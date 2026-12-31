# Accountable Agentic Execution, July 2026

This directory contains the [archived PDF](Accountable_Agentic_Execution.pdf) and the unchanged [original inventory](ARCHIVE_MANIFEST.json). The twenty paths in that inventory belong to the source repository. To fetch a file, resolve its `original_path` at [the recorded source commit](https://github.com/DecapodLabs/accountable-agentic-execution/tree/d0ea9e060245ff4752ec494f46e1a06a7c1e90df). The `archived_path` fields refer to the original archive layout. All twenty original files matched both byte length and SHA-256 on anonymous retrieval during the DL-RES-002 repair.

The superseding study is *Accountable Agentic Engineering*. See [the current source](../../Accountable_Agentic_Engineering.tex) and [the current PDF](../../Accountable_Agentic_Engineering.pdf). The [previous archive note](https://github.com/DecapodLabs/research/blob/b7473caa8deb4d53bf3d68df423a2e547c4e4619/studies/DL-RES-001-accountable-agentic-engineering/archive/v1/README.md) records the historical URLs.

## Which file to verify

The [deposited PDF](https://raw.githubusercontent.com/DecapodLabs/research/b7473caa8deb4d53bf3d68df423a2e547c4e4619/studies/DL-RES-001-accountable-agentic-engineering/archive/v1/Accountable_Agentic_Execution.pdf) is the original edition, 222,301 bytes with SHA-256 `d7ef845109e2093b113f0a6ba77b544ff7f12c1cc32e452d8091a40ce354c68d`. It predates the privacy edits to the source. Four repository citations embedded in that historical PDF returned HTTP 404 without credentials on 2026-12-31. This establishes an access limitation only. Their names are omitted here. The original inventory’s historical `tree/main/archive` URL also returned 404. Resolve the files at the source commit above.

The [separate Pages edition](https://decapodlabs.ai/accountable-agentic-execution/Accountable_Agentic_Execution.pdf) was 222,246 bytes with SHA-256 `283d347bccd5dbcfbb10207879cf40b5b84c28531fc98ba5aed016d080e97355` on that date. Both have 26 pages. The Pages build reflects the [source edit](https://github.com/DecapodLabs/accountable-agentic-execution/commit/c50aac8742e0e7ef63e6293b970f9a770f6d512a) removing three private repository identifiers. The review found a fourth unavailable citation in that build. The legacy address serves a rebuilt document and can change. Use the deposited file to verify the archive.

## Reproduce the synthetic checks

From a new disposable checkout of [the recorded source](https://github.com/DecapodLabs/accountable-agentic-execution/tree/d0ea9e060245ff4752ec494f46e1a06a7c1e90df), run the following at its root.

```sh
make check
python3 -B artifact/scripts/evaluate_native_integration.py --input artifact/fixtures/native-integration --data-kind synthetic_fixture
```

These checks exercise the source repository's synthetic evidence. The superseding manuscript lives in the research repository. Its build command is recorded in the [study index](../../REPRODUCIBILITY_MANIFEST.json).
