#!/usr/bin/env python3
"""Synthetic event-trace checker; not a Memoria driver, proof, or timing benchmark."""
import copy
import itertools
import json

OPS = {"a": {"a1", "a2"}, "b": {"b1"}, "c": {"c1"}}
POLICY = {"a": None, "b": None, "c": ("target", "v0")}

def check(events):
    """Validate named fixture operations against independently observed state snapshots.

    'observe' snapshots come from a trusted test reader, never from a response.
    Local state is per durable store, remote publish is per writer lane.
    This fixture assumes no deletion/retention and one immutable op per member.
    """
    errors = set()
    local, remote, accepted = {}, {}, {}
    seen, retired = set(), set()
    accepted_snapshots = set()
    current = {"target": "v0"}
    sessions = {}
    def err(x): errors.add(x)
    for e in events:
        kind = e["event"]
        if kind == "observe":
            store = e["store"]
            after = {}
            for op, members in e["members"].items():
                s = set(members)
                if len(s) != len(members): err("duplicate_member")
                if op not in OPS or s != OPS[op]:
                    err("partial_or_wrong_members")
                after[op] = s
            if e["stage"] == "local":
                old = local.get(store, {})
                if not old.keys() <= after.keys(): err("lost_local_durable")
                local[store] = after
            elif e["stage"] == "writer":
                old = remote.get(store, {})
                if not old.keys() <= after.keys(): err("lost_writer_publication")
                remote[store] = after
            elif e["stage"] == "accepted":
                old = accepted.get(store, {})
                if not old.keys() <= after.keys(): err("lost_accepted_history")
                for op in after.keys() - old.keys():
                    if not any(x.get(op) == OPS.get(op) for x in remote.values()):
                        err("accept_without_verified_publication")
                    condition = POLICY.get(op)
                    if condition:
                        key, expected = condition
                        if current.get(key) != expected: err("stale_condition")
                        current[key] = "v1"
                accepted[store] = after
                seen.update(after)
                accepted_snapshots.add(frozenset(after))
            else: err("unknown_stage")
        elif kind == "intervening_authority_change":
            # Explicit trusted test action, not an unverified command reply.
            current[e["target"]] = e["version"]
        elif kind == "ack":
            op, stage, store = e["op"], e["stage"], e["store"]
            stage_maps = {"local": local, "writer": remote, "accepted": accepted}
            if stage not in stage_maps or stage_maps[stage].get(store, {}).get(op) != OPS.get(op):
                err("premature_or_wrong_ack")
        elif kind == "withdraw":
            retired.add(e["op"])
        elif kind == "read":
            # Named authoritative accepted snapshot, not just returned hits.
            delivered = set(e["history"])
            frontier = set(e["frontier"])
            live = set(e["live"])
            session = e["session"]
            floor = set(e.get("floor", []))
            if e["status"] == "ok":
                if not floor <= frontier or not sessions.get(session, set()) <= frontier:
                    err("read_frontier_regression")
                if not delivered <= frontier or not frontier <= seen or frozenset(frontier) not in accepted_snapshots:
                    err("unverified_read_frontier")
                if not live <= delivered or live & retired:
                    err("stale_or_unbound_live_claim")
                sessions[session] = frontier
            elif e["status"] not in {"incomplete", "pending", "unsupported"}:
                err("unknown_read_status")
        else: err("unknown_event")
    return sorted(errors)

def obs(stage, store, ops):
    return {"event":"observe","stage":stage,"store":store,
            "members":{o:sorted(OPS[o]) for o in ops}}

def ack(op,stage,store):
    return {"event":"ack","op":op,"stage":stage,"store":store}

def read(f, live=None, floor=(), status="ok"):
    return {"event":"read","session":"reader","history":list(f),"frontier":list(f),
            "live":list(f if live is None else live),"floor":list(floor),"status":status}

def valid():
    return [obs("local","disk-a",["a"]),ack("a","local","disk-a"),
            obs("local","disk-b",["b"]),ack("b","local","disk-b"),
            obs("writer","lane-a",["a"]),ack("a","writer","lane-a"),
            obs("writer","lane-b",["b"]),obs("accepted","shared",["a","b"]),
            ack("a","accepted","shared"),ack("b","accepted","shared"),
            read(["a","b"],floor=["a"]),{"event":"withdraw","op":"a"},
            read(["a","b"],live=["b"],floor=["a"]),
            read(["b"],status="incomplete",floor=["a","b"])]

def terminal(e):
    # Deliberately weak comparator: final accepted operation IDs and membership.
    last=[x for x in e if x["event"]=="observe" and x["stage"]=="accepted"]
    return last[-1]["members"] if last else {}

def main():
    baseline=valid()
    assert not check(baseline)
    attacks={}
    def mutate(name, f, expected):
        trace=copy.deepcopy(baseline); f(trace); got=check(trace)
        assert expected in got, (name,got)
        assert terminal(trace)==terminal(baseline), name
        attacks[name]=got
    mutate("premature_ack",lambda t:t.insert(0,ack("a","local","disk-a")),"premature_or_wrong_ack")
    mutate("lost_acknowledged_local",lambda t:t.insert(2,obs("local","disk-a",[])),"lost_local_durable")
    mutate("partial_accepted_prefix",lambda t:t.insert(7,{"event":"observe","stage":"accepted","store":"shared","members":{"a":["a1"]}}),"partial_or_wrong_members")
    mutate("unpublished_acceptance",lambda t:t.insert(0,obs("accepted","shared",["a"])),"accept_without_verified_publication")
    mutate("duplicate_membership",lambda t:t.insert(7,{"event":"observe","stage":"accepted","store":"shared","members":{"a":["a1","a1","a2"]}}),"duplicate_member")
    mutate("lost_accepted_prefix",lambda t:t.__setitem__(slice(10,10),[obs("accepted","shared",["b"]),obs("accepted","shared",["a","b"])]),"lost_accepted_history")
    mutate("lost_writer_publication",lambda t:t.insert(6,obs("writer","lane-a",[])),"lost_writer_publication")
    mutate("stale_successful_read",lambda t:t.insert(11,read(["b"],floor=["a","b"])),"read_frontier_regression")
    mutate("invented_subfrontier",lambda t:t.insert(10,read(["a"])),"unverified_read_frontier")
    mutate("withdrawn_claim_resurrection",lambda t:t.insert(12,read(["a","b"],live=["a","b"])),"stale_or_unbound_live_claim")
    # Conditional mutation control: change authority after staging, before acceptance.
    cond=[obs("local","disk-c",["c"]),obs("writer","lane-c",["c"]),
          {"event":"intervening_authority_change","target":"target","version":"v2"},
          obs("accepted","shared",["c"])]
    assert "stale_condition" in check(cond)
    assert not check(cond[:2]+cond[3:])
    # Separate writer event order does not matter when per-lane stages are respected.
    paths=[[obs("local","disk-a",["a"]),ack("a","local","disk-a"),obs("writer","lane-a",["a"])],
           [obs("local","disk-b",["b"]),ack("b","local","disk-b"),obs("writer","lane-b",["b"])]]
    count=0
    for slots in itertools.combinations(range(6),3):
        ai=bi=0; trace=[]
        for i in range(6):
            lane=0 if i in slots else 1
            j=ai if lane==0 else bi
            trace.append(paths[lane][j])
            if lane==0: ai+=1
            else: bi+=1
        trace += [obs("accepted","shared",["a","b"]),read(["a","b"])]
        assert not check(trace)
        count+=1
    print(json.dumps({"scope":"synthetic trace checker; not native Memoria",
        "valid_interleavings":count,"same_terminal_state_mutations_detected":len(attacks),
        "mutations":attacks,"stale_conditional_control_detected":True},sort_keys=True,indent=2))
if __name__=="__main__": main()
