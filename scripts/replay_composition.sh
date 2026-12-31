#!/usr/bin/env bash
# Reproduce the historical pre-commit shape in a new disposable checkout.
set -euo pipefail
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
base=31895f41cd11ef535c79ed912efe30031001f656
candidate=d569e11e103bb87dcc293cd98c282b904e23571a
git init -q "$root/source"
cd "$root/source"
git -c credential.helper= fetch --no-tags --depth=2 https://github.com/DecapodLabs/decapod.git "$candidate"
test "$(git rev-parse FETCH_HEAD)" = "$candidate"
test "$(git rev-parse FETCH_HEAD^)" = "$base"
git checkout -q --detach "$base"
git restore --source="$candidate" --staged --worktree -- .
test "$(git write-tree)" = "$(git rev-parse "$candidate^{tree}")"
git diff --exit-code
echo "bbe3e45908a47e188d8906f296499f83c8346015703e4bd133543b8e5bf2bd26  tests/verification_qualification_2703/contracts.v1.json" | shasum -a 256 -c -
echo "Verified base $base and staged tree from $candidate"
cargo fetch --locked
export CARGO_NET_OFFLINE=true
cargo test --locked --test observability_projections
python3 tests/verification_qualification_2703/replay_holdout.py
python3 - <<'PY'
import json
from pathlib import Path
report = json.loads(Path("docs/conformance/empirical-assurance-2704-replay.json").read_bytes())
summary = report["replay_summary"]
print(summary)
if summary["holdout_cases_matched"] != 8 or not summary["all_expectations_matched"]:
    raise SystemExit("Frozen holdout expectations changed")
PY
