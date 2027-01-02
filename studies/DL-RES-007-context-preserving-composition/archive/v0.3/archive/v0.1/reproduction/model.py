#!/usr/bin/env python3
"""Finite reference model, not the Memoria implementation. Python 3 stdlib only."""
from dataclasses import dataclass
from itertools import permutations, product
import json

WORLDS = frozenset(("A", "B"))
@dataclass(frozen=True, order=True)
class Write:
    id: str
    writer: str
    fact: str
    worlds: tuple
    deps: tuple = ()
    withdraw: str = ""

def accepted(log):
    """Deterministic materialization, denying equivocation and dependent writes."""
    by_id = {}
    for w in log:
        by_id.setdefault(w.id, set()).add(w)
    candidates = {i: next(iter(ws)) for i, ws in by_id.items() if len(ws) == 1}
    result = {}
    while True:
        more = {i: w for i, w in candidates.items() if i not in result
                and set(w.deps) <= result.keys()
                and all(not result[d].withdraw for d in w.deps)
                and (not w.withdraw or w.withdraw in w.deps)
                and (w.withdraw or (w.worlds and set(w.worlds) <= WORLDS))}
        if not more:
            return result
        result.update(more)

def live(log):
    a = accepted(log)
    removed = {w.withdraw for w in a.values() if w.withdraw}
    # Withdrawals are non-retractable in this model. Dependencies on withdrawn
    # evidence make an assertion presently inapplicable, not historically absent.
    invalid = set(removed)
    while True:
        more = {i for i,w in a.items() if not w.withdraw and set(w.deps) & invalid}
        if more <= invalid:
            break
        invalid |= more
    return {i:w for i,w in a.items() if not w.withdraw and i not in invalid}

def flatten(log):
    return frozenset(w.fact for w in live(log).values())

def effective_scopes(rows):
    # Causal dependencies are evidence prerequisites in this deliberately
    # restricted model; intersect transitively, rather than widening a child.
    scopes = {}
    while len(scopes) < len(rows):
        more = {}
        for i,w in rows.items():
            if i in scopes or not set(w.deps) <= scopes.keys():
                continue
            scope = set(w.worlds)
            for dep in w.deps:
                scope.intersection_update(scopes[dep])
            more[i] = frozenset(scope)
        if not more:
            raise AssertionError("live graph not dependency-closed")
        scopes.update(more)
    return scopes

def compatible_witnesses(log, facts):
    """Conjunctive query with a shared scope variable, retaining proof alternatives."""
    rows = live(log)
    scopes = effective_scopes(rows)
    out = set()
    for choice in product(*(sorted(w for w in rows.values() if w.fact == f) for f in facts)):
        context = set(WORLDS)
        for record in choice:
            context.intersection_update(scopes[record.id])
        for world in context:
            out.add((world, tuple(w.id for w in choice)))
    return frozenset(out)

def oracle(log, facts):
    rows = live(log)
    def valid_in(i, world):
        w = rows[i]
        return world in w.worlds and all(valid_in(d, world) for d in w.deps)
    return frozenset((world, ids) for world in WORLDS
        for ids in product(*(sorted(i for i,w in rows.items()
                                   if w.fact == f and valid_in(i, world)) for f in facts)))

def canon(log):
    return (tuple(sorted(accepted(log))), tuple(sorted(live(log))),
            tuple(sorted(compatible_witnesses(log, ("p", "q")))))

def run():
    # Baseline: type/identity/endpoint-valid evidence; context erased at query time.
    p = Write("p1","writer-a","p",("A",))
    q_bad = Write("q1","writer-b","q",("B",))
    q_good = Write("q1","writer-b","q",("A",))
    bad, good = {p,q_bad}, {p,q_good}
    assert flatten(bad) == flatten(good) == {"p","q"}
    assert not compatible_witnesses(bad, ("p","q"))
    assert compatible_witnesses(good, ("p","q")) == {("A",("p1","q1"))}
    # Exhaust every pair of nonempty scope masks, including alternatives.
    masks = (("A",), ("B",), ("A","B"))
    pairs = false_positives = 0
    for a,b in product(masks, repeat=2):
        log = {Write("x","a","p",a), Write("y","b","q",b)}
        pairs += 1
        assert compatible_witnesses(log, ("p","q")) == oracle(log, ("p","q"))
        false_positives += not bool(compatible_witnesses(log, ("p","q")))
    # Three writers, dependency, correction/withdrawal, alternative support, repeat.
    q_alt = Write("q2","writer-c","q",("A",))
    child = Write("r1","writer-a","r",("A",),("p1","q2"))
    retract = Write("w1","writer-b","",(),("p1",),"p1")
    events = (p, q_bad, q_alt, child, retract)
    expected = canon(set(events))
    schedules = prefixes = 0
    for seq in permutations(events):
        seen = set()
        for w in seq:
            seen.add(w)
            assert compatible_witnesses(seen, ("p","q")) == oracle(seen, ("p","q"))
            assert canon(seen | {w}) == canon(seen)
            assert all(set(r.deps) <= accepted(seen).keys() for r in accepted(seen).values())
            prefixes += 1
        assert canon(seen) == expected
        assert "p1" not in live(seen) and "r1" not in live(seen)
        assert "p1" in accepted(seen) and "r1" in accepted(seen)
        schedules += 1
    # Enhancement: declared child scope alone is insufficient; evidence scope
    # must propagate, and dependent evidence cannot silently broaden it.
    wide_child = Write("wide","a","r",("A","B"),("p1",))
    b_only = Write("b-only","b","q",("B",))
    closure_log = {p,wide_child,b_only}
    assert not compatible_witnesses(closure_log, ("r","q"))
    assert compatible_witnesses(closure_log, ("r","q")) == oracle(closure_log, ("r","q"))
    # Equivocation (different bytes, same operation id) never picks an arrival winner.
    conflict = Write("q2","writer-c","q",("B",))
    for seq in permutations((q_alt, conflict, child)):
        seen = set(seq)
        assert "q2" not in accepted(seen) and "r1" not in accepted(seen)
    # Causal cycles and incomplete transactions are outside the materialized history.
    cyc = {Write("u","a","p",("A",),("v",)),Write("v","b","q",("A",),("u",))}
    assert not accepted(cyc)
    return {"scope_mask_pairs":pairs, "flattened_false_positive_pairs":false_positives,
            "scope_aware_oracle_mismatches":0, "three_writer_schedules":schedules,
            "prefix_checks":prefixes, "equivocation_schedules":6, "transitive_scope_counterexample":1,
            "model":"finite synthetic reference only","memoria_runtime":"planned_not_executed"}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
