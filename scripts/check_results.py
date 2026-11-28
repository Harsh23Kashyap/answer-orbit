"""Independent scalar audit of every order, answer identity and bootstrap draw."""

import hashlib
import itertools
import json
import math
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
BASELINES = (
    "original",
    "cyclic_mean",
    "mean_probability",
    "mean_log_probability",
    "plurality",
    "mean_margin",
    "median_log_probability",
)
ALL = (*BASELINES, "worst_margin")


def fixed(value):
    return float(
        Decimal(str(float(value))).quantize(
            Decimal("0.0000000001"), rounding=ROUND_HALF_EVEN
        )
    )


def recalculate(records, answer):
    assert type(answer) is int and answer in (0, 1, 2, 3)
    assert len(records) == 24
    orders = list(itertools.permutations((0, 1, 2, 3)))
    by_order = {}
    for record in records:
        order = record["order"]
        assert len(order) == 4 and all(type(i) is int for i in order)
        key = tuple(order)
        assert key in orders and key not in by_order
        assert len(record["logits"]) == 4
        assert all(
            type(v) in (int, float) and math.isfinite(v) for v in record["logits"]
        )
        by_order[key] = record["logits"]
    assert set(by_order) == set(orders)
    p, log, margin, choices = {}, {}, {}, []
    for order in orders:
        values = by_order[order]
        offset = max(values)
        denominator = offset + math.log(math.fsum(math.exp(x - offset) for x in values))
        ordered_log = [
            values[order.index(identity)] - denominator for identity in range(4)
        ]
        log[order] = ordered_log
        p[order] = [math.exp(value) for value in ordered_log]
        margin[order] = [
            ordered_log[i] - max(value for j, value in enumerate(ordered_log) if j != i)
            for i in range(4)
        ]
        choices.append(min(range(4), key=lambda i: (-p[order][i], i)))
    rotations = [tuple(range(i, 4)) + tuple(range(i)) for i in range(4)]
    vectors = {
        "original": p[(0, 1, 2, 3)],
        "cyclic_mean": [
            math.fsum(p[order][i] for order in rotations) / 4 for i in range(4)
        ],
        "mean_probability": [
            math.fsum(p[order][i] for order in orders) / 24 for i in range(4)
        ],
        "mean_log_probability": [
            math.fsum(log[order][i] for order in orders) / 24 for i in range(4)
        ],
        "plurality": [choices.count(i) for i in range(4)],
        "mean_margin": [
            math.fsum(margin[order][i] for order in orders) / 24 for i in range(4)
        ],
        "median_log_probability": [
            (
                sorted(log[order][i] for order in orders)[11]
                + sorted(log[order][i] for order in orders)[12]
            )
            / 2
            for i in range(4)
        ],
        "worst_margin": [min(margin[order][i] for order in orders) for i in range(4)],
    }
    vectors = {name: [fixed(v) for v in values] for name, values in vectors.items()}
    predictions = {
        name: min(range(4), key=lambda i: (-values[i], i))
        for name, values in vectors.items()
    }
    origin = choices[0]
    audit = {
        "orders": 24,
        "order_correct": sum(i == answer for i in choices),
        "exact_answer_matches_original": choices.count(origin),
        "correctness_matches_original": sum(
            (i == answer) == (origin == answer) for i in choices
        ),
        "both_wrong_but_answer_changed": sum(
            origin != answer and i != answer and i != origin for i in choices
        ),
        "correct_to_wrong": sum(origin == answer and i != answer for i in choices),
        "wrong_to_correct": sum(origin != answer and i == answer for i in choices),
    }
    all_pairs = list(itertools.combinations(choices, 2))
    histogram = [choices.count(i) for i in range(4)]
    pair_audit = {
        "denominator": len(all_pairs),
        "exact_answer_agreement": sum(a == b for a, b in all_pairs),
        "correctness_agreement": sum(
            (a == answer) == (b == answer) for a, b in all_pairs
        ),
        "both_wrong_different_answer": sum(
            a != answer and b != answer and a != b for a, b in all_pairs
        ),
        "top_choice_entropy_bits": -math.fsum(
            (n / 24) * math.log2(n / 24) for n in histogram if n
        ),
    }
    return {
        "pair_audit": pair_audit,
        "scores": vectors,
        "predictions": predictions,
        "per_order_predictions": choices,
        "correct": {name: int(i == answer) for name, i in predictions.items()},
        "order_audit": audit,
    }


def verify(cases, report):
    assert len(cases) == 240 and len({row["id"] for row in cases}) == 240
    assert [row["split"] for row in cases].count("development") == 80
    assert [row["split"] for row in cases].count("test") == 160
    for row in cases:
        assert row["summary"] == recalculate(row["records"], row["gold"])
    counts = {
        split: {
            method: sum(
                row["summary"]["correct"][method]
                for row in cases
                if row["split"] == split
            )
            for method in ALL
        }
        for split in ("development", "test")
    }
    assert report["correct_counts"] == counts
    assert report["counts"] == {"development": 80, "test": 160, "source_forwards": 5760}
    test = [row for row in cases if row["split"] == "test"]
    best = max(counts["test"][method] for method in BASELINES)
    gain_count = counts["test"]["worst_margin"] - best
    observed = report["primary"]
    assert observed["proposed"] == "worst_margin" and observed["controls"] == list(
        BASELINES
    )
    assert observed["gain_count"] == gain_count and observed["gain"] == gain_count / 160
    assert observed["strongest_controls"] == [
        method for method in BASELINES if counts["test"][method] == best
    ]
    draws = (
        np.random.Generator(np.random.PCG64(20261128))
        .integers(0, 160, size=(2000, 160))
        .tolist()
    )
    assert (
        report["bootstrap"]["rng"] == "NumPy PCG64"
        and report["bootstrap"]["seed"] == 20261128
    )
    assert report["bootstrap"]["indices"] == draws
    diffs = []
    for draw in draws:
        values = {
            name: sum(test[i]["summary"]["correct"][name] for i in draw) for name in ALL
        }
        diffs.append(
            (values["worst_margin"] - max(values[name] for name in BASELINES)) / 160
        )
    assert report["bootstrap"]["differences"] == diffs
    ordered = sorted(diffs)
    interval = []
    for p in (0.025, 0.975):
        position = (len(ordered) - 1) * p
        a, b = math.floor(position), math.ceil(position)
        interval.append(ordered[a] + (ordered[b] - ordered[a]) * (position - a))
    assert all(
        abs(a - b) <= 1e-12
        for a, b in zip(interval, observed["interval95"], strict=True)
    )
    assert observed["target"] == 0.05
    assert observed["target_met"] == (gain_count * 100 >= 160 * 5 and interval[0] > 0)
    return {
        "passed": True,
        "questions": 240,
        "orders": 5760,
        "methods": 8,
        "bootstrap_draws": 2000,
        "scope": "Independent mapping/normalization/aggregation/accuracy/control-ceiling and bootstrap recount; source/native provenance checked separately.",
    }


if __name__ == "__main__":
    case_path = BASE / "results/cases.json"
    report_path = BASE / "results/analysis.json"
    result = verify(
        json.loads(case_path.read_text()), json.loads(report_path.read_text())
    )
    result["cases_sha256"] = hashlib.sha256(case_path.read_bytes()).hexdigest()
    result["analysis_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    with (BASE / "results/analysis-validation.json").open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
