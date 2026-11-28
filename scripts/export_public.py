"""Export hash-bound repeat evidence without publishing source token sequences."""

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
raw = BASE / "results/native-recheck.json"
report = json.loads(raw.read_text())
assert report["passed"] is True and len(report["comparisons"]) == 8
public = {key: value for key, value in report.items() if key != "comparisons"}
public["schema"] = "answer-orbit/public-native-repeat-v1"
public["original_report_sha256"] = hashlib.sha256(raw.read_bytes()).hexdigest()
public["comparisons"] = [
    row
    | {
        "request": {
            key: value for key, value in row["request"].items() if key != "input_ids"
        }
    }
    for row in report["comparisons"]
]
public["scope"] = (
    "Numeric repeat evidence and exact public request identities; original token sequences and full private native report remain local. Full source/token reconstruction and actual repeated execution were validated locally."
)
output = BASE / "results/native-repeat-summary.json"
output.write_text(json.dumps(public, indent=2, allow_nan=False) + "\n")
print("Exported eight token-free numeric native repeat records")
