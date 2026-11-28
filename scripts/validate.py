"""Bind full independent input, native-receipt and scalar checks to the seal."""

import hashlib
import json
from pathlib import Path

from check_inputs import inspect
from check_receipts import verify as receipts
from check_recheck import current_hashes
from check_recheck import inspect as repeats
from check_results import verify as results
from run import verify_freeze, write_new

BASE = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    from transformers import AutoTokenizer

    verify_freeze(BASE)
    target = BASE / "results/validation.json"
    assert not target.exists()

    def sha(name):
        return hashlib.sha256((BASE / name).read_bytes()).hexdigest()

    bound_names = (
        "freeze.json",
        "inputs/selection.json",
        "inputs/model-artifacts.json",
        "results/native.jsonl",
        "results/cases.json",
        "results/analysis.json",
        "results/native-recheck.json",
    )
    bindings = {name: sha(name) for name in bound_names}
    tokenizer = AutoTokenizer.from_pretrained(
        "Qwen/Qwen2.5-0.5B-Instruct",
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        trust_remote_code=False,
        local_files_only=True,
    )
    source = inspect(tokenizer)
    selection = json.loads((BASE / "inputs/selection.json").read_text())
    native = [
        json.loads(line)
        for line in (BASE / "results/native.jsonl").read_text().splitlines()
    ]
    cases = json.loads((BASE / "results/cases.json").read_text())
    analysis = json.loads((BASE / "results/analysis.json").read_text())
    raw = receipts(
        selection,
        native,
        sha("inputs/model-artifacts.json"),
        cases,
        sha("inputs/runtime.json"),
    )
    scalar = results(cases, analysis)
    recheck = json.loads((BASE / "results/native-recheck.json").read_text())
    repeated = repeats(
        recheck,
        json.loads((BASE / "inputs/private/cases.json").read_text()),
        native,
        current_hashes(BASE),
    )
    verify_freeze(BASE)
    assert bindings == {name: sha(name) for name in bound_names}
    write_new(
        target,
        {
            "passed": True,
            "bindings": bindings,
            "source": source,
            "receipts": raw,
            "analysis": scalar,
            "native_recheck": repeated,
            "scope": "Full selected-source/token/native-receipt/aggregate/bootstrap checks with eight independently repeated native orders; every frozen input remains unchanged.",
        },
    )
    print(
        json.dumps(
            {
                "passed": True,
                "source_questions": 240,
                "original_forwards": 5760,
                "fixed_native_rechecks": 8,
                "methods": 8,
                "bootstrap_draws": 2000,
            }
        )
    )
