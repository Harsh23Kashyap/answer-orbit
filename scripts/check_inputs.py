"""Independent source selection, permutation and exact-token audit; no scoring imports."""

import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

BASE = Path(__file__).resolve().parents[1]


def encoded(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalized(value):
    return " ".join(value.casefold().split())


def inspect(tokenizer, root=BASE):
    source = Path(root) / "source/arc/ARC-Challenge"
    raw = {
        split: pq.read_table(source / name).to_pylist()
        for split, name in (
            ("development", "validation-00000-of-00001.parquet"),
            ("test", "test-00000-of-00001.parquet"),
        )
    }
    assert {split: len(rows) for split, rows in raw.items()} == {
        "development": 299,
        "test": 1172,
    }
    duplicate = Counter(
        normalized(row["question"]) for rows in raw.values() for row in rows
    )
    pattern = re.compile(
        r"\b(?:above|below|first|second|third|fourth)\b|\b(?:option|choice)\s+[A-D]\b|\b[A-D]\s+(?:and|or)\s+[A-D]\b|\bboth\s+[A-D]\b",
        re.IGNORECASE,
    )
    selected, counts = [], {}
    for split in ("development", "test"):
        eligible, excluded = [], Counter()
        seen = set()
        for index, row in enumerate(raw[split]):
            assert row["id"] not in seen
            seen.add(row["id"])
            question = row["question"]
            choices = row["choices"]["text"]
            labels = row["choices"]["label"]
            texts = [question] + choices
            if len(choices) != 4 or len(labels) != 4:
                reason = "not_four_choices"
            elif any(type(value) is not str or not value.strip() for value in texts):
                reason = "empty_text"
            elif (
                len({normalized(value) for value in choices}) != 4
                or len(set(labels)) != 4
                or sum(value == row["answerKey"] for value in labels) != 1
            ):
                reason = "ambiguous_choice_or_gold"
            elif any(
                control in value
                for value in texts
                for control in tokenizer.all_special_tokens
            ):
                reason = "role_token"
            elif duplicate[normalized(question)] != 1:
                reason = "duplicate_question"
            elif any(pattern.search(value) for value in texts):
                reason = "position_reference"
            else:
                reason = None
            if reason:
                excluded[reason] += 1
                continue
            requests = []
            for order in itertools.permutations((0, 1, 2, 3)):
                text = (
                    "Question: "
                    + question
                    + "\n"
                    + "\n".join(
                        chr(65 + k) + ": " + choices[identity]
                        for k, identity in enumerate(order)
                    )
                    + "\nAnswer:"
                )
                ids = tokenizer.encode(text, add_special_tokens=False)
                if not ids or len(ids) > 512:
                    reason = "token_bound"
                    break
                for letter, token in zip("ABCD", (362, 425, 356, 422), strict=True):
                    if tokenizer.encode(" " + letter, add_special_tokens=False) != [
                        token
                    ] or tokenizer.encode(
                        text + " " + letter, add_special_tokens=False
                    ) != ids + [token]:
                        reason = "answer_boundary"
                        break
                if reason:
                    break
                requests.append(
                    {
                        "order": list(order),
                        "input_ids": ids,
                        "input_sha256": sha(encoded(ids)),
                        "prompt_sha256": sha(text.encode()),
                        "tokens": len(ids),
                    }
                )
            if reason:
                excluded[reason] += 1
                continue
            eligible.append(
                {
                    "id": row["id"],
                    "source_row": index,
                    "source_sha256": sha(encoded(row)),
                    "split": split,
                    "question": question,
                    "choices": choices,
                    "original_labels": labels,
                    "gold": next(
                        i for i, label in enumerate(labels) if label == row["answerKey"]
                    ),
                    "rank": sha(("answer-orbit-v1|" + row["id"]).encode()),
                    "requests": requests,
                }
            )
        eligible.sort(key=lambda row: (row["rank"], row["id"]))
        n = 80 if split == "development" else 160
        assert len(eligible) >= n
        selected.extend(eligible[:n])
        counts[split] = {
            "source": len(raw[split]),
            "eligible": len(eligible),
            "selected": n,
            "exclusions": dict(excluded),
        }
    assert len(selected) == 240 and len({row["id"] for row in selected}) == 240
    private = Path(root) / "inputs/private/cases.json"
    assert selected == json.loads(private.read_text())
    public = json.loads((Path(root) / "inputs/selection.json").read_text())
    assert (
        public["counts"] == counts
        and public["source_commit"] == "210d026faf9955653af8916fad021475a3f00453"
    )
    assert public["private_sha256"] == sha(private.read_bytes())
    projection = []
    for row in selected:
        item = {
            key: row[key]
            for key in ("id", "source_row", "source_sha256", "split", "gold", "rank")
        }
        item["requests"] = [
            {
                key: request[key]
                for key in ("order", "input_sha256", "prompt_sha256", "tokens")
            }
            for request in row["requests"]
        ]
        projection.append(item)
    assert public["cases"] == projection
    return {
        "passed": True,
        "source_rows": 1471,
        "selected": 240,
        "requests": 5760,
        "counts": counts,
        "source_forwards": 0,
        "scope": "Independent full source/schema/filter/rank/mapping/token reconstruction; no model or endpoint calculation.",
    }


if __name__ == "__main__":
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen2.5-0.5B-Instruct",
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        local_files_only=True,
        trust_remote_code=False,
    )
    result = inspect(tokenizer)
    output = BASE / "inputs/independent-preparation.json"
    with output.open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
