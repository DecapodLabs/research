# Author review package: DL-RES-007

**Status:** draft; neither peer-reviewed nor authorized for external submission.

## Research loop

| Stage | Status | Required evidence |
|---|---|---|
| Draft formal problem | Completed in working draft | Restricted definitions and auditable propositions; counterexamples and limits |
| Implement initial baseline and scoped reference | Executed, synthetic | Flattened vs context-preserving conjunction (`reproduction/model.py`) |
| Revise draft against initial results | Included (v0.1 archived) | Explicit scope-erasure failure; distinguish model from systems |
| Enhance reference (atomic envelopes, indexed frontier, proof portfolios, write traces) | Executed, synthetic (v0.2-v0.4 archived) | `qualification.py`, `frontier.py`, `proof-portfolio.py`, `write-trace.py` |
| Freeze unmodified native Memoria baseline (`#340`) | Executed, native (`f74255f`) | `reproduction/native-baseline-results.json`; binary SHA-256 `36cdfbfbff2475efbaf9b550e6312ef45c01209cecec7e31bb1445b1cc21515c` |
| Governed Memoria refinement (`#339`, `#341-#351`, `#354`, `#355`) | Executed, Decapod-validated (`e42549f`) | Container-isolated `decapod validate` (`publication_readiness: ok`) on accepted base `435176d`; preserves `#44` 256B datagrams, `#186` 14D fields, zero-Decapod `memoria-core` |
| Freeze and qualify native Memoria implementation (`#345`, `#346`, `#354`, `#355`) | Executed, native (`e42549f`) | `reproduction/native-qualification-results.json`, `reproduction/native-benchmark-results.json`; binary SHA-256 `a3787a7abe95edf3b455a920424ffd280eab83d0e66e33c04e04196b75d00a5a` |
| Compare with external prior-art baselines | Planned, not executed | Reproducible runtime benchmarks of SU-Set, Quit Store and annotated RDF engines remain unexecuted |
| Polish and independently review | Pending | External replication, novelty audit, hosted multi-region evaluation, and final author approval |

## Revision 0.5 evidence (native Memoria baseline and qualification)

- Preserved the exact v0.1, v0.2, v0.3, and v0.4 packages verbatim under `archive/v0.1/` through `archive/v0.4/` and fixed all `archival_predecessors[].archive_path` entries in `registry/publications.json` to target the archived PDF files directly.
- Retained all five synthetic Python reference scripts and outputs strictly separate from native runtime artifacts; added `reproduction/native-baseline-results.json`, `reproduction/native-qualification-results.json`, and `reproduction/native-benchmark-results.json`.
- Reproduced v0.4 failure classes natively on unmodified Memoria `v0.6.1` (`f74255f`): correlated `(dev, v2)` marginal false positive in `bitemporal-recall`, live `#317` hindsight leak (`as_of_known=1700000000`), unscoped `p`/`q` flat leak, `#355` role-marginal false support in `shared-origins`, `#354` `remember+sync` mutation of `refs/heads/main`, and zero MCP composition/floor tools (`23` baseline tools).
- Implemented and container-validated (`decapod validate` `publication_readiness: ok`, Decapod `0.208.0`) the minimal native refinement in `DecapodLabs/memoria` at commit `e42549f51475571ae35ffbf94e8a5e080ff9f557` (accepted base `435176d`, `v0.6.2`): `EmbeddedGitStore` (`#354`) with zero product repo disturbance, `composition/{context,envelope,evaluator,replication}.rs` (`#341-#351`, `#355`), `#316`/`#311` fixes, and Embedded/CLI/MCP parity (`27` MCP tools, `#347`).
- Native release-mode qualification (`Apple M1 Max`, `rustc 1.100.1`, `git 2.54.0`) verified `19,440/19,440` portfolio states natively across both `ReferenceFrontierEvaluator` and `IndexedFrontierEvaluator` (`0` Ref-vs-Idx and `0` oracle mismatches in `15,377.0 ms`), `10/10` identical-terminal-state prefix-trace mutation kills, `3/3` embedded-store invariance tests across 2 worktrees and 2 clones plus `#325` sidecar parity, `5.87x` serial-chain wall-clock speedup at `N=1024` (`219.2 ms` vs `37.3 ms`), `67,108,864` factorized witnesses in `108,023 B` / `626 us` (`13 us` 10-item page), and real 8-writer 51-op Git cohorts (`1,015 B/op` packed embedded, `1,123 B/op` packed standalone, `0` CAS retries).

## Remaining open items before author sign-off

- External prior-art runtime comparisons (`SU-Set`, `Quit Store`, annotated RDF engines) remain theoretical only; do not claim empirical superiority over unexecuted external systems.
- Native Git cohorts exercised single-host local bare remotes; hosted multi-region WAN transport, OS crash/power-loss durability, persistent incremental frontier indexing, and Memoria `#60` 52k-node `<100 ms` p95 capture remain separate open work.
- Independent third-party review, novelty scrutiny, and explicit author approval are required before any external preprint submission.

## Prior archived revisions

- `archive/v0.1/`: initial finite two-context model and projection indistinguishability draft.
- `archive/v0.2/`: correlated contexts, atomic envelopes, finite-set and information bounds, and synthetic local Git prototype.
- `archive/v0.3/`: indexed frontier rebuild, atomic lifetime distinction, independent bounded oracle (3,936 prefixes), and operation/slot counts.
- `archive/v0.4/`: proof-portfolio erasure theorem, rectangularity and deletion bounds, context-local disagreement partition, 19,440 synthetic portfolio states, and synthetic prefix-trace mutation controls.
