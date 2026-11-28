"""Authored challenge fixtures for answer identity, strong controls and invalid banks."""

import sys
import unittest
from copy import deepcopy
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import aggregates, probabilities, summarize_case


def records_for(identity_logits):
    return [
        {"order": list(order), "logits": [identity_logits[i] for i in order]}
        for order in permutations(range(4))
    ]


class MappingTests(unittest.TestCase):
    def test_every_order_maps_back_to_the_same_answer(self):
        records = records_for([-3.0, 2.0, -1.0, 0.5])
        result = summarize_case(records, 1)
        self.assertEqual(set(result["predictions"].values()), {1})
        self.assertEqual(result["order_audit"]["order_correct"], 24)
        self.assertEqual(set(result["correct"].values()), {1})

    def test_scores_map_source_identities_instead_of_answer_positions(self):
        records = [
            {"order": list(order), "logits": [3.0, 0.0, -1.0, -2.0]}
            for order in permutations(range(4))
        ]
        result = aggregates(records)
        self.assertEqual(result["per_order_predictions"].count(0), 6)
        self.assertEqual(result["per_order_predictions"].count(3), 6)
        self.assertEqual(len(set(result["scores"]["mean_probability"])), 1)
        self.assertEqual(result["predictions"]["original"], 0)

    def test_equal_correctness_can_hide_a_different_wrong_answer(self):
        records = records_for([3.0, 1.0, 0.0, -1.0])
        records[1]["logits"] = [5.0 if i == 1 else 0.0 for i in records[1]["order"]]
        result = summarize_case(records, 3)
        self.assertEqual(result["order_audit"]["correctness_matches_original"], 24)
        self.assertEqual(result["order_audit"]["exact_answer_matches_original"], 23)
        self.assertEqual(result["order_audit"]["both_wrong_but_answer_changed"], 1)

    def test_missing_and_duplicate_orders_do_not_become_zero_scores(self):
        records = records_for([1.0, 2.0, 0.0, -1.0])
        with self.assertRaises(ValueError):
            aggregates(records[:-1])
        duplicate = deepcopy(records)
        duplicate[-1] = duplicate[0]
        with self.assertRaises(ValueError):
            aggregates(duplicate)

    def test_nonfinite_logits_and_invalid_gold_are_rejected(self):
        for logits in (
            [0, 1, 2],
            [0, 1, float("nan"), 2],
            [0, 1, float("inf"), 2],
            [0, 1, True, 2],
        ):
            with self.assertRaises(ValueError):
                probabilities(logits)
        with self.assertRaises(ValueError):
            summarize_case(records_for([1.0, 2.0, 3.0, 4.0]), True)

    def test_logit_translation_does_not_change_predictions(self):
        left = records_for([-2.0, 1.0, 3.0, -4.0])
        right = [{**r, "logits": [v + 1000 for v in r["logits"]]} for r in left]
        self.assertEqual(
            aggregates(left)["predictions"], aggregates(right)["predictions"]
        )

    def test_input_row_order_cannot_change_aggregates(self):
        rows = records_for([-2.0, 1.0, 3.0, -4.0])
        self.assertEqual(aggregates(rows), aggregates(list(reversed(rows))))

    def test_full_order_scores_follow_reindexed_choice_identities(self):
        import random

        rng = random.Random(98)
        original = [
            {"order": list(order), "logits": [rng.uniform(-5, 5) for _ in range(4)]}
            for order in permutations(range(4))
        ]
        new_to_old = [2, 0, 3, 1]
        old_to_new = {old: new for new, old in enumerate(new_to_old)}
        remapped = [
            {"order": [old_to_new[i] for i in row["order"]], "logits": row["logits"]}
            for row in original
        ]
        left, right = aggregates(original), aggregates(remapped)
        for method in (
            "mean_probability",
            "mean_log_probability",
            "plurality",
            "mean_margin",
            "median_log_probability",
            "worst_margin",
        ):
            for new, old in enumerate(new_to_old):
                self.assertEqual(
                    left["scores"][method][old], right["scores"][method][new]
                )

    def test_maximin_and_full_probability_control_are_distinct(self):
        rows = records_for([1.0, 0.5, -10.0, -10.0])
        # One hostile order strongly punishes identity zero. Averaging still picks zero.
        order = rows[0]["order"]
        rows[0]["logits"] = [
            -8.0 if i == 0 else 0.5 if i == 1 else -10.0 for i in order
        ]
        result = aggregates(rows)
        self.assertEqual(result["predictions"]["mean_probability"], 0)
        self.assertEqual(result["predictions"]["worst_margin"], 1)


if __name__ == "__main__":
    unittest.main()
