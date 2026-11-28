"""Recount public numeric evidence while retaining the private native-check boundary."""

import hashlib
import json
import subprocess
from pathlib import Path

from check_receipts import verify as receipts
from check_results import verify as analyze
from native_audit import compare

BASE = Path(__file__).resolve().parents[1]


def sha(name):
    return hashlib.sha256((BASE / name).read_bytes()).hexdigest()


def inspect():
    freeze = json.loads((BASE / "freeze.json").read_text())
    public_count = 0
    for row in freeze["files"]:
        if not row["committed"]:
            continue
        assert sha(row["path"]) == row["sha256"]
        original = subprocess.check_output(
            ["git", "show", freeze["input_commit"] + ":" + row["path"]], cwd=BASE
        )
        assert hashlib.sha256(original).hexdigest() == row["sha256"]
        public_count += 1
    selection = json.loads((BASE / "inputs/selection.json").read_text())
    raw = [
        json.loads(line)
        for line in (BASE / "results/native.jsonl").read_text().splitlines()
    ]
    cases = json.loads((BASE / "results/cases.json").read_text())
    report = json.loads((BASE / "results/analysis.json").read_text())
    receipts(
        selection,
        raw,
        sha("inputs/model-artifacts.json"),
        cases,
        sha("inputs/runtime.json"),
    )
    analyze(cases, report)
    local = json.loads((BASE / "results/validation.json").read_text())
    assert local["passed"] is True
    for name in (
        "freeze.json",
        "inputs/selection.json",
        "inputs/model-artifacts.json",
        "results/native.jsonl",
        "results/cases.json",
        "results/analysis.json",
    ):
        assert local["bindings"][name] == sha(name)
    repeat = json.loads((BASE / "results/native-repeat-summary.json").read_text())
    assert repeat["schema"] == "answer-orbit/public-native-repeat-v1"
    assert (
        repeat["original_report_sha256"]
        == local["bindings"]["results/native-recheck.json"]
    )
    assert (
        repeat["passed"] is True
        and repeat["native_calls"] == 8
        and repeat["fixed_cases"] == 4
    )
    assert set(repeat["bindings"]) == {
        "freeze.json",
        "inputs/model-artifacts.json",
        "inputs/runtime.json",
        "scripts/native_audit.py",
        "scripts/recheck.py",
        "inputs/private/cases.json",
        "results/native.jsonl",
    }
    for name, digest in repeat["bindings"].items():
        if name == "inputs/private/cases.json":
            assert digest == selection["private_sha256"]
        else:
            assert digest == sha(name)
    expected = []
    for split in ("development", "test"):
        chosen = sorted(
            (case for case in selection["cases"] if case["split"] == split),
            key=lambda r: r["id"],
        )[:2]
        expected.extend(
            (case, order) for case in chosen for order in ([0, 1, 2, 3], [0, 1, 3, 2])
        )
    assert len(repeat["comparisons"]) == len(expected) == 8
    by_key = {(row["id"], tuple(row["order"])): row for row in raw}
    for number, (measured, (case, order)) in enumerate(
        zip(repeat["comparisons"], expected, strict=True), 1
    ):
        assert (
            measured["id"] == case["id"]
            and measured["split"] == case["split"]
            and measured["order"] == order
            and measured["status"] == "passed"
        )
        assert (
            measured["attempted_native_calls"]
            == measured["observed_native_calls"]
            == measured["independent"]["native_call"]
            == number
        )
        assert measured["request"] == next(
            r for r in case["requests"] if r["order"] == order
        )
        assert measured["original"] == by_key[(case["id"], tuple(order))]
        assert measured["independent"]["runtime_manifest_sha256"] == sha(
            "inputs/runtime.json"
        )
        compare(measured["original"], measured["independent"])
    return {
        "passed": True,
        "frozen_public_files": public_count,
        "frozen_private_files_unavailable": len(freeze["files"]) - public_count,
        "original_native_receipts": 5760,
        "questions": 240,
        "methods": 8,
        "bootstrap_draws": 2000,
        "saved_numeric_native_repeats": 8,
        "scope": "Public committed-science and complete numeric recount. Actual model execution, original token reconstruction and private native-check files are local evidence; this public check performs no fresh inference.",
    }


if __name__ == "__main__":
    print(json.dumps(inspect()))
