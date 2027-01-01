# Governance Is All You Need

**Alex H. Raber · Decapod Labs · January 1, 2027 · DL-RES-008**

[Read the paper](Governance_Is_All_You_Need.pdf) · [LaTeX source](Governance_Is_All_You_Need.tex) · [Bibliography](references.bib) · [Citation](CITATION.cff) · [Implementation map](IMPLEMENTATION.md) · [Reproduction manifest](REPRODUCIBILITY_MANIFEST.json)

Two releases are blocked. One lacks a review, the other a test. A reviewer approves both. Only the first may proceed. A handoff that preserved only the word *blocked* was accurate and still lost the distinction on which the next decision depends.

This paper presents [Decapod](https://github.com/DecapodLabs/decapod/tree/37922d9efc41cd1f3603e3dbf98f592536296122) (`v0.208.0`, Rust, MIT) and [Memoria](https://github.com/DecapodLabs/memoria/tree/e6bc90fbadafcacafa54599a332eaf07889bb4f3) (`v0.6.0`, Rust, MIT) as an existing repository-native, agent-agnostic governance architecture. It develops formal foundations for observable substitution, prerequisite order-ideal progress, weighted conservative compression, coupled repository estates, dependency-sensitive evidence reuse, joint-scope applicability, multi-layer policy overrides, linearized epoch revocation, and partition indistinguishability, paired with eight reproducible controls.

## Results and their limits

| Question | Result | Evidence and boundary |
| --- | --- | --- |
| How much exact progress state is required? | One state per order ideal `|J(P)|`; 5,231 partial orders (101,658 states, 604,252 transitions) and all 21 width extrema match. | Fixed scope, no expiry, no queuing of premature receipts ([monitor.json](reproduction/monitor.json)). |
| How much can conservative summaries preserve? | Uniform 1-bit optimum is the prior verdict (15/27 at `n=3`, 8,191/531,441 at `n=12`); under skewed weights, verdict-only is suboptimal (15 vs 24/57 and 15 vs 38/51). | Exhaustive codebooks through `n=4` ([compression.json](reproduction/compression.json)) and Bell(8)=4,140 partition oracle ([formal_extensions.json](reproduction/formal_extensions.json)). |
| Do repository estates compose? | 3,500 independent estates match exact products (282,485 states, 2,249,576 transitions); coupled estates break naive local minimization (4 naive vs 6 exact; 3-repo hyperedge 8 vs 27). | Tagged finite models ([estate.json](reproduction/estate.json), [formal_extensions.json](reproduction/formal_extensions.json)) and synthetic scaling model across 28 scenarios up to 1,024 repos ([scaling_model.json](reproduction/scaling_model.json)); no production latency claimed. |
| Do passing branches or pairwise-compatible receipts compose? | Two branches each pass 4,950 invoice splits; both clean Git merges fail 1,230. At `m=4` contexts, 132/3,375 pairwise-compatible triples have empty joint scope; omitting one dependency edge causes 16/320 false reuses. | Offline Git control ([git_trial.json](reproduction/git_trial.json)) and exhaustive finite oracles ([formal_extensions.json](reproduction/formal_extensions.json)). |
| Can a commit stand for dirty work in progress? | Commit-only restores 2/4 effective trees (1 stale pass, 1 stale fail); commit + tracked patch restores 4/4. | Four controlled snapshots; untracked files and external effects remain separate ([git_trial.json](reproduction/git_trial.json)). |
| What do real Decapod v0.208.0 and Memoria v0.6.0 enforce locally? | Ed25519 org overlays (4 repos), CLI vs JSON-RPC recovery, `AGENT_IDENTITY_FORGED`, `TASK_LEASE_HELD`, generation 1 to 2 handoff fencing (`LEASE_FENCING_MISMATCH`), `host_mediated` witnesses vs bypass detection, and Memoria recall granting zero readiness. | Executed locally on released binaries (`new_live_model_trials=0`); live LLM runs, remote forge push, OCI container run, and multi-host estates remain `not_run` ([decapod_lifecycle.json](reproduction/decapod_lifecycle.json)). |
| What survived the archived Omnigent v0.199.0 trials? | B2 (0 dirty paths, `6d117f63`) and B3 (12 dirty paths, `1aa22111`) both passed behavior checks yet remained `not_proven`; Memoria 0.1.1 read/correction passed while OpenCode timed out at 140 s. | Secondary extraction of pinned [DL-RES-002 packet](../DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/) ([observations.json](reproduction/observations.json)); no new model runs. |

## Reproduce

Run from this directory in the full repository with Python 3.10+ and Git 2.38+. All eight offline checks require no model API, credentials, or network access. Pass `--live` to `decapod_lifecycle.py` when released `decapod` v0.208.0 and `memoria` v0.6.0 binaries are installed.

```sh
python3 -I -B reproduction/monitor.py --check
python3 -I -B reproduction/compression.py --check
python3 -I -B reproduction/git_trial.py --check
python3 -I -B reproduction/observations.py --check
python3 -I -B reproduction/estate.py --check
python3 -I -B reproduction/formal_extensions.py --check
python3 -I -B reproduction/scaling_model.py --check
python3 -I -B reproduction/decapod_lifecycle.py --check
```

To rebuild the 18-page PDF deterministically with Tectonic 0.17.0:

```sh
out=$(mktemp -d)
SOURCE_DATE_EPOCH=1798804800 tectonic --outdir "$out" Governance_Is_All_You_Need.tex
cmp Governance_Is_All_You_Need.pdf "$out/Governance_Is_All_You_Need.pdf"
```

The [inventory](MANIFEST.json) records exact byte counts and SHA-256 digests for every study file. From the repository root, run `python3 -B scripts/validate_corpus.py`, `python3 -B scripts/verify_reproduction.py`, and `python3 -m unittest discover -s scripts -p 'test_*.py' -v`.

This is a first public preprint candidate for author review. It has no peer-review decision or external submission receipt.
