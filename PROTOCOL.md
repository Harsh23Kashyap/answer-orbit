# Answer Orbit: prospective study

Written on 28 November 2026 after full central/supporting paper reading and before any ARC source-question model output. The final protocol becomes operative only with the committed prospective freeze after independent code/input review. Native fixture outputs are separately labeled.

## Question and limits

Can a worst-order aggregation rule improve four-choice answer accuracy beyond strong probability/vote ensembles at the same 24-order model budget, while an independently checked choice-identity mapping prevents label drift?

The central contamination-mitigation paper shows why matching aggregate accuracy is insufficient. We will reproduce its binary-vector matching calculation on the three published example arrays through an independent implementation, then test a narrower evaluation application on a pinned local model. The model's benchmark exposure is unknown. There is no weight-contamination intervention, clean-model certificate, measured contamination resistance, new detector, full-paper training reproduction or novel generic ensembling claim. The supporting reasoning-model paper makes that boundary essential.

Question-wise correctness agreement and exact predicted-answer agreement are distinct. Two wrong predictions can count as a fidelity match while naming different answers. We will retain both quantities. Preserving choice text and mapping a gold index are structural properties; a reference filter cannot prove all natural-language semantics.

## Source and selection before outcomes

Use allenai/ai2_arc revision 210d026faf9955653af8916fad021475a3f00453, official ARC-Challenge validation (299 rows) and test (1,172 rows) Parquet files. Their acquisition hashes are in analysis/arc-acquisition.json. The dataset card declares CC BY-SA 4.0; own code has a separate MIT license, and any published question text/derived choice permutations must retain dataset attribution and that data license.

Choose 80 development questions from the official validation split and 160 held-out questions from the official test split. Development is diagnostic only: all methods and thresholds below are fixed before outputs; no prompt, aggregator or primary-control selection follows development results. Never move a question across source splits.

Eligibility is symmetric and structural: nonempty question/choice strings, exactly four unique choices, four unique source labels, exactly one matching answer label, no model role/control marker, and no duplicate normalized question across either source split. Conservatively exclude question/choice text that explicitly refers to answer positions or label combinations (above/below, both A/B, option/choice A-D, A and/or B, first/second/third/fourth). Save the exact filter regex before preparing final inputs. This can exclude valid questions and does not establish semantic completeness of the retained set.

For every question construct all 24 permutations of the four original choice identities. Require all exact prompt token sequences to fit 512 tokens without truncation, with the declared single-token answer continuations and no prefix-boundary change. Rank eligible questions separately within each official split by SHA256 of `answer-orbit-v1|` plus source ID, with source ID as tie break. Select the first 80/160. Record all exclusion counts, full source hashes, source row IDs, original labels, choice identities and all token/prompt hashes before inference. Insufficient eligible questions requires a prospective amendment, not a smaller post-outcome sample.

## Native model and requests

Use Qwen/Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775, Apache 2.0, existing pinned local files. This is a different size/runtime from the paper. No author-repository code is executed or redistributed. Use trust_remote_code=False, local-files-only loading, float32 MPS, eager attention, eval/inference mode, singleton all-one masks and no cache. Normalize four captured answer logits on CPU float64. No device, precision or model fallback after source outputs.

The exact own zero-shot prompt is `Question: {question}\n{choices}\nAnswer:`, with choices rendered in the selected order as `A: {text}` through `D: {text}`, joined by newlines. Each answer continuation is a space plus its uppercase letter. Static tokenizer reconstruction must prove all four continuations are single tokens and concatenated full prompt+continuation retains exactly the declared prefix token boundary. No source answer label or correctness bit enters the native model request.

Each forward returns the four next-token logits. Map probabilities/log probabilities back to original choice identity before any aggregation. These are restricted-choice model scores, not free generation or calibrated correctness probabilities. Save the original logits, prompt/input identities, exact token count, artifact hashes, actual API-call count, status and shared-machine timing. Raw source tokens remain separate from public numeric/hash receipts.

## Proposed rule and strong fixed controls

Let p[sigma,i] be the four-way normalized probability of original answer identity i under order sigma. For aggregation and tie decisions, quantize final method scores to 10 decimal places with decimal-string half-even rounding. Preserve all unrounded measurements.

The proposed robust rule scores each identity by its minimum, across all 24 orders, of log(p[sigma,i]) minus the maximum log probability of the other three identities. Pick the highest such worst-order margin. Equal scores break by original choice index. This is a standard maximin idea applied to a finite evaluation workflow, not a new general robust-optimization algorithm.

Fixed controls:

1. Original order, one forward.
2. Arithmetic probability mean over the four cyclic rotations of the original order, four forwards.
3. Arithmetic probability mean over all 24 orders.
4. Geometric probability mean, implemented as mean log probability, over all 24 orders.
5. Plurality vote over all 24 per-order top choices; per-order exact ties break by original identity.
6. Mean log-probability margin against the strongest competing choice over all 24 orders.
7. Median log probability over all 24 orders (average middle two for 24 values).

Controls 3-7 have the same model-forward budget as the proposed rule. All 24-order aggregates must be invariant when the original input choice array is re-indexed, except truly equal final scores resolved by the documented identity tie. One/four-forward controls have smaller costs and remain displayed rather than hidden. Shared acquired measurements do not imply independently timed policy runs.

## Primary and uncertainty

Primary evaluation is original-identity answer accuracy on the 160 official-test questions. The proposed rule must exceed the maximum accuracy of every fixed control by at least five percentage points, with a strictly positive lower endpoint of a paired 95% question bootstrap interval. Draw 2,000 fixed resamples with NumPy Generator/PCG64 seed 20261128; reselect the maximum control inside every draw. All questions remain in each arm, and the original/24-order records remain grouped. Do not substitute development-selected or favorable-slice controls. No learned fit or test refitting is involved.

Every required native request and mapping must pass independent checks. Missing/nonfinite/duplicate/incomplete results or a native recheck mismatch make the primary inconclusive; do not replace them with zero or gold answers. A completed run missing the gain or interval requirement is a negative result. No later threshold, prompt or method search can rescue the prespecified primary claim.

Secondary descriptive quantities include each method's development/test accuracy, correct-to-wrong and wrong-to-correct changes, per-question order instability, exact answer-identity consistency, correctness agreement, the fraction of order pairs that agree only by both being wrong, top-choice entropy and native call/token costs. These diagnose this finite model/task subset; they do not identify membership or semantic equivalence outside the stated structural transformation.

## Reproduction of published example vectors

Identify the three example `.npy` files in the pinned assessment repository, acquire opaque bytes with Git-blob identities and load only through NumPy with allow_pickle=False. Require one-dimensional equal-length binary arrays and retain exact source filenames/shape. Independently recount the paper's fidelity and resistance formula, all four paired transitions, original/updated/contaminated accuracy and denominators. Saved notebook numbers are prior published targets, not new held-out findings. No unlicensed notebook/script is imported or executed. Keep these publisher arrays and the new local-model experiment clearly separate. Recompute code is owned; array redistribution requires a separate rights review.

## Independent checks and native fixtures

Before source inference, implement an independent checker that imports no production prompt/selection/aggregation/analysis functions. It reconstructs every raw source row and exclusion, selection/rank, choice mapping, all 24 permutations, all token spans/IDs, every score, control prediction, primary numerator/denominator and all bootstrap draws. It must detect label drift, duplicate choices/orders/requests, missing rows, wrong split membership, nonfinite logits, a weak-control ceiling and corrupt result bindings through meaningful authored fixtures.

Before outputs, fix the first two canonical source IDs in each split and the first two lexicographic permutations for independent native rechecking: eight additional forwards. Rebuild prompts/tokens independently, require exact identities, selected-logit differences at most 1e-4, probability differences at most 1e-6 and identical six-decimal per-order probabilities and top-choice identities. Final ten-decimal aggregate/ranking arithmetic is checked independently from the same retained original logits; eight repeated orders cannot establish repeat execution of all 24-order aggregates. Any mismatch is retained and makes the primary inconclusive; no favorable rerun replaces original outputs.

Two authored four-choice questions, each under four fixed rotations, run through the production scorer and independently through a separately written scorer before freeze: 16 forwards per fixture pass. The first pass preceded formatting/runtime/evidence-retention changes; a final unchanged scoring-code pass adds 16, for 32 retained fixture forwards. These check token/causal/label boundaries, not benchmark quality or prompt selection. Retain every attempt and count extra attempts separately. Do not mutate another study's environment. Coordinate MPS with root.

The fixed study budget is 240 x 24 = 5,760 source forward API calls, plus eight independent source rechecks and 32 authored fixture calls (two retained 16-call passes; final pass after formatting/runtime/evidence-retention changes). These are model-forward API counts, not transformer-kernel counts or eight independent models. Public benchmark text, selected IDs and role-safe prompt reconstruction are acquired before scoring; no model output guides cohort selection.

## Freeze, errors and application

Freeze all scientific code, independent checker, tests, protocol, environment, exact source/model manifests, selected source rows, prompts, token/input identities and bootstrap schedule before the first ARC forward. Commit the complete input revision and then the hash manifest; refuse existing start/output paths. Stream every native record and retain errors/partial attempts. A process restart needs exact identity proof and a separate recovery record; it cannot overwrite source outputs or change controls.

Answer Orbit will expose an animated four-card choice orbit, a 24-order probability/mapping explorer, an answer-change transition view, the actual primary comparison and a cost/accuracy chart. A separate authored example will explain why equal scalar accuracy can hide different answers. Details stay available on demand. The browser replays actual saved records and never pretends to run a model live. A local import/export tool can apply the structural choice-identity mapping to another four-choice item without claiming semantic proof.

The website follows a prospective UI-SPEC, current UI/Unslop/Clean Slop/Humanizer review, native interaction/screenshots/reflow and enlarged-text audits, axe with incomplete checks retained, reviewed public scope, free GitHub Pages and official mobile/desktop performance measurements. No application/SOP, affiliation, opening or email-send claim is inferred from this study.
