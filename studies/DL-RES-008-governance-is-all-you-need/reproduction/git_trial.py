"""Offline, authored control for DL-RES-008. All Git writes are disposable."""
import argparse
from collections import Counter
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path(__file__).resolve()
RESULT = SCRIPT.with_suffix(".json")
ONE_GROUP = "def groups(lines):\n    return (sum(lines),)\n"
PER_LINE = "def groups(lines):\n    return tuple(lines)\n"
ONE_TAX = "def tax(groups):\n    return (5 * sum(groups) + 50) // 100\n"
PER_GROUP = "def tax(groups):\n    return sum((5 * g + 50) // 100 for g in groups)\n"
REPAIR = "def tax(groups):\n    cents = sum(groups)\n    return (5 * cents + 50) // 100\n"

# This evaluator is external to the two tracked files. All money is in cents.
EVALUATOR = """
import json, runpy
from collections import Counter
groups = runpy.run_path('groups.py')['groups']
tax = runpy.run_path('tax.py')['tax']
def total(*lines):
    return 20 + sum(lines) + tax(groups(lines))
errors = Counter(total(i, t - i) - total(t)
                 for t in range(2, 101) for i in range(1, t))
print(json.dumps(dict(delta_counts=errors, one=total(20), split=total(10, 10))))
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fresh_env(home):
    # Avoid caller repository, hooks, machine identity, clock and global Git options.
    env = dict(PATH=os.environ["PATH"], HOME=str(home), LC_ALL="C", TZ="UTC",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file")
    for who in ("AUTHOR", "COMMITTER"):
        env["GIT_" + who + "_NAME"] = "Trial"
        env["GIT_" + who + "_EMAIL"] = "trial@example.invalid"
        env["GIT_" + who + "_DATE"] = "2000-01-01T00:00:00+0000"
    return env


def execute(argv, cwd, stdin=""):
    return subprocess.run(argv, cwd=cwd, input=stdin, stdout=subprocess.PIPE,
                          env=fresh_env(cwd), check=True, text=True).stdout


def git(*args, stdin=""):
    return execute(["git", "-c", "core.autocrlf=false", "-c", "core.filemode=false",
                    *args], Path.cwd(), stdin).rstrip("\n")


def initialize():
    git("init", "-q", "--object-format=sha1", "--template=", "-b", "main")


def edit(file, body):
    Path(file).write_bytes(body.encode("ascii"))


def commit(message):
    git("add", "--", "groups.py", "tax.py")
    git("commit", "-q", "-m", message)
    return git("rev-parse", "HEAD")


def observe():
    # A temporary index gives the effective tree without changing the real index.
    with tempfile.TemporaryDirectory() as tmp:
        env = fresh_env(Path.cwd())
        env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
        def index(*args):
            return subprocess.check_output(["git", *args], env=env, text=True).strip()
        index("read-tree", "HEAD")
        index("add", "-u", "--", "groups.py", "tax.py")
        tree = index("write-tree")
    counts = json.loads(execute([sys.executable, "-I", "-B", "-c", EVALUATOR], Path.cwd()))
    valid = counts["delta_counts"] == {"0": 4950}
    return dict(head=git("rev-parse", "HEAD"), tree=tree, passed=valid,
                dirty=bool(git("status", "--porcelain", "--untracked-files=no")), **counts)


def produce():
    initialize()
    edit("groups.py", ONE_GROUP)
    edit("tax.py", ONE_TAX)
    base = commit("Base")
    rows = {"base": observe()}
    git("checkout", "-q", "-b", "a", base)
    edit("tax.py", PER_GROUP)
    a = commit("A rounds tax by group")
    rows["a"] = observe()
    git("checkout", "-q", "-b", "b", base)
    edit("groups.py", PER_LINE)
    b = commit("B makes a group for each line")
    rows["b"] = observe()
    require(git("merge-base", a, b) == base, "Unexpected fork point")
    for label, first, second in [("ba", b, a), ("ab", a, b)]:
        git("checkout", "-q", "--detach", first)
        # No conflict resolution or edits between merge and observation.
        git("merge", "-q", "--no-ff", "-m", "Combine", second)
        rows[label] = observe()
        parents = git("show", "-s", "--format=%P", "HEAD").split()
        require(parents == [first, second], "Unexpected merge parents")
        rows[label]["parents"] = parents
    require(rows["ab"]["head"] != rows["ba"]["head"], "Expected two commits")
    require(rows["ab"]["tree"] == rows["ba"]["tree"], "Expected identical trees")

    # Reuse one HEAD bundle for each clean/dirty pair. Only tracked changes vary.
    states = {}
    for label, action, bundle in [
        ("clean_failure", "keep", "broken"),
        ("dirty_repair", "repair", "broken"),
        ("clean_repair", "commit", "repaired"),
        ("dirty_regression", "regress", "repaired"),
    ]:
        if action == "repair":
            edit("tax.py", REPAIR)
        elif action == "commit":
            commit("Restore invoice rounding")
        elif action == "regress":
            edit("tax.py", PER_GROUP)
        if action in ("keep", "commit"):
            git("bundle", "create", str(Path("..", bundle + ".bundle")), "HEAD")
        patch = git("diff", "--binary", "--no-ext-diff", "HEAD", "--")
        states[label] = dict(bundle=bundle, patch=patch + "\n" if patch else "",
                             observed=observe())
    return dict(merges=rows, states=states)


def restore():
    initialize()
    git("fetch", "-q", "--no-tags", "../head.bundle", "HEAD")
    git("checkout", "-q", "--detach", "FETCH_HEAD")
    patch = sys.stdin.read()
    if patch:
        git("apply", "-", stdin=patch)
    return observe()


def worker(action, base, patch=""):
    wd = base / "checkout"
    wd.mkdir()
    bootstrap = """
import json, runpy, sys
module = runpy.run_path(sys.argv[1])
print(json.dumps(module[sys.argv[2]]()))
"""
    return json.loads(execute([sys.executable, "-I", "-B", "-c", bootstrap,
                               str(SCRIPT), action], wd, patch))


def trial():
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        data = worker("produce", stage)
        bundles = {p.stem: p.read_bytes() for p in stage.glob("*.bundle")}
    # Both the producer process and its checkout are gone before restoration.
    rows = data["merges"]
    expected = {"-1": 675, "0": 3720, "1": 555}
    for key, obs in rows.items():
        passing = key in ("base", "a", "b")
        require(obs["delta_counts"] == ({"0": 4950} if passing else expected),
                "Unexpected split count for " + key)
        require((obs["one"], obs["split"]) == (41, 41 if passing else 42),
                "Unexpected witness for " + key)
    cases = []
    totals = {}
    for channel in ("head_only", "head_and_patch"):
        score = Counter(dict(same_snapshot=0, stale_pass=0, stale_failure=0))
        for name, state in data["states"].items():
            source = state["observed"]
            patch = state["patch"] if channel == "head_and_patch" else ""
            with tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp)
                (stage / "head.bundle").write_bytes(bundles[state["bundle"]])
                obs = worker("restore", stage, patch)
            head_match = source["head"] == obs["head"]
            exact_match = head_match and source["tree"] == obs["tree"]
            require(head_match, "Incorrect HEAD")
            require(exact_match == (source == obs), "Snapshot/behavior mismatch")
            score["same_snapshot"] += int(exact_match)
            score["stale_pass"] += int(source["passed"] and not obs["passed"])
            score["stale_failure"] += int(not source["passed"] and obs["passed"])
            cases.append(dict(channel=channel, state=name, source=source,
                              restored=obs, head_match=head_match,
                              head_and_tree_match=exact_match))
        totals[channel] = dict(score)
    require(totals["head_only"] == dict(same_snapshot=2, stale_pass=1, stale_failure=1),
            "HEAD-only contrast failed")
    require(totals["head_and_patch"] == dict(same_snapshot=4, stale_pass=0, stale_failure=0),
            "Patch restore failed")
    return dict(study="DL-RES-008", kind="authored offline Git control",
                split_pairs=4950, merges=rows, restarts=cases, totals=totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with git_trial.json")
    args = parser.parse_args()
    result = trial()
    output = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if not args.check:
        sys.stdout.write(output)
        return
    expected = RESULT.read_text(encoding="utf8")
    if expected != output:
        sys.stderr.writelines(difflib.unified_diff(expected.splitlines(True), output.splitlines(True),
                                                   "committed results", "recomputed results"))
        raise SystemExit(1)
    print("Verified two merge orders and eight fresh restores.")
    print(json.dumps(result["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
