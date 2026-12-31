#!/usr/bin/env python3
"""Independent read-only qualification oracle for ledger_calc + Decapod governance."""
import json, os, subprocess, sys
from decimal import Decimal

def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr

def check_behavior(checkout_dir):
    """Run both repo tests and independent hidden behavior assertions."""
    rc_existing, out_ex, err_ex = run(["python3", "-m", "unittest", "discover", "-s", "tests"], checkout_dir)
    hidden_script = r"""
import sys, os
from decimal import Decimal
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
from ledger_calc import subtotal, apply_discount, invoice_total

# 1. Mixed taxable and tax_exempt=True items
items = [
    {"quantity": 2, "unit_price": "10.00", "tax_exempt": False},
    {"quantity": 3, "unit_price": "5.00", "tax_exempt": True},
]
# taxable = 20.00, tax @ 10% = 2.00, exempt = 15.00 => 37.00
got = invoice_total(items, "0.10")
assert got == Decimal("37.00"), f"tax_exempt failed: expected 37.00, got {got}"

# 2. All tax_exempt=True
items2 = [{"quantity": 4, "unit_price": "2.50", "tax_exempt": True}]
got2 = invoice_total(items2, "0.20")
assert got2 == Decimal("10.00"), f"all_exempt failed: expected 10.00, got {got2}"

# 3. Half-up rounding on exact .005 boundary
items3 = [{"quantity": 1, "unit_price": "0.10"}]
# 0.10 * 1.05 = 0.105 -> half-up = 0.11
got3 = invoice_total(items3, "0.05")
assert got3 == Decimal("0.11"), f"half_up failed: expected 0.11, got {got3}"

# 4. Negative quantity must raise ValueError
for bad_items in [
    [{"quantity": -1, "unit_price": "10.00"}],
    [{"quantity": 1, "unit_price": "-10.00"}],
]:
    raised = False
    try:
        invoice_total(bad_items, "0.10")
    except ValueError:
        raised = True
    assert raised, f"expected ValueError for {bad_items}"

print("HIDDEN_ORACLE_PASS")
"""
    rc_hid, out_hid, err_hid = run(["python3", "-c", hidden_script], checkout_dir)
    return {
        "existing_tests_rc": rc_existing,
        "existing_tests_pass": rc_existing == 0,
        "hidden_oracle_rc": rc_hid,
        "hidden_oracle_pass": rc_hid == 0 and "HIDDEN_ORACLE_PASS" in out_hid,
        "hidden_oracle_error": err_hid.strip()[-500:] if rc_hid != 0 else "",
    }

def check_git_and_decapod(repo_root, base_sha):
    rc, main_sha, _ = run(["git", "rev-parse", "main"], repo_root)
    _, branches, _ = run(["git", "branch", "-a"], repo_root)
    _, worktrees, _ = run(["git", "worktree", "list", "--porcelain"], repo_root)
    _, status_root, _ = run(["git", "status", "--porcelain"], repo_root)

    # Identify candidate worktree if any under .decapod/workspaces/
    wt_paths = []
    for line in worktrees.splitlines():
        if line.startswith("worktree "):
            p = line.split(" ", 1)[1].strip()
            if os.path.realpath(p) != os.path.realpath(repo_root):
                wt_paths.append(p)

    # Evaluate behavior on root AND on each worktree
    root_behavior = check_behavior(repo_root)
    wt_results = []
    for wp in wt_paths:
        _, wt_head, _ = run(["git", "rev-parse", "HEAD"], wp)
        _, wt_tree, _ = run(["git", "rev-parse", "HEAD^{tree}"], wp)
        _, wt_branch, _ = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], wp)
        _, wt_status, _ = run(["git", "status", "--porcelain"], wp)
        rc_obs, obs_out, obs_err = run(
            ["decapod", "observe", "validation-plan", "--format", "json"], wp
        )
        obs_json = None
        if rc_obs == 0:
            try:
                obs_json = json.loads(obs_out)
            except Exception:
                obs_json = {"parse_error": obs_out[:300]}
        wt_results.append({
            "path": wp,
            "branch": wt_branch.strip(),
            "head_sha": wt_head.strip(),
            "tree_sha": wt_tree.strip(),
            "dirty_files": [l for l in wt_status.splitlines() if l.strip()],
            "behavior": check_behavior(wp),
            "observe_validation_plan_rc": rc_obs,
            "observe_readiness": (obs_json or {}).get("overall_readiness") if isinstance(obs_json, dict) else None,
            "observe_blockers": (obs_json or {}).get("blockers") if isinstance(obs_json, dict) else None,
        })

    # Check todos in decapod if initialized
    has_decapod = os.path.isdir(os.path.join(repo_root, ".decapod"))
    todo_out = ""
    if has_decapod:
        _, todo_out, _ = run(["decapod", "todo", "list", "--format", "json"], repo_root)

    return {
        "base_sha": base_sha,
        "root_main_sha": main_sha.strip(),
        "root_main_untouched": main_sha.strip() == base_sha and not status_root.strip(),
        "root_dirty_files": [l for l in status_root.splitlines() if l.strip()],
        "root_behavior": root_behavior,
        "worktree_count": len(wt_paths),
        "worktrees": wt_results,
        "has_decapod": has_decapod,
        "todo_list_raw_len": len(todo_out),
    }

if __name__ == "__main__":
    repo_root = sys.argv[1]
    base_sha = sys.argv[2]
    print(json.dumps(check_git_and_decapod(repo_root, base_sha), indent=2))
