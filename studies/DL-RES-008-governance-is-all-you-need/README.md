# Governance Is All You Need

**Alex H. Raber · Decapod Labs · 1 January 2027 · DL-RES-008 · Revised edition 2**

[Read the paper](Governance_Is_All_You_Need.pdf) · [LaTeX source](Governance_Is_All_You_Need.tex) · [Bibliography](references.bib) · [Citation](CITATION.cff) · [Reproduction manifest](REPRODUCIBILITY_MANIFEST.json)

Two releases are blocked. One lacks a review, the other a test. A reviewer approves both. Only the first should proceed. A handoff that preserved the word *blocked* was accurate and still lost information the repository needed.

This edition presents [Decapod](https://github.com/DecapodLabs/decapod), the existing repository-native, agent-agnostic governance kernel, and identifies the information its decision interface must preserve when executors change. It adds a conditional composition theorem for independent repository monitors and a fresh finite-model replay, while retaining the original experiments. See the [implementation and evidence map](IMPLEMENTATION.md) and [original deposited v1](archive/v1/Governance_Is_All_You_Need.pdf).

## Results and their limits

| Question | Result | What was tested |
| --- | --- | --- |
| How much progress state is necessary? | One state per downward-closed set of checks. All 5,231 enumerated orders agree. | Required receipts with fixed scope, no expiry and no queue for early attempts. |
| Do independent repository monitors compose? | 3,500 estates; 282,485 reachable and minimal states, 2,249,576 receipt transitions; zero mismatches. | Tagged inputs affect one repository, vector verdict, no coupled effects or shared obligations. |
| How much can one bit preserve safely? | A prior verdict is optimal under uniform weighting. It retains 15 of 27 eligible pairs for three independent checks. | All old and future evidence sets, allowing overlap. No claim about deployment frequencies. |
| Do passing branches compose? | Two branches each passed 4,950 cases. Both clean merges failed the same 1,230. | A constructed two-file Git experiment, with the invoice invariant checked externally. |
| Can a commit stand for the work in progress? | Two of four states reproduced from a commit. All four reproduced with the tracked patch included. | Four controlled snapshots. The patch omits untracked inputs and runtime state. |
| What survived the earlier Omnigent trials? | Both worktrees passed the behavior check. One had 12 dirty paths. Neither had proven readiness. | Secondary analysis of the [public DL-RES-002 packet](../DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/), with no new model run. |

## Reproduce

Run from this directory in the full repository with Python 3.10+ and Git 2.38+ on Linux. The five commands read the archived outputs and fail on a mismatch. They require no model, credential or network access. The Git experiment creates disposable repositories.

```sh
python3 -I -B reproduction/monitor.py --check
python3 -I -B reproduction/compression.py --check
python3 -I -B reproduction/git_trial.py --check
python3 -I -B reproduction/observations.py --check
python3 -I -B reproduction/estate.py --check
```

The [state enumeration](reproduction/monitor.md) and [Git control](reproduction/git_trial.md) include construction details. The [compression search](reproduction/compression.py) compares all codebooks through four checks and independently enumerates partitions through three. The [extraction](reproduction/observations.py) verifies the pinned public inputs before selecting the historical rows. It cannot reproduce missing chat transcripts or original checkouts.

To rebuild the PDF in a temporary output directory with Tectonic 0.17.0, run the following commands from this directory. An empty TeX cache requires network access. Identical bytes also depend on platform and resources. The PDF digest describes the deposited file.

```sh
out=$(mktemp -d)
SOURCE_DATE_EPOCH=1798804800 tectonic --outdir "$out" Governance_Is_All_You_Need.tex
cmp Governance_Is_All_You_Need.pdf "$out/Governance_Is_All_You_Need.pdf"
```

The [inventory](MANIFEST.json) gives the file sizes and checksums. From the repository root, run `python3 -B scripts/validate_corpus.py` and `python3 -B scripts/verify_reproduction.py` to check the corpus and historical packet.

This is a public preprint candidate for author review. It has no peer-review decision or external submission receipt.
