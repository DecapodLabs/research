# DL-RES-005 Formalization and Scrutiny Protocol: Compositional Correctness and Evidence-Bound Software Delivery

- **Study ID:** `DL-RES-005`
- **Author:** Alex H. Raber, Decapod Labs
- **Status:** `portfolio_formalized` (Concurrent 8/16/32-head replay `decapod#2636` and batched remote verification `dactyl#209` NOT YET EXECUTED)
- **Public Apparatus:** [DecapodLabs/decapod](https://github.com/DecapodLabs/decapod) (`#2239`, `#2636`, `#2694`, `#2703`, `#2704`) and [DecapodLabs/dactyl](https://github.com/DecapodLabs/dactyl) (`#209`)

## 1. Core Formal Propositions

1. **P5.1 (Git Textual Mergeability != Semantic Compositional Correctness):** Disjoint clean three-way merges can violate shared invariants, schemas, or contracts (`CE-005-A`: `decapod#2693` clean merge failing external read-only oracle).
2. **P5.2 (Exact Candidate-Base-Policy-Oracle Evidence Binding):** Advancing `base` invalidates prior current-readiness receipts even with zero textual conflicts (`CE-005-B`: hosted GitHub Ruleset `30477505` NC-5a/NC-5b `HTTP 405`; `CE-005-E`: `decapod#2239` `valid_on_immutable_subject` vs. current `stale`).
3. **P5.3 (Shadow Compatible Batching Under Equal Obligations):** Compatible independent heads assembled into one deterministic tree can amortize serial `O(k)` / `O(k^2)` validation churn subject to mandatory safe batch splitting on aggregate failure and immediate stop if duplicate workflow triggers dominate (`CE-005-D`).
4. **P5.4 (Verifier Sensitivity Boundary):** Weakening verifier assertions allows defective implementations to pass green (`CE-005-C`: `decapod#2703`/`#2704` `QUAL-VERIFIER-WEAK-001`, `1/1` survival on length-only SHA3-256 check vs. `12/12` kills on exact oracle).
5. **P5.5 (Verification Economics Denominator):** Measure cost per independently verified accepted contribution, including verification amplification, queue latency, and stale-invalidation rework.

## 2. Reproduce the existing evidence

From the research repository root, use Bash, Git 2.23+, shasum, Python 3.10+ and Rust with the toolchain specified by the Decapod checkout. The [runner](../../scripts/replay_composition.sh) downloads a public revision and locked dependencies before executing both checks offline.

```bash
bash scripts/replay_composition.sh
```

The [historical receipt](https://github.com/DecapodLabs/decapod/blob/d569e11e103bb87dcc293cd98c282b904e23571a/docs/conformance/empirical-assurance-2704.v1.json) came from a pre-commit tree. The parent alone lacks the harness. Checking out the child alone changes the commit compared by the verifier. In a fresh temporary directory the runner keeps the recorded parent at HEAD, stages the complete published child tree, verifies its tree ID and checks the frozen contract digest. This reconstructs the published inputs. The precise uncommitted working directory and machine timings are unavailable.

The runner executes `cargo test --locked --test observability_projections` and `python3 tests/verification_qualification_2703/replay_holdout.py` at the Decapod root. Expect eight matching holdout verdicts, including the intentional survivor, and clean baselines. A failing check exits nonzero. The temporary checkout is discarded. These checks cover the existing foundations only.

## 3. Remaining Gates Before Manuscript Drafting

1. Execute deterministic 8-head and 4/8/16/32-head concurrent admission replay (`DecapodLabs/decapod#2636`).
2. Execute batched remote verification and merge-dependent regression controls (`DecapodLabs/dactyl#209`).
