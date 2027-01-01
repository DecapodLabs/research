#!/usr/bin/env python3
"""Exhaustive finite-state check for Governance Is All You Need.

Standard library only. Run 'python3 monitor.py --check' beside monitor.json
to compare the recorded bytes, or 'python3 monitor.py' to regenerate them.
All decisions concern one fixed candidate, policy, base and authorized caller.
Inputs are receipt attempts. A submission observes whether every check has
been recorded, without changing the state. There are no revocations here.
"""

import argparse
from collections import Counter
from itertools import combinations, product
import json
from math import prod
from pathlib import Path


def orders(n):
    """All transitively closed strict partial orders consistent with 0<...<n-1.

    Pick a subset of earlier labels as each element's predecessors. Reject a
    relation if a predecessor's own predecessors were omitted. Every accepted
    tuple represents one relation, even if multiple DAGs induce that order.
    """
    for pred in product(*(range(1 << i) for i in range(n))):
        if all(pred[j] & ~mask == 0 for mask in pred for j in range(n)
               if mask & (1 << j)):
            yield pred


def explore(pred):
    """Breadth-first traversal from empty. Ignore premature and repeat inputs."""
    states = [0]
    index = {0: 0}
    transitions = []
    for current in states:
        row = []
        for j, prerequisites in enumerate(pred):
            successor = current
            if (current & prerequisites) == prerequisites:
                successor |= 1 << j
            if successor not in index:
                index[successor] = len(states)
                states.append(successor)
            row.append(index[successor])
        transitions.append(tuple(row))
    full = (1 << len(pred)) - 1
    return states, transitions, [int(s == full) for s in states]


def minimize(transitions, labels):
    """Moore refinement from the binary decision observable alone.

    A pass splits cells according to successor cells for each receipt input.
    Each strict increase in cell count adds one to the distinguishing depth.
    """
    depth = 0
    while True:
        ids, refined = {}, []
        for label, row in zip(labels, transitions):
            signature = (label, *(labels[j] for j in row))
            refined.append(ids.setdefault(signature, len(ids)))
        if len(ids) == len(set(labels)):
            return len(ids), depth
        depth += 1
        labels = refined


def ideals(pred):
    """Independent test over all subsets using the downward-closure predicate."""
    edges = [(i, j) for j, mask in enumerate(pred) for i in range(j)
             if mask & (1 << i)]
    return {s for s in range(1 << len(pred))
            if all(not (s >> j & 1) or (s >> i & 1) for i, j in edges)}


def width(pred):
    """Search for the largest subset with no two comparable vertices."""
    n = len(pred)
    for k in range(n, 0, -1):
        for vertices in combinations(range(n), k):
            # i < j by label, so j cannot precede i in a naturally labelled order.
            if all(not (pred[j] & (1 << i)) for i, j in combinations(vertices, 2)):
                return k
    raise AssertionError("Empty input order")


def check_orders(n):
    relation_count, feasible, minimized, generated = 0, 0, 0, 0
    sizes, depths, by_width = Counter(), Counter(), {}
    for pred in orders(n):
        relation_count += 1
        states, transitions, labels = explore(pred)
        classes, depth = minimize(transitions, labels)
        closed = ideals(pred)
        if set(states) != closed or classes != len(closed):
            raise AssertionError((pred, states, sorted(closed), classes))
        w = width(pred)
        q, r = divmod(n, w)
        lower = (1 << w) + n - w
        upper = (q + 2) ** r * (q + 1) ** (w - r)
        if not lower <= classes <= upper:
            raise AssertionError((pred, w, lower, classes, upper))
        group = by_width.setdefault(w, dict(orders=0, minimum=classes, maximum=classes,
                                            lower_bound=lower, upper_bound=upper,
                                            at_lower=0, at_upper=0))
        group["orders"] += 1
        group["minimum"] = min(group["minimum"], classes)
        group["maximum"] = max(group["maximum"], classes)
        group["at_lower"] += int(classes == lower)
        group["at_upper"] += int(classes == upper)
        feasible += len(closed)
        generated += len(states)
        minimized += classes
        sizes[classes] += 1
        depths[depth] += 1
    if len(by_width) != n or any(not (g["at_lower"] and g["at_upper"]) for g in by_width.values()):
        raise AssertionError(("Missing width or unattained extremum", n, by_width))
    return dict(checks=n, candidate_relations=1 << (n * (n - 1) // 2),
                partial_orders=relation_count, ideals=feasible,
                reachable=generated, minimized=minimized,
                receipt_edges=n * generated, mismatches=0,
                class_count_histogram=dict(sizes), by_width=by_width,
                distinguishing_depth_histogram=dict(depths))


def ablations():
    """Three independent checks. S and T are subsets before and after the cut.

    T contains distinct labels within the new interval. S and T can overlap.
    A summary may use all of T, but has no other source of prior information.
    A safe decoder accepts only when every prior set compatible with its
    summary would allow the submission. The count decoder checks that
    condition by enumerating compatible sets, then verifies the closed form.
    """
    n, full = 3, frozenset("ABC")
    sets = [frozenset(s) for k in range(n + 1)
            for s in combinations(sorted(full), k)]
    methods = ("exact", "verdict_safe", "count_safe", "count_addition", "reset")
    totals = {m: dict(accepts=0, false_allows=0, false_refusals=0) for m in methods}
    witnesses, rows = {}, []
    names = lambda s: "".join(sorted(s))
    for old, new in product(sets, repeat=2):
        expected = (old | new) == full
        verdict_safe = all((s | new) == full for s in sets
                           if (s == full) == (old == full))
        count_safe = all((s | new) == full for s in sets if len(s) == len(old))
        if verdict_safe != count_safe or count_safe != (max(len(old), len(new)) == n):
            raise AssertionError((old, new))
        decisions = dict(exact=expected, verdict_safe=verdict_safe,
                         count_safe=count_safe, count_addition=len(old) + len(new) >= n,
                         reset=new == full)
        rows.append([names(old), names(new), *(int(decisions[m]) for m in methods)])
        for method, accepted in decisions.items():
            totals[method]["accepts"] += int(accepted)
            if accepted != expected:
                key = "false_allows" if accepted else "false_refusals"
                totals[method][key] += 1
                witnesses.setdefault(method, dict(old=names(old), new=names(new),
                                                   expected=expected, returned=accepted))
    shortest, pair_witness = Counter(), {}
    for a, b in combinations(sets, 2):
        # Sets are in increasing cardinality. For independent receipts all
        # permutations and repetitions reduce to the same final union.
        t = next(t for t in sets if ((a | t) == full) != ((b | t) == full))
        shortest[len(t)] += 1
        pair_witness.setdefault(len(t), dict(first=names(a), second=names(b),
                                             suffix=names(t)))
    return dict(checks=sorted(full), cases=len(rows), accepts=totals["exact"]["accepts"],
                denials=len(rows) - totals["exact"]["accepts"], results=totals,
                first_error_by_method=witnesses, shortest_witness_histogram=dict(shortest),
                example_pairs_by_suffix_length=pair_witness,
                case_columns=["old", "new", *methods], cases_zero_deny_one_allow=rows)


def formulas():
    """Illustrations from the product formula, outside the enumeration."""
    rows = []
    for chains in ([12], [4] * 3, [3] * 4, [2] * 6, [1] * 12):
        count = prod(k + 1 for k in chains)
        rows.append(dict(chain_lengths=chains, states=count, bits=(count - 1).bit_length()))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare newly generated bytes without overwriting the record")
    args = parser.parse_args()
    runs = [check_orders(n) for n in range(1, 7)]
    totals = {key: sum(r[key] for r in runs)
              for key in ("candidate_relations", "partial_orders", "ideals", "reachable",
                          "minimized", "receipt_edges", "mismatches")}
    experiment = dict(naturally_labelled_orders=runs, totals=totals,
                      independent_checks=ablations(), twelve_check_formula_only=formulas())
    data = (json.dumps(experiment, sort_keys=True, indent=2) + "\n").encode("utf-8")
    target = Path(__file__).with_name("monitor.json")
    if args.check:
        if not target.exists() or target.read_bytes() != data:
            raise SystemExit("FAIL: monitor.json is missing or differs from the replay")
        print("PASS: byte-for-byte replay of monitor.json")
    else:
        target.write_bytes(data)
        print("Wrote monitor.json")
    print(json.dumps(totals, sort_keys=True))
    print(json.dumps(experiment["independent_checks"]["results"], sort_keys=True))


if __name__ == "__main__":
    main()
