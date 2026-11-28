"""Scalar verification of published-vector transitions and saved example endpoints."""

import json
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    arrays = {
        name: np.load(
            BASE / "source/published-vectors" / ("llama_31_8b_" + name + ".npy"),
            allow_pickle=False,
        ).tolist()
        for name in ("clean_typo", "clean_vanilla", "conta_typo")
    }
    report = json.loads((BASE / "results/published-reproduction.json").read_text())
    assert report["source_revision"] == "27dba45e8071b42ff1c7eb9d28cf6d5816f78363"
    for metric, other in (("fidelity", "clean_vanilla"), ("resistance", "conta_typo")):
        a, b = arrays["clean_typo"], arrays[other]
        assert len(a) == len(b) == 1172
        assert all(x in (0, 1) for x in a + b)
        counts = [
            [
                sum(x == i and y == j for x, y in zip(a, b, strict=True))
                for j in range(2)
            ]
            for i in range(2)
        ]
        observed = report[metric]
        assert observed["transitions"] == counts and observed["n"] == len(a)
        assert observed["matches"] == counts[0][0] + counts[1][1]
        assert observed["agreement"] == sum(
            x == y for x, y in zip(a, b, strict=True)
        ) / len(a)
        assert observed["left_correct"] == sum(a) and observed["right_correct"] == sum(
            b
        )
        assert observed["left_accuracy"] == sum(a) / len(a) and observed[
            "right_accuracy"
        ] == sum(b) / len(b)
        assert abs(observed["difference"] - (sum(b) - sum(a)) / len(a)) < 1e-12
    with (BASE / "results/published-validation.json").open("x") as stream:
        json.dump(
            {
                "passed": True,
                "vectors": 3,
                "rows_per_vector": 1172,
                "paired_transition_tables": 2,
                "author_code_executed": False,
            },
            stream,
            indent=2,
        )
    print("Published reproduction independently recounted: three 1,172-row vectors")
