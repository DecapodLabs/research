# DL-RES-004 Formalization and Matched-Control Protocol: Spatial Intent and Externally Mediated Metacognition

- **Study ID:** `DL-RES-004`
- **Author:** Alex H. Raber, Decapod Labs
- **Status:** `portfolio_formalized` (Confirmatory matched-control experiments NOT YET EXECUTED)
- **Public Apparatus:** [DecapodLabs/decapod](https://github.com/DecapodLabs/decapod) (`docs/research/constitution-public-history.json`, `docs/research/host-outcome-pilot/`)

## 1. Non-Metaphorical Operational Definitions

- **Spatial Intent:** $\mathcal{I}_t = \langle \Omega_t, \mathcal{K}_t, \mathcal{B}_t, \mathcal{U}_t \rangle$ over repository state space $\mathcal{S}$: admissible target region $\Omega_t$, forbidden subspaces / hard invariants $\mathcal{K}_t$, admissible trajectory corridor $\mathcal{B}_t$, and explicit uncertainty / escalation set $\mathcal{U}_t$. A user prompt is a lossy 1-D projection of $\mathcal{I}_t$.
- **Externally Mediated Metacognition:** Strictly an observable structural feedback loop between transient model inference and an independent deterministic kernel (`orientation -> reflect -> diagnostics -> revision -> independent validation`). Makes zero claim of machine consciousness, qualia, or subjective awareness.

## 2. Core Formal Propositions and Explicit Counterexamples

1. **P4.1 (Manifold Projection vs. Prompt Under-Specification):** Pre-inference projection of $\mathcal{I}_t$ increases adherence to unstated repository invariants conditioned on actual delivery into model context. *Counterexample `CE-004-B` (`host-outcome-pilot`):* unobserved provider payloads leave delivery `unknown`; *Counterexample `CE-004-D`:* commit chronology proves byte existence, never efficacy.
2. **P4.2 (Bounded Escalation Partition):** Separating local bounded investigation (`reflect`) from reserved human decisions (`human_decision` / `blocked`) partitions unnecessary chatter from genuine missing authority.
3. **P4.3 (Non-Self-Ratifying Reflection):** Reflection improves judgment only when anchored to an external independent oracle or deterministic checker; unanchored self-critique can narrow acceptance criteria to match defective code (`CE-004-C`).
4. **P4.4 (Governance Cost-Benefit Trade-Off):** Mediation imposes non-zero latency and token overhead; on trivial single-file edits, overhead can exceed benefit (`CE-004-A`: baseline Codex completed a greeting edit in `30.19s` vs. governed timeouts at `600.02s` during pilot runs).

## 3. Preregistered 4-Arm Confirmatory Design (Not Yet Executed)

- **Arm 0:** Natural prompt baseline (no governance kernel, no static checklist).
- **Arm 1:** Static instruction control matching information content of $\mathcal{I}_t$ without executable diagnostics.
- **Arm 2:** Externally mediated governance loop (`orientation`, scoped capsules, `reflect`, deterministic validation).
- **Arm 3:** Unanchored self-reflection ablation (testing `P4.3` directly).
- **Primary Endpoints:** Independent read-only hidden-oracle pass rate, false-completion rate, reserved vs. unnecessary human interventions, and total wall-clock time/tokens/USD per independently verified accepted outcome (including failed/timed-out runs in denominator).
- **Stop / Falsification Rule:** `P4.1`–`P4.3` are falsified on the cohort if Arm 2 fails to outperform Arm 1 on oracle pass rate or false-completion reduction at matched cost/time.
