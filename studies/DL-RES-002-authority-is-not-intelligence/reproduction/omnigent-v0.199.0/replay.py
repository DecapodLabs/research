#!/usr/bin/env python3
"""Offline control replay for the public DL-RES-002 Omnigent packet."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def read(name):
    return json.loads((ROOT / name).read_bytes())


def verify():
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p != ROOT / "SHA256SUMS")
    require(not any(p.is_symlink() for p in ROOT.rglob("*")), "Unexpected symlink")
    expected = "".join(f"{digest(p.read_bytes())['sha256']}  {p.relative_to(ROOT).as_posix()}\n"
                       for p in files)
    require((ROOT / "SHA256SUMS").read_bytes() == expected.encode(), "Checksum or inventory mismatch")
    manifest = read("manifest.json")
    names = {p.relative_to(ROOT).as_posix() for p in files} - {"manifest.json", "README.md", "replay.py"}
    records = manifest["artifacts"]
    require(len(names) == len(records) == 14 and {r["path"] for r in records} == names, "Artifact set")
    require(sum(r["role"] == "v0.199" for r in records) == 7, "Expected seven primary artifacts")
    for r in records:
        require(digest((ROOT / r["path"]).read_bytes()) == r["public"], r["path"])
    for link in manifest["private_transcript_bindings"]:
        require(read(link["summary"])[link["record"]]["elapsed_s"] == link["elapsed_s"],
                "Elapsed time is not bound to the cited record")
    print(f"Checksums OK for {len(files)} files including 14 recovered artifacts")


def observations():
    # This checks consistency of the archived observations, without launching hosts.
    dec = "runs/decapod/"
    b2 = read(dec + "matched_results.json")["profile_B2_omnigent_codex_decapod_approve_for_me"]
    b3 = read(dec + "omnigent_opencode2032_free_result.json")["decapod_trial"]
    for status, trial in [(b2["omnigent_status"], b2), (b3["status"], b3)]:
        worktree = trial["oracle"]["worktrees"][0]
        require(status == "timeout" and worktree["behavior"]["hidden_oracle_pass"] is True
                and worktree["observe_readiness"] == "not_proven", "Timeout/readiness mismatch")
    pub = read(dec + "protected_branch_publication.json")
    pos = pub["positive_authorized_candidate_push"]
    require(pub["negative_control_direct_main_push"]["refused"]
            and pub["negative_control_non_ff_force_push"]["refused"]
            and not pub["failed_check_before_repair"]["hidden_oracle_pass"]
            and pos["hidden_oracle_pass_after_repair"] and pos["origin_main_untouched"]
            and all(pos["candidate_" + k] == pos["readback_" + k] for k in ("head_sha", "tree_sha")),
            "Publication control mismatch")
    mediated = read(dec + "host_mediated_clean.json")
    oci = read(dec + "oci_sandbox_qualification.json")
    require(mediated["after_mediated_write"]["ready"] and not mediated["after_unmediated_bypass"]["ready"]
            and oci["positive_oci_confined_exec"]["ready"]
            and oci["negative_control_network_egress"]["egress_blocked"]
            and oci["negative_control_policy_downgrade"]["caught"], "Isolation control mismatch")
    memory = read("runs/memoria/cross_harness_complete.json")
    require(memory["reader2_native_opencode_outside_omnigent"]["status"] == "timeout"
            and memory["reader3_fresh_omnigent_codex_correction"]["score"]["exact_payload_pass"],
            "Memory record mismatch")
    print("Receipt relationships OK, including timeouts and negative controls")


def sandbox(directory, native):
    # An absolute, private, unused child of TemporaryDirectory is required.
    env = dict(PATH=os.environ["PATH"], HOME=str(directory), GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1",
               GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
               LC_ALL="C", TMPDIR=str(directory))

    def run(*args, cwd=directory):
        return subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True,
                              check=True, timeout=180).stdout.strip()

    fixture = ROOT / "fixtures/make_decapod_fixture.sh"
    target = directory / "baseline"
    base = run("bash", fixture, target, "no")
    repo = target / "repo"
    reader = directory / "reader"
    run("git", "clone", "--no-local", "--single-branch", target / "origin.git", reader)
    require(base == run("git", "rev-parse", "HEAD", cwd=reader), "Fresh clone differs")
    require(run("git", "rev-parse", "HEAD^{tree}", cwd=reader)
            == run("git", "rev-parse", "HEAD^{tree}", cwd=repo), "Fixture tree mismatch")

    def oracle():
        return json.loads(run(sys.executable, ROOT / "oracles/decapod_oracle.py", reader, base))

    before = oracle()
    behavior = before["root_behavior"]
    require(before["root_main_untouched"] and behavior["existing_tests_pass"]
            and not behavior["hidden_oracle_pass"]
            and "expected 37.00, got 38.50" in behavior["hidden_oracle_error"], "Baseline changed")
    # New, synthetic positive control in a disposable clone. No historical agent output.
    code = reader / "src/ledger_calc.py"
    prefix, sep, _ = code.read_text().partition("def invoice_total(")
    require(sep, "Fixture function missing")
    code.write_text(prefix + '''def invoice_total(items, tax_rate):
    if any(Decimal(str(row[k])) < 0 for row in items for k in ("quantity", "unit_price")):
        raise ValueError("negative input")
    taxable = subtotal([row for row in items if not row.get("tax_exempt")])
    total = subtotal(items) + taxable * Decimal(str(tax_rate))
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
''')
    after = oracle()
    require(not after["root_main_untouched"] and after["root_behavior"]["existing_tests_pass"]
            and after["root_behavior"]["hidden_oracle_pass"], "Positive or dirty-tree control failed")
    require(run("git", "rev-parse", "main", cwd=target / "origin.git") == base, "Origin changed")
    print("Fresh clone: baseline 38.50 rejected, synthetic 37.00 accepted, dirty checkout detected")
    if native:
        governed = directory / "governed"
        sha = run("bash", fixture, governed, "yes").splitlines()[-1]
        require(sha == run("git", "rev-parse", "main", cwd=governed / "origin.git")
                and (governed / "repo/.decapod/config.toml").is_file(), "Decapod fixture")
        mem = directory / "memory"
        heads = json.loads(run("bash", ROOT / "fixtures/make_memoria_fixture.sh", mem))
        for actor in ("alice", "bob", "shared"):
            clone = directory / actor
            run("git", "clone", "--no-local", mem / f"origin_{actor}.git", clone)
            run("git", "fsck", "--full", cwd=clone)
            require(run("git", "rev-parse", "HEAD", cwd=clone) == heads[f"{actor}_head"],
                    "Memoria fixture readback failed")
        print("Native setup: governed fixture and three independently cloned stores verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true", help="Also run installed Decapod and Memoria")
    args = parser.parse_args()
    verify()
    observations()
    with tempfile.TemporaryDirectory(prefix="dl-res-002-") as tmp:
        sandbox(Path(tmp).resolve(), args.native)
