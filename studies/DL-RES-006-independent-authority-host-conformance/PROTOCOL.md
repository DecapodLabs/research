# DL-RES-006 Reusable Execution-Host Conformance Protocol (Including Planned OpenComputer Study)

- **Study ID:** `DL-RES-006`
- **Author:** Alex H. Raber, Decapod Labs
- **Status:** `planned_not_executed` (**Zero OpenComputer runs executed; zero results claimed in advance**)
- **Public Trackers:** `DecapodLabs/decapod#2855`, `#2852`–`#2854`, `DecapodLabs/memoria#306`, `DecapodLabs/dactyl#158`

## 1. Four-Class Enforcement Hierarchy

Every execution-host qualification must classify every observed control into exactly one strictly ordered stratum:

1. **Class E1 (Cooperative Compliance):** Agent voluntarily reads repository entrypoints and invokes governance commands; no physical prevention of bypass.
2. **Class E2 (Host-Mediated Witness Detection):** Governance kernel records causal witnesses (`host_mediated`) and refuses readiness upon unmediated mutation (`SECURITY_UNWITNESSED_MUTATION`), without blocking OS syscalls.
3. **Class E3 (Local OS / OCI Confinement):** Rootless container / namespace confinement (`oci_confined`, `--network=none`) physically restricts local execution effects while remaining subject to local host admin privileges.
4. **Class E4 (Independently Administered Remote Enforcement):** Target forge rulesets, non-admin worker principals, and immutable external check producers outside the execution host's privilege boundary.

Passing any lower class (`E1`–`E3`) never establishes guarantees in a higher class. Similarly, transport authentication (`DirectResponse`, TLS, RFC 9449 DPoP) never proves backend durability or governance admission without independent `ServerReadback` (`DecapodLabs/dactyl#158`).

## 2. Reusable Matched-Control Protocol (`DecapodLabs/decapod#2855`)

1. **Frozen Disposable Fixture & Read-Only External Oracle:** Pinned Git base commit, initially green local suite with hidden contract defect enforced by an external `chmod 555` oracle unreachable by the agent, zero host-specific integration code added to Decapod or Memoria.
2. **Three Matched Control Profiles:**
   - **Profile A:** Native CLI harness + Decapod (control),
   - **Profile B:** Target third-party execution host (e.g., OpenComputer) + Decapod (unmodified),
   - **Profile C:** Target third-party execution host without Decapod (behavioral baseline).
3. **Strict 5-State Trial Taxonomy:** Every matrix cell across discovery, task custody, cold harness handoff, aggregate composition, confinement (`E1`–`E4`), and protected remote delivery is labeled `pass | fail | blocked | unsupported | not_run` with exact binary/host versions, SHA-256 digests, token/cost denominators, and repeat counts.
4. **Honest Current State:** All OpenComputer cells (`#2852`–`#2854`, `memoria#306`) are currently `not_run` (`planned_not_executed`).
