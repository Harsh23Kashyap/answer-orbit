"""Validate every saved repeat receipt instead of trusting its passed flag."""

import hashlib
from pathlib import Path

from native_audit import compare

NAMES = (
    "freeze.json",
    "inputs/model-artifacts.json",
    "inputs/runtime.json",
    "scripts/native_audit.py",
    "scripts/recheck.py",
    "inputs/private/cases.json",
    "results/native.jsonl",
)


def inspect(report, private, native, hashes):
    assert (
        report["passed"] is True
        and report["native_calls"] == 8
        and report["fixed_cases"] == 4
    )
    assert set(report["bindings"]) == set(NAMES)
    assert report["bindings"] == hashes
    source = {(r["id"], tuple(r["order"])): r for r in native}
    expected = []
    for split in ("development", "test"):
        subset = sorted(
            (case for case in private if case["split"] == split), key=lambda r: r["id"]
        )[:2]
        assert len(subset) == 2
        expected.extend(
            (case, order) for case in subset for order in ([0, 1, 2, 3], [0, 1, 3, 2])
        )
    assert len(report["comparisons"]) == len(expected) == 8
    for i, (row, (case, order)) in enumerate(
        zip(report["comparisons"], expected, strict=True), 1
    ):
        assert (
            row["id"] == case["id"]
            and row["split"] == case["split"]
            and row["order"] == order
        )
        assert row["status"] == "passed"
        assert (
            type(row["attempted_native_calls"]) is int
            and row["attempted_native_calls"] == i
        )
        assert (
            type(row["observed_native_calls"]) is int
            and row["observed_native_calls"] == i
        )
        request = next(r for r in case["requests"] if r["order"] == order)
        assert row["request"] == request
        original = source[(case["id"], tuple(order))]
        assert row["original"] == original
        repeat = row["independent"]
        assert type(repeat["native_call"]) is int and repeat["native_call"] == i
        assert repeat["observed_input_sha256"] == request["input_sha256"]
        assert repeat["runtime_manifest_sha256"] == hashes["inputs/runtime.json"]
        compare(original, repeat)
    return {
        "passed": True,
        "fixed_cases": 4,
        "repeated_orders": 8,
        "scope": "Exact prospective repeat IDs/orders, every original binding and actual repeat comparison independently checked.",
    }


def current_hashes(root):
    return {
        name: hashlib.sha256((Path(root) / name).read_bytes()).hexdigest()
        for name in NAMES
    }
