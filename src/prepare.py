"""Select source questions using structure and exact token contracts, not model scores."""

import hashlib
import json
import re
from collections import Counter
from itertools import permutations
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LABEL_IDS = [362, 425, 356, 422]
POSITION = re.compile(
    r"\b(?:above|below|first|second|third|fourth)\b|\b(?:option|choice)\s+[A-D]\b|\b[A-D]\s+(?:and|or)\s+[A-D]\b|\bboth\s+[A-D]\b",
    re.IGNORECASE,
)


def packed(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha(value):
    return hashlib.sha256(
        value.encode() if isinstance(value, str) else value
    ).hexdigest()


def normalize(text):
    return " ".join(text.casefold().split())


def prompt(question, choices, order):
    listed = "\n".join(
        f"{chr(65 + position)}: {choices[index]}"
        for position, index in enumerate(order)
    )
    return f"Question: {question}\n{listed}\nAnswer:"


def specs(tokenizer, question, choices):
    rows = []
    for order in permutations(range(4)):
        text = prompt(question, choices, order)
        ids = tokenizer.encode(text, add_special_tokens=False)
        if not ids or len(ids) > 512:
            raise ValueError("token_bound")
        for i, letter in enumerate("ABCD"):
            continuation = tokenizer.encode(" " + letter, add_special_tokens=False)
            whole = tokenizer.encode(text + " " + letter, add_special_tokens=False)
            if continuation != [LABEL_IDS[i]] or whole != ids + continuation:
                raise ValueError("answer_boundary")
        rows.append(
            {
                "order": list(order),
                "input_ids": ids,
                "input_sha256": sha(packed(ids)),
                "prompt_sha256": sha(text),
                "tokens": len(ids),
            }
        )
    return rows


def prepare(tokenizer, source_root):
    source_root = Path(source_root)
    files = {
        "development": "validation-00000-of-00001.parquet",
        "test": "test-00000-of-00001.parquet",
    }
    sources = {
        name: pq.read_table(source_root / filename).to_pylist()
        for name, filename in files.items()
    }
    if [len(sources[s]) for s in sources] != [299, 1172]:
        raise ValueError("Unexpected official source counts")
    duplicates = Counter(
        normalize(row["question"]) for rows in sources.values() for row in rows
    )
    special = tuple(tokenizer.all_special_tokens)
    selected, counts = [], {}
    for split, rows in sources.items():
        eligible, exclusions = [], Counter()
        seen_ids = set()
        for index, raw in enumerate(rows):
            source_id, question = raw["id"], raw["question"]
            if source_id in seen_ids:
                raise ValueError("Duplicate official source ID")
            seen_ids.add(source_id)
            choices, labels = raw["choices"]["text"], raw["choices"]["label"]
            texts = [question, *choices]
            reason = None
            if len(choices) != 4 or len(labels) != 4:
                reason = "not_four_choices"
            elif any(type(s) is not str or not s.strip() for s in texts):
                reason = "empty_text"
            elif (
                len({normalize(s) for s in choices}) != 4
                or len(set(labels)) != 4
                or labels.count(raw["answerKey"]) != 1
            ):
                reason = "ambiguous_choice_or_gold"
            elif any(token in text for text in texts for token in special):
                reason = "role_token"
            elif duplicates[normalize(question)] != 1:
                reason = "duplicate_question"
            elif any(POSITION.search(text) for text in texts):
                reason = "position_reference"
            if reason:
                exclusions[reason] += 1
                continue
            try:
                requests = specs(tokenizer, question, choices)
            except ValueError as error:
                exclusions[str(error)] += 1
                continue
            eligible.append(
                {
                    "id": source_id,
                    "source_row": index,
                    "source_sha256": sha(packed(raw)),
                    "split": split,
                    "question": question,
                    "choices": choices,
                    "original_labels": labels,
                    "gold": labels.index(raw["answerKey"]),
                    "rank": sha("answer-orbit-v1|" + source_id),
                    "requests": requests,
                }
            )
        target = 80 if split == "development" else 160
        eligible.sort(key=lambda row: (row["rank"], row["id"]))
        if len(eligible) < target:
            raise ValueError("Insufficient pre-score eligible questions")
        selected.extend(eligible[:target])
        counts[split] = {
            "source": len(rows),
            "eligible": len(eligible),
            "selected": target,
            "exclusions": dict(exclusions),
        }
    return selected, counts


if __name__ == "__main__":
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen2.5-0.5B-Instruct",
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        local_files_only=True,
        trust_remote_code=False,
    )
    cases, counts = prepare(tokenizer, ROOT / "source/arc/ARC-Challenge")
    private = ROOT / "inputs/private/cases.json"
    private.parent.mkdir(parents=True, exist_ok=True)
    with private.open("x") as stream:
        stream.write(packed(cases) + "\n")
    public = [
        {
            key: value
            for key, value in row.items()
            if key not in ("question", "choices", "original_labels", "requests")
        }
        | {
            "requests": [
                {k: v for k, v in request.items() if k != "input_ids"}
                for request in row["requests"]
            ]
        }
        for row in cases
    ]
    with (ROOT / "inputs/selection.json").open("x") as stream:
        json.dump(
            {
                "source_commit": "210d026faf9955653af8916fad021475a3f00453",
                "counts": counts,
                "cases": public,
                "private_sha256": sha(private.read_bytes()),
            },
            stream,
            indent=2,
            allow_nan=False,
        )
        stream.write("\n")
    print(
        packed(
            {
                "counts": counts,
                "requests": sum(len(r["requests"]) for r in cases),
                "source_forwards": 0,
            }
        )
    )
