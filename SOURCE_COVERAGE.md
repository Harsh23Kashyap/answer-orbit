# Source coverage

28 November 2026. Acquisition, reading, source-only parsing and actual execution are distinct. No ARC source-question inference exists at this preparation stage. The separately labeled published example-vector reproduction has now been recounted.

## Papers read in full

- Central: Sun, Wang, Li, Wang and Zhang, The Emperor’s New Clothes in Benchmarking? A Rigorous Examination of Mitigation Strategies for LLM Benchmark Data Contamination, arXiv 2503.16402v1. All 23 pages and 1,552 physical extracted lines read through EOF, including references, methods, recipes and examples. PDF SHA-256 e674af1c9ba6c401f1e1168af768b1b00067d612c259d6655a91b1be14eea16a.
- Supporting: Wang, Li, Ko and Zhang, On The Fragility of Benchmark Contamination Detection in Reasoning Models, arXiv 2510.02386v2. All 42 pages and 2,288 physical extracted lines read through EOF, including the proof and all appendix tables. PDF SHA-256 9adcabae3906b4d895c83f2440ec0dd5993463665b0663a851f2ac49139cf3a4.

Visual inspection covered central pages 2, 3, 7 and 8 (accuracy/matching illustration, full pipeline, result/significance tables, fidelity/resistance plot and qualitative failures), and supporting pages 2, 6 and 10 (two-stage pipeline, detector trends/distributions and final-stage distributions). Other figures were read through their extracted captions and text; no full visual-inspection claim is made. Proof reading is not independent proof certification.

## Selected artifact reading

ASTRAL-Group/BDC-mitigation-assessment at 27dba45e8071b42ff1c7eb9d28cf6d5816f78363 contains 3,174 blobs in the acquired tree inventory. Exactly eight files were acquired, Git-blob verified and read through EOF, 1,135 lines total: README.md, requirements.txt, example/calculate_metrics.ipynb, src/evaluation/eval_arc_c.py, src/evaluation/eval_utils.py, src/mitigation/formatting.py, src/mitigation/mitigation_arc_c.py and src/mitigation/chat_utils.py. The complete per-path SHA/line ledger is analysis/artifact-acquisition.json. Notebook cell content and saved output were read as data, not executed.

No root licence grant was found. All author code stays read-only; none is executed, imported or redistributed. The other 3,166 blobs were not acquired or read. The supporting LRM_Conta_Detection_Arena repository was identified and its absent root licence checked, but no implementation from it has been acquired or used. ASTRA in the archived plan is a different VLM jailbreak project and is not this study’s contamination artifact.

## What this permits us to claim

The central paper defines fidelity through question-wise correctness matching and resistance through matching before/after known controlled weight contamination. Semantic preservation alone does not establish behavioral fidelity. High fidelity alone does not establish resistance. Aggregate accuracy can hide opposing question-level changes; equally wrong outcomes can also agree while predicted answers differ. The supporting work shows why a negative detector signal cannot certify a clean model.

A local answer-order robustness experiment may test a useful, bounded evaluation extension, but must not claim a clean base model, full training reproduction, new contamination detector, semantic proof for unconstrained paraphrases or measured resistance without a known contamination intervention. The current design and all success criteria must precede source-question outputs.

## Contact verification

The current homepage was inspected in the native browser on 28 November 2026. It gives huan@huan-zhang.com and invites CV plus a brief research statement for visiting/intern routes; PhD applicants are asked to apply to ECE/CS and email about that application. A direct urllib retrieval returned 403; no bypass was attempted. A separate cached extraction was not treated as the current check. Native text and contact receipt remain private in analysis/. No owner application, SOP mention, admission, eligibility or supervision interest was verified.

## Dataset card

The complete pinned ARC README (9,001 bytes) was read through EOF. Its metadata declares CC BY-SA 4.0; its prose licensing subsection remains a placeholder. The benchmark card does not establish the local model’s training exposure. All 1,471 official validation/test rows were structurally parsed and independently reconstructed for eligibility; this is not a claim of manually reading every question as prose.
