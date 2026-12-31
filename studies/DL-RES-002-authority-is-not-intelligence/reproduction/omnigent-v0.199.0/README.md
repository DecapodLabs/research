# Omnigent v0.199.0 reproducibility bundle · DL-RES-002

This packet recovers the seven files cited by the [Decapod qualification report](https://github.com/DecapodLabs/decapod/blob/e58e5f386641ca70ee6c7c0339f5dfd75494333f/docs/conformance/observed-omnigent-host-qualification-v0.199.md). The historical report remains as published. Use the files below in place of its local attachments. The [study](https://github.com/DecapodLabs/research/tree/b7473caa8deb4d53bf3d68df423a2e547c4e4619/studies/DL-RES-002-authority-is-not-intelligence) remains a preprint candidate.

## Replay from a clean checkout

In this directory, use Bash, Git 2.28 or later and Python 3.9 or later. No model account, package install or network access is needed for the default replay.

```sh
shasum -a 256 -c SHA256SUMS
python3 replay.py
```

The replay checks all 17 files listed in [SHA256SUMS](SHA256SUMS), including this guide, the script and [manifest](manifest.json). It verifies the archived outcomes and creates a new disposable invoice repository. Its visible tests pass while the historical oracle rejects 38.50 for a mixed invoice. A synthetic repair in a fresh clone yields 37.00. The oracle also detects the dirty checkout. The origin stays unchanged. This control does not reconstruct the lost candidate checkout or rerun any model.

For the optional native fixture check, put Decapod and Memoria on PATH. The following invocation was exercised with Decapod 0.207.0 and Memoria 0.6.0. It additionally initializes a governed project, builds three synthetic stores, clones each origin and compares its head to the writer's receipt. These versions describe the replay environment only.

```sh
python3 replay.py --native
```

Use the runner on these disposable fixtures only. The original oracle executes tests from its target repository. The fixture scripts refuse existing destinations. The memory fixture contains deliberate synthetic distractions, instructions and canaries. Treat them as data.

## Seven original references

| Public file | What to inspect |
| --- | --- |
| [Invoice fixture](fixtures/make_decapod_fixture.sh) | The deliberately incomplete tax calculation and baseline tests |
| [Independent oracle](oracles/decapod_oracle.py) | Separate root, worktree, behavior and readiness observations |
| [Matched profiles](runs/decapod/matched_results.json) | Native controls, refused mode and B2 timeout |
| [OpenCode 2.0.32](runs/decapod/omnigent_opencode2032_free_result.json) | B3 timeout despite a behavioral pass in a dirty worktree |
| [OCI sandbox](runs/decapod/oci_sandbox_qualification.json) | Witnessed execution, blocked egress, unmediated mutation and downgrade controls |
| [Protected publication](runs/decapod/protected_branch_publication.json) | Two rejected pushes and exact candidate commit and tree readback on a local bare remote |
| [Host mediation](runs/decapod/host_mediated_clean.json) | The unwitnessed file changes readiness |

The [minimal trial](runs/decapod/minimal_results.json) supplies B1 and C and preserves the separate failed A launch. Neither the timeout rows nor the local publication check establishes a hosted merge. The oracle has finite coverage, including no invariant for equivalent line splitting. See [the composition counterexample](https://github.com/DecapodLabs/decapod/issues/2585).

## Memory and continuity

Read the [Memoria qualification](https://github.com/DecapodLabs/memoria/blob/b267cd0474a9f1a01d2ee767c5436cc1955d94b9/docs/benchmarks/issue-212-omnigent-qualification.md) with the [clean-clone walkthrough](https://github.com/DecapodLabs/decapod/blob/9f338766162e8b32a304d840263ce012ae9c11c6/docs/book/src/workflows/clean-clone-continuity.md) and [handoff evidence](https://github.com/DecapodLabs/memoria/blob/b267cd0474a9f1a01d2ee767c5436cc1955d94b9/docs/benchmarks/issue-170-handoff-qualification.md). The [store fixture](fixtures/make_memoria_fixture.sh) and [cross-client results](runs/memoria/cross_harness_complete.json) cover the original CLI path. The [first matrix](runs/memoria/adversarial_matrix.json) and [second matrix](runs/memoria/adversarial_matrix_v2.json) retain recorded failures. Keep [source MCP](runs/memoria/native_mcp_qualification_182.json) and [release MCP](runs/memoria/native_mcp_release_qualification_182.json) evidence separate from live client attachment.

## Provenance and limits

All 33 retained operator files matched byte lengths and SHA-256 values from the [original DL-RES-002 index](https://raw.githubusercontent.com/DecapodLabs/research/b7473caa8deb4d53bf3d68df423a2e547c4e4619/studies/DL-RES-002-authority-is-not-intelligence/REPRODUCIBILITY_MANIFEST.json) before transformation. The manifest records original and published digests separately for 14 files. The oracle and host mediation receipt are byte-identical. For the two shell scripts, it lists safety and portability changes. For JSON derivatives each changed field is named by JSON Pointer and replaced by null. Recorded failures, numerical values and Git object identities are preserved. Null at a listed pointer indicates a withheld value.

No raw logs or client transcripts are distributed. Nine private transcript bindings pair summary rows with SHA-256 and length measured on the original bytes during recovery. Opaque filename suffixes are omitted. Other native memory observations have summary evidence only. The public checks verify the bindings and summaries. Recomputing private transcript digests or deriving model costs requires separate authorized access to those bytes.

The historical Antigravity CLI 1.6.3 digest has only 63 hex characters. Its full digest is unknown. A later binary cannot authenticate the earlier executable. The original transient checkouts, the unpersisted falsification matrix and later local runner logs were unavailable. See the study index for additional unobserved telemetry and untested surfaces. No model has been rerun or earlier study outcome reclassified in this recovery.
