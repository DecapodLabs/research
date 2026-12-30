# Compositional Correctness and Evidence-Bound Software Delivery

**Study ID:** `DL-RES-005`  
**Author:** Alex H. Raber, Decapod Labs  
**Status:** `portfolio_formalized` (Gated on concurrent 8/16/32-head replay under `DecapodLabs/decapod#2636` and batched remote verification under `DecapodLabs/dactyl#209`)  
**Peer-Reviewed:** No  
**Source Apparatus:** [DecapodLabs/decapod](https://github.com/DecapodLabs/decapod) and [DecapodLabs/dactyl](https://github.com/DecapodLabs/dactyl)

## Abstract

When multiple autonomous coding agents concurrently produce individually verified, textually non-conflicting pull requests against an advancing repository tip, clean Git three-way merges and per-branch green CI fail to establish aggregate compositional correctness. `DL-RES-005` formalizes five structural laws for concurrent autonomous software delivery: textual mergeability does not imply semantic compositional correctness (`P5.1`); verification evidence is strictly bound to `(tree, base, policy, oracle, freshness)` and invalidated by moving bases absent proved input invariance (`P5.2`); shadow compatible batching under equal obligations reduces serial re-validation churn subject to safe bisection on aggregate failure (`P5.3`); admission soundness is upper-bounded by independent verifier mutation sensitivity (`P5.4`); and delivery economics must be measured per independently verified accepted contribution (`P5.5`). Existing deterministic foundations already prove `12/12` bad-implementation mutation kills with `1/1` weakened-verifier survival (`decapod#2703`/`#2704`), six separated read-side evidence dispositions (`decapod#2239`), and hosted stale-base/changed-head refusals (`decapod#2694` NC-5a/NC-5b). Full concurrent 4/8/16/32-head replay (`decapod#2636`) and batched remote verification (`dactyl#209`) remain open prerequisites before manuscript drafting.
