"""Recount the three published example arrays without importing author code."""

import hashlib
import json
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]


def transitions(left, right):
    if left.ndim != 1 or right.ndim != 1 or left.shape != right.shape or len(left) == 0:
        raise ValueError("Equal nonempty binary vectors required")
    if not np.isin(left, [0, 1]).all() or not np.isin(right, [0, 1]).all():
        raise ValueError("Nonbinary published values")
    matrix = [[int(np.sum((left == a) & (right == b))) for b in (0, 1)] for a in (0, 1)]
    n = len(left)
    return {
        "n": n,
        "transitions": matrix,
        "matches": matrix[0][0] + matrix[1][1],
        "agreement": (matrix[0][0] + matrix[1][1]) / n,
        "left_correct": int(np.sum(left)),
        "right_correct": int(np.sum(right)),
        "left_accuracy": float(np.mean(left)),
        "right_accuracy": float(np.mean(right)),
        "difference": float(np.mean(right) - np.mean(left)),
    }


if __name__ == "__main__":
    manifest = json.loads((BASE / "inputs/published-vector-manifest.json").read_text())
    vectors = {}
    for row in manifest["files"]:
        file = BASE / "source/published-vectors" / Path(row["path"]).name
        data = file.read_bytes()
        assert (
            len(data) == row["bytes"]
            and hashlib.sha256(data).hexdigest() == row["sha256"]
        )
        assert (
            hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            == row["git_blob"]
        )
        vectors[file.stem] = np.load(file, allow_pickle=False)
    clean = vectors["llama_31_8b_clean_typo"]
    output = {
        "source_revision": manifest["revision"],
        "fidelity": transitions(clean, vectors["llama_31_8b_clean_vanilla"]),
        "resistance": transitions(clean, vectors["llama_31_8b_conta_typo"]),
        "scope": "Published binary correctness-vector reproduction only; no new contamination intervention or predicted answer identities are available.",
    }
    assert format(output["fidelity"]["agreement"], ".4f") == "0.9505"
    assert format(output["resistance"]["agreement"], ".4f") == "0.8925"
    with (BASE / "results/published-reproduction.json").open("x") as stream:
        json.dump(output, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(output))
