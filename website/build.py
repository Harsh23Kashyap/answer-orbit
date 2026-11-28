"""Ship only independently validated saved evidence with unchanged scientific inputs."""

import hashlib
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
WEB = BASE / "website"
DIST = WEB / "dist"


def read(name):
    return json.loads((BASE / name).read_text())


def sha(name):
    return hashlib.sha256((BASE / name).read_bytes()).hexdigest()


def write(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def figure():
    pieces = [
        '<svg viewBox="0 0 640 420" role="img" aria-label="Mechanism illustration: original choice identities reconnect to different answer positions"><defs><linearGradient id="orbit-track" x1="0" x2="1"><stop stop-color="#708993" stop-opacity=".3"/><stop offset="1" stop-color="#708993" stop-opacity=".8"/></linearGradient></defs><g fill="#d3dfe3" font-size="16"><text x="24" y="30">Original identity</text><text x="440" y="30">Displayed position</text></g>'
    ]
    muted = ["#b8d2e4", "#e4b5a8", "#c8d5b7", "#dfcea4"]
    target = [2, 0, 3, 1]
    for i in range(4):
        y, end = 85 + i * 92, 85 + target[i] * 92
        pieces.append(
            f'<g class="hero-choice"><path d="M132 {y}C300 {y} 300 {end} 474 {end}" fill="none" stroke="url(#orbit-track)" stroke-width="2"/><path d="M132 {y}h24M450 {end}h24" stroke="{muted[i]}" stroke-width="3"/><rect x="26" y="{y - 25}" width="104" height="50" rx="10" fill="#354d57"/><circle cx="50" cy="{y}" r="15" fill="none" stroke="{muted[i]}"/><text x="50" y="{y + 5}" text-anchor="middle" fill="#edf3f5" font-size="15">{i + 1}</text><path d="M78 {y - 5}h30M78 {y + 5}h18" stroke="#a8bbc4" stroke-width="2"/><circle cx="302" cy="{(y + end) / 2}" r="4" fill="{muted[i]}"/><circle class="hero-traveler" r="6" fill="{muted[i]}" opacity="0"><animateMotion id="orbit-motion-{i}" dur="1.5s" begin="indefinite" path="M132 {y}C300 {y} 300 {end} 474 {end}"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.05;.9;1" begin="orbit-motion-{i}.begin" dur="1.5s"/></circle><rect x="474" y="{end - 25}" width="116" height="50" rx="10" fill="#354d57"/><text x="494" y="{end + 6}" fill="#edf3f5" font-size="20">{"ABCD"[target[i]]}</text><circle cx="556" cy="{end}" r="15" fill="none" stroke="{muted[i]}"/><text x="556" y="{end + 5}" fill="#edf3f5" text-anchor="middle" font-size="15">{i + 1}</text></g>'
        )
    pieces.append("</svg>")
    return "".join(pieces)


def build():
    validation = read("results/validation.json")
    assert validation["passed"] is True
    for name, digest in validation["bindings"].items():
        assert sha(name) == digest, name
    freeze = read("freeze.json")
    for row in freeze["files"]:
        assert sha(row["path"]) == row["sha256"], row["path"]
    cases = read("results/cases.json")
    source = read("inputs/private/cases.json")
    selection = read("inputs/selection.json")
    assert len(cases) == len(source) == len(selection["cases"]) == 240
    assert sha("inputs/private/cases.json") == selection["private_sha256"]
    report = read("results/analysis.json")
    native = read("results/run-complete.json")
    assert native["source_calls"] == 5760 and native["native_sha256"] == sha(
        "results/native.jsonl"
    )
    recheck = read("results/native-recheck.json")
    assert recheck["passed"] is True and recheck["native_calls"] == 8
    DIST.mkdir(exist_ok=True)
    (DIST / "cases").mkdir(exist_ok=True)
    html = (WEB / "template.html").read_text()
    for marker in ("/* PAGE_STYLES */", "<!-- EDITOR -->", "<!-- HERO_SVG -->"):
        assert html.count(marker) == 1
    html = (
        html.replace("/* PAGE_STYLES */", (WEB / "styles.css").read_text())
        .replace("<!-- EDITOR -->", (WEB / "editor.html").read_text())
        .replace("<!-- HERO_SVG -->", figure())
    )
    (DIST / "index.html").write_text(html)
    for name in ("app.mjs", "logic.mjs"):
        shutil.copyfile(WEB / name, DIST / name)
    shutil.copytree(WEB / "fonts", DIST / "fonts", dirs_exist_ok=True)
    shutil.copytree(WEB / "figures", DIST / "figures", dirs_exist_ok=True)
    index = []
    for actual, item in zip(cases, source, strict=True):
        assert (
            actual["id"] == item["id"]
            and actual["split"] == item["split"]
            and actual["gold"] == item["gold"]
        )
        filename = hashlib.sha256(item["id"].encode()).hexdigest()[:20] + ".json"
        payload = {
            "schema": "answer-orbit/case-v1",
            **actual,
            **{
                key: item[key]
                for key in (
                    "question",
                    "choices",
                    "original_labels",
                    "source_row",
                    "source_sha256",
                )
            },
            "data_license": "CC BY-SA 4.0; AI2 ARC, Clark et al. 2018; original wording, derived order permutations",
            "source_revision": "210d026faf9955653af8916fad021475a3f00453",
        }
        write(DIST / "cases" / filename, payload)
        index.append(
            {
                "id": item["id"],
                "split": item["split"],
                "question": item["question"],
                "file": filename,
                "exact_matches": actual["summary"]["order_audit"][
                    "exact_answer_matches_original"
                ],
                "proposed": actual["summary"]["predictions"]["worst_margin"],
                "mean": actual["summary"]["predictions"]["mean_probability"],
            }
        )
    write(DIST / "cases/index.json", index)
    test = [row for row in cases if row["split"] == "test"]
    pair_totals = {
        key: sum(row["summary"]["pair_audit"][key] for row in test)
        for key in (
            "denominator",
            "exact_answer_agreement",
            "correctness_agreement",
            "both_wrong_different_answer",
        )
    }
    transitions = {
        "both_correct": 0,
        "wrong_to_correct": 0,
        "correct_to_wrong": 0,
        "both_wrong": 0,
    }
    for row in test:
        old, new = (
            row["summary"]["correct"][name] for name in ("original", "worst_margin")
        )
        transitions[
            "both_correct"
            if old and new
            else "wrong_to_correct"
            if new
            else "correct_to_wrong"
            if old
            else "both_wrong"
        ] += 1
    summary = {
        "schema": "answer-orbit/site-v1",
        "correct_counts": report["correct_counts"],
        "primary": report["primary"],
        "pair_totals": pair_totals,
        "transitions": transitions,
        "published": read("results/published-reproduction.json"),
        "costs": {
            "source_calls": 5760,
            "recheck_calls": 8,
            "fixture_calls": 32,
            "total_calls": 5800,
            "source_elapsed_seconds": native["elapsed_seconds"],
        },
        "validation": {
            "passed": True,
            "sha256": sha("results/validation.json"),
            "analysis_sha256": sha("results/analysis.json"),
            "native_sha256": sha("results/native.jsonl"),
            "freeze_sha256": sha("freeze.json"),
        },
        "scope": "Saved restricted-choice probabilities and fixed finite aggregates. Unknown training exposure; no contamination-resistance or free-generation claim.",
    }
    write(DIST / "site.json", summary)
    (DIST / ".nojekyll").write_text("")
    print(
        json.dumps(
            {
                "case_files": len(index),
                "source_orders": 5760,
                "primary_gain": report["primary"]["gain"],
                "target_met": report["primary"]["target_met"],
            }
        )
    )


if __name__ == "__main__":
    build()
