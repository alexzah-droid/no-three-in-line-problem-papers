#!/usr/bin/env python3
"""Step 2 (Exact Profiles), Step 3a (r=0, r=1 with Method A & B), and Step 4a (1-for-1 swaps)."""
import json
import math
import os
import time
from collections import Counter, defaultdict

BASE = "/workspace/c148-structural-research"
N = 75


def collinear(a, b, c) -> bool:
    return (b[0] - a[0]) * (c[1] - a[1]) == (b[1] - a[1]) * (c[0] - a[0])


def compute_blocking_pairs(pts):
    """Exact E_p for every free cell p in {0..74}^2 \ S."""
    pts = [tuple(p) for p in pts]
    pts_set = set(pts)
    m = len(pts)
    E_p = {}
    for x in range(N):
        for y in range(N):
            if (x, y) not in pts_set:
                E_p[(x, y)] = []

    for i in range(m):
        x1, y1 = pts[i]
        for j in range(i + 1, m):
            x2, y2 = pts[j]
            dx = x2 - x1
            dy = y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            sx = dx // g
            sy = dy // g
            # Walk forward from (x1, y1)
            x, y = x1 + sx, y1 + sy
            while 0 <= x < N and 0 <= y < N:
                if (x, y) != (x2, y2):
                    assert (x, y) not in pts_set, "Input S has collinear triple!"
                    E_p[(x, y)].append((i, j))
                x += sx
                y += sy
            # Walk backward from (x1, y1)
            x, y = x1 - sx, y1 - sy
            while 0 <= x < N and 0 <= y < N:
                assert (x, y) not in pts_set, "Input S has collinear triple!"
                E_p[(x, y)].append((i, j))
                x -= sx
                y -= sy
    return E_p


def exact_mvc_size(edges):
    """Exact minimum vertex cover size for a small graph given as list of (u, v) pairs."""
    if not edges:
        return 0, []
    # Deduplicate edges
    ed = sorted(set((min(u, v), max(u, v)) for u, v in edges))
    # Build adjacency
    adj = defaultdict(set)
    for u, v in ed:
        adj[u].add(v)
        adj[v].add(u)

    # Branch on highest-degree vertex
    def solve(rem_edges):
        if not rem_edges:
            return 0, []
        deg = Counter()
        for u, v in rem_edges:
            deg[u] += 1
            deg[v] += 1
        # Pick vertex of max degree
        v, d = deg.most_common(1)[0]
        if d == 1:
            # Disjoint matching
            cover = [e[0] for e in rem_edges]
            return len(rem_edges), cover
        # Branch 1: include v
        e1 = [e for e in rem_edges if e[0] != v and e[1] != v]
        c1, s1 = solve(e1)
        # Branch 2: exclude v -> must include all neighbors of v
        nbrs = set()
        for a, b in rem_edges:
            if a == v:
                nbrs.add(b)
            elif b == v:
                nbrs.add(a)
        e2 = [e for e in rem_edges if e[0] not in nbrs and e[1] not in nbrs]
        c2, s2 = solve(e2)
        if 1 + c1 <= len(nbrs) + c2:
            return 1 + c1, [v] + s1
        else:
            return len(nbrs) + c2, list(nbrs) + s2

    return solve(ed)


def run_config(name, cfg):
    t0 = time.time()
    pts = [tuple(p) for p in cfg["points"]]
    pts_set = set(pts)
    row_cnt = Counter(x for x, y in pts)
    col_cnt = Counter(y for x, y in pts)
    def_rows = {r for r in range(N) if row_cnt[r] < 2}
    def_cols = {c for c in range(N) if col_cnt[c] < 2}

    E_p = compute_blocking_pairs(pts)
    assert len(E_p) == N * N - len(pts)

    # Profile decomposition
    b_dist = Counter()
    b_axis_dist = Counter()
    b_obl_dist = Counter()
    by_region = defaultdict(Counter)  # region -> b(p) counter
    by_region_obl = defaultdict(Counter)

    b_vals = {}
    for p, pairs in E_p.items():
        b = len(pairs)
        b_vals[p] = b
        b_ax = 0
        b_ob = 0
        for i, j in pairs:
            if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1]:
                b_ax += 1
            else:
                b_ob += 1
        assert b_ax + b_ob == b
        b_dist[b] += 1
        b_axis_dist[b_ax] += 1
        b_obl_dist[b_ob] += 1
        reg = (
            "def_rc" if (p[0] in def_rows and p[1] in def_cols) else
            "def_r"  if (p[0] in def_rows) else
            "def_c"  if (p[1] in def_cols) else
            "full_rc"
        )
        by_region[reg][b] += 1
        by_region_obl[reg][b_ob] += 1

    P_r_sizes = {}
    for r in range(16):
        P_r_sizes[str(r)] = sum(cnt for b, cnt in b_dist.items() if b <= r)

    # --- Step 3a: r = 0 ---
    P0 = sorted(p for p, b in b_vals.items() if b == 0)
    assert len(P0) == 0, f"{name} has a 149-point extension at r=0: {P0}"
    # Export r=0 certificate: for every free cell, one witness pair (and for cells in def_rc, ALL pairs)
    cert_r0 = {
        "config": name,
        "r": 0,
        "result": "UNSAT",
        "num_free_cells": len(E_p),
        "min_b": min(b_vals.values()),
        "def_rc_cells_all_pairs": [
            {"p": list(p), "b": len(E_p[p]), "pairs": [[list(pts[i]), list(pts[j])] for i, j in E_p[p]]}
            for p in sorted(E_p.keys()) if p[0] in def_rows and p[1] in def_cols
        ],
        "one_witness_per_free_cell": [
            [p[0], p[1], E_p[p][0][0], E_p[p][0][1]]
            for p in sorted(E_p.keys())
        ],
    }
    with open(f"{BASE}/certificates/cert_r0_{name}.json", "w") as f:
        json.dump(cert_r0, f)

    # --- Step 3a: r = 1 Method A (direct removal enumeration) ---
    # Remove u = (ux, uy) in S. Residual capacities: row r has cap = 2 - row_cnt_rem[r], col c has cap = 2 - col_cnt_rem[c].
    # Any added point must lie in a row with cap >= 1 and col with cap >= 1.
    # For each u in S, candidate cells are ((def_rows | {ux}) x (def_cols | {uy})) \ (S \ {u})
    # Note: u itself is NOT in A (A is subset of G \ S, since removing u and adding u back doesn't increase size).
    methodA_pairs_checked = 0
    methodA_solutions = []
    methodA_reasons = Counter()
    for ui, (ux, uy) in enumerate(pts):
        cand_rows = sorted(def_rows | {ux})
        cand_cols = sorted(def_cols | {uy})
        rcap = {r: (2 - row_cnt[r] + (1 if r == ux else 0)) for r in cand_rows}
        ccap = {c: (2 - col_cnt[c] + (1 if c == uy else 0)) for c in cand_cols}
        cands = [(r, c) for r in cand_rows for c in cand_cols if (r, c) not in pts_set]
        # Filter cands that individually have no blocking pair in S \ {u}
        valid_single = []
        for p in cands:
            rem_pairs = [pair for pair in E_p[p] if pair[0] != ui and pair[1] != ui]
            if not rem_pairs:
                valid_single.append(p)
        # Check pairs of valid_single
        for a_idx in range(len(valid_single)):
            p1 = valid_single[a_idx]
            for b_idx in range(a_idx + 1, len(valid_single)):
                p2 = valid_single[b_idx]
                methodA_pairs_checked += 1
                if p1[0] == p2[0] and rcap[p1[0]] < 2:
                    methodA_reasons["row_cap"] += 1
                    continue
                if p1[1] == p2[1] and ccap[p1[1]] < 2:
                    methodA_reasons["col_cap"] += 1
                    continue
                # Check if any w in S \ {u} is collinear with p1, p2
                blocked_by_w = False
                for wi, w in enumerate(pts):
                    if wi == ui:
                        continue
                    if collinear(p1, p2, w):
                        blocked_by_w = True
                        break
                if blocked_by_w:
                    methodA_reasons["F_pair"] += 1
                else:
                    methodA_solutions.append((ui, p1, p2))

    # --- Step 3a: r = 1 Method B (Lemma 2 on P_1) ---
    P1 = sorted(p for p, b in b_vals.items() if b <= 1)
    methodB_solutions = []
    methodB_cert_pairs = []
    methodB_reasons = Counter()
    for i in range(len(P1)):
        p1 = P1[i]
        for j in range(i + 1, len(P1)):
            p2 = P1[j]
            # F({p1, p2})
            F = [wi for wi, w in enumerate(pts) if collinear(p1, p2, w)]
            F_set = set(F)
            # H_A edges on S \ F
            edges = []
            for pair in E_p[p1]:
                if pair[0] not in F_set and pair[1] not in F_set:
                    edges.append(pair)
            for pair in E_p[p2]:
                if pair[0] not in F_set and pair[1] not in F_set:
                    edges.append(pair)
            tau, _ = exact_mvc_size(edges)
            d_val = len(F) + tau
            if d_val <= 1:
                methodB_solutions.append((p1, p2, d_val))
            else:
                reason = f"|F|={len(F)},tau={tau}"
                methodB_reasons[reason] += 1
                methodB_cert_pairs.append({
                    "p1": list(p1),
                    "p2": list(p2),
                    "F": F,
                    "H_edges": [list(e) for e in edges],
                    "tau": tau,
                    "d": d_val,
                })

    assert len(methodA_solutions) == len(methodB_solutions) == 0, (
        f"r=1 mismatch or solution! A={methodA_solutions}, B={methodB_solutions}"
    )

    cert_r1 = {
        "config": name,
        "r": 1,
        "result": "UNSAT",
        "P1_size": len(P1),
        "P1": [list(p) for p in P1],
        "methodA_valid_single_pairs_checked": methodA_pairs_checked,
        "methodA_reasons": dict(methodA_reasons),
        "methodB_pairs_checked": len(P1) * (len(P1) - 1) // 2,
        "methodB_reasons": dict(methodB_reasons),
        "pairs": methodB_cert_pairs,
    }
    with open(f"{BASE}/certificates/cert_r1_{name}.json", "w") as f:
        json.dump(cert_r1, f, indent=2)

    # --- Step 4a: 1-for-1 swaps (148 -> 148) ---
    swaps_1 = []
    for p, pairs in sorted(E_p.items()):
        if not pairs:
            # Would mean r=0 exists (already ruled out)
            continue
        common = set(pairs[0])
        for pair in pairs[1:]:
            common &= set(pair)
            if not common:
                break
        for ui in sorted(common):
            # Independent double check: verify all pairs in E_p[p] contain ui
            assert all(ui in pair for pair in pairs)
            swaps_1.append({"remove_idx": ui, "remove_pt": list(pts[ui]), "add_pt": list(p), "b_p": len(pairs)})

    # Check if any 1-for-1 neighbor has P0 != empty or different P_r profile
    neighbor_summaries = []
    for sw in swaps_1:
        ui = sw["remove_idx"]
        p_add = tuple(sw["add_pt"])
        pts_new = [pts[k] for k in range(len(pts)) if k != ui] + [p_add]
        E_new = compute_blocking_pairs(pts_new)
        b_new = Counter(len(v) for v in E_new.values())
        neighbor_summaries.append({
            "remove": sw["remove_pt"],
            "add": sw["add_pt"],
            "min_b": min(b_new.keys()),
            "P0": b_new[0],
            "P1": b_new[0] + b_new[1],
            "P2": b_new[0] + b_new[1] + b_new[2],
            "P3": sum(b_new[k] for k in range(4)),
        })

    elapsed = time.time() - t0
    profile = {
        "config": name,
        "n": N,
        "num_points": len(pts),
        "num_free": len(E_p),
        "def_rows": sorted(def_rows),
        "def_cols": sorted(def_cols),
        "min_b": min(b_vals.values()),
        "max_b": max(b_vals.values()),
        "mean_b": sum(b_vals.values()) / len(b_vals),
        "b_dist": {str(k): b_dist[k] for k in sorted(b_dist.keys())},
        "b_axis_dist": {str(k): b_axis_dist[k] for k in sorted(b_axis_dist.keys())},
        "b_oblique_dist": {str(k): b_obl_dist[k] for k in sorted(b_obl_dist.keys())},
        "P_r_sizes": P_r_sizes,
        "by_region_b": {reg: {str(k): v[k] for k in sorted(v.keys())} for reg, v in by_region.items()},
        "by_region_oblique": {reg: {str(k): v[k] for k in sorted(v.keys())} for reg, v in by_region_obl.items()},
        "r0_result": "UNSAT",
        "r1_result": "UNSAT",
        "r1_P1_size": len(P1),
        "r1_methodA_pairs": methodA_pairs_checked,
        "r1_methodB_pairs": len(P1) * (len(P1) - 1) // 2,
        "r1_methodB_reasons": dict(methodB_reasons),
        "swaps_1_count": len(swaps_1),
        "swaps_1": swaps_1,
        "swaps_1_neighbor_summaries": neighbor_summaries,
        "elapsed_sec": round(elapsed, 3),
    }

    with open(f"{BASE}/results/profile_{name}.json", "w") as f:
        json.dump(profile, f, indent=2)

    print(f"=== {name} ({elapsed:.2f}s) ===")
    print(f"  b(p): min={profile['min_b']}, max={profile['max_b']}, mean={profile['mean_b']:.3f}")
    print(f"  |P_r| (r=0..10): " + ", ".join(f"r={r}:{P_r_sizes[str(r)]}" for r in range(11)))
    print(f"  r=0: UNSAT (min b = {profile['min_b']})")
    print(f"  r=1: UNSAT (Method A checked {methodA_pairs_checked}, Method B checked {len(P1)*(len(P1)-1)//2}, reasons={dict(methodB_reasons)})")
    print(f"  1-for-1 swaps (148->148): {len(swaps_1)}")
    for ns in neighbor_summaries[:5]:
        print(f"    neighbor: {ns}")
    return profile


def main():
    with open(f"{BASE}/data/configs.json") as f:
        configs = json.load(f)
    all_profiles = {}
    for name, cfg in configs.items():
        all_profiles[name] = run_config(name, cfg)
    with open(f"{BASE}/results/all_profiles.json", "w") as f:
        json.dump(all_profiles, f, indent=2)


if __name__ == "__main__":
    main()
