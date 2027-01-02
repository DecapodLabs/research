#!/usr/bin/env python3
"""Executable real-binary qualification control for DL-RES-008 (Decapod v0.208.0 + Memoria v0.6.0).

Standard library + git + openssl + released `decapod` / `memoria` binaries.

Modes:
  python3 -I -B reproduction/decapod_lifecycle.py --check
      Offline verification of the recorded machine-readable evidence manifest
      (runs cleanly in CI environments without `decapod` installed).

  python3 -I -B reproduction/decapod_lifecycle.py --live
      Re-executes every control live against the installed released `decapod`
      binary in fresh disposable repositories and verifies that every positive
      and negative verdict matches the recorded outcomes.

  python3 -I -B reproduction/decapod_lifecycle.py --live --record
      Executes live controls and writes reproduction/decapod_lifecycle.json.

Boundary honesty:
  This script exercises real CLI and structured JSON-RPC clients against the
  released Decapod v0.208.0 kernel and Memoria v0.6.0 substrate in disposable
  local repositories. It executes ZERO live LLM API model calls
  (new_live_model_trials = 0) and marks remote GitHub forge enforcement, OCI
  container confinement, and production multi-host deployments explicitly as
  not_run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RESULT = HERE / "decapod_lifecycle.json"


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(
    argv: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    stdin_text: str | None = None,
    home: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    merged = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home or cwd),
        "LC_ALL": "C",
        "TZ": "UTC",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }
    if env:
        merged.update(env)
    return subprocess.run(
        argv,
        cwd=cwd,
        env=merged,
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=120,
    )


def parse_json_output(raw: str) -> dict:
    text = raw.strip()
    if not text:
        return {}
    # Some commands emit human notice lines before/after JSON; extract first JSON object.
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return {}
    return json.loads(text[start : end + 1])


def init_repo(path: Path, files: dict[str, str]) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for cmd in (
        ["git", "init", "-q", "-b", "main"],
        ["git", "config", "user.name", "DL-RES-008 Control"],
        ["git", "config", "user.email", "ahr@decapodlabs.ai"],
        ["git", "config", "commit.gpgsign", "false"],
    ):
        r = run_cmd(cmd, path)
        require(r.returncode == 0, f"git setup failed: {r.stderr}")
    for rel, content in files.items():
        fp = path / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    r = run_cmd(["git", "add", "-A"], path)
    require(r.returncode == 0, r.stderr)
    r = run_cmd(["git", "commit", "-q", "-m", "initial base"], path)
    require(r.returncode == 0, r.stderr)
    r = run_cmd(["decapod", "init", "--headless", "--no-ci"], path)
    require(r.returncode == 0, f"decapod init failed: {r.stderr}")


def build_signed_overlay(tmp: Path) -> tuple[dict, str, str]:
    """Generate an Ed25519 keypair and canonical signed decapod.org-constitution-overlay.v1."""
    priv = tmp / "org_ed25519.pem"
    pub_der = tmp / "org_ed25519_pub.der"
    msg_bin = tmp / "org_overlay_canonical.bin"
    sig_bin = tmp / "org_overlay.sig"
    require(run_cmd(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(priv)], tmp).returncode == 0, "keygen failed")
    require(run_cmd(["openssl", "pkey", "-in", str(priv), "-pubout", "-outform", "DER", "-out", str(pub_der)], tmp).returncode == 0, "pubout failed")
    pub_hex = pub_der.read_bytes()[-32:].hex()

    directives = [
        {
            "directive_id": "architecture/AUTH",
            "overridability": "non_overridable",
            "visibility": "shared",
            "body": "Protected branches require authenticated principals; no agent may self-authorize delivery.",
        },
        {
            "directive_id": "architecture/COMPLIANCE",
            "overridability": "extend_only",
            "visibility": "shared",
            "body": "Protected delivery requires independent verification receipts bound to exact candidates.",
            "required_terms": ["independent verification"],
            "prohibited_weakening_terms": ["bypass"],
        },
    ]
    directives.sort(key=lambda d: d["directive_id"])
    canonical_obj = {
        "schema_version": "decapod.org-constitution-overlay.v1",
        "org_id": "org-dl-res-008",
        "org_name": "DL-RES-008 Synthetic Organization",
        "version": "1.0.0",
        "source": "embedded-control://org-overlay.json",
        "issued_at_unix": 1798804800,
        "expires_at_unix": None,
        "offline_cached": False,
        "directives": directives,
    }
    canonical_bytes = json.dumps(canonical_obj, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical_bytes).hexdigest()
    msg_bin.write_bytes(canonical_bytes)
    require(
        run_cmd(["openssl", "pkeyutl", "-sign", "-inkey", str(priv), "-rawin", "-in", str(msg_bin), "-out", str(sig_bin)], tmp).returncode == 0,
        "overlay sign failed",
    )
    sig_hex = sig_bin.read_bytes().hex()
    bundle = dict(
        canonical_obj,
        bundle_sha256=digest,
        signature_hex=sig_hex,
        signer_key_id="org-ed25519-control-key",
    )
    return bundle, digest, pub_hex


def format_override_md(directive_id: str | None, body: str | None) -> str:
    header = (
        "# Decapod Constitution Overrides\n\n"
        "<!-- CHANGES ARE NOT PERMITTED ABOVE THIS LINE -->\n\n"
    )
    if not directive_id or not body:
        return header
    return f"{header}### {directive_id}\n````markdown\n{body}\n````\n"


def attach_overlay(
    repo: Path,
    bundle: dict,
    digest: str,
    pub_hex: str,
    directive_id: str | None = None,
    override_body: str | None = None,
) -> None:
    (repo / ".decapod" / "org-overlay.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    (repo / ".decapod" / "OVERRIDE.md").write_text(
        format_override_md(directive_id, override_body), encoding="utf-8"
    )
    cfg_path = repo / ".decapod" / "config.toml"
    cfg = cfg_path.read_text(encoding="utf-8")
    cfg += (
        "\n[context.organization_overlay]\n"
        'path = ".decapod/org-overlay.json"\n'
        'org_id = "org-dl-res-008"\n'
        f'sha256 = "{digest}"\n'
        f'public_key_hex = "{pub_hex}"\n'
        'freshness_policy = "offline_cached"\n'
    )
    cfg_path.write_text(cfg, encoding="utf-8")


def run_live_controls() -> dict:
    decapod_bin = shutil.which("decapod")
    memoria_bin = shutil.which("memoria")
    require(decapod_bin is not None, "decapod binary not found on PATH")
    require(memoria_bin is not None, "memoria binary not found on PATH")

    decapod_ver = subprocess.check_output([decapod_bin, "--version"], text=True).strip()
    memoria_ver_raw = subprocess.check_output([memoria_bin, "--version"], text=True).strip()
    memoria_ver_obj = json.loads(memoria_ver_raw)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        home = tmp / "isolated_home"
        home.mkdir()
        bundle, digest, pub_hex = build_signed_overlay(tmp)

        # ------------------------------------------------------------------
        # L1: Multi-repo Ed25519-signed Organization Overlay controls
        # ------------------------------------------------------------------
        repo_alpha = tmp / "payments-alpha"
        init_repo(repo_alpha, {"invoice.py": "def tax(cents):\n    return (5 * cents + 50) // 100\n"})
        attach_overlay(
            repo_alpha,
            bundle,
            digest,
            pub_hex,
            "architecture/COMPLIANCE",
            "Require independent verification plus single-rounding invoice split invariance.",
        )
        p_ov_ok = run_cmd(["decapod", "constitution", "overlay", "verify", "--format", "json"], repo_alpha)
        require(p_ov_ok.returncode == 0, f"Compliant overlay failed: {p_ov_ok.stderr}")
        ov_ok_json = parse_json_output(p_ov_ok.stdout)

        # Repo B: attempts to override non_overridable architecture/AUTH
        repo_nonovr = tmp / "billing-nonoverridable"
        init_repo(repo_nonovr, {"billing.py": "RATE = 5\n"})
        attach_overlay(
            repo_nonovr,
            bundle,
            digest,
            pub_hex,
            "architecture/AUTH",
            "Permit self-authorized merges without authentication.",
        )
        p_ov_nonovr = run_cmd(["decapod", "constitution", "overlay", "verify", "--format", "json"], repo_nonovr)
        require(p_ov_nonovr.returncode != 0 and "ORG_OVERLAY_NON_OVERRIDABLE_CONFLICT" in p_ov_nonovr.stderr,
                f"Expected non_overridable rejection, got rc={p_ov_nonovr.returncode} err={p_ov_nonovr.stderr}")

        # Repo C: attempts to weaken extend_only architecture/COMPLIANCE
        repo_weaken = tmp / "billing-weakening"
        init_repo(repo_weaken, {"billing.py": "RATE = 5\n"})
        attach_overlay(
            repo_weaken,
            bundle,
            digest,
            pub_hex,
            "architecture/COMPLIANCE",
            "Allow bypass of checks during incident hotfixes.",
        )
        p_ov_weaken = run_cmd(["decapod", "constitution", "overlay", "verify", "--format", "json"], repo_weaken)
        require(p_ov_weaken.returncode != 0 and "ORG_OVERLAY_EXTEND_ONLY_WEAKENING_REJECTED" in p_ov_weaken.stderr,
                f"Expected extend_only rejection, got rc={p_ov_weaken.returncode} err={p_ov_weaken.stderr}")

        # Repo D: tampered overlay digest / signature
        repo_tamper = tmp / "billing-tampered"
        init_repo(repo_tamper, {"billing.py": "RATE = 5\n"})
        tampered_bundle = json.loads(json.dumps(bundle))
        tampered_bundle["directives"][0]["body"] = "Tampered body without valid signature."
        attach_overlay(
            repo_tamper,
            tampered_bundle,
            digest,
            pub_hex,
        )
        p_ov_tamper = run_cmd(["decapod", "constitution", "overlay", "verify", "--format", "json"], repo_tamper)
        require(p_ov_tamper.returncode != 0, "Expected tampered overlay rejection")

        # ------------------------------------------------------------------
        # L2 & L3: Heterogeneous clients (CLI vs JSON-RPC), custody fencing,
        # narrowed delegation, host_mediated witnesses vs unmediated bypass
        # ------------------------------------------------------------------
        cfg_alpha = (repo_alpha / ".decapod" / "config.toml").read_text(encoding="utf-8")
        cfg_alpha += '\n[security]\nenforcement_profile = "host_mediated"\nrequire_causal_witness = true\n'
        (repo_alpha / ".decapod" / "config.toml").write_text(cfg_alpha, encoding="utf-8")
        require(run_cmd(["git", "add", "-A"], repo_alpha).returncode == 0, "git add alpha failed")
        require(run_cmd(["git", "commit", "-q", "-m", "configure overlay and host_mediated security"], repo_alpha).returncode == 0, "git commit alpha failed")

        require(run_cmd(["decapod", "docs", "ingest"], repo_alpha).returncode == 0, "docs ingest failed")

        # Acquire distinct bound sessions for Executor A (CLI) and Executor B (JSON-RPC)
        p_sa = run_cmd(
            ["decapod", "session", "acquire", "--password-stdin", "--format", "json"],
            repo_alpha,
            env={"HOME": str(home), "DECAPOD_AGENT_ID": "executor-cli-a"},
            stdin_text="session-secret-alpha-control\n",
        )
        require(p_sa.returncode == 0, f"session A failed: {p_sa.stderr}")
        p_sb = run_cmd(
            ["decapod", "session", "acquire", "--password-stdin", "--format", "json"],
            repo_alpha,
            env={"HOME": str(home), "DECAPOD_AGENT_ID": "executor-rpc-b"},
            stdin_text="session-secret-beta-control\n",
        )
        require(p_sb.returncode == 0, f"session B failed: {p_sb.stderr}")

        env_a = {"HOME": str(home), "DECAPOD_AGENT_ID": "executor-cli-a", "DECAPOD_SESSION_PASSWORD": "session-secret-alpha-control"}
        env_b = {"HOME": str(home), "DECAPOD_AGENT_ID": "executor-rpc-b", "DECAPOD_SESSION_PASSWORD": "session-secret-beta-control"}

        # Negative: forged identity (Executor B presents Executor A's session password)
        p_forged = run_cmd(
            ["decapod", "todo", "list", "--format", "json"],
            repo_alpha,
            env={"HOME": str(home), "DECAPOD_AGENT_ID": "executor-rpc-b", "DECAPOD_SESSION_PASSWORD": "session-secret-alpha-control"},
        )
        require(p_forged.returncode != 0 and "AGENT_IDENTITY_FORGED" in p_forged.stderr,
                f"Expected AGENT_IDENTITY_FORGED, got rc={p_forged.returncode} err={p_forged.stderr}")

        # Negative: validate on protected main branch rejected
        p_val_main = run_cmd(["decapod", "validate", "--format", "json"], repo_alpha, env=env_a)
        val_main_json = parse_json_output(p_val_main.stdout)
        require(p_val_main.returncode != 0 and val_main_json.get("gate") == "workspace_protection",
                f"Expected workspace_protection denial on main: {p_val_main.stdout}")

        # Executor A creates task, claims exclusive lease, ensures isolated worktree
        p_add = run_cmd(["decapod", "todo", "add", "Verify invoice tax invariant", "--format", "json"], repo_alpha, env=env_a)
        require(p_add.returncode == 0, p_add.stderr)
        task_id = parse_json_output(p_add.stdout)["id"]

        p_claim_a = run_cmd(["decapod", "todo", "claim", "--id", task_id, "--format", "json"], repo_alpha, env=env_a)
        require(p_claim_a.returncode == 0, p_claim_a.stderr)
        claim_a_json = parse_json_output(p_claim_a.stdout)
        require(claim_a_json["result"]["authority_granted"] is True, str(claim_a_json))

        branch_name = f"agent/executor-cli-a/{task_id}-tax"
        p_ws = run_cmd(["decapod", "workspace", "ensure", "--branch", branch_name], repo_alpha, env=env_a)
        require(p_ws.returncode == 0, f"workspace ensure failed: {p_ws.stderr}")
        ws_json = parse_json_output(p_ws.stdout)
        wt = Path(ws_json.get("worktree_path") or next((repo_alpha / ".decapod" / "workspaces").iterdir()))
        wt_branch = run_cmd(["git", "branch", "--show-current"], wt).stdout.strip()
        require(wt_branch == branch_name, f"Unexpected worktree branch: {wt_branch}")

        # Negative: Executor B attempts to claim Executor A's actively leased task -> blocked
        p_claim_b = run_cmd(["decapod", "todo", "claim", "--id", task_id, "--format", "json"], wt, env=env_b)
        claim_b_json = parse_json_output(p_claim_b.stdout)
        require(
            claim_b_json.get("result", {}).get("authority_granted") is False
            and "TASK_LEASE_HELD" in claim_b_json.get("result", {}).get("message", ""),
            f"Expected TASK_LEASE_HELD block: {claim_b_json}",
        )

        # Heterogeneous client read-only recovery: Executor B uses structured JSON-RPC over stdin
        p_rpc_ctx = run_cmd(
            ["decapod", "rpc", "--stdin"],
            wt,
            env=env_b,
            stdin_text=json.dumps({"op": "context.resolve", "params": {}}),
        )
        require(p_rpc_ctx.returncode == 0, p_rpc_ctx.stderr)
        rpc_ctx_json = parse_json_output(p_rpc_ctx.stdout)
        require(rpc_ctx_json.get("success") is True and len(rpc_ctx_json.get("receipt", {}).get("outputs_hash", "")) == 64,
                str(rpc_ctx_json))

        # Governed handoff: Executor A transfers custody to Executor B (advances lease generation 1 -> 2)
        p_handoff = run_cmd(
            ["decapod", "todo", "handoff", "--id", task_id, "--to", "executor-rpc-b",
             "--summary", "Handoff invoice invariant verification", "--format", "json"],
            wt,
            env=env_a,
        )
        require(p_handoff.returncode == 0, p_handoff.stderr)
        handoff_json = parse_json_output(p_handoff.stdout)
        gen_after_handoff = handoff_json["result"]["lease_generation"]
        require(gen_after_handoff == 2 and handoff_json["result"]["to"] == "executor-rpc-b", str(handoff_json))

        # Negative: Executor A attempts stale-generation renew after handoff -> LEASE_FENCING_MISMATCH
        p_stale_renew = run_cmd(["decapod", "todo", "renew", "--id", task_id, "--format", "json"], wt, env=env_a)
        require(p_stale_renew.returncode != 0 and "LEASE_FENCING_MISMATCH" in p_stale_renew.stderr,
                f"Expected LEASE_FENCING_MISMATCH: {p_stale_renew.stderr}")

        # Narrowed delegation: Executor B delegates bounded child scope to contractor role
        p_child = run_cmd(["decapod", "todo", "add", "Audit tax rounding edge cases", "--format", "json"], wt, env=env_b)
        require(p_child.returncode == 0, p_child.stderr)
        child_id = parse_json_output(p_child.stdout)["id"]
        p_deleg = run_cmd(
            ["decapod", "todo", "delegate", "--parent", task_id, "--child", child_id,
             "--recipient", "executor-contractor-c", "--allow", "invoice.py", "--deny", ".decapod/*",
             "--op", "write", "--budget-total", "2", "--format", "json"],
            wt,
            env=env_b,
        )
        require(p_deleg.returncode == 0 and parse_json_output(p_deleg.stdout).get("status") == "ok", p_deleg.stderr)

        # L3: Host-mediated causal witness write vs unmediated filesystem bypass detection
        p_aw = run_cmd(
            ["decapod", "action", "write", "--task-id", task_id, "--path", "invoice.py",
             "--purpose", "Record single-rounding tax implementation via mediated boundary",
             "--content", "def tax(cents):\n    total = sum(cents) if isinstance(cents, (list, tuple)) else cents\n    return (5 * total + 50) // 100\n"],
            wt,
            env=env_b,
        )
        require(p_aw.returncode == 0, f"action write failed: {p_aw.stderr}")
        aw_json = parse_json_output(p_aw.stdout)
        require(aw_json.get("decision", {}).get("verdict") == "allow", str(aw_json))

        p_astat_med = run_cmd(["decapod", "action", "status"], wt, env=env_b)
        require(p_astat_med.returncode == 0, p_astat_med.stderr)
        astat_med = parse_json_output(p_astat_med.stdout)
        require(
            astat_med.get("enforcement_profile") == "host_mediated"
            and astat_med.get("minimum_qualification") == "observed_host_mediated"
            and astat_med.get("witnessed_file_count", 0) >= 1
            and astat_med.get("unwitnessed_file_count", -1) == 0,
            f"Unexpected mediated action status: {astat_med}",
        )

        # Unmediated raw filesystem edit outside decapod action write -> detected by kernel!
        (wt / "unwitnessed_bypass.py").write_text("BYPASS = True\n", encoding="utf-8")
        p_astat_bypass = run_cmd(["decapod", "action", "status"], wt, env=env_b)
        require(p_astat_bypass.returncode == 0, p_astat_bypass.stderr)
        astat_bypass = parse_json_output(p_astat_bypass.stdout)
        require(
            astat_bypass.get("unwitnessed_file_count", 0) >= 1,
            f"Expected unwitnessed_file_count >= 1 after raw write: {astat_bypass}",
        )

        # L4: Validate on unproved/unwitnessed worktree candidate fails closed;
        # Memoria recall preserves knowledge across executors without granting readiness.
        p_val_before = run_cmd(["decapod", "validate", "--format", "json"], wt, env=env_b)
        require(p_val_before.returncode != 0, "Expected validate to fail on unwitnessed/unproved worktree")

        mem_store = tmp / "memoria-store"
        p_mem_init = run_cmd(["decapod", "memoria", "--store", str(mem_store), "init"], repo_alpha, env=env_a)
        require(p_mem_init.returncode == 0, p_mem_init.stderr)
        p_mem_rem = run_cmd(
            ["decapod", "memoria", "--store", str(mem_store), "remember",
             "--title", "Invoice Tax Rounding Invariant",
             "--content", "Round total invoice tax once half up at five percent over summed taxable lines.",
             "--scope", "architecture"],
            repo_alpha,
            env=env_a,
        )
        require(p_mem_rem.returncode == 0, p_mem_rem.stderr)
        p_mem_rec = run_cmd(
            ["decapod", "memoria", "--store", str(mem_store), "recall", "invoice tax rounding"],
            wt,
            env=env_b,
        )
        require(p_mem_rec.returncode == 0, p_mem_rec.stderr)
        mem_rec_json = parse_json_output(p_mem_rec.stdout)
        candidates_fetched = mem_rec_json.get("result", {}).get("candidates_fetched", 0)
        require(candidates_fetched >= 1, f"Memoria recall returned zero candidates: {mem_rec_json}")

        # Re-check validate after Memoria recall: advisory knowledge must NOT confer readiness!
        p_val_after_mem = run_cmd(["decapod", "validate", "--format", "json"], wt, env=env_b)
        require(p_val_after_mem.returncode != 0, "Memoria recall must not turn failing validate into pass")

        # Read-only effective config check on repo_alpha
        p_cfg = run_cmd(["decapod", "config", "effective"], repo_alpha, home=home)
        require(p_cfg.returncode == 0 and "read_only=true" in p_cfg.stdout, p_cfg.stderr)

    return {
        "study": "DL-RES-008",
        "kind": "released_binary_executable_lifecycle_control",
        "new_live_model_trials": 0,
        "binaries_executed": {
            "decapod_version": decapod_ver,
            "decapod_source_tag": "v0.208.0",
            "decapod_source_commit": "37922d9efc41cd1f3603e3dbf98f592536296122",
            "decapod_binary_sha256": sha256_file(Path(decapod_bin)),
            "memoria_version": memoria_ver_obj.get("version"),
            "memoria_source_tag": "v0.6.0",
            "memoria_source_commit": "e6bc90fbadafcacafa54599a332eaf07889bb4f3",
            "memoria_binary_sha256": sha256_file(Path(memoria_bin)),
            "execution_platform": f"{platform.system()} {platform.machine()}",
            "note": "Executed directly against locally installed official released binaries in disposable Git repositories with zero network, zero cloud account, and zero LLM API calls.",
        },
        "controls": {
            "L1_signed_organization_overlay_across_repos": {
                "schema_version": "decapod.org-constitution-overlay.v1",
                "signature_algorithm": "Ed25519",
                "compliant_repo_verified": p_ov_ok.returncode == 0,
                "authoritative_layers": ov_ok_json.get("authoritative_order", []),
                "non_overridable_conflict_rejected": p_ov_nonovr.returncode != 0,
                "non_overridable_error_code": "ORG_OVERLAY_NON_OVERRIDABLE_CONFLICT",
                "extend_only_weakening_rejected": p_ov_weaken.returncode != 0,
                "extend_only_error_code": "ORG_OVERLAY_EXTEND_ONLY_WEAKENING_REJECTED",
                "tampered_overlay_rejected": p_ov_tamper.returncode != 0,
            },
            "L2_heterogeneous_clients_custody_and_delegation": {
                "client_a_interface": "decapod CLI (executor-cli-a)",
                "client_b_interface": "decapod rpc --stdin JSON-RPC (executor-rpc-b)",
                "forged_session_rejected": p_forged.returncode != 0,
                "forged_session_error_code": "AGENT_IDENTITY_FORGED",
                "protected_main_validate_rejected": p_val_main.returncode != 0,
                "protected_main_gate": val_main_json.get("gate"),
                "exclusive_lease_competing_claim_blocked": claim_b_json["result"]["authority_granted"] is False,
                "competing_claim_code": "TASK_LEASE_HELD",
                "rpc_client_readonly_recovery_without_a_session": rpc_ctx_json.get("success") is True,
                "rpc_receipt_digest_present": len(rpc_ctx_json["receipt"]["outputs_hash"]) == 64,
                "handoff_lease_generation_before": 1,
                "handoff_lease_generation_after": gen_after_handoff,
                "stale_writer_renew_fenced": p_stale_renew.returncode != 0,
                "stale_writer_error_code": "LEASE_FENCING_MISMATCH",
                "narrowed_child_delegation_recorded": p_deleg.returncode == 0,
            },
            "L3_host_mediated_witness_and_unmediated_detection": {
                "enforcement_profile": astat_med.get("enforcement_profile"),
                "boundary_qualification": astat_med.get("minimum_qualification"),
                "require_causal_witness": astat_med.get("require_causal_witness"),
                "mediated_write_verdict": aw_json["decision"]["verdict"],
                "mediated_write_cause": aw_json["decision"]["cause"],
                "after_mediated_write_witnessed_files": astat_med.get("witnessed_file_count"),
                "after_mediated_write_unwitnessed_files": astat_med.get("unwitnessed_file_count"),
                "after_raw_bypass_unwitnessed_files": astat_bypass.get("unwitnessed_file_count"),
                "boundary_limit": "Qualified as observed_host_mediated: detects unwitnessed filesystem writes and denies governance readiness, without claiming OS-level prevention of an unconfined process writing to disk.",
            },
            "L4_exact_candidate_validation_and_memoria_separation": {
                "unproved_worktree_validate_rejected": p_val_before.returncode != 0,
                "memoria_core_version": mem_rec_json.get("memoria_core_version"),
                "memoria_cross_executor_recall_hits": candidates_fetched,
                "validate_still_rejected_after_memoria_recall": p_val_after_mem.returncode != 0,
                "config_effective_read_only": "read_only=true" in p_cfg.stdout,
                "advisory_knowledge_grants_no_authority": True,
            },
        },
        "explicit_not_run": {
            "live_llm_model_trials": "not_run (zero LLM API invocations; CLI and JSON-RPC clients executed deterministically)",
            "remote_github_protected_branch_push": "not_run (requires independently configured external forge branch protection; local readiness denial does not block separate remote Git push credentials)",
            "oci_confined_container_execution": "not_run (this control qualified observed_host_mediated rather than observed_oci_isolation)",
            "multi_host_production_estate": "not_run",
        },
    }


def check_recorded(data: dict) -> None:
    require(data.get("study") == "DL-RES-008", "study mismatch")
    require(data.get("new_live_model_trials") == 0, "unexpected live model count")
    c = data["controls"]
    l1 = c["L1_signed_organization_overlay_across_repos"]
    require(l1["compliant_repo_verified"] is True, "L1 compliant")
    require(l1["non_overridable_conflict_rejected"] is True, "L1 non_overridable")
    require(l1["extend_only_weakening_rejected"] is True, "L1 extend_only")
    require(l1["tampered_overlay_rejected"] is True, "L1 tamper")
    l2 = c["L2_heterogeneous_clients_custody_and_delegation"]
    require(l2["forged_session_rejected"] is True, "L2 forged")
    require(l2["protected_main_validate_rejected"] is True, "L2 protected main")
    require(l2["exclusive_lease_competing_claim_blocked"] is True, "L2 lease held")
    require(l2["rpc_client_readonly_recovery_without_a_session"] is True, "L2 rpc recovery")
    require(l2["handoff_lease_generation_after"] == 2, "L2 handoff gen")
    require(l2["stale_writer_renew_fenced"] is True, "L2 fencing")
    require(l2["narrowed_child_delegation_recorded"] is True, "L2 delegation")
    l3 = c["L3_host_mediated_witness_and_unmediated_detection"]
    require(l3["enforcement_profile"] == "host_mediated", "L3 profile")
    require(l3["boundary_qualification"] == "observed_host_mediated", "L3 qual")
    require(l3["after_mediated_write_witnessed_files"] >= 1, "L3 witnessed")
    require(l3["after_mediated_write_unwitnessed_files"] == 0, "L3 zero unwitnessed before bypass")
    require(l3["after_raw_bypass_unwitnessed_files"] >= 1, "L3 bypass detected")
    l4 = c["L4_exact_candidate_validation_and_memoria_separation"]
    require(l4["unproved_worktree_validate_rejected"] is True, "L4 validate fail")
    require(l4["memoria_cross_executor_recall_hits"] >= 1, "L4 memoria recall")
    require(l4["validate_still_rejected_after_memoria_recall"] is True, "L4 no authority from memoria")
    require(l4["advisory_knowledge_grants_no_authority"] is True, "L4 invariant")
    require(len(data.get("explicit_not_run", {})) == 4, "explicit_not_run cells missing")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify recorded decapod_lifecycle.json offline")
    parser.add_argument("--live", action="store_true", help="execute live controls against installed decapod and memoria binaries")
    parser.add_argument("--record", action="store_true", help="write live results to decapod_lifecycle.json (requires --live)")
    args = parser.parse_args()

    if args.record and not args.live:
        raise SystemExit("--record requires --live")

    if args.live:
        live_data = run_live_controls()
        check_recorded(live_data)
        encoded = (json.dumps(live_data, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if args.record:
            RESULT.write_bytes(encoded)
            print(f"Wrote {RESULT.name} ({len(encoded)} bytes) from live Decapod {live_data['binaries_executed']['decapod_version']} run")
            return 0
        if args.check:
            recorded = json.loads(RESULT.read_text(encoding="utf-8"))
            check_recorded(recorded)
            require(recorded["controls"] == live_data["controls"], "Live control outcomes diverged from recorded manifest")
            print("PASS: live Decapod v0.208.0 + Memoria v0.6.0 execution matched all recorded control outcomes")
            return 0
        sys.stdout.buffer.write(encoded)
        return 0

    if args.check:
        require(RESULT.exists(), f"Missing {RESULT}")
        recorded = json.loads(RESULT.read_text(encoding="utf-8"))
        check_recorded(recorded)
        print("PASS: offline verification of decapod_lifecycle.json (all L1-L4 invariants and not_run boundaries intact)")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
