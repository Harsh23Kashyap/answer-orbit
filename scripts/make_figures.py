"""Export presentation figures from the independently validated saved analysis."""

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "website/figures"
OUT.mkdir(exist_ok=True)
validation = json.loads((BASE / "results/validation.json").read_text())
assert validation["passed"]
for name, digest in validation["bindings"].items():
    assert hashlib.sha256((BASE / name).read_bytes()).hexdigest() == digest
report = json.loads((BASE / "results/analysis.json").read_text())
cases = json.loads((BASE / "results/cases.json").read_text())
published = json.loads((BASE / "results/published-reproduction.json").read_text())
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9baeb6",
        "text.color": "#233943",
        "axes.labelcolor": "#233943",
        "xtick.color": "#53656c",
        "ytick.color": "#53656c",
        "svg.fonttype": "none",
        "savefig.facecolor": "#f3f6f6",
        "figure.facecolor": "#f3f6f6",
        "axes.facecolor": "#f3f6f6",
    }
)


def save(fig, name):
    fig.savefig(OUT / (name + ".svg"), bbox_inches="tight")
    svg = OUT / (name + ".svg")
    svg.write_text(
        "\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n"
    )
    fig.savefig(OUT / (name + ".png"), dpi=180, bbox_inches="tight")
    plt.close(fig)


names = [
    "Original order (1 call)",
    "Four-cycle mean (4 calls)",
    "Probability mean (24 calls)",
    "Geometric mean (24 calls)",
    "Plurality vote (24 calls)",
    "Mean margin (24 calls)",
    "Median log probability (24 calls)",
    "Worst-order margin (24 calls)",
]
methods = list(report["correct_counts"]["test"])
values = [report["correct_counts"]["test"][name] / 160 * 100 for name in methods]
fig, ax = plt.subplots(figsize=(10, 5.5), layout="constrained")
ax.barh(
    names,
    values,
    color=["#9b4939" if name == "worst_margin" else "#647f8c" for name in methods],
    height=0.6,
)
for i, (value, key) in enumerate(zip(values, methods, strict=True)):
    ax.text(
        value + 1,
        i,
        f"{report['correct_counts']['test'][key]}/160 · {value:.2f}%",
        va="center",
        fontsize=10,
    )
ax.set(
    xlim=(0, 100),
    xlabel="Held-out answer accuracy (%)",
    title="The proposed worst-order rule missed the improvement target",
)
ax.invert_yaxis()
ax.grid(axis="x", alpha=0.2)
ax.set_axisbelow(True)
save(fig, "answer-accuracy")
fig, ax = plt.subplots(figsize=(10, 3.5), layout="constrained")
p = report["primary"]
center = p["gain"] * 100
low, high = [x * 100 for x in p["interval95"]]
ax.errorbar(
    [center],
    [0],
    xerr=[[center - low], [high - center]],
    fmt="o",
    color="#9b4939",
    capsize=8,
    markersize=9,
)
ax.axvline(0, color="#53656c", linewidth=1)
ax.axvline(5, color="#647f8c", linestyle="--", label="Frozen +5 pp target")
ax.set(
    xlim=(-12, 8),
    ylim=(-0.7, 0.7),
    yticks=[],
    xlabel="Accuracy gain over the maximum of seven fixed controls (percentage points)",
    title="Worst-order margin: −3.75 pp, paired 95% interval [−8.77, −0.63]",
)
ax.legend(frameon=False, loc="lower right")
ax.text(
    -11,
    0.45,
    "2,000 fixed question resamples; strongest control reselected in every draw",
    fontsize=10,
)
save(fig, "primary-comparison")
test = [r for r in cases if r["split"] == "test"]
keys = [
    "exact_answer_agreement",
    "correctness_agreement",
    "both_wrong_different_answer",
]
totals = [sum(r["summary"]["pair_audit"][key] for r in test) for key in keys]
denom = 160 * 276
fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
ax.barh(
    ["Exact answer agreement", "Correctness agreement", "Both wrong, different answer"],
    [n / denom * 100 for n in totals],
    color=["#647f8c", "#647f8c", "#9b4939"],
    height=0.55,
)
for i, n in enumerate(totals):
    ax.text(
        n / denom * 100 + 1,
        i,
        f"{n:,}/{denom:,} · {n / denom * 100:.2f}%",
        va="center",
        fontsize=10,
    )
ax.set(
    xlim=(0, 100),
    xlabel="Unordered within-question answer-order pairs (%)",
    title="Correctness matching hides changes between different wrong answers",
)
ax.invert_yaxis()
ax.grid(axis="x", alpha=0.2)
ax.set_axisbelow(True)
save(fig, "identity-agreement")
fig, axes = plt.subplots(1, 2, figsize=(9, 4.5), layout="constrained")
for ax, (name, metric) in zip(
    axes,
    [("Published fidelity", "fidelity"), ("Published resistance", "resistance")],
    strict=True,
):
    data = np.array(published[metric]["transitions"])
    ax.imshow(data, cmap="Greys", vmin=0, vmax=1172)
    for (y, x), n in np.ndenumerate(data):
        ax.text(
            x,
            y,
            str(n),
            ha="center",
            va="center",
            color="#edf3f5" if n > 600 else "#233943",
            fontsize=18,
        )
    ax.set(
        xticks=[0, 1],
        xticklabels=["Wrong", "Correct"],
        yticks=[0, 1],
        yticklabels=["Wrong", "Correct"],
        xlabel="Clean vanilla" if metric == "fidelity" else "Contaminated typo",
        ylabel="Clean typo",
        title=name + "\n" + str(published[metric]["matches"]) + "/1,172 matches",
    )
fig.suptitle(
    "Reproduction of three published binary correctness vectors; no new weight intervention",
    fontsize=12,
)
save(fig, "published-transitions")
print(
    json.dumps(
        {
            "figures": 4,
            "formats": ["svg", "png"],
            "analysis_sha256": validation["bindings"]["results/analysis.json"],
            "scope": "Presentation exports of existing validated results; no inference, fit or additional research endpoint.",
        }
    )
)
