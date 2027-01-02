# Reproduction Guide (DL-RES-007 v0.5)

This directory strictly separates two evidence tiers:

1. **Bounded synthetic Python reference models (v0.1-v0.4):** Standard-library scripts that verify the formal specifications independently of any production database. These are NOT production Memoria results.
2. **Native Memoria baseline, qualification, and release benchmarks (v0.5):** Compiled Rust artifacts executed against pinned commits of `https://github.com/DecapodLabs/memoria`, real Git repositories, compiled `memoria` CLI binaries, and native stdio MCP sessions.

---

## Tier 1: Synthetic Python Reference Models (v0.1-v0.4)

Run in the study directory using Python 3.10+ (standard library only):

```sh
python3 reproduction/model.py | diff -u reproduction/results.json -
python3 reproduction/qualification.py | diff -u reproduction/qualification-results.json -
python3 reproduction/frontier.py | diff -u reproduction/frontier-results.json -
python3 reproduction/proof-portfolio.py | diff -u reproduction/proof-portfolio-results.json -
python3 reproduction/write-trace.py | diff -u reproduction/write-trace-results.json -
```

Notes on synthetic reference scripts:
- `model.py` (v0.1): two contexts, 9 nonempty scope mask pairs, 120 delivery permutations, 600 prefixes, 6 equivocation orders, 1 transitive-scope fixture.
- `qualification.py` (v0.2): seed 7007, 225 scope pairs, 3,375 triples, 24 transaction schedules, 96 oracle prefixes, 2,048 seeded schedules, and a synthetic 3-writer local Git prototype (note `git_version` varies by host; compare invariant counts and logical digests).
- `frontier.py` (v0.3): seed 70073, 3,936 independently checked prefixes, 6 negative structural fixtures, 1 envelope-cycle fixture, and operation/slot counts (not wall-clock timings or serialized bytes).
- `proof-portfolio.py` and `write-trace.py` (v0.4): 19,440 synthetic two-role portfolio states, 64 positive/contrary three-world mask pairs, 20 valid interleavings, 10 same-terminal-state mutation kills, and 1 stale conditional control.

---

## Tier 2: Native Memoria Baseline, Qualification, and Benchmarks (v0.5)

### Frozen Unmodified Baseline (`#340`)

Recorded in `reproduction/native-baseline-results.json`:
- Repository: `https://github.com/DecapodLabs/memoria`
- Commit: `f74255f854c82d2aaf50688d4da945f6b75daab4` (`v0.6.1`)
- Release binary SHA-256 (`macos-aarch64`, `rustc 1.100.1`): `36cdfbfbff2475efbaf9b550e6312ef45c01209cecec7e31bb1445b1cc21515c`

```sh
git clone https://github.com/DecapodLabs/memoria.git
cd memoria
git checkout f74255f854c82d2aaf50688d4da945f6b75daab4
cargo build --release --locked --bin memoria
shasum -a 256 target/release/memoria
```

### Validated Native Candidate (`#339`, `#341-#351`, `#354`, `#355`)

Recorded in `reproduction/native-qualification-results.json` and `reproduction/native-benchmark-results.json`:
- Repository: `https://github.com/DecapodLabs/memoria`
- Accepted base commit: `435176d30847ce8cb2a813a3d87c435e464ad626` (`v0.6.2`)
- Validated candidate commit: `e42549f51475571ae35ffbf94e8a5e080ff9f557` (branch `agent/agy-mem339/code_01mb9r8tnw3nwpzg-dl-res-007-program`)
- Release binary SHA-256 (`macos-aarch64`, `rustc 1.100.1`): `a3787a7abe95edf3b455a920424ffd280eab83d0e66e33c04e04196b75d00a5a`
- Container-isolated governance validation: Decapod `0.208.0`, `decapod validate` (`scope: publication_readiness`, `status: ok`, all four required proof commands passed)

```sh
git fetch origin agent/agy-mem339/code_01mb9r8tnw3nwpzg-dl-res-007-program
git checkout e42549f51475571ae35ffbf94e8a5e080ff9f557
cargo build --release --locked --bin memoria
shasum -a 256 target/release/memoria

# Embedded project Git store isolation (#354):
cargo test --locked -p memoria-core --test embedded_git_store_354

# Native qualification suite (combinatorial, atomic/lifecycle, #348/#316/#311, prefix-trace oracle, CLI/Embedded/MCP handoff):
cargo test --locked --test dl_res_007_qualification

# Opt-in release-mode exhaustive 19,440-state dual-evaluator & Git/chain/factorization benchmark exporter (#346):
cargo test --release --locked --test dl_res_007_qualification \
  dl_res_007_export_native_qualification_and_benchmarks_346 -- --ignored --exact --nocapture
```

Notes on native evidence boundaries:
- On macOS, set `MEMORIA_GIT_BIN` to a direct Git binary (bypassing the Apple `xcrun` shim) to reproduce the direct-Git cohort timings; hardware, OS, Git version, and load affect wall-clock numbers, while exact invariant counts, mismatch counts (`0`), mutation kills (`10/10`), and serialized byte counts are deterministic.
- External prior-art engines (`SU-Set`, `Quit Store`, annotated RDF stores) are NOT executed in this bundle; comparisons in the manuscript remain theoretical.
