"""One non-overwriting, frozen source pass with durable native receipts."""

import hashlib
import json
import math
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
from core import analyze, summarize_case
from native import Model


def utc():
    return datetime.now(UTC).isoformat()


def verify_freeze(root):
    freeze = json.loads((root / "freeze.json").read_text())
    assert freeze["state"] == "prospective; zero ARC forwards"
    for row in freeze["files"]:
        path = root / row["path"]
        assert path.stat().st_size == row["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], row[
            "path"
        ]
        if row["committed"]:
            committed = subprocess.check_output(
                ["git", "show", freeze["input_commit"] + ":" + row["path"]], cwd=root
            )
            assert hashlib.sha256(committed).hexdigest() == row["sha256"]
    assert (
        subprocess.check_output(["git", "show", "HEAD:freeze.json"], cwd=root)
        == (root / "freeze.json").read_bytes()
    )
    return freeze


def diagnostic(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {"nonfinite": repr(value)}
    if isinstance(value, dict):
        return {k: diagnostic(v) for k, v in value.items()}
    if isinstance(value, list):
        return [diagnostic(v) for v in value]
    return value


def write_new(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    verify_freeze(BASE)
    paths = [
        BASE / "results" / name
        for name in (
            "run-start.json",
            "native.jsonl",
            "run-complete.json",
            "cases.json",
            "analysis.json",
            "native-recheck.json",
            "analysis-validation.json",
            "receipt-validation.json",
        )
    ]
    if any(path.exists() for path in paths):
        raise FileExistsError(
            "Prior source attempt/output exists; preserve it and review recovery separately"
        )
    preflight = json.loads((BASE / "analysis/native-preflight-passed.json").read_text())
    assert preflight["passed"] and preflight["source_calls"] == 0
    for name, value in preflight["code"].items():
        assert hashlib.sha256((BASE / name).read_bytes()).hexdigest() == value
    frozen = hashlib.sha256((BASE / "freeze.json").read_bytes()).hexdigest()
    write_new(
        paths[0],
        {
            "utc": utc(),
            "pid": os.getpid(),
            "freeze_sha256": frozen,
            "head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=BASE, text=True
            ).strip(),
            "state": "starting single unchanged source pass",
        },
    )
    private = json.loads((BASE / "inputs/private/cases.json").read_text())
    output = []
    started = time.perf_counter()
    model = Model()
    try:
        with paths[1].open("x", buffering=1) as stream:
            for case in private:
                records = []
                for request in case["requests"]:
                    row = {
                        "id": case["id"],
                        "split": case["split"],
                        **{k: v for k, v in request.items() if k != "input_ids"},
                    }
                    try:
                        row.update(model.score(request), status="ok")
                    except BaseException as error:
                        row.update(
                            status="error",
                            error_type=type(error).__name__,
                            error=str(error),
                            native_attempt=diagnostic(
                                getattr(model, "last_attempt", None)
                            ),
                        )
                        stream.write(json.dumps(row, allow_nan=False) + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                        raise
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
                    records.append(row)
                output.append(
                    {
                        "id": case["id"],
                        "split": case["split"],
                        "gold": case["gold"],
                        "records": records,
                        "summary": summarize_case(records, case["gold"]),
                    }
                )
                stream.flush()
                os.fsync(stream.fileno())
                print(
                    json.dumps(
                        {
                            "completed_questions": len(output),
                            "native_calls": model.calls,
                            "seconds": time.perf_counter() - started,
                        }
                    ),
                    flush=True,
                )
        assert model.calls == model.observed_calls == 5760
    finally:
        model.close()
    write_new(paths[3], output)
    write_new(paths[4], analyze(output))
    write_new(
        paths[2],
        {
            "utc": utc(),
            "freeze_sha256": frozen,
            "source_calls": 5760,
            "questions": len(output),
            "elapsed_seconds": time.perf_counter() - started,
            "native_sha256": hashlib.sha256(paths[1].read_bytes()).hexdigest(),
        },
    )
