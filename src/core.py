"""Finite choice-order aggregates and a fixed paired accuracy comparison."""

import math
from decimal import ROUND_HALF_EVEN, Decimal
from itertools import permutations

import numpy as np

ORDERS = tuple(permutations(range(4)))
CONTROLS = (
    "original",
    "cyclic_mean",
    "mean_probability",
    "mean_log_probability",
    "plurality",
    "mean_margin",
    "median_log_probability",
)
METHODS = (*CONTROLS, "worst_margin")
CYCLIC = tuple(tuple((i + shift) % 4 for i in range(4)) for shift in range(4))


def rounded(value):
    if not math.isfinite(value):
        raise ValueError("Nonfinite aggregate")
    return float(
        Decimal(str(float(value))).quantize(
            Decimal("0.0000000001"), rounding=ROUND_HALF_EVEN
        )
    )


def probabilities(logits):
    if len(logits) != 4 or any(
        type(v) not in (int, float) or not math.isfinite(v) for v in logits
    ):
        raise ValueError("Four finite answer logits required")
    high = max(logits)
    normalizer = high + math.log(math.fsum(math.exp(v - high) for v in logits))
    logs = [v - normalizer for v in logits]
    return [math.exp(v) for v in logs], logs


def aggregates(records):
    if any(
        len(row["order"]) != 4 or any(type(i) is not int for i in row["order"])
        for row in records
    ):
        raise ValueError("Four integer choice identities required")
    indexed = {tuple(row["order"]): row for row in records}
    if len(indexed) != len(records) or set(indexed) != set(ORDERS):
        raise ValueError("Every one of the 24 distinct orders is required")
    probability_rows, log_rows = {}, {}
    for order, row in indexed.items():
        p, logs = probabilities(row["logits"])
        probability_rows[order] = [p[order.index(i)] for i in range(4)]
        log_rows[order] = [logs[order.index(i)] for i in range(4)]
    margins = {
        order: [row[i] - max(row[j] for j in range(4) if j != i) for i in range(4)]
        for order, row in log_rows.items()
    }
    votes = [0] * 4
    for row in probability_rows.values():
        votes[max(range(4), key=lambda i: (row[i], -i))] += 1
    result = {
        "original": probability_rows[(0, 1, 2, 3)],
        "cyclic_mean": [
            math.fsum(probability_rows[order][i] for order in CYCLIC) / 4
            for i in range(4)
        ],
        "mean_probability": [
            math.fsum(row[i] for row in probability_rows.values()) / 24
            for i in range(4)
        ],
        "mean_log_probability": [
            math.fsum(row[i] for row in log_rows.values()) / 24 for i in range(4)
        ],
        "plurality": votes,
        "mean_margin": [
            math.fsum(row[i] for row in margins.values()) / 24 for i in range(4)
        ],
        "median_log_probability": [
            math.fsum(sorted(row[i] for row in log_rows.values())[11:13]) / 2
            for i in range(4)
        ],
        "worst_margin": [min(row[i] for row in margins.values()) for i in range(4)],
    }
    result = {name: [rounded(v) for v in values] for name, values in result.items()}
    predictions = {
        name: max(range(4), key=lambda i: (values[i], -i))
        for name, values in result.items()
    }
    per_order = [
        max(range(4), key=lambda i: (probability_rows[order][i], -i))
        for order in ORDERS
    ]
    return {
        "scores": result,
        "predictions": predictions,
        "per_order_predictions": per_order,
    }


def summarize_case(records, gold):
    if type(gold) is not int or gold not in range(4):
        raise ValueError("Unknown original answer identity")
    result = aggregates(records)
    chosen = result["per_order_predictions"]
    original = chosen[0]
    right = [int(prediction == gold) for prediction in chosen]
    result["correct"] = {
        name: int(value == gold) for name, value in result["predictions"].items()
    }
    frequencies = [chosen.count(i) for i in range(4)]

    def pairs(n):
        return n * (n - 1) // 2

    result["pair_audit"] = {
        "denominator": 276,
        "exact_answer_agreement": sum(pairs(n) for n in frequencies),
        "correctness_agreement": pairs(sum(right)) + pairs(24 - sum(right)),
        "both_wrong_different_answer": pairs(24 - sum(right))
        - sum(pairs(n) for i, n in enumerate(frequencies) if i != gold),
        "top_choice_entropy_bits": -math.fsum(
            (n / 24) * math.log2(n / 24) for n in frequencies if n
        ),
    }
    result["order_audit"] = {
        "orders": 24,
        "order_correct": sum(right),
        "exact_answer_matches_original": sum(value == original for value in chosen),
        "correctness_matches_original": sum(value == right[0] for value in right),
        "both_wrong_but_answer_changed": sum(
            original != gold and value != gold and value != original for value in chosen
        ),
        "correct_to_wrong": sum(original == gold and value != gold for value in chosen),
        "wrong_to_correct": sum(original != gold and value == gold for value in chosen),
    }
    return result


def analyze(cases):
    if len(cases) != 240 or len({row["id"] for row in cases}) != 240:
        raise ValueError("The fixed 240-case census is required")
    splits = {
        split: [row for row in cases if row["split"] == split]
        for split in ("development", "test")
    }
    if [len(splits[s]) for s in splits] != [80, 160]:
        raise ValueError("Official split counts changed")
    totals = {
        split: {
            name: sum(row["summary"]["correct"][name] for row in rows)
            for name in METHODS
        }
        for split, rows in splits.items()
    }
    test = splits["test"]
    maximum = max(totals["test"][name] for name in CONTROLS)
    delta = totals["test"]["worst_margin"] - maximum
    rng = np.random.Generator(np.random.PCG64(20261128))
    draws = rng.integers(0, 160, size=(2000, 160))
    differences = []
    for draw in draws:
        proposed = sum(test[int(i)]["summary"]["correct"]["worst_margin"] for i in draw)
        control = max(
            sum(test[int(i)]["summary"]["correct"][name] for i in draw)
            for name in CONTROLS
        )
        differences.append((proposed - control) / 160)
    interval = np.quantile(differences, [0.025, 0.975], method="linear").tolist()
    return {
        "counts": {"development": 80, "test": 160, "source_forwards": 5760},
        "correct_counts": totals,
        "primary": {
            "proposed": "worst_margin",
            "controls": list(CONTROLS),
            "gain_count": delta,
            "gain": delta / 160,
            "interval95": interval,
            "target": 0.05,
            "target_met": delta * 100 >= 160 * 5 and interval[0] > 0,
            "strongest_controls": [
                name for name in CONTROLS if totals["test"][name] == maximum
            ],
        },
        "bootstrap": {
            "rng": "NumPy PCG64",
            "seed": 20261128,
            "indices": draws.tolist(),
            "differences": differences,
        },
    }
