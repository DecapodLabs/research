# Implementation and evidence boundaries (edition 2)

Canonical implementation: [Decapod v0.208.0](https://github.com/DecapodLabs/decapod/tree/37922d9efc41cd1f3603e3dbf98f592536296122), Rust, MIT; source commit 37922d9efc41cd1f3603e3dbf98f592536296122. The paper's protocol model is not a claim that the kernel implements the paper's minimal bit encodings.

| Claim | Source or evidence | Scope |
| --- | --- | --- |
| Existing repository-native governor, separate agent/harness | [Governed execution](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/docs/architecture/governed-execution.md), [governed transitions](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/docs/architecture/governed-transitions.md) | Source and documented contract; direct unmediated actions outside the configured boundary are not universally controlled. |
| Agent-agnostic interfaces; committed state portable | [Interoperability](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/docs/book/src/concepts/interoperability.md), [clean-clone continuity](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/docs/book/src/workflows/clean-clone-continuity.md) | Documented scope. New executor needs fresh authority. An interface advertisement is not a live host test. |
| Offline replacement fixture | [Rust test](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/tests/replacement_agent_continuity_2619.rs), [fixture](https://github.com/DecapodLabs/decapod/blob/37922d9efc41cd1f3603e3dbf98f592536296122/tests/fixtures/replacement_agent_continuity_2619.json) | Reviewed source at pinned revision; not rerun for this edition. |
| Agent-independent progress state and estate factorization | [Monitor](reproduction/monitor.json), [compression](reproduction/compression.json), [estate](reproduction/estate.json) | Formal and finite-model results, not production storage sizing. Scope is fixed, with independent tagged inputs, vector verdicts for estates and no cross-store effects. |
| Noncomposition and interrupted candidate recovery | [Git control](reproduction/git_trial.json) | Offline controlled operations; no model-generated changes. |
| Real host observations | [Extraction](reproduction/observations.json), [historical DL-RES-002 packet](../DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/) | Archived observations, not a new trial or a field rate. |

## Edition 2 binary observation

A locally available Linux x86-64 Decapod executable returned `decapod 0.208.0` from `--version`. Its SHA-256 was `756e78032f02d7cb57ad769b4e9c7f34d77814e51ffeefdad5a7a2f5a1e4da1e`. The available release archive matched its accompanying checksum, `9e816fade2e701fa205d1c206c8fe5ea3e49bc79c52c2cf4e883c5da085df674`. The help surface exposed, among others, constitution, todo, workspace, validate, govern, rpc, action, auth, state and memoria. This establishes executable availability and command discovery, not a source-to-binary reproducible build, independent signature validation or end-to-end enforcement. No new live model/host qualification was run. The stronger enterprise qualification remains open.

Canonical release: https://github.com/DecapodLabs/decapod/releases/tag/v0.208.0.
