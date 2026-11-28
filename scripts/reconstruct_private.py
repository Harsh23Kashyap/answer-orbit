# ruff: noqa: E402
"""Rebuild missing private token inputs and refuse any mismatch with the seal."""

import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
from transformers import AutoTokenizer

from prepare import packed, prepare, sha

if __name__ == "__main__":
    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen2.5-0.5B-Instruct",
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        local_files_only=True,
        trust_remote_code=False,
    )
    cases, counts = prepare(tokenizer, BASE / "source/arc/ARC-Challenge")
    expected = json.loads((BASE / "inputs/selection.json").read_text())
    encoded = (packed(cases) + "\n").encode()
    assert counts == expected["counts"] and sha(encoded) == expected["private_sha256"]
    path = BASE / "inputs/private/cases.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded)
    print(
        "Reconstructed all240 private cases and5760 requests; exact sealed bytes, zero model calls"
    )
