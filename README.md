# Decapod Labs Research

Canonical public research corpus, formal manuscripts, empirical qualification studies, reproducibility manifests, and publication registry of **Decapod Labs**.

- **Website Research Index:** [decapodlabs.ai/research/](https://decapodlabs.ai/research/)
- **Research Contact:** `ahr@decapodlabs.ai`
- **Distribution Target:** [alphaXiv](https://www.alphaxiv.org/) (verified direct preprints only; screening is not peer review)
- **Research Harness Tooling:** Upstream [alphaXiv/OpenResearch](https://github.com/alphaXiv/OpenResearch) (`orx`, a local-first agent execution harness) is kept deliberately separate from this institutional publication corpus.

---

## Governance Is All You Need

[Read the paper](studies/DL-RES-008-governance-is-all-you-need/Governance_Is_All_You_Need.pdf) · [Study and replication instructions](studies/DL-RES-008-governance-is-all-you-need/) · [Machine-readable results](studies/DL-RES-008-governance-is-all-you-need/reproduction/)

DL-RES-008 presents Decapod (`v0.208.0`, Rust, MIT) and Memoria (`v0.6.0`, Rust, MIT) as an existing repository-native, agent-agnostic governance architecture. The paper formalizes observable substitution, prerequisite order-ideal progress, weighted conservative compression, coupled repository estates, dependency-sensitive evidence reuse, joint-scope applicability, multi-layer policy overrides, linearized revocation, and partition indistinguishability, verified across eight reproducible controls (5,231 partial orders, 4,140 set partitions, 3,500 independent estates, 28 synthetic scaling scenarios, Git merge/restore controls, released-binary local controls, and archived Omnigent observations).

## Reproduce the Omnigent observations

[Download the signed release’s archive and checksum](https://github.com/DecapodLabs/research/releases/tag/dl-res-002-omnigent-v0.199.0) to run the replay without cloning this repository. The release tag binds the SHA-256 of the compressed packet, `dae5edf75d768953704efdbff6499bfd2666e4c74e29a8d06ca222ddfca807e8`.

Start with the [versioned DL-RES-002 packet](https://github.com/DecapodLabs/research/blob/58cee336d65b66c55dccf2539a4fc6166d035efb/studies/DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/README.md) or the [copy in this checkout](studies/DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/README.md). The packet contains all seven files referenced by the original qualification, with a record of what changed for publication.

Read the [Decapod v0.199 report](https://github.com/DecapodLabs/decapod/blob/25359ac60abc098d44448b404342f704c0a1f45f/docs/conformance/observed-omnigent-host-qualification-v0.199.md) and [Memoria #212 report](https://github.com/DecapodLabs/memoria/blob/3d395119a70fbc6f83109d0556bbc32a04fdd3c3/docs/benchmarks/issue-212-omnigent-qualification.md) alongside the [clean-clone walkthrough](https://github.com/DecapodLabs/decapod/blob/25359ac60abc098d44448b404342f704c0a1f45f/docs/book/src/workflows/clean-clone-continuity.md). These annotated editions point back to the packet. The [study index](studies/DL-RES-002-authority-is-not-intelligence/REPRODUCIBILITY_MANIFEST.json) records their checksums separately from the eight documents captured during the original study.

Run `python3 scripts/verify_reproduction.py` from the repository root for offline integrity checks and the disposable replay. Add `--download` to verify the immutable public bytes without credentials, including the twenty original files indexed in DL-RES-001. The research corpus preserves the original PDFs and study outcomes. Private logs remain unavailable for public replay. Two archived Memoria MCP receipts report partial results, including a failed ambiguous revision check. Their individual results take precedence over aggregate descriptions.

## Methodological Standard

Decapod Labs publishes engineering science under five non-negotiable rules:

1. **Formal Precision:** Definitions, state transitions, invariants, and propositions are stated explicitly and separated from empirical observations and design aspirations.
2. **Adversarial Counterexamples:** Every major proposition declares its exact boundary of validity and constructed counterexamples demonstrating where it fails when assumptions are relaxed.
3. **Artifact-Bound Claims:** Every empirical metric links directly to pinned repository commits, machine-readable manifests, and SHA-256 digests. Missing raw logs or unexecuted benchmarks are marked `unavailable` or `planned_not_executed`, never interpolated.
4. **Preservation of History:** Superseded manuscripts and historical evidence are archived verbatim with immutable SHA-256 manifests; historical URLs and release identifiers are never silently erased.
5. **Honest Publication Status:** Preprints are never represented as peer-reviewed acceptances. No placeholder DOIs or unverified alphaXiv URLs are permitted.

---

## Canonical Study Registry

Authoritative machine-readable metadata lives in [`registry/publications.json`](registry/publications.json) validated against [`registry/schema.json`](registry/schema.json).

| Study ID | Kind | Title | Status | Peer-Reviewed |
|---|---|---|---|---|
| `DL-RES-001` | Foundational Position Paper | *Accountable Agentic Engineering: Architectural Foundations of Cognitive Coherence in Autonomous Systems* | `ready_for_author_review` | No (Preprint candidate) |
| `DL-RES-002` | Architectural Theory & Empirical Proof | *Authority Is Not Intelligence: Architectural Independence in Autonomous Computational Systems* | `ready_for_author_review` | No (Preprint candidate) |
| `DL-RES-003` | Portfolio Formalization | *Epistemic Custody, Temporal Knowledge, and Collective Cognitive Coherence* | `portfolio_formalized` | No |
| `DL-RES-004` | Portfolio Formalization | *Spatial Intent, Externally Mediated Metacognition, and Autonomous Engineering Judgment* | `portfolio_formalized` | No |
| `DL-RES-005` | Portfolio Formalization | *Compositional Correctness and Evidence-Bound Software Delivery* | `portfolio_formalized` | No |
| `DL-RES-006` | Protocol / Planned Study | *Independent Authority, Scoped Custody, and Cross-Host Conformance (incl. OpenComputer Follow-On)* | `planned_not_executed` | No |
| `DL-RES-007` | Formal Study | [*Context-Preserving Composition in Replicated Knowledge Graphs: Epistemic Integrity Beyond Convergence*](studies/DL-RES-007-context-preserving-composition/) | `draft` | No |
| `DL-RES-008` | Formal study and executable controls | [*Governance Is All You Need*](studies/DL-RES-008-governance-is-all-you-need/) | `ready_for_author_review` | No (Preprint candidate) |

---

## Autonomous Templated Publication Engine

This repository is structured as a zero-dependency templated publication engine so new studies can be scaffolded, verified, compiled, and prepared for author sign-off and alphaXiv distribution deterministically:

```bash
# 1. Scaffold a new study package from templates/study-template/
python3 scripts/new_study.py \
  --id DL-RES-009 \
  --slug my-study-slug \
  --kind empirical_study \
  --title "Your Formal Study Title"

# 2. Compile LaTeX manuscript via Tectonic and seal SHA-256 MANIFEST.json
python3 scripts/build_study.py studies/DL-RES-009-my-study-slug --compile

# 3. Validate the entire corpus and optionally export decapodlabs.ai site registry JSON
python3 scripts/validate_corpus.py
python3 scripts/export_site_registry.py --out publications.json
python3 -m unittest discover -s scripts -p 'test_*.py'
```

### Repository Structure

- `registry/publications.json`: Canonical machine-readable publication registry consumed by `decapodlabs.ai/research/`.
- `registry/schema.json`: Strict Draft 2020-12 JSON Schema for publication entries and status transitions.
- `studies/<study-id>-<slug>/`: Self-contained study package (`MANIFEST.json`, LaTeX source, compiled PDF, `references.bib`, `ABSTRACT.md`, `REPRODUCIBILITY_MANIFEST.json`, `CITATION.cff`, `AUTHOR_REVIEW_PACKAGE.md`, and archival lineage where applicable).
- `templates/study-template/`: Canonical Eulerian LaTeX + metadata template for autonomous study creation.
- `scripts/new_study.py`: Deterministic study scaffolder.
- `scripts/build_study.py`: Deterministic LaTeX compiler (`tectonic`) and SHA-256 `MANIFEST.json` sealer.
- `scripts/export_site_registry.py`: Website projection exporter for `decapodlabs.ai/research/publications.json`.
- `scripts/validate_corpus.py` & `scripts/test_corpus.py`: Fail-closed verification suite enforcing SHA-256 integrity, PDF validity, zero fabricated DOIs/alphaXiv URLs, and selective disclosure hygiene.

## License

Unless otherwise noted in a study's `MANIFEST.json` or `CITATION.cff`, corpus tooling and text are licensed under the MIT License (`LICENSE`), and authors retain copyright over their manuscripts under standard preprint licensing.

### Repeat manuscript builds

Run `python3 -B scripts/check_builds.py` with Tectonic 0.17.0. The first run
requires network access for TeX resources. CI renders the template and rebuilds
DL-RES-001 and DL-RES-002 twice in separate temporary trees. It rejects unresolved
references and compares PDF bytes using the same compiler and TeX resources.
The default `SOURCE_DATE_EPOCH=1798675200` fixes the PDF creation time. A caller
can override it. Historical deposits remain unchanged and their checksums are
verified separately. Registry and seal timestamps record actual update times.

For an intentional revision of a registered paper, run
`python3 scripts/build_study.py studies/<study-directory> --compile --update-registry`.
Omit `--compile` to seal an existing PDF. The command stages the study inventories,
page count and digest, validates the corpus, then replaces the registry atomically.
Review the diff before publishing. Active study metadata uses
`ahr@decapodlabs.ai`. Archived sources retain their original attribution.

### Portable reference builds

From a clean clone, run either command at the repository root with a running
Linux container engine that supports `linux/amd64`. Apple Silicon needs x86-64
emulation. The host also needs Bash, Git, curl, tar and shasum.

```bash
bash scripts/rebuild_reference.sh
# Or use Podman
CONTAINER_ENGINE=podman bash scripts/rebuild_reference.sh
```

The script exports only committed inputs from `HEAD`, checks the compiler archive
and builds a temporary working copy inside the container. It prints three PDF
hashes and fails on either inconsistent builds or a difference from the
[reference measurements](https://github.com/DecapodLabs/research/issues/8#issuecomment-8272509023).
No host checkout or credentials are mounted. The container engine may cache
image layers. Package mirrors and TeX resources require network access.

The reference uses an Ubuntu 24.04 image pinned by digest, Linux x86-64
Tectonic 0.17.0 and a fixed epoch. OS packages and TeX resources are fetched
at build time. The output check detects drift in those dependencies.
Native macOS builds of DL-RES-001 produced different PDF bytes even under UTC.
Use the container for comparison to the Linux reference. The native two-build
check above remains useful for local edits. After an intentional manuscript
revision, independently rebuild on two fresh runners and review any change
to `REFERENCE` in `scripts/check_builds.py` alongside the source diff.
