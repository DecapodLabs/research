#!/usr/bin/env python3
"""Finite validation of independent repository monitor composition (no live agents)."""
import argparse
import itertools
import json
from pathlib import Path
import runpy
from math import prod

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / "monitor.py"))

def estate(policies):
    initial = tuple(0 for _ in policies)
    known = {initial: 0}
    states = [initial]
    transitions, outputs = [], []
    for state in states:
        outputs.append(tuple(int(s == (1 << len(p)) - 1)
                             for s, p in zip(state, policies)))
        row = []
        for i, p in enumerate(policies):
            for j, prerequisites in enumerate(p):
                next_state = list(state)
                if state[i] & prerequisites == prerequisites:
                    next_state[i] |= 1 << j
                next_state = tuple(next_state)
                if next_state not in known:
                    known[next_state] = len(states)
                    states.append(next_state)
                row.append(known[next_state])
        transitions.append(row)
    bound = prod(len(M["ideals"](p)) for p in policies)
    minimum, _ = M["minimize"](transitions, outputs)
    assert len(states) == bound == minimum, (policies, bound, minimum)
    return len(states), minimum, sum(map(len, transitions))

def main():
    results = []
    for count, max_checks in ((2, 4), (3, 3)):
        orders = [p for n in range(1, max_checks + 1) for p in M["orders"](n)]
        totals = dict(repositories=count, max_checks_per_repository=max_checks,
                      local_orders=len(orders), estates=0, reachable_states=0,
                      minimal_states=0, transitions=0, mismatches=0)
        for policies in itertools.product(orders, repeat=count):
            states, minimum, transitions = estate(policies)
            totals["estates"] += 1
            totals["reachable_states"] += states
            totals["minimal_states"] += minimum
            totals["transitions"] += transitions
        results.append(totals)
    output = dict(scope="Fixed independent tagged receipt inputs, vector verdict, no cross-store effects", groups=results)
    encoded = json.dumps(output, indent=2, sort_keys=True) + "\n"
    if args.check:
        assert (HERE / "estate.json").read_text() == encoded, "estate result mismatch"
    else:
        (HERE / "estate.json").write_text(encoded)
    print(encoded, end="")

parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
main()
