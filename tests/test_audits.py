"""Corruption fixtures for raw evidence, control ceilings and frozen inputs."""

import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch as mock_patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
sys.path.insert(0, str(BASE / "scripts"))
from check_receipts import RUNTIME
from check_receipts import verify as audit_receipts
from check_recheck import NAMES
from check_recheck import inspect as audit_repeat
from check_results import verify as audit_results
from native_audit import compare
from recheck import compare_and_keep, perform
from reproduce_vectors import transitions
from run import diagnostic, write_new
from test_core import records_for

from core import aggregates, analyze, summarize_case


def census():
    rows = []
    for i in range(240):
        records = records_for([2.0, 1.0, 0.0, -1.0])
        rows.append(
            {
                "id": str(i),
                "split": "development" if i < 80 else "test",
                "gold": i % 4,
                "records": records,
                "summary": summarize_case(records, i % 4),
            }
        )
    return rows


def evidence():
    selection, receipts = {"cases": []}, []
    for i in range(240):
        case = {
            "id": str(i),
            "split": "development" if i < 80 else "test",
            "gold": i % 4,
            "requests": [],
        }
        for request in records_for([1.0, 2.0, 0.0, -1.0]):
            spec = {
                "order": request["order"],
                "tokens": 10,
                "input_sha256": str(i) + str(request["order"]),
                "prompt_sha256": "prompt",
            }
            case["requests"].append(spec)
            receipts.append(
                {
                    "id": case["id"],
                    "split": case["split"],
                    **spec,
                    "status": "ok",
                    "observed_input_sha256": spec["input_sha256"],
                    "native_call": len(receipts) + 1,
                    "model_artifacts_sha256": "artifact",
                    "runtime": RUNTIME,
                    "elapsed_ms": 1.0,
                    "logits": request["logits"],
                }
            )
        selection["cases"].append(case)
    return selection, receipts


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = census()
        cls.analysis = analyze(cls.cases)
        cls.selection, cls.receipts = evidence()

    def test_full_independent_census_and_every_bootstrap_draw(self):
        self.assertTrue(audit_results(self.cases, self.analysis)["passed"])

    def test_each_bootstrap_draw_reselects_the_strongest_control(self):
        cases = deepcopy(self.cases)
        for i, row in enumerate(r for r in cases if r["split"] == "test"):
            flags = row["summary"]["correct"]
            flags.update({method: 0 for method in flags})
            flags["original"] = int(i < 80)
            flags["mean_probability"] = int(i >= 80)
            flags["worst_margin"] = int(i < 80)
        result = analyze(cases)
        self.assertEqual(result["primary"]["gain_count"], 0)
        self.assertTrue(all(value <= 0 for value in result["bootstrap"]["differences"]))
        self.assertTrue(any(value < 0 for value in result["bootstrap"]["differences"]))
        self.assertFalse(result["primary"]["target_met"])

    def test_a_deleted_strong_control_is_rejected(self):
        changed = deepcopy(self.analysis)
        changed["primary"]["controls"].remove("mean_probability")
        with self.assertRaises(AssertionError):
            audit_results(self.cases, changed)

    def test_a_changed_bootstrap_draw_is_rejected(self):
        changed = deepcopy(self.analysis)
        changed["bootstrap"]["indices"][0][0] = (
            changed["bootstrap"]["indices"][0][0] + 1
        ) % 160
        with self.assertRaises(AssertionError):
            audit_results(self.cases, changed)

    def test_a_changed_answer_mapping_is_rejected(self):
        changed = deepcopy(self.cases)
        changed[0]["summary"]["predictions"]["original"] = 3
        with self.assertRaises(AssertionError):
            audit_results(changed, self.analysis)

    def test_raw_receipt_census_passes(self):
        self.assertTrue(
            audit_receipts(self.selection, self.receipts, "artifact")["passed"]
        )

    def test_raw_corruptions_are_not_silent_fallbacks(self):
        patches = [
            {"status": "error"},
            {"id": "invented"},
            {"split": "test"},
            {"tokens": 9},
            {"observed_input_sha256": "wrong"},
            {"model_artifacts_sha256": "wrong"},
            {"native_call": True},
            {"logits": [0, 1, float("nan"), 2]},
            {"elapsed_ms": -1},
            {"order": [False, 1, 2, 3]},
            {"runtime": "CPU fallback"},
        ]
        for patch in patches:
            changed = deepcopy(self.receipts)
            changed[0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(AssertionError):
                audit_receipts(self.selection, changed, "artifact")

    def test_missing_or_duplicated_raw_order_rejected(self):
        with self.assertRaises(AssertionError):
            audit_receipts(self.selection, self.receipts[:-1], "artifact")
        changed = deepcopy(self.receipts)
        changed[1] = changed[0]
        with self.assertRaises(AssertionError):
            audit_receipts(self.selection, changed, "artifact")

    def test_case_summary_cannot_swap_gold_or_raw_logits(self):
        cases = [
            {
                "id": c["id"],
                "split": c["split"],
                "gold": c["gold"],
                "records": self.receipts[i * 24 : (i + 1) * 24],
            }
            for i, c in enumerate(self.selection["cases"])
        ]
        self.assertTrue(
            audit_receipts(self.selection, self.receipts, "artifact", cases)["passed"]
        )
        cases[0]["gold"] = 3
        with self.assertRaises(AssertionError):
            audit_receipts(self.selection, self.receipts, "artifact", cases)

    def test_bool_choice_identity_rejected(self):
        rows = records_for([0, 1, 2, 3])
        rows[0]["order"][0] = False
        with self.assertRaises(ValueError):
            aggregates(rows)

    def test_native_comparison_rejects_input_and_numerical_drift(self):
        left = {"observed_input_sha256": "same", "tokens": 10, "logits": [0, 1, 2, 3]}
        compare(left, deepcopy(left))
        for patch in (
            {"observed_input_sha256": "wrong"},
            {"tokens": 9},
            {"logits": [0, 1, 2, 3.01]},
        ):
            with self.assertRaises(AssertionError):
                compare(left, left | patch)

    def test_runtime_receipt_binding_rejects_missing_or_changed_manifest(self):
        with self.assertRaises(KeyError):
            audit_receipts(
                self.selection, self.receipts, "artifact", runtime_sha="runtime"
            )
        changed = deepcopy(self.receipts)
        for row in changed:
            row["runtime_manifest_sha256"] = "runtime"
        self.assertTrue(
            audit_receipts(self.selection, changed, "artifact", runtime_sha="runtime")[
                "passed"
            ]
        )
        changed[-1]["runtime_manifest_sha256"] = "other"
        with self.assertRaises(AssertionError):
            audit_receipts(self.selection, changed, "artifact", runtime_sha="runtime")

    def test_repeat_report_cannot_replace_native_evidence_with_a_passed_flag(self):
        hashes = {name: "hash" for name in NAMES}
        native = deepcopy(self.receipts)
        for row in native:
            row["runtime_manifest_sha256"] = "hash"
        source = {(r["id"], tuple(r["order"])): r for r in native}
        comparisons = []
        for split in ("development", "test"):
            chosen = sorted(
                (c for c in self.selection["cases"] if c["split"] == split),
                key=lambda r: r["id"],
            )[:2]
            for case in chosen:
                for order in ([0, 1, 2, 3], [0, 1, 3, 2]):
                    original = source[(case["id"], tuple(order))]
                    request = next(r for r in case["requests"] if r["order"] == order)
                    number = len(comparisons) + 1
                    comparisons.append(
                        {
                            "id": case["id"],
                            "split": split,
                            "order": order,
                            "status": "passed",
                            "attempted_native_calls": number,
                            "observed_native_calls": number,
                            "original": original,
                            "request": request,
                            "independent": original | {"native_call": number},
                        }
                    )
        report = {
            "passed": True,
            "native_calls": 8,
            "fixed_cases": 4,
            "bindings": hashes,
            "comparisons": comparisons,
        }
        self.assertTrue(
            audit_repeat(report, self.selection["cases"], native, hashes)["passed"]
        )
        for field, value in (("bindings", {}), ("comparisons", [{}] * 8)):
            with self.assertRaises((AssertionError, KeyError)):
                audit_repeat(
                    report | {field: value}, self.selection["cases"], native, hashes
                )
        altered = deepcopy(report)
        altered["comparisons"][0]["independent"]["logits"][0] += 1
        with self.assertRaises(AssertionError):
            audit_repeat(altered, self.selection["cases"], native, hashes)

    def test_mismatching_native_measurement_is_retained(self):
        row = {
            "original": {
                "observed_input_sha256": "same",
                "tokens": 2,
                "logits": [0, 1, 2, 3],
            }
        }
        measured = {
            "observed_input_sha256": "same",
            "tokens": 2,
            "logits": [0, 1, 2, 4],
        }
        request = {"input_ids": [1, 2]}
        with self.assertRaises(AssertionError):
            compare_and_keep(row, request, measured, request)
        self.assertEqual(row["independent"], measured)
        self.assertEqual(row["request"], request)
        self.assertNotEqual(row["status"], "passed")

    def test_nonfinite_error_receipts_remain_json_serializable(self):
        value = diagnostic({"logits": [float("nan"), float("inf"), 1]})
        encoded = json.dumps(value, allow_nan=False)
        self.assertIn('"nonfinite": "nan"', encoded)

    def test_failed_native_setup_has_a_durable_error_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "inputs/private").mkdir(parents=True)
            (root / "results").mkdir()
            (root / "inputs/private/cases.json").write_text(
                json.dumps(self.selection["cases"])
            )
            (root / "results/native.jsonl").write_text(
                "\n".join(json.dumps(r) for r in self.receipts)
            )

            def fail():
                raise RuntimeError("authored loader failure")

            with (
                mock_patch("recheck.binding", return_value={}),
                self.assertRaises(RuntimeError),
            ):
                perform(root, model_factory=fail)
            receipt = json.loads(
                (root / "results/native-recheck-attempt.json").read_text()
            )
            self.assertEqual(receipt["failure"]["error_type"], "RuntimeError")
            self.assertEqual(receipt["failure"]["error"], "authored loader failure")
            self.assertEqual(receipt["attempted_native_calls"], 0)
            self.assertFalse((root / "results/native-recheck.json").exists())

    def test_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "result.json"
            write_new(path, {"first": True})
            with self.assertRaises(FileExistsError):
                write_new(path, {"first": False})
            self.assertEqual(json.loads(path.read_text()), {"first": True})

    def test_published_accuracy_equality_is_not_matching(self):
        import numpy as np

        result = transitions(np.array([1, 0, 0, 1]), np.array([0, 1, 1, 0]))
        self.assertEqual(result["difference"], 0)
        self.assertEqual(result["agreement"], 0)
        with self.assertRaises(ValueError):
            transitions(np.array([1, 2]), np.array([1, 0]))


if __name__ == "__main__":
    unittest.main()
