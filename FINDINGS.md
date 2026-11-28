# Findings

## Frozen primary: target missed

The worst-order log-probability-margin rule answers 78/160 held-out questions correctly. The strongest of all seven fixed controls, full arithmetic probability mean, answers 84/160. Gain: −6 questions, −3.75 percentage points. The paired 2,000-draw question bootstrap, selecting the maximum control again inside every draw, gives 95% interval [−8.765625,−0.625] percentage points. The required +5 points and positive lower endpoint were both missed.

| Fixed method | Development /80 | Held-out /160 | Calls per question |
|---|---:|---:|---:|
| Original order |38|72|1|
| Four-cycle probability mean |48|83|4|
| Full probability mean |46|84|24|
| Geometric mean |47|82|24|
| Plurality |45|82|24|
| Mean margin |46|83|24|
| Median log probability |47|83|24|
| Proposed worst-order margin |47|78|24|

Development is diagnostic. No prompt/threshold/aggregator was fit or selected after development outcomes. All 24-order methods share the acquired bank; separate policy-latency runs were not measured. The cheaper four-cycle result is a descriptive secondary observation, not a replacement primary.

## Matching correctness can hide changing wrong answers

Each of 160 test questions contributes 276 unordered pairs of orders: 44,160 pairs total. Exact answer-identity agreement is 28,862/44,160 (65.3578%); correctness agreement is 33,588/44,160 (76.0598%). The 4,726-pair difference (10.7020%) consists of different answers that are both wrong. These pair counts are descriptive, dependent within question and not 44,160 independent trials.

Original order versus the proposed aggregate has 57 both-correct cases, 21 wrong-to-correct, 15 correct-to-wrong and 67 both-wrong. Net gain over original is six questions, but the stronger mean control still wins. The complete frozen criterion compares with that stronger control.

## Published example reproduction

The safely loaded published arrays contain 1,172 binary correctness values each. Fidelity compares clean typo with clean vanilla: transitions [[200,36],[22,914]], 1,114 matches/1,172 = 0.9505119454. Resistance compares clean typo with contaminated typo: [[117,119],[7,929]], 1,046/1,172 = 0.8924914676. Rows/columns are wrong/correct; the left vector is clean typo in both tables. The notebook’s rounded 0.9505/0.8925 values are prior published targets, reproduced without executing author code.

Those binary arrays cannot recover predicted answer identities. The new experiment retains those identities and tests their distinction from correctness matching. The local model has no controlled weight-contamination intervention, so its order experiment measures no contamination resistance.

## Boundaries

All results concern one pinned 0.5B model and one deterministic selected finite ARC subset. Training exposure is unknown. All 24 orders preserve exact choice text and identity structurally; the conservative reference filter cannot prove all natural-language equivalence. The model is scored through four allowed next tokens, not free answer generation. A different prompt/model/runtime may behave differently; no such search rescues this target.
