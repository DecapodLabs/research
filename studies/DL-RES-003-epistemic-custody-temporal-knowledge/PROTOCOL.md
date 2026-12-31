# DL-RES-003 Formalization and Scrutiny Protocol: Epistemic Custody, Temporal Knowledge, and Collective Cognitive Coherence

- **Study ID:** `DL-RES-003`
- **Author:** Alex H. Raber, Decapod Labs
- **Status:** `portfolio_formalized` (Not yet drafted for external preprint submission)
- **Public Apparatus:** [DecapodLabs/memoria](https://github.com/DecapodLabs/memoria) (`#92`, `#93`, `#138`, `#168`, `#169`, `#170`, `#172`, `#182`, `#212`, `#230`, `#257`)

## 1. Core Formal Propositions

1. **P3.1 (Retrieval-Validity Orthogonality):** High lexical/hybrid recall@k and sub-millisecond lookup latency neither imply nor preserve epistemic validity; top-k similarity retrieval can achieve `Recall@5 = 1.0` while surfacing superseded facts or displacing active operational dissent.
2. **P3.2 (Epistemic Transition Dominance Over Frequency):** Explicit `supersedes` and `withdraws` edges must strictly dominate read frequency, recency, and historical outcome weights.
3. **P3.3 (Lineage Independence / Anti-Echo Collapse):** Repeated copies or paraphrases sharing one `derived_from` root contribute at most one independent corroboration witness.
4. **P3.4 (Bounded-Context Honesty vs. Full Replay):** Deterministic scoped handoff (`context-pack`) eliminates stale/withdrawn leakage under tight byte budgets, but requires explicit `truncated: true`, `omitted_by_budget`, and revision-pinned `next_cursor` continuation to recover lexically disjoint cross-cutting clues.
5. **P3.5 (Knowledge-Authority Separation):** Retrieved knowledge records, inter-bot messages (`ibc`), and handoff packs remain strictly untrusted data (`untrusted_data: true`, `grants_authority: false`, `establishes_ownership: false`).

## 2. Recorded Negative Results and Counterexamples

- **CE-003-A (`memoria#230`):** Bounded outcome-frequency reranking (`max_success_scale=0.10`) yielded `0.00` Recall@1 lift on rarely used decisive facts; `max_success_scale=0.40` induced `cold_start_regressions=1` (`worst_case_mrr_delta=-0.5000`) and `1.52x` p50 latency overhead (`304.2 ms -> 463.5 ms`). Shipped ranking retained.
- **CE-003-B (`memoria#138`):** Plain `rank` displaced active operational dissent across store sizes `11`, `2,000`, `2,001`, and Glacier `4,100` (`dissent_preserved: false`), whereas `prism-graph` preserved `5/5`.
- **CE-003-C (`memoria#170`):** Under tight budgets (`max_items=3, max_bytes=2800`), `bounded_context_pack` missed a lexically disjoint 64KB cap clue on turn 1 (`5/6`), recovering `6/6` only via explicit `truncated: true` + `next_cursor` (while `full_replay` hit `6/6` with `3` stale claims).
- **CE-003-D (`memoria#169` / `#212`):** Per-record ACLs inside a shared single-UID local Git clone are explicitly unsupported; confidentiality requires separate repositories or OS-enforced principals.

## 3. Reproduce the qualification tests

Use two clean Memoria checkouts with Git, Rust and Python 3. Run each block at the root of the indicated revision. Cargo needs the locked dependencies before an offline run. The tests exercise recorded controls. They do not rerun the planned held-out study.

For the integration suites, use [the pinned qualification checkout](https://github.com/DecapodLabs/memoria/tree/3d395119a70fbc6f83109d0556bbc32a04fdd3c3). The [Omnigent qualification](https://github.com/DecapodLabs/memoria/blob/3d395119a70fbc6f83109d0556bbc32a04fdd3c3/docs/benchmarks/issue-212-omnigent-qualification.md) distinguishes the historical observations from subsequent corrections.

```bash
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
cargo test --locked --test qualification_230_outcome_recall -- --nocapture
cargo test --locked --test qualification_170_bounded_handoff -- --nocapture
cargo test --locked --test ibc_169
cargo test --locked --test mcp_qualification_182
```

For #138, use the [historical benchmark checkout](https://github.com/DecapodLabs/memoria/tree/6a67cc517ab579afc376272cb5cb23f0044bc4f0). Build its own binary. The replay returned 75 paired rows and passed all ten scenarios. A repeat using Memoria 0.6.0 returned just ID 1 where the size-ten fixture expected IDs 1 through 5. Treat the results as revision-specific.

```bash
cargo build --release --locked
python3 -B tests/qualification138/measure.py "$PWD/target/release/memoria" --scenarios
```

## 4. Remaining Gate Before Manuscript Drafting

Execute the permissioned, redacted real-world held-out `>240B` recall benchmark tracked in `DecapodLabs/memoria#182` and reconcile non-redundancy against `DL-RES-001` and `DL-RES-002`.
