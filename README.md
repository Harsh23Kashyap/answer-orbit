# Answer Orbit

[Interactive review](https://harsh23kashyap.github.io/answer-orbit/upgraded/)

[Open the interactive workbench](https://harsh23kashyap.github.io/answer-orbit/) · [GitHub repository](https://github.com/Harsh23Kashyap/answer-orbit)

A choice-order workbench inspired by Huan Zhang and collaborators’ benchmark-contamination research. It follows original answer identities through all 24 orders, reproduces a published matching calculation, and tests a fixed worst-order aggregation rule against seven controls.

The primary result is negative. Worst-order margin answers 78/160 held-out ARC-Challenge questions correctly (48.75%); the full probability mean answers 84/160 (52.50%). The proposed gain is −3.75 percentage points with a paired 95% interval [−8.765625,−0.625]. The frozen +5-point/positive-interval target was missed. All controls remain visible.

The four-rotation mean answers 83/160 with four calls per question; the best full mean gets one additional question with 24. This is a descriptive budget tradeoff, not a later replacement for the failed primary criterion.

## Evidence and scope

- Full reading: central arXiv 2503.16402v1, 23 pages; supporting 2510.02386v2, 42 pages; eight selected author-artifact files through EOF. SOURCE_COVERAGE.md is the frozen preparation ledger.
- Published reproduction: three 1,172-entry binary correctness vectors reproduce fidelity 1,114/1,172 and resistance 1,046/1,172. An independent scalar checker recounts both transition tables. Author code was read, not executed or redistributed.
- New experiment: 80 official-validation development questions and 160 official-test questions; all 24 permutations; 5,760 native singleton Qwen2.5-0.5B-Instruct forwards. No development fitting or method selection.
- Independent validation: all 1,471 source rows/filter/rank/token contracts reconstructed; all 5,760 raw native receipts bound to exact prepared inputs; all 240 cases / eight aggregates / 2,000 re-maximized bootstrap draws checked; eight fixed orders rerun through a separate native scorer.
- Cost: 5,760 source calls + eight source repeats + 32 retained authored fixture calls = 5,800 native forward API calls. The unchanged source run took 276.555 seconds on a shared machine; this is observational timing.
- Primary and evidence rules were committed before ARC inference. Input commit `c9942174bc3f7a077f3a9a8708d1f0356eca6d3c`; seal commit `923e1304c82eb5abfc5e259263f8db6db2ab0d71`; manifest SHA256 `289f69cf4f2d4f0d191abcd3cd87b95f8620ad59a45166c48823a162d45bb573`. The coordinator’s current-byte/absence gate preceded launch.

This is a finite answer-order evaluation extension. Base-model benchmark exposure is unknown. There is no new weight-contamination intervention, clean-model certificate, generic contamination detector, unrestricted semantic-equivalence proof or full training reproduction. Restricted-choice probabilities differ from free generation and calibrated correctness probabilities.

## Application

The website replays every selected question, its 24 original-logit measurements and all fixed method choices. Search by text/source ID, filter by split or answer changes, step or play finite order replays, inspect the original identity mapping, compare actual accuracy/budgets and download a complete case. The opening short disagreement was chosen after the run for readability; the evaluation subset is unchanged.

A separate fictional two-question exercise shows equal accuracy with different correctness outcomes. A local structural packer exports 24 permutations of your four-choice item. It makes no model call and validates structure, not unrestricted meaning. Motion has a visible off switch and respects reduced-motion preference. Tables accompany the charts; detailed methods stay expandable.

Four independently rendered figures are available as SVG and PNG under website/figures. The original UI includes self-hosted OFL fonts and an explicit source/WYSIWYG editing utility. Editable/downloaded views do not modify saved scientific results. Quality checks and any pending checks are in QUALITY.md and UI-REVIEW.md.

## Recount the public evidence

The public numeric checks require Python 3.12 and NumPy 2.5.5; they do not load a model or reconstruct withheld token input files.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3 -m venv .venv-public
.venv-public/bin/python -m pip install numpy==2.5.5
.venv-public/bin/python -m unittest discover -s tests -q
.venv-public/bin/python scripts/check_public.py
node website/check.mjs
python3 -m http.server 8827 --directory website/dist
```

Public CI checks the 35 committed scientific inputs, complete numeric receipts/scalars/bootstrap and token-free saved native-repeat evidence. The five private frozen inputs and actual repeated native execution remain separately documented local checks. A passed public recount is not a new MPS or source-token reconstruction run.

## Full local reconstruction

Use the exact pinned runtime in inputs/runtime.json for like-for-like native measurements; the model loaders refuse drift. requirements.lock records 39 installed packages. The original local run used CPython 3.12.12 on Darwin 25.6.0/arm64, Torch 2.15.0 and Transformers 5.24.1, float32 MPS/eager with no fallback.

```sh
uv venv --python 3.12.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
.venv/bin/python scripts/acquire.py --weights --published-vectors
.venv/bin/python scripts/reconstruct_private.py
```

Acquisition uses fixed revisions and exact source/model/Git-blob hashes. It never executes author code. Original model weights and source files remain local. The reconstruction helper writes the private token bank only if its complete bytes match the published selection hash.

The original run paths intentionally refuse overwrite. Reproduction should use a separate output checkout or a separately documented new study run; preserve the original results and prospective seal. Do not change the original study to make it pass on a different runtime. scripts/run.py, scripts/recheck.py and scripts/validate.py show the complete native chain. Presentation exporters and public packaging helpers were added after results and are outside the scientific freeze.

## Rights

Original code: MIT. ARC question text, labels/keys and derived permutation packs:AI2/Clark et al., CC BY-SA 4.0; see DATA-LICENSE.md. Fonts retain their OFL notices. Papers, author source/arrays, weights, private input tokens, correspondence and browser QA are excluded from publication. No affiliation or endorsement is implied.
