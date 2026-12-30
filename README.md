# Decapod Labs Research

Canonical public research corpus, formal manuscripts, empirical qualification studies, reproducibility manifests, and publication registry of **Decapod Labs**.

- **Website Research Index:** [decapodlabs.ai/research/](https://decapodlabs.ai/research/)
- **Research Contact:** `ahr@decapodlabs.ai`
- **Distribution Target:** [alphaXiv](https://www.alphaxiv.org/) (verified direct preprints only; screening is not peer review)
- **Research Harness Tooling:** Upstream [alphaXiv/OpenResearch](https://github.com/alphaXiv/OpenResearch) (`orx`, a local-first agent execution harness) is kept deliberately separate from this institutional publication corpus.

---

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

---

## Autonomous Templated Publication Engine

This repository is structured as a zero-dependency templated publication engine so new studies can be scaffolded, verified, compiled, and prepared for author sign-off and alphaXiv distribution deterministically:

```bash
# 1. Scaffold a new study package from templates/study-template/
python3 scripts/new_study.py \
  --id DL-RES-007 \
  --slug my-study-slug \
  --kind empirical_study \
  --title "Your Formal Study Title"

# 2. Compile LaTeX manuscript via Tectonic and seal SHA-256 MANIFEST.json
python3 scripts/build_study.py studies/DL-RES-007-my-study-slug --compile

# 3. Validate the entire corpus and optionally export decapodlabs.ai site registry JSON
python3 scripts/validate_corpus.py
python3 scripts/export_site_registry.py --out /tmp/publications.json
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
