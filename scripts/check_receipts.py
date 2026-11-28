"""Check the saved native stream against every prospectively selected request."""

import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RUNTIME = "float32 MPS/eager; singleton all-one mask; no cache"


def verify(selection, rows, artifact_sha, cases=None, runtime_sha=None):
    expected = [
        (case, request) for case in selection["cases"] for request in case["requests"]
    ]
    assert len(expected) == len(rows) == 5760
    seen = set()
    for number, ((case, request), row) in enumerate(
        zip(expected, rows, strict=True), 1
    ):
        assert (
            row["status"] == "ok"
            and row["id"] == case["id"]
            and row["split"] == case["split"]
        )
        assert row["order"] == request["order"]
        assert all(type(i) is int for i in row["order"])
        assert (
            row["input_sha256"]
            == row["observed_input_sha256"]
            == request["input_sha256"]
        )
        assert row["prompt_sha256"] == request["prompt_sha256"]
        assert type(row["tokens"]) is int and row["tokens"] == request["tokens"]
        assert type(row["native_call"]) is int and row["native_call"] == number
        if runtime_sha is not None:
            assert row["runtime_manifest_sha256"] == runtime_sha
        assert (
            row["model_artifacts_sha256"] == artifact_sha and row["runtime"] == RUNTIME
        )
        assert len(row["logits"]) == 4 and all(
            type(x) in (int, float) and math.isfinite(x) for x in row["logits"]
        )
        assert (
            type(row["elapsed_ms"]) in (int, float)
            and math.isfinite(row["elapsed_ms"])
            and row["elapsed_ms"] >= 0
        )
        identity = (row["id"], tuple(row["order"]))
        assert identity not in seen
        seen.add(identity)
    if cases is not None:
        assert len(cases) == 240
        for case, chosen in zip(cases, selection["cases"], strict=True):
            assert case["id"] == chosen["id"] and case["split"] == chosen["split"]
            assert type(case["gold"]) is int and case["gold"] == chosen["gold"]
            assert case["records"] == [row for row in rows if row["id"] == case["id"]]
    return {
        "passed": True,
        "requests": len(rows),
        "source_input_identities": len(seen),
        "scope": "All original native receipts bound to selected source/prompt/token/artifact identities; repeat native execution is checked separately.",
    }


if __name__ == "__main__":
    file = BASE / "results/native.jsonl"
    rows = [json.loads(line) for line in file.read_text().splitlines()]
    manifest = BASE / "inputs/model-artifacts.json"
    output = verify(
        json.loads((BASE / "inputs/selection.json").read_text()),
        rows,
        hashlib.sha256(manifest.read_bytes()).hexdigest(),
        json.loads((BASE / "results/cases.json").read_text()),
    )
    output["native_sha256"] = hashlib.sha256(file.read_bytes()).hexdigest()
    with (BASE / "results/receipt-validation.json").open("x") as stream:
        stream.write(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output))
