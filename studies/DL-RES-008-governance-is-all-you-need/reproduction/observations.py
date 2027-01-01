"""Extract Table 4 and the separate memory observations from the public corpus."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2] / "DL-RES-002-authority-is-not-intelligence/reproduction/omnigent-v0.199.0/runs"
PINS = {
    "decapod/matched_results.json": "bc6abba7d235b665ce0027731effb9ec4a368fa46a597f7787a03a76719573e7",
    "decapod/omnigent_opencode2032_free_result.json": "51bee16d7e7a4f3af8e90ce97e252ad2a47ed574e0f12cdb8865115b871ea56d",
    "memoria/cross_harness_complete.json": "4a8580efc5b16d01ee81fb8066117ce59ff41b86cd1dec70092274c4c8028417",
}


def read(name):
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Source digest mismatch for " + name)
    return json.loads(raw)


def profile(trial):
    oracle = trial["oracle"]
    worktree, = oracle["worktrees"]
    return dict(status=trial.get("omnigent_status", trial.get("status")),
                elapsed_seconds=trial["elapsed_s"], root_unchanged=oracle["root_main_untouched"],
                root_pass=oracle["root_behavior"]["hidden_oracle_pass"],
                base=trial["base_sha"], head=worktree["head_sha"],
                changed_head=trial["base_sha"] != worktree["head_sha"],
                dirty_paths=len(worktree["dirty_files"]),
                worktree_pass=worktree["behavior"]["hidden_oracle_pass"],
                readiness=worktree["observe_readiness"], blockers=worktree["observe_blockers"])


def extract():
    a,b,c = PINS
    mem = read(c)
    return dict(source="58cee336d65b66c55dccf2539a4fc6166d035efb", input_digests=PINS,
                B2=profile(read(a)["profile_B2_omnigent_codex_decapod_approve_for_me"]),
                B3=profile(read(b)["decapod_trial"]),
                separate_memory_trial=dict(
                    native_memory=mem["omnigent_builtin_memory_enabled"],
                    published=mem["writer1_omnigent_codex"]["published_pass"],
                    forward=mem["reader1_native_agy_outside_omnigent"]["exact_payload_pass"],
                    correction_advanced=mem["writer2_native_agy_correction"]["origin_main_advanced"],
                    reverse=mem["reader3_fresh_omnigent_codex_correction"]["score"]["exact_payload_pass"],
                    opencode_reader=mem["reader2_native_opencode_outside_omnigent"]))


if __name__ == "__main__":
    data = (json.dumps(extract(),indent=2,sort_keys=True)+"\n").encode()
    if sys.argv[1:] == ["--check"]:
        if HERE.with_suffix(".json").read_bytes() != data:
            raise SystemExit("Archived observation mismatch")
        print("Historical extraction matches the recorded bytes.")
    elif not sys.argv[1:]:
        sys.stdout.buffer.write(data)
    else:
        raise SystemExit("usage: python3 observations.py [--check]")
