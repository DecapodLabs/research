#!/usr/bin/env python3
"""Deterministic synthetic scaling model for enterprise repository estates (F3/F7).

Standard library only (Python 3.10+). Run:
  python3 -I -B reproduction/scaling_model.py --check
to verify exact byte-for-byte agreement with scaling_model.json, or omit
--check to regenerate it.

Explicit boundary: this is an analytical and deterministic computational model
using canonical Decapod record shapes, NOT a measured production deployment or
benchmark of host hardware latency.
"""

from __future__ import annotations

import argparse
from collections import deque
import json
from math import ceil, log2
from pathlib import Path
import random
import runpy

HERE = Path(__file__).resolve().parent
RESULT = HERE / "scaling_model.json"
MONITOR = runpy.run_path(str(HERE / "monitor.py"))
SEED = 20270101

# Four heterogeneous 6-check repository policy posets (naturally labeled, verified via monitor.py):
# 1. serial_chain_6: 0<1<2<3<4<5 -> 7 ideals
# 2. diamond_join_6: (0,1,2 parallel) -> 3 -> (4,5 parallel) -> verified ideals
# 3. two_pipelines_3x2: two disjoint chains of length 3 -> 4*4 = 16 ideals
# 4. three_pipelines_2x3: three disjoint chains of length 2 -> 3^3 = 27 ideals
POLICY_ARCHETYPES: dict[str, tuple[int, ...]] = {
    "serial_chain_6": (0, 1, 3, 7, 15, 31),
    "diamond_join_6": (0, 0, 0, 7, 15, 15),
    "two_pipelines_3x2": (0, 1, 3, 0, 8, 24),
    "three_pipelines_2x3": (0, 1, 0, 4, 0, 16),
}


def canonical_authoritative_repo_bytes(repo_idx: int, policy_name: str, active_tasks: int = 2) -> int:
    """Exact byte length of canonical JSON authoritative state per repository."""
    record = {
        "schema_version": "decapod.governance-estate-unit.v1",
        "repo_id": f"repo-{repo_idx:04d}",
        "policy_archetype": policy_name,
        "base_commit": f"{repo_idx:040x}",
        "effective_candidate": f"{(repo_idx + 1):040x}",
        "policy_digest": f"{(repo_idx + 2):064x}",
        "org_overlay_digest": f"{7:064x}",
        "custody_generation": 1,
        "active_tasks": [
            {
                "task_id": f"task_{repo_idx:04d}_{t}",
                "custodian_role": "employee" if t == 0 else "contractor",
                "obligations_completed": [0, 1],
                "obligations_open": [2, 3, 4, 5],
            }
            for t in range(active_tasks)
        ],
    }
    return len(json.dumps(record, separators=(",", ":"), sort_keys=True).encode("utf-8"))


def canonical_projection_repo_bytes(repo_idx: int, policy_name: str) -> int:
    """Exact byte length of a non-authoritative read-only projection per repository."""
    proj = {
        "authoritative": False,
        "repo_id": f"repo-{repo_idx:04d}",
        "policy_archetype": policy_name,
        "readiness": "not_proven",
        "open_obligation_count": 4,
    }
    return len(json.dumps(proj, separators=(",", ":"), sort_keys=True).encode("utf-8"))


def build_edges(topology: str, k: int, cluster_size: int = 4) -> list[tuple[int, int]]:
    """Directed dependency edges u -> v meaning a change in u can affect v."""
    edges: list[tuple[int, int]] = []
    if topology == "disconnected_clusters":
        for start in range(0, k, cluster_size):
            end = min(start + cluster_size, k)
            # Small chain inside each cluster; zero edges across clusters.
            for u in range(start, end - 1):
                edges.append((u, u + 1))
    elif topology == "star_org_overlay":
        # Repo 0 represents shared org overlay/policy change; leaf repos have no cross-edges.
        for v in range(1, k):
            edges.append((0, v))
    elif topology == "path_pipeline":
        for u in range(k - 1):
            edges.append((u, u + 1))
    elif topology == "hub_and_spoke_shared_lib":
        # Shared core library at node 0 depended on by all consumers 1..k-1.
        for v in range(1, k):
            edges.append((0, v))
    elif topology == "dense_coupled_cluster":
        for u in range(k):
            for v in range(k):
                if u != v:
                    edges.append((u, v))
    else:
        raise ValueError(f"Unknown topology: {topology}")
    return edges


def affected_counts(k: int, edges: list[tuple[int, int]]) -> tuple[int, int, int]:
    """Return (sum_affected, max_affected, min_affected) over all k single-node changes."""
    adj: list[list[int]] = [[] for _ in range(k)]
    for u, v in edges:
        adj[u].append(v)
    total = 0
    max_a = 0
    min_a = k
    for src in range(k):
        seen = {src}
        q = deque([src])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        c = len(seen)
        total += c
        max_a = max(max_a, c)
        min_a = min(min_a, c)
    return total, max_a, min_a


def evaluate_estate(
    topology: str,
    k: int,
    ideal_counts: dict[str, int],
    rng: random.Random,
) -> dict:
    names = sorted(POLICY_ARCHETYPES)
    assigned = [names[(i + rng.randint(0, len(names) - 1)) % len(names)] for i in range(k)]
    edges = build_edges(topology, k)
    sum_aff, max_aff, min_aff = affected_counts(k, edges)

    # Logical state cardinality (log2 exact upper bound via component / boundary model):
    # - disconnected_clusters: independent clusters; within each cluster of c repos with
    #   (c-1) directed edges and 2-variant interface contract per edge -> +1 bit per edge.
    # - star_org_overlay: 1 shared org policy epoch boundary (2 states = 1 bit) x prod(m_j).
    # - path_pipeline: k-1 interface bindings (2 variants each) x prod(m_j).
    # - hub_and_spoke_shared_lib: 1 hub interface variant (2 states = 1 bit) x prod(m_j).
    # - dense_coupled_cluster: ordered pair couplings k*(k-1) bits + local states.
    local_log2 = sum(log2(ideal_counts[p]) for p in assigned)
    if topology == "disconnected_clusters":
        boundary_bits = len(edges)
        components = ceil(k / 4)
    elif topology in ("star_org_overlay", "hub_and_spoke_shared_lib"):
        boundary_bits = 1 if k > 1 else 0
        components = 1
    elif topology == "path_pipeline":
        boundary_bits = max(0, k - 1)
        components = 1
    elif topology == "dense_coupled_cluster":
        boundary_bits = len(edges)
        components = 1
    else:
        raise ValueError(topology)

    total_log2_upper = local_log2 + boundary_bits
    auth_bytes = sum(canonical_authoritative_repo_bytes(i, p) for i, p in enumerate(assigned))
    proj_bytes = sum(canonical_projection_repo_bytes(i, p) for i, p in enumerate(assigned))

    # Workforce/principal distribution (disjoint scoped roles, no single global agent grant)
    principals = {
        "employees_team_scoped": max(1, ceil(k / 4)),
        "contractors_cluster_scoped": max(1, ceil(k / 8)),
        "external_vendors_repo_scoped": max(1, ceil(k / 16)),
        "verifier_workloads_scoped": max(1, ceil(k / 4)),
    }

    return {
        "topology": topology,
        "repositories": k,
        "components": components,
        "dependency_edges": len(edges),
        "boundary_bits_upper": boundary_bits,
        "local_state_log2_sum": round(local_log2, 4),
        "global_state_log2_upper": round(total_log2_upper, 4),
        "global_fixed_width_bits_upper": ceil(total_log2_upper),
        "authoritative_bytes_total": auth_bytes,
        "authoritative_bytes_per_repo_mean": round(auth_bytes / k, 2),
        "projection_bytes_total": proj_bytes,
        "projection_bytes_per_repo_mean": round(proj_bytes / k, 2),
        "single_repo_change_affected_repos_mean": round(sum_aff / k, 4),
        "single_repo_change_affected_repos_min": min_aff,
        "single_repo_change_affected_repos_max": max_aff,
        "single_repo_change_blast_fraction_mean": round((sum_aff / k) / k, 6),
        "policy_distribution": {p: assigned.count(p) for p in names},
        "principals": principals,
    }


def run_model() -> dict:
    # Verify archetype ideal counts independently via monitor.py
    ideal_counts = {}
    for name, pred in POLICY_ARCHETYPES.items():
        states, trans, labels = MONITOR["explore"](pred)
        classes, _ = MONITOR["minimize"](trans, labels)
        closed = MONITOR["ideals"](pred)
        assert len(states) == classes == len(closed), (name, len(states), classes, len(closed))
        ideal_counts[name] = classes

    rng = random.Random(SEED)
    rows = []
    for topology in (
        "disconnected_clusters",
        "star_org_overlay",
        "path_pipeline",
        "hub_and_spoke_shared_lib",
    ):
        for k in (1, 4, 16, 64, 256, 1024):
            rows.append(evaluate_estate(topology, k, ideal_counts, rng))
    for k in (2, 3, 4, 6):
        rows.append(evaluate_estate("dense_coupled_cluster", k, ideal_counts, rng))

    return {
        "study": "DL-RES-008",
        "kind": "synthetic_scaling_model",
        "production_deployment_measured": False,
        "seed": SEED,
        "policy_archetype_ideals": ideal_counts,
        "notes": (
            "Logical state cardinality is multiplicative across independent components, "
            "so fixed-width logical bits and canonical per-repo authoritative bytes scale "
            "additively O(k), while recomputation blast radius is governed by the "
            "dependency graph's reachable affected set rather than total estate size k. "
            "Synthetic analytical model only; no production runtime throughput is claimed."
        ),
        "scenarios": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify against scaling_model.json")
    args = parser.parse_args()
    payload = run_model()
    encoded = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if args.check:
        if not RESULT.exists() or RESULT.read_bytes() != encoded:
            raise SystemExit("FAIL: scaling_model.json is missing or differs from replay")
        print("PASS: byte-for-byte replay of scaling_model.json (28 estate scenarios verified)")
        return 0
    RESULT.write_bytes(encoded)
    print(f"Wrote {RESULT.name} ({len(encoded)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
