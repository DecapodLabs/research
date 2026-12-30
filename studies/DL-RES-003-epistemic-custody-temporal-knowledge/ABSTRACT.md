# Epistemic Custody, Temporal Knowledge, and Collective Cognitive Coherence

**Study ID:** `DL-RES-003`  
**Author:** Alex H. Raber, Decapod Labs  
**Status:** `portfolio_formalized` (Pre-draft; gated on permissioned real-world held-out `>240B` benchmark under `DecapodLabs/memoria#182`)  
**Peer-Reviewed:** No  
**Source Apparatus:** [DecapodLabs/memoria](https://github.com/DecapodLabs/memoria)

## Abstract

Within Decapod Labs' program on the computational organization of intelligence, `DL-RES-003` investigates why high-throughput, high-recall memory retrieval alone fails to sustain collective cognitive coherence across distributed fleets of transient coding agents. Modeling institutional memory at accepted Git revision $r$ as a typed bitemporal directed graph $M_r = (V_r, E_r, \Sigma_r)$ with explicit epistemic transitions (`supersedes`, `withdraws`, `contradicts`, `challenges`, `verified_by`, `derived_from`, `informed_by`, `cites`), we formalize five propositions separating retrieval speed from epistemic validity: retrieval-validity orthogonality, dominance of explicit epistemic transitions over historical frequency signals, lineage-independence anti-echo collapse, bounded-context honesty with explicit truncation cursors, and strict separation of untrusted knowledge from execution authority. Existing reproducible benchmarks on `DecapodLabs/memoria` (`v0.2.0`–`v0.3.0`) already establish both positive foundations (100k routine E2E Git/clone/graph validation, 50M engine-control scaling at 0.71 ms p95 exact-ID lookup and 2.28 ms p95 routed search, 20-process concurrent 60/60 zero-torn-read stress, 18/18 `>240B` UTF-8 CLI-to-MCP parity) and decisive negative results (`memoria#230`: outcome-frequency reranking at `max_success_scale=0.40` caused cold-start MRR regression `-0.5000` and `1.52x` p50 latency overhead, leading to hard rejection). `DL-RES-003` remains in `portfolio_formalized` status pending execution of the permissioned real-world held-out `>240B` recall benchmark (`memoria#182`) and non-redundancy reconciliation against `DL-RES-001` and `DL-RES-002`.
