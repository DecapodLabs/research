#!/usr/bin/env python3
"""DL-RES-007 reference: indexed frontier evaluation, independent bounded oracle.
Run from study: python3 reproduction/frontier.py
No Memoria runtime, timings, or persistent incremental index is claimed.
"""
from collections import Counter, defaultdict, deque
from itertools import permutations, product
import json
import random
from qualification import Record, Tx, FULL, U, materialize, effective, witnesses

def index_view(log):
    """Rebuild a transient index at an immutable received frontier."""
    tx_claims = defaultdict(set)
    record_claims = defaultdict(set)
    for t in log:
        tx_claims[t.id].add(t)
        for r in t.records:
            record_claims[r.id].add(t)
    from qualification import valid
    eligible = {t for t in log if valid(t) and len(tx_claims[t.id]) == 1
                and all(len(record_claims[r.id]) == 1 for r in t.records)}
    by_id = {r.id: (t, r) for t in eligible for r in t.records}
    waiting = defaultdict(list)
    count = {}
    for t in eligible:
        local = {r.id for r in t.records}
        deps = {d for r in t.records for d in r.deps if d not in local}
        count[t] = len(deps)
        for d in deps:
            if d in by_id and not by_id[d][1].withdraw:
                waiting[d].append(t)
    ready = deque(t for t in eligible if not count[t])
    admitted = {}
    admitted_txs = set()
    wakeups = 0
    while ready:
        t = ready.popleft()
        admitted_txs.add(t.id)
        for r in t.records:
            admitted[r.id] = r
            for successor in waiting[r.id]:
                count[successor] -= 1
                wakeups += 1
                if not count[successor]:
                    ready.append(successor)
    children = defaultdict(list)
    for r in admitted.values():
        if not r.withdraw:
            for d in set(r.deps):
                children[d].append(r.id)
    dead = {r.withdraw for r in admitted.values() if r.withdraw}
    pending = deque(dead)
    invalidation_edges = 0
    while pending:
        for i in children[pending.popleft()]:
            invalidation_edges += 1
            if i not in dead:
                dead.add(i)
                pending.append(i)
    live = {i:r for i,r in admitted.items() if not r.withdraw and i not in dead}
    degree = {i: len(set(r.deps)) for i,r in live.items()}
    queue = deque(i for i in live if not degree[i])
    masks = {i:r.scope for i,r in live.items()}
    scope_edges = 0
    while queue:
        i = queue.popleft()
        for j in children[i]:
            if j not in live:
                continue
            masks[j] &= masks[i]
            degree[j] -= 1
            scope_edges += 1
            if not degree[j]:
                queue.append(j)
    assert not any(degree.values())
    return admitted_txs, admitted, live, masks, {
        "eligible_envelopes":len(eligible), "dependency_wakeups":wakeups,
        "invalidation_edge_visits":invalidation_edges,"scope_edge_visits":scope_edges}

def independent(log, facts):
    """No imported validation/materialization; exponential small-domain oracle."""
    def structural(t):
        if not t.id or not t.writer or not t.records:
            return False
        rs = {r.id:r for r in t.records}
        if len(rs)!=len(t.records): return False
        for r in rs.values():
            if r.withdraw:
                if r.fact or r.scope or r.withdraw not in r.deps or r.withdraw in rs:
                    return False
            elif not r.fact or r.scope not in range(1,FULL+1):
                return False
            if any(d in rs and rs[d].withdraw for d in r.deps): return False
        # Explicit permutations as an independent internal DAG predicate.
        return any(all(set(rs[i].deps)&rs.keys() <= set(order[:k])
                       for k,i in enumerate(order)) for order in permutations(rs))
    txcount=Counter(t.id for t in log)
    owners=Counter(i for t in log for i in {r.id for r in t.records})
    eligible=[t for t in log if structural(t) and txcount[t.id]==1
              and all(owners[r.id]==1 for r in t.records)]
    legal=[]
    for order in permutations(eligible):
        seen={}; accepted=set()
        for t in order:
            local={r.id for r in t.records}
            required={d for r in t.records for d in r.deps if d not in local}
            if any(d not in seen or seen[d].withdraw for d in required):
                continue
            seen.update((r.id,r) for r in t.records)
            accepted.add(t.id)
        legal.append((accepted,seen))
    admitted={i:r for _,rs in legal for i,r in rs.items()}
    txs=set().union(*(ids for ids,_ in legal))
    withdrawn={r.withdraw for r in admitted.values() if r.withdraw}
    def ancestors(i):
        return {i}|set().union(*(ancestors(d) for d in admitted[i].deps))
    live={i:r for i,r in admitted.items() if not r.withdraw and not ancestors(i)&withdrawn}
    masks={i:sum(1<<u for u in range(len(U)) if all(admitted[d].scope&(1<<u)
                    for d in ancestors(i))) for i in live}
    ans={(u,ids) for u in range(len(U)) for ids in product(*(
        sorted(i for i,r in live.items() if r.fact==f and masks[i]&(1<<u))
        for f in facts))}
    return txs,admitted,live,masks,ans

def factor(view,facts):
    _,_,live,masks,_=view
    groups=defaultdict(list)
    for i,r in live.items():
        for u in range(len(U)):
            if masks[i]&(1<<u):
                groups[u,r.fact].append(i)
    return [(u,tuple(tuple(sorted(groups[u,f])) for f in facts)) for u in range(len(U))]

def expand(f):
    return {(u,ids) for u,gs in f for ids in product(*gs)}

def check(log):
    facts=("p","q")
    idx=index_view(log)
    expected=independent(log,facts)
    assert idx[:4]==expected[:4]
    assert expand(factor(idx,facts))==expected[4]
    old=materialize(log)
    assert idx[:3]==old and idx[3]==effective(old[2])
    assert expected[4]==witnesses(log,facts)
    return idx

def small_suite():
    rng=random.Random(70073)
    prefixes=0
    # Every order of a fixed late-collision + withdrawal + missing dependency case.
    a=Tx("a","w1",(Record("a","p",3),Record("s","q",15)))
    b=Tx("b","w2",(Record("b","q",15,("a",)),))
    w=Tx("w","w3",(Record("w","",0,("a",),"a"),))
    c=Tx("c","w4",(Record("a","p",12),))
    for order in permutations((a,b,w,c)):
        log=set()
        for t in order:
            log.add(t);check(log);prefixes+=1
    v=check({a,b,w})
    assert {"a","s"} <= v[1].keys() and "s" in v[2] and "a" not in v[2] and "b" not in v[2]
    assert check({a,b})[2].keys() != check({a,b,c})[2].keys()
    # Envelope-level cycle despite acyclic record dependencies.
    x=Tx("x","w1",(Record("x1","p",1),Record("x2","p",1,("y1",))))
    y=Tx("y","w2",(Record("y1","q",1),Record("y2","q",1,("x1",))))
    assert not check({x,y})[1]
    # Structural negatives: repeated IDs, missing prerequisites, cyclic internal records,
    # malformed scope, illegal withdrawal and dependency on a withdrawal.
    bad=[
        Tx("repeat","w",(Record("i","p",1),Record("i","q",1))),
        Tx("missing","w",(Record("i","p",1,("absent",)),)),
        Tx("cycle","w",(Record("i","p",1,("j",)),Record("j","q",1,("i",)))),
        Tx("scope","w",(Record("i","p",0),)),
        Tx("withdraw","w",(Record("i","",0,(),"a"),)),
        Tx("dep","w",(Record("i","p",1,("w",)),))]
    for t in bad:
        assert t.id not in check({a,w,t})[0]
    # Randomized bounded histories include forward dependencies, conflicts, withdrawals,
    # invalid masks and independent positive records; oracle checks every prefix.
    random_prefixes=0
    for trial in range(96):
        ts=[]
        for i in range(5):
            rid=f"r{i}"
            ds=tuple(sorted({f"r{rng.randrange(6)}"} if rng.randrange(3)==0 else set()))
            if i and rng.randrange(5)==0:
                target=f"r{rng.randrange(i)}"
                rs=(Record(rid,"",0,(target,),target),)
            else:
                rs=(Record(rid,rng.choice(("p","q")),rng.randrange(16),ds),)
            if i==4 and trial%3==0:
                rs=(Record("r0","q",rng.randrange(1,16)),)
            ts.append(Tx(f"t{i if trial%4 or i!=4 else 0}",f"w{i%3}",rs))
        for _ in range(8):
            order=ts[:];rng.shuffle(order);log=set()
            for t in order:
                log.add(t);check(log);random_prefixes+=1
    return {"seed":70073,"late_conflict_and_withdrawal_schedules":24,
            "fixed_prefix_checks":prefixes,"random_histories":96,"random_prefix_checks":random_prefixes,
            "structural_negative_fixtures":len(bad),"envelope_cycle_fixtures":1,
            "atomic_admission_not_atomic_lifetime":True,"oracle_mismatches":0}

def scaling():
    out=[]
    for n in (16,64,256,1024):
        ts={Tx(f"t{i}","w",(Record(f"r{i}","p",15,(f"r{i-1}",) if i else ()),))
            for i in range(n)}
        # Count actual candidate readiness tests in the synchronous full-scan algorithm.
        remaining=set(ts); admitted=set(); tests=0
        while remaining:
            tests+=len(remaining)
            batch={t for t in remaining if all(set(r.deps)<=admitted for r in t.records)}
            assert batch
            admitted.update(r.id for t in batch for r in t.records)
            remaining-=batch
        v=index_view(ts); assert len(v[1])==n
        assert v[:3]==materialize(ts)
        assert tests==n*(n+1)//2
        # Add withdrawal of the first record, invalidate transitive dependents.
        w=Tx("withdraw","w",(Record("wd","",0,("r0",),"r0"),))
        retracted=index_view(ts|{w})
        assert not retracted[2] and retracted[4]["invalidation_edge_visits"]==n-1
        out.append({"chain_envelopes":n,"full_scan_readiness_tests":tests,
                    "indexed_dependency_wakeups":v[4]["dependency_wakeups"],
                    "indexed_scope_edge_visits":v[4]["scope_edge_visits"],
                    "withdrawal_invalidation_edge_visits":retracted[4]["invalidation_edge_visits"]})
    f=[]
    for n in (4,16,64,256):
        ts={Tx(f"t-{p}-{i}","w",(Record(f"{p}-{i}",p,15),))
            for p in ("p","q","r") for i in range(n)}
        groups=factor(index_view(ts),("p","q","r"))
        slots=sum(len(g) for _,gs in groups for g in gs)
        count=sum(__import__("math").prod(map(len,gs)) for _,gs in groups)
        assert count==4*n**3 and slots==12*n
        if n<=16: assert len(expand(groups))==count
        f.append({"alternatives_per_role":n,"factor_identity_slots":slots,"explicit_witness_tuples":count})
    return {"chain":out,"witness_factorization":f,"counts_not_timings":True}

if __name__=="__main__":
    print(json.dumps({"scope":"synthetic indexed frontier reference; not Memoria",
                      "correctness":small_suite(),"scaling":scaling()},sort_keys=True,indent=2))
