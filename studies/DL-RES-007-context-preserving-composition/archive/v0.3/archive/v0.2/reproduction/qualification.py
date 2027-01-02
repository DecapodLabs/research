#!/usr/bin/env python3
"""DL-RES-007 v0.2 synthetic qualification; stdlib only, Git CLI for transport.

This is a reference simulator and Git-backed prototype, NOT Memoria.
Run: python3 reproduction/qualification.py
"""
from collections import defaultdict
from dataclasses import asdict, dataclass
from itertools import combinations, permutations, product
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
import random
import subprocess
import tempfile

U = ("dev:v1", "dev:v2", "prod:v1", "prod:v2")
FULL = (1 << len(U)) - 1

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()

def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()

@dataclass(frozen=True, order=True)
class Record:
    id: str
    fact: str
    scope: int
    deps: tuple = ()
    withdraw: str = ""

@dataclass(frozen=True, order=True)
class Tx:
    id: str
    writer: str
    records: tuple

def wire(t):
    return asdict(t)

def decode(data):
    d = json.loads(data)
    return Tx(d["id"], d["writer"], tuple(Record(r["id"], r["fact"], r["scope"],
                                               tuple(r["deps"]),r["withdraw"]) for r in d["records"]))

def external_deps(t):
    local = {r.id for r in t.records}
    return {d for r in t.records for d in r.deps} - local

def valid(t):
    ids = {r.id for r in t.records}
    if not t.id or not t.writer or not ids or len(ids) != len(t.records):
        return False
    # Internal evidence dependencies must be acyclic. Withdrawal is terminal.
    local = {r.id:r for r in t.records}
    while local:
        ready = [i for i,r in local.items() if not (set(r.deps)&local.keys())]
        if not ready: return False
        for i in ready:
            r=local.pop(i)
            if (r.withdraw and (r.scope or r.fact or r.withdraw not in r.deps
                                 or r.withdraw in ids)) or (
                not r.withdraw and (not r.fact or not 0 < r.scope <= FULL)):
                return False
    return not any(d in ids and next(x for x in t.records if x.id==d).withdraw
                   for r in t.records for d in r.deps)

def candidates(log):
    by_tx=defaultdict(set)
    by_record=defaultdict(set)
    for t in log:
        by_tx[t.id].add(t)
        for r in t.records:
            by_record[r.id].add(t)
    return {t for t in log if valid(t) and len(by_tx[t.id])==1
            and all(len(by_record[r.id])==1 for r in t.records)}

def materialize(log):
    """Transaction atomic admission; no partial visibility of sibling records."""
    remaining=candidates(log); accepted={}; txids=set()
    while True:
        ready={t for t in remaining if external_deps(t)<=accepted.keys()
               and all(not accepted[d].withdraw for d in external_deps(t))}
        if not ready: break
        for t in ready:
            txids.add(t.id)
            accepted.update((r.id,r) for r in t.records)
        remaining -= ready
    dead={r.withdraw for r in accepted.values() if r.withdraw}
    while True:
        more={r.id for r in accepted.values() if not r.withdraw and set(r.deps)&dead}
        if more<=dead: break
        dead|=more
    live={i:r for i,r in accepted.items() if not r.withdraw and i not in dead}
    return txids,accepted,live

def effective(live):
    out={}
    while len(out)<len(live):
        ready=[r for r in live.values() if r.id not in out and set(r.deps)<=out.keys()]
        assert ready
        for r in ready:
            mask=r.scope
            for d in r.deps: mask &= out[d]
            out[r.id]=mask
    return out

def witnesses(log, facts):
    _,_,live=materialize(log)
    masks=effective(live)
    # Factorized context-indexed candidate sets. Explicit witness tuples for validation.
    by_world=[]
    for w in range(len(U)):
        groups=[sorted(r.id for r in live.values() if r.fact==f and masks[r.id]&(1<<w)) for f in facts]
        by_world.append((w,tuple(tuple(g) for g in groups)))
    return {(w,ids) for w,groups in by_world for ids in product(*groups)}

def brute_oracle(log,facts):
    """Independently enumerate legal transaction orders; recursive per-world evidence check."""
    by_tx=defaultdict(set); by_rec=defaultdict(set)
    for t in log:
        by_tx[t.id].add(t)
        for r in t.records: by_rec[r.id].add(t)
    eligible=[t for t in log if valid(t) and len(by_tx[t.id])==1
              and all(len(by_rec[r.id])==1 for r in t.records)]
    possible=[]
    for n in range(len(eligible)+1):
        for seq in permutations(eligible,n):
            rs={}; ok=True
            for t in seq:
                local={r.id for r in t.records}
                needed={d for r in t.records for d in r.deps if d not in local}
                if not all(d in rs and not rs[d].withdraw for d in needed):
                    ok=False; break
                rs.update((r.id,r) for r in t.records)
            if ok: possible.append(rs)
    union={i:r for rs in possible for i,r in rs.items()}
    removed={r.withdraw for r in union.values() if r.withdraw}
    def supports(i,w):
        r=union[i]
        return not r.withdraw and i not in removed and bool(r.scope&(1<<w)) and all(supports(d,w) for d in r.deps)
    ans={(w,ids) for w in range(len(U)) for ids in product(*(
        sorted(i for i,r in union.items() if r.fact==f and supports(i,w)) for f in facts))}
    return union,ans

def signature(log):
    txs,accepted,live=materialize(log)
    return digest({"received":[wire(t) for t in sorted(log)],"admitted":sorted(txs),
        "historical_records":sorted(accepted),"live":sorted(live),
        "effective":effective(live),"witnesses":sorted(witnesses(log,("p","q")))})

def fixtures():
    a=Tx("ta","a",(Record("p","p",0b0011),Record("s","s",0b1111,("p",))))
    b=Tx("tb","b",(Record("q","q",0b1100),))
    c=Tx("tc","c",(Record("q2","q",0b0010),Record("r","r",0b1111,("q2","p"))))
    d=Tx("td","b",(Record("wd","",0,("p",),"p"),))
    return a,b,c,d

def exhaustive():
    masks=range(1,FULL+1)
    false_flat=0; false_marginal=0; pairwise_false=0
    def marginal(m):
        active=[U[i].split(":") for i in range(len(U)) if m&(1<<i)]
        env={x[0] for x in active}; version={x[1] for x in active}
        return sum(1<<i for i,x in enumerate(U) if x.split(":")[0] in env and x.split(":")[1] in version)
    for a,b in product(masks,repeat=2):
        exact=bool(a&b)
        false_flat += not exact
        false_marginal += bool(marginal(a)&marginal(b)) and not exact
    for a,b,c in product(masks,repeat=3):
        pairwise_false += bool(a&b and a&c and b&c) and not bool(a&b&c)
    assert false_flat>0 and false_marginal>0 and pairwise_false>0
    # Three-way Helly boundary, every pair overlaps but three-way intersection is empty.
    assert (3&6 and 3&5 and 6&5) and not (3&6&5)
    a,b,c,d=fixtures()
    schedule_count=prefix_count=atomic_blocked=0
    results=set()
    for seq in permutations((a,b,c,d)):
        log=set()
        for t in seq:
            log.add(t); txs,accepted,live=materialize(log)
            oracle_history,oracle_witness=brute_oracle(log,("p","q"))
            assert accepted==oracle_history
            assert witnesses(log,("p","q"))==oracle_witness
            assert signature(log)==signature(log|{t})
            for part in log:
                ids={r.id for r in part.records}
                assert ids<=accepted.keys() or not ids&accepted.keys()
            if c in log and a not in log:
                assert "q2" not in accepted and "r" not in accepted
                atomic_blocked+=1
            prefix_count+=1
        assert "p" in accepted and "p" not in live and "r" not in live
        results.add(signature(log));schedule_count+=1
    assert len(results)==1
    # Record/transaction equivocation blocks the whole envelope, not a single member.
    bad=Tx("tc","c",(Record("q2","q",0b1000),Record("r","r",0b1111,("q2","p"))))
    for seq in permutations((a,c,bad)):
        assert set(materialize(set(seq))[1])=={"p","s"}
    # Every nonempty exact scope has distinct singleton-probe signature.
    probe_sigs={tuple(bool(m&(1<<i)) for i in range(len(U))) for m in masks}
    assert len(probe_sigs)==len(tuple(masks))
    return {"context_count":len(U),"ordered_scope_pairs":225,"flat_false_positive_pairs":false_flat,
            "marginal_false_positive_pairs":false_marginal,"ordered_scope_triples":3375,
            "pairwise_only_false_positive_triples":pairwise_false,"singleton_signature_count":len(probe_sigs),
            "transaction_schedules":schedule_count,"prefix_checks":prefix_count,
            "dependency_blocked_prefixes":atomic_blocked,"oracle_mismatches":0,
            "equivocation_schedules":6,"logical_digest":next(iter(results))}

def randomized():
    rng=random.Random(7007); schedules=0; mismatches=0; partial=0
    for trial in range(128):
        # Eight transactions with a generated acyclic prerequisite graph; some carry two records.
        ts=[]; ids=[]
        for i in range(8):
            r_id=f"r{i}"
            deps=tuple(sorted(rng.sample(ids,min(len(ids),rng.randrange(3)))))
            rs=[Record(r_id,rng.choice(("p","q","r")),rng.randrange(1,16),deps)]
            if i%3==0: rs.append(Record(f"aux{i}","support",15,(r_id,)))
            ts.append(Tx(f"t{i}",str(i%3),tuple(rs))); ids.extend(r.id for r in rs)
        canonical_final=signature(set(ts))
        for _ in range(16):
            order=ts[:];rng.shuffle(order); log=set()
            for t in order:
                log.add(t)
                _,accepted,_=materialize(log)
                for x in log:
                    group={r.id for r in x.records}
                    partial+=bool(group&accepted.keys()) and not group<=accepted.keys()
            mismatches+=signature(log)!=canonical_final;schedules+=1
    assert mismatches==partial==0
    return {"seed":7007,"generated_histories":128,"schedules":schedules,
            "final_digest_mismatches":mismatches,"partial_admissions":partial}

def git(cwd,*args,data=None,check=True):
    p=subprocess.run(["git", "-C",str(cwd),*args], input=data, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE,check=check,env={**os.environ,
                     "GIT_AUTHOR_NAME":"Reference Writer","GIT_AUTHOR_EMAIL":"reference@invalid",
                     "GIT_COMMITTER_NAME":"Reference Writer","GIT_COMMITTER_EMAIL":"reference@invalid",
                     "GIT_AUTHOR_DATE":"2027-01-01T00:00:00Z","GIT_COMMITTER_DATE":"2027-01-01T00:00:00Z"})
    return p.stdout.decode().strip()

def append(cwd,ref,t,expected=None):
    old=git(cwd,"rev-parse","--verify",ref,check=False) or None
    if expected is not None and old!=expected: return False
    payload=canonical(wire(t)); env=canonical({"payload_sha256":hashlib.sha256(payload).hexdigest(),
                                               "transaction":wire(t)})
    blob=git(cwd,"hash-object","-w","--stdin",data=env)
    tree=git(cwd,"mktree",data=f"100644 blob {blob}\ttx.json\n".encode())
    args=["commit-tree",tree,"-m",t.id]+(["-p",old] if old else [])
    commit=git(cwd,*args)
    p=subprocess.run(["git","-C",str(cwd),"update-ref",ref,commit,old or "0"*40],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return p.returncode==0

def read_frontier(cwd,refs):
    log=set()
    for oid in refs:
        for commit in git(cwd,"rev-list",oid).splitlines():
            e=json.loads(git(cwd,"show",f"{commit}:tx.json"))
            assert hashlib.sha256(canonical(e["transaction"])).hexdigest()==e["payload_sha256"]
            log.add(decode(canonical(e["transaction"])))
    return log

def git_experiment():
    a,b,c,d=fixtures(); final=set((a,b,c,d)); expected=signature(final)
    with tempfile.TemporaryDirectory(prefix="dl-res-007-") as td:
        root=Path(td);origin=root/"origin.git";origin.mkdir();git(origin,"init","--bare","--object-format=sha1")
        writers={name:root/name for name in "abc"}
        for path in writers.values():
            path.mkdir();git(path,"init","--object-format=sha1")
            git(path,"remote","add","origin",str(origin))
        for name,tx in (("a",a),("b",b),("c",c)):
            assert append(writers[name],"refs/memoria/writers/"+name,tx)
        # independent concurrent subprocess push from three disjoint local repos
        def push(name):
            r="refs/memoria/writers/"+name
            git(writers[name],"push","origin",r+":"+r);return name
        with ThreadPoolExecutor(3) as pool: assert sorted(pool.map(push,"abc"))==list("abc")
        ref="refs/memoria/writers/b";before=git(writers["b"],"rev-parse",ref)
        assert append(writers["b"],ref,d,expected=before)
        # Actual Git CAS failure, not merely a caller-side stale precheck.
        current=git(writers["b"],"rev-parse",ref)
        stale=subprocess.run(["git","-C",str(writers["b"]),"update-ref",ref,before,before],
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        assert stale.returncode!=0 and git(writers["b"],"rev-parse",ref)==current
        push("b")
        # Replay identical transaction bytes in a distinct commit; the logical event set remains one.
        assert append(writers["a"],"refs/memoria/writers/a",a)
        push("a")
        # Persist an object without updating any ref; unreachable objects must not be accepted.
        staged=git(writers["c"],"hash-object","-w","--stdin",data=b"unpublished fixture")
        assert staged not in git(writers["c"],"rev-list","--objects","--all")
        hashes=set(); distinct_commit_frontiers=set(); prefix_checks=0
        for n,order in enumerate(permutations("abc")):
            reader=root/f"reader{n}";reader.mkdir();git(reader,"init","--object-format=sha1")
            git(reader,"remote","add","origin",str(origin));frontier=[]
            for name in order:
                ref="refs/memoria/writers/"+name
                git(reader,"fetch","--no-tags","origin",ref+":"+ref)
                frontier.append(git(reader,"rev-parse",ref))
                read=read_frontier(reader,frontier)
                expected_read=set()
                for arrived in order[:len(frontier)]:
                    expected_read.update({"a":(a,),"b":(b,d),"c":(c,)}[arrived])
                assert read==expected_read
                hist,ws=brute_oracle(read,("p","q"))
                assert materialize(read)[1]==hist and witnesses(read,("p","q"))==ws
                prefix_checks+=1
            retrieved=read_frontier(reader,frontier)
            assert retrieved==final
            hashes.add(signature(retrieved));distinct_commit_frontiers.add(tuple(sorted(frontier)))
            assert not git(reader,"show-ref","--verify","refs/heads/main",check=False)
        assert hashes=={expected}
        assert len(distinct_commit_frontiers)==1
    return {"independent_writer_repositories":3,"concurrent_pushes":3,"fresh_readers":6,
            "fetch_orders":6,"verified_final_logical_digests":len(hashes),
            "stale_local_CAS_rejections":1,"writes_to_main":0,
            "duplicate_transaction_replay":1,"unpublished_object_fixture":1,
            "pinned_frontier_prefix_checks":prefix_checks,
            "git_version":subprocess.check_output(["git","--version"],text=True).strip(),
            "logical_digest":expected}

def main():
    print(json.dumps({"scope":"synthetic reference and real local Git transport; not Memoria",
                     "exhaustive":exhaustive(),"randomized":randomized(),"git_transport":git_experiment()},
                    indent=2,sort_keys=True))
if __name__=="__main__":main()
