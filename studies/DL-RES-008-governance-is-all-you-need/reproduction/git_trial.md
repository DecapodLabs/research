# Two merges and eight cold restarts

This is a newly authored offline control for *Governance Is All You Need* (DL-RES-008). It adapts the grouping example from the [v0.207 offline controls](https://github.com/DecapodLabs/decapod/blob/40986cc7953ebb24e27ecb86133bb8f318f2555c/docs/conformance/ibm-bob-codex-controls-v0.207.md). The two source files, bounded search and cold-restart experiment are new. No Decapod component, model, host integration, service account or network connection participates.

## Run

From this directory, run the following command with Python 3 and Git on PATH. The recorded run used Python 3.12.16 and Git 2.56.1 on Linux.

```sh
python3 -I -B git_trial.py --check
```

The script creates disposable local repositories, fixes Git identity and timestamps, and compares the regenerated JSON to [git_trial.json](git_trial.json). Omit `--check` to print the newly generated record. A mismatch produces a diff and exits nonzero. The script writes no project files. The experiment uses Python's standard library and the Git executable.

## What the branches change

A synthetic invoice contains a 20-cent exempt item and a taxable total of *t* cents. The invoice rule calls for 5% tax, rounded half up once. Integer arithmetic computes tax as `(5 * t + 50) // 100` cents. The base groups all taxable lines together before applying the rule.

Branch A changes only `tax.py` to round tax within each group. Branch B changes only `groups.py` to place each taxable line in its own group. A alone retains one group. B alone sums all groups before rounding. The combined implementation rounds each line independently.

An evaluator outside both files compares one taxable line of *t* cents with two positive taxable lines of *i* and *t − i* cents for every *t* from 2 through 100 and every *i* from 1 through *t − 1*. These 4,950 ordered cases count both line orders when they differ. Each delta is the split total minus the one-line total, in cents.

| Checked code | −1 | 0 | +1 | One 20-cent line | Two 10-cent lines |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base | 0 | 4,950 | 0 | 41 | 41 |
| A only | 0 | 4,950 | 0 | 41 | 41 |
| B only | 0 | 4,950 | 0 | 41 | 41 |
| A then B | 675 | 3,720 | 555 | 41 | 42 |
| B then A | 675 | 3,720 | 555 | 41 | 42 |

The script checks each merge's ordered parent IDs. Two distinct Git merge commits contain the same tree, `88493eca9d3be580fd1a9c9fcb18258555388cb2`. The second row of merge results repeats the same computation on identical code. Pooling those rows would double count the cases. The 1,230 violations are a property of this finite input set. Equivalence under line splitting alone cannot establish general invoice correctness.

## What survives restart

One producer prepares four source states. Each clean state and the dirty state immediately following it share a single Git HEAD bundle. A dirty state contains one unstaged tracked edit to `tax.py`. The producer exits and its working directory is deleted. Eight readers start in separate Python processes, each in a new empty directory. A reader fetches HEAD from a local bundle, checks out that commit, optionally applies the captured Git diff against HEAD, then runs the external evaluator. The parent process keeps the source observations for scoring. The reader receives no source score.

| Source state | Source check | HEAD alone | HEAD with tracked patch |
| --- | --- | --- | --- |
| Clean merge | Fail | Fail | Fail |
| Same HEAD, uncommitted repair | Pass | Fail | Pass |
| Committed repair | Pass | Pass | Pass |
| Same repaired HEAD, uncommitted regression | Fail | Pass | Fail |

A match requires both the original commit and the effective tracked tree, obtained with a temporary index. All eight restores retain the commit. HEAD alone reproduces two of four complete snapshots. Supplying the tracked patch reproduces four of four. A cache that transfers source verdicts on HEAD equality would reuse a pass on a failing restore and a failure on a passing restore. Comparing both commit and effective tree would decline both transfers. No cache or production receipt service was invoked.

These are paired, deliberately selected cases. A patch is sufficient for this fixture because both files are tracked, the evaluator stays fixed and no other material state changes. The control excludes untracked files, staged versus unstaged distinctions, external effects, custody, policy changes, verifier replacement and process memory. It measures recovery of a declared projection of work, without estimating population success rates or general agent competence.
