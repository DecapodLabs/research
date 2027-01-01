# Finite-state replay

Run `python3 monitor.py --check` to recompute the results and compare the exact bytes of `monitor.json`. Running without the flag regenerates that file. The script uses the Python standard library and no network access. The recorded run used Python 3.12.16.

The input is a sequence of attempted receipts for required checks. The repository, base, candidate, policy and authorized caller stay fixed. Each receipt is independently valid for that scope. A prerequisite must already be recorded. A premature receipt has no effect and must be presented again. Repeats have no effect. A submission reads whether all checks are recorded and leaves the state unchanged. This experiment measures the information needed to preserve that decision. It excludes storage for proofs and identifiers, changes of scope, transfers of authority and revocations.

## Enumeration and minimization

For each size from one through six, the script enumerates every subset of pairs with strictly increasing labels and retains the transitive relations. Every finite partial order has such a labelling. Isomorphic orders may occur under different labellings. Each retained relation defines one monitor.

The script traverses the monitor from the empty state using every receipt input. It groups states by the binary decision, then repeatedly splits groups whenever an input takes two members to different groups. The resulting stable partition captures exactly what future submissions can distinguish. Separately, the script examines every subset and tests downward closure against the relation. It checks both equality of the reachable and downward-closed sets and agreement of their cardinality with the minimized state count.

The 5,231 orders give 101,658 reachable pairs of order and state, including 604,252 receipt transitions when self-loops are counted. All counts agree. As a cross-check, adding a new largest label with exactly one chosen ideal as its predecessors gives a bijection from order-ideal pairs of size n to naturally labelled orders of size n + 1.

Width is computed independently by searching vertex subsets in descending size for pairwise incomparability. For n = qw + r with 0 ≤ r < w, the script checks the lower bound 2^w + n − w and the upper bound (q + 2)^r × (q + 1)^(w − r). Both extrema occur for each of the 21 size and width pairs. At n = 6, the ranges of minimized state counts for widths one through six are 7, 8–16, 11–27, 18–36, 33–48 and 64. The JSON reports actual minima, maxima and multiplicities alongside the bounds.

## Three independent checks

Each of 64 rows gives the distinct old receipts S, distinct subsequent receipts T and one final decision per method. The empty string represents the empty set. A label may occur on both sides. All methods see the same T. No method may reread S beyond the summary it retained. A false refusal is a disagreement at this submission, even if a later rerun could supply the missing evidence.

| Retained information and decoder | Allows | False allows | False refusals |
| --- | ---: | ---: | ---: |
| Exact union | 27 | 0 | 0 |
| Prior verdict, conservative | 15 | 0 | 12 |
| Prior count, conservative | 15 | 0 | 12 |
| Prior count plus new count, threshold three | 42 | 15 | 0 |
| Reset, require every label again | 8 | 0 | 19 |

A conservative decoder accepts exactly when **every** old set compatible with the summary would pass after T. Given the old count k, the minimum possible union size is the larger of k and the size of T. Nesting the smaller set inside the larger attains that minimum. An old count below three gives no guarantee about any specific missing label. The conservative verdict decoder reaches the same result because a prior denial is consistent with an empty set.

For example, old A followed by BC completes the work, whereas old B followed by BC leaves A missing. Both old sets have one element and both started with a denial. A conservative count decoder refuses both. Summing counts accepts both. The totals describe exhaustive cases, with no assumption about frequency in a deployment.

For each unordered pair of old sets, the script tries suffixes in increasing size and records the shortest one giving different decisions. Reordering and repetition have no effect for independent checks. Seven pairs differ immediately, 15 need one receipt and six need two. The twelve-check rows in the JSON are formula evaluations for disjoint chains, outside the enumerated range.
