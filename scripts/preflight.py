"""Two authored questions through two separately written scorers, once each."""

import hashlib
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
from native_audit import IndependentModel, compare
from transformers import AutoTokenizer

from native import Model
from prepare import specs

ITEMS = [
    {
        "id": "fixture-shapes",
        "question": "Which named shape has three sides?",
        "choices": ["circle", "triangle", "square", "pentagon"],
    },
    {
        "id": "fixture-count",
        "question": "What is two plus three?",
        "choices": ["four", "seven", "five", "nine"],
    },
]
ORDERS = [tuple((i + shift) % 4 for i in range(4)) for shift in range(4)]

if __name__ == "__main__":
    path = BASE / "analysis/native-preflight.json"
    path.parent.mkdir(exist_ok=True)
    with path.open("x") as stream:
        stream.write('{"state":"started; no source questions"}\n')
    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen2.5-0.5B-Instruct",
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        local_files_only=True,
        trust_remote_code=False,
    )
    rows = []
    model = Model()
    try:
        for item in ITEMS:
            bank = {
                tuple(r["order"]): r
                for r in specs(tokenizer, item["question"], item["choices"])
            }
            for order in ORDERS:
                request = bank[order]
                rows.append(
                    {
                        "id": item["id"],
                        "request": request,
                        "production": model.score(request),
                    }
                )
    finally:
        model.close()
    with (BASE / "analysis/native-preflight-production.json").open("x") as stream:
        json.dump(rows, stream, indent=2, allow_nan=False)
    checker = IndependentModel()
    try:
        lookup = {item["id"]: item for item in ITEMS}
        for row in rows:
            request, measured = checker.measure(
                lookup[row["id"]], row["request"]["order"]
            )
            assert request == row["request"]
            compare(row["production"], measured)
            row["independent"] = measured
    finally:
        checker.close()
    code = {
        str(p.relative_to(BASE)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (
            BASE / "src/native.py",
            BASE / "src/prepare.py",
            BASE / "scripts/native_audit.py",
            Path(__file__),
        )
    }
    with (BASE / "analysis/native-preflight-passed.json").open("x") as stream:
        json.dump(
            {
                "passed": True,
                "authored_questions": 2,
                "production_calls": 8,
                "independent_calls": 8,
                "source_calls": 0,
                "code": code,
                "measurements": rows,
            },
            stream,
            indent=2,
            allow_nan=False,
        )
    print(
        "Authored native preflight passed: 8 production + 8 independent calls; zero ARC forwards"
    )
