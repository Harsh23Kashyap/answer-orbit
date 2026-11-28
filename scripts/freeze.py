"""Seal committed scientific inputs and private source bytes before ARC forwards."""

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PRIVATE = [
    "inputs/private/cases.json",
    "source/arc/README.md",
    "source/arc/ARC-Challenge/validation-00000-of-00001.parquet",
    "source/arc/ARC-Challenge/test-00000-of-00001.parquet",
    "analysis/native-preflight-passed.json",
]


def freeze():
    if (BASE / "freeze.json").exists():
        raise FileExistsError("Freeze already exists")
    if any(
        (BASE / "results" / name).exists()
        for name in ("native.jsonl", "run-start.json", "cases.json", "analysis.json")
    ):
        raise FileExistsError("ARC outputs already exist")
    status = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=BASE, text=True
    )
    assert not status.strip(), "Commit scientific inputs before sealing"
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=BASE, text=True
    ).strip()
    files = []
    names = (BASE / "FREEZE_INPUTS.txt").read_text().splitlines()
    assert len(names) == len(set(names)) and all(
        name and not name.startswith("/") and ".." not in Path(name).parts
        for name in names
    )
    for name in names + PRIVATE:
        file = BASE / name
        content = file.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if name in names:
            assert (
                subprocess.check_output(["git", "show", commit + ":" + name], cwd=BASE)
                == content
            )
        files.append(
            {
                "path": name,
                "bytes": len(content),
                "sha256": digest,
                "committed": name in names,
            }
        )
    result = {
        "state": "prospective; zero ARC forwards",
        "utc": datetime.now(timezone.utc).isoformat(),
        "input_commit": commit,
        "files": files,
        "native_preflight_calls": 32,
        "scope": "Two retained authored fixture passes (16 calls each); first followed by formatting/runtime/evidence-retention changes, final exact scoring-code binding passed. Published example-vector outcomes are separate prior targets, not ARC outputs.",
    }
    with (BASE / "freeze.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(
        json.dumps(
            {
                "input_commit": commit,
                "files": len(files),
                "sha256": hashlib.sha256(
                    (BASE / "freeze.json").read_bytes()
                ).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    freeze()
