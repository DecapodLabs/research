#!/usr/bin/env python3
"""Bounded synthetic witness-portfolio controls; not a Memoria implementation."""
from itertools import combinations, product
from collections import defaultdict
import json

LEFT = ("a", "c")
RIGHT = ("b", "d")
SOURCES = LEFT + RIGHT
CLAUSES = tuple(product(LEFT, RIGHT))
WORLDS = (1, 2)

def subsets(xs):
    return [frozenset(c) for n in range(len(xs)+1) for c in combinations(xs,n)]

def exact(portfolio, scopes, withdrawn):
    # Direct witness enumeration: retain declared proof-clause correlation.
    return {(w,l,r) for l,r in portfolio for w in WORLDS
            if l not in withdrawn and r not in withdrawn
            and scopes[l]&w and scopes[r]&w}

def indexed(portfolio, scopes, withdrawn):
    # Separate implementation: source -> clause adjacency, world bit intersections.
    by_source=defaultdict(set)
    masks={}
    for clause in portfolio:
        masks[clause]=3
        for s in clause:
            by_source[s].add(clause)
    for s in SOURCES:
        for clause in by_source[s]:
            masks[clause] &= 0 if s in withdrawn else scopes[s]
    return {(w,*clause) for clause,mask in masks.items()
            for w in WORLDS if mask&w}

def marginal(portfolio):
    return frozenset(product({l for l,r in portfolio},{r for l,r in portfolio}))

def portfolio_controls():
    ps=subsets(CLAUSES)[1:]; ws=subsets(SOURCES)
    signatures=defaultdict(list)
    for p in ps:
        signatures[marginal(p)].append(p)
    collision_pairs=sum(len(g)*(len(g)-1)//2 for g in signatures.values())
    counts=defaultdict(int)
    for p,withdrawn,mask_tuple in product(ps,ws,product((1,2,3),repeat=4)):
        scopes=dict(zip(SOURCES,mask_tuple))
        a=exact(p,scopes,withdrawn); b=indexed(p,scopes,withdrawn)
        assert a==b
        m=exact(marginal(p),scopes,withdrawn)
        counts["tested_states"]+=1
        counts["marginal_invented_witness_states"]+=bool(m-a)
        counts["marginal_false_supported_states"]+=bool(m) and not a
        counts["marginal_invented_witness_tuples"]+=len(m-a)
    # Two different explicit OR-of-AND portfolios with identical marginal projection.
    diagonal=frozenset((("a","b"),("c","d")))
    offdiag=frozenset((("a","d"),("c","b")))
    scopes={s:3 for s in SOURCES}; withdrawn=frozenset(("a","d"))
    assert marginal(diagonal)==marginal(offdiag)
    assert not exact(diagonal,scopes,withdrawn)
    assert exact(offdiag,scopes,withdrawn)=={(1,"c","b"),(2,"c","b")}
    return {**counts,"portfolios":len(ps),"withdrawal_sets":len(ws),
            "scope_assignments":3**4,"indistinguishable_marginal_portfolio_pairs":collision_pairs,
            "oracle_mismatches":0,
            "withdrawal_counterexample":{"withdrawn":["a","d"],"diagonal_supported":False,
                                         "off_diagonal_supported":True}}

def contradiction_controls():
    # A typed claim key and explicit contrary assertion, within one finite context schema.
    # This is an optional skeptical query projection, not an assertion that facts are true.
    U=(1,2,4)
    counts=defaultdict(int)
    for positive,negative in product(range(8),repeat=2):
        both=positive&negative
        positive_only=positive&~negative
        negative_only=negative&~positive
        neither=7&~(positive|negative)
        assert (both|positive_only|negative_only|neither)==7
        assert sum(x.bit_count() for x in (both,positive_only,negative_only,neither))==3
        # False conflict: positive and contrary exist in different contexts only.
        counts["disjoint_positive_and_negative_states"]+=bool(positive and negative and not both)
        # Global suppression removes permitted positive-only worlds.
        global_positive=positive if not negative else 0
        counts["global_suppression_loses_positive_only_states"]+=bool(positive_only&~global_positive)
        counts["global_suppression_loses_positive_only_worlds"]+=(positive_only&~global_positive).bit_count()
        # Global ignoring of contradictory context returns conflicted worlds as unopposed.
        counts["ignore_conflict_states"]+=bool(both)
        counts["tested_scope_pairs"]+=1
        for w in U:
            assert sum(bool(x&w) for x in (both,positive_only,negative_only,neither))==1
    return dict(counts)

if __name__=="__main__":
    print(json.dumps({"scope":"bounded synthetic controls; not Memoria runtime",
        "portfolio":portfolio_controls(),"contradiction":contradiction_controls()},sort_keys=True,indent=2))
