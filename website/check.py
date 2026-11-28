"""Check the shipped page, original source-row hashes and saved numeric exports."""

import hashlib
import json
from pathlib import Path

from build import figure

BASE = Path(__file__).resolve().parents[1]
WEB = BASE / "website"
DIST = WEB / "dist"


def read(path):
    return json.loads(path.read_text())


def inspect():
    template = (
        (WEB / "template.html")
        .read_text()
        .replace("/* PAGE_STYLES */", (WEB / "styles.css").read_text())
        .replace("<!-- EDITOR -->", (WEB / "editor.html").read_text())
        .replace("<!-- HERO_SVG -->", figure())
    )
    assert (DIST / "index.html").read_text() == template
    expected = {"index.html", ".nojekyll", "site.json", "cases/index.json"}
    for name in ("app.mjs", "logic.mjs"):
        assert (WEB / name).read_bytes() == (DIST / name).read_bytes()
        expected.add(name)
    for directory in ("fonts", "figures"):
        for path in (WEB / directory).rglob("*"):
            if path.is_file():
                relative = str(path.relative_to(WEB))
                expected.add(relative)
                assert path.read_bytes() == (DIST / relative).read_bytes()
    index = read(DIST / "cases/index.json")
    selection = read(BASE / "inputs/selection.json")
    numeric = read(BASE / "results/cases.json")
    assert len(index) == len(selection["cases"]) == len(numeric) == 240
    for entry, chosen, case in zip(index, selection["cases"], numeric, strict=True):
        assert entry["id"] == chosen["id"] == case["id"]
        assert entry["split"] == chosen["split"] == case["split"]
        assert (
            entry["file"]
            == hashlib.sha256(entry["id"].encode()).hexdigest()[:20] + ".json"
        )
        name = "cases/" + entry["file"]
        expected.add(name)
        shipped = read(DIST / name)
        assert all(shipped[key] == value for key, value in case.items())
        assert entry["question"] == shipped["question"]
        assert len(shipped["choices"]) == len(shipped["original_labels"]) == 4
        original = {
            "id": shipped["id"],
            "question": shipped["question"],
            "choices": {
                "label": shipped["original_labels"],
                "text": shipped["choices"],
            },
            "answerKey": shipped["original_labels"][shipped["gold"]],
        }
        digest = hashlib.sha256(
            json.dumps(
                original, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode()
        ).hexdigest()
        assert digest == shipped["source_sha256"] == chosen["source_sha256"]
        assert shipped["source_row"] == chosen["source_row"]
        assert "CC BY-SA 4.0" in shipped["data_license"]
        assert (
            entry["exact_matches"]
            == case["summary"]["order_audit"]["exact_answer_matches_original"]
        )
        assert entry["proposed"] == case["summary"]["predictions"]["worst_margin"]
        assert entry["mean"] == case["summary"]["predictions"]["mean_probability"]
    summary = read(DIST / "site.json")
    report = read(BASE / "results/analysis.json")
    assert summary["schema"] == "answer-orbit/site-v1"
    assert (
        summary["correct_counts"] == report["correct_counts"]
        and summary["primary"] == report["primary"]
    )
    assert summary["published"] == read(BASE / "results/published-reproduction.json")
    for key, name in [
        ("sha256", "results/validation.json"),
        ("analysis_sha256", "results/analysis.json"),
        ("native_sha256", "results/native.jsonl"),
        ("freeze_sha256", "freeze.json"),
    ]:
        assert (
            summary["validation"][key]
            == hashlib.sha256((BASE / name).read_bytes()).hexdigest()
        )
    assert summary["costs"]["total_calls"] == 5800
    test = [c for c in numeric if c["split"] == "test"]
    for key, total in summary["pair_totals"].items():
        assert total == sum(c["summary"]["pair_audit"][key] for c in test)
    transitions = {
        "both_correct": 0,
        "wrong_to_correct": 0,
        "correct_to_wrong": 0,
        "both_wrong": 0,
    }
    for case in test:
        a, b = (
            case["summary"]["correct"][name] for name in ("original", "worst_margin")
        )
        transitions[
            "both_correct"
            if a and b
            else "wrong_to_correct"
            if b
            else "correct_to_wrong"
            if a
            else "both_wrong"
        ] += 1
    assert summary["transitions"] == transitions
    actual = {str(path.relative_to(DIST)) for path in DIST.rglob("*") if path.is_file()}
    assert actual == expected, (actual - expected, expected - actual)
    return {
        "passed": True,
        "runtime_paths": len(actual),
        "complete_cases": 240,
        "original_source_row_hashes": 240,
        "scope": "Exact compiled/source asset identity, every shipped question/choice/gold source-row hash and all saved numeric exports. Separate from browser/model execution.",
    }


if __name__ == "__main__":
    print(json.dumps(inspect()))
