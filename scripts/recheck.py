"""Repeat eight fixed orders, retaining raw measurements even on mismatch."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from native_audit import IndependentModel, compare
from run import diagnostic, verify_freeze, write_new

BASE = Path(__file__).resolve().parents[1]


def binding(root):
    verify_freeze(root)
    return {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (
            "freeze.json",
            "inputs/model-artifacts.json",
            "inputs/runtime.json",
            "scripts/native_audit.py",
            "scripts/recheck.py",
            "inputs/private/cases.json",
            "results/native.jsonl",
        )
    }


def fixed_cases(private):
    fixed = []
    for split in ("development", "test"):
        chosen = sorted(
            (row for row in private if row["split"] == split), key=lambda row: row["id"]
        )[:2]
        fixed.extend(
            (case, order) for case in chosen for order in ([0, 1, 2, 3], [0, 1, 3, 2])
        )
    return fixed


def compare_and_keep(row, request, measured, selected, compare_fn=compare):
    row.update(
        request=request, independent=measured, status="measured; comparison pending"
    )
    assert request == selected
    compare_fn(row["original"], measured)
    row["status"] = "passed"


def perform(root, model_factory=IndependentModel):
    identities = binding(root)
    target = root / "results/native-recheck.json"
    assert not target.exists()
    start = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "state": "starting eight fixed source orders",
        "bindings": identities,
    }
    write_new(root / "results/native-recheck-start.json", start)
    private = json.loads((root / "inputs/private/cases.json").read_text())
    original = {
        (r["id"], tuple(r["order"])): r
        for r in (
            json.loads(line)
            for line in (root / "results/native.jsonl").read_text().splitlines()
        )
    }
    evidence = []
    model = None
    failure = None
    try:
        model = model_factory()
        with (root / "results/native-recheck-attempt.jsonl").open(
            "x", buffering=1
        ) as stream:
            for case, order in fixed_cases(private):
                row = {
                    "id": case["id"],
                    "split": case["split"],
                    "order": order,
                    "original": original[(case["id"], tuple(order))],
                    "status": "started",
                }
                stream.write(json.dumps(row) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                evidence.append(row)
                try:
                    request, measured = model.measure(case, order)
                    selected = next(r for r in case["requests"] if r["order"] == order)
                    compare_and_keep(row, request, measured, selected)
                except BaseException as error:
                    row.update(
                        status="failed",
                        error_type=type(error).__name__,
                        error=str(error),
                        last_native_attempt=diagnostic(
                            getattr(model, "last_attempt", None)
                        ),
                    )
                    raise
                finally:
                    row.update(
                        attempted_native_calls=model.calls,
                        observed_native_calls=model.observed,
                    )
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
            assert model.calls == model.observed == 8
    except BaseException as error:
        failure = {
            "status": "failed",
            "error_type": type(error).__name__,
            "error": str(error),
        }
        raise
    finally:
        attempted = model.calls if model else 0
        observed = model.observed if model else 0
        if model:
            model.close()
        write_new(
            root / "results/native-recheck-attempt.json",
            {
                "bindings": identities,
                "failure": failure,
                "attempted_native_calls": attempted,
                "observed_native_calls": observed,
                "completed_comparisons": sum(r["status"] == "passed" for r in evidence),
                "receipts": evidence,
            },
        )
    assert binding(root) == identities
    output = {
        "passed": True,
        "native_calls": 8,
        "fixed_cases": 4,
        "bindings": identities,
        "comparisons": evidence,
        "scope": "Eight repeated native orders; every final aggregate checked independently from original logits, not repeated here.",
    }
    write_new(target, output)
    return output


if __name__ == "__main__":
    perform(BASE)
    print("Eight fixed independent native source comparisons passed")
