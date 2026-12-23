#!/usr/bin/env python3
"""Independent pure-Python exact-integer verifier for Step 1 and r = 0, 1, 2, 3, 4, 5."""
import hashlib
import json
import math
import time
from collections import defaultdict

BASE = "/workspace/c148-structural-research"
N = 75


def collinear(a, b, c) -> bool:
    return (b[0] - a[0]) * (c[1] - a[1]) == (b[1] - a[1]) * (c[0] - a[0])


def exact_blocking_pairs(pts):
    pts_set = set(pts)
    E_p = {(x, y): [] for x in range(N) for y in range(N) if (x, y) not in pts_set}
    m = len(pts)
    for i in range(m):
        x1, y1 = pts[i]
        for j in range(i + 1, m):
            x2, y2 = pts[j]
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            for sgn in (1, -1):
                x, y = x1 + sgn * sx, y1 + sgn * sy
                while 0 <= x < N and 0 <= y < N:
                    if (x, y) != (x2, y2):
                        assert (x, y) not in pts_set, "Collinear triple in S!"
                        E_p[(x, y)].append((i, j))
                    x += sgn * sx
                    y += sgn * sy
    # Verify Proposition 1: every E_p is a matching (vertex-disjoint edges)
    for p, edges in E_p.items():
        used = set()
        for u, v in edges:
            assert u not in used and v not in used, f"E_p at {p} is NOT a matching!"
            used.add(u)
            used.add(v)
    return E_p


def tau_union_of_two_matchings(edges):
    """Exact O(|E|) vertex cover of a union of two matchings (paths and even cycles)."""
    if not edges:
        return 0
    ed = set((min(u, v), max(u, v)) for u, v in edges)
    adj = defaultdict(list)
    for u, v in ed:
        adj[u].append(v)
        adj[v].append(u)
    visited = set()
    tau = 0
    for start in adj:
        if start in visited:
            continue
        # BFS component
        comp = []
        stack = [start]
        visited.add(start)
        while stack:
            u = stack.pop()
            comp.append(u)
            for nb in adj[u]:
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        # Count edges in component
        e_cnt = sum(len(adj[u]) for u in comp) // 2
        # Verify max degree <= 2
        assert all(len(adj[u]) <= 2 for u in comp)
        tau += (e_cnt + 1) // 2
    return tau


def exact_mvc_general(edges, limit):
    """Independent exact MVC <= limit for general small graphs."""
    if not edges:
        return True
    if limit <= 0:
        return False
    ed = sorted(set((min(u, v), max(u, v)) for u, v in edges))
    # Greedy matching lower bound
    matched = set()
    msz = 0
    for u, v in ed:
        if u not in matched and v not in matched:
            matched.add(u)
            matched.add(v)
            msz += 1
            if msz > limit:
                return False
    deg = defaultdict(int)
    for u, v in ed:
        deg[u] += 1
        deg[v] += 1
    max_v = max(deg, key=lambda k: deg[k])
    if deg[max_v] == 1:
        return len(ed) <= limit
    # Branch 1: include max_v
    e1 = [e for e in ed if e[0] != max_v and e[1] != max_v]
    if exact_mvc_general(e1, limit - 1):
        return True
    # Branch 2: exclude max_v -> include all neighbors
    nbrs = {e[1] if e[0] == max_v else e[0] for e in ed if e[0] == max_v or e[1] == max_v}
    if len(nbrs) > limit:
        return False
    e2 = [e for e in ed if e[0] not in nbrs and e[1] not in nbrs]
    return exact_mvc_general(e2, limit - len(nbrs))


def independent_verify_r(name, pts, E_p, r, target_k):
    t0 = time.time()
    Pr = sorted(p for p, edges in E_p.items() if len(edges) <= r)
    M = len(Pr)
    if M < target_k:
        return {"r": r, "k": target_k, "Pr": M, "edges": 0, "core": 0, "nodes": 0, "result": "UNSAT", "sec": round(time.time() - t0, 3)}

    # Build pairwise compatibility graph using exact O(|E|) formula for union of 2 matchings
    adj = [[] for _ in range(M)]
    F_pair = {}
    edge_cnt = 0
    m = len(pts)
    for i in range(M):
        pi = Pr[i]
        ei = E_p[pi]
        for j in range(i + 1, M):
            pj = Pr[j]
            Fij = {w for w in range(m) if collinear(pi, pj, pts[w])}
            if len(Fij) > r:
                continue
            h_ed = [e for e in ei if e[0] not in Fij and e[1] not in Fij] + [
                e for e in E_p[pj] if e[0] not in Fij and e[1] not in Fij
            ]
            tau = tau_union_of_two_matchings(h_ed)
            if len(Fij) + tau <= r:
                adj[i].append(j)
                adj[j].append(i)
                F_pair[(i, j)] = Fij
                F_pair[(j, i)] = Fij
                edge_cnt += 1

    # (target_k - 1)-core peeling
    deg = [len(adj[i]) for i in range(M)]
    alive = [True] * M
    q = [i for i in range(M) if deg[i] < target_k - 1]
    head = 0
    while head < len(q):
        u = q[head]
        head += 1
        if not alive[u]:
            continue
        alive[u] = False
        for v in adj[u]:
            if alive[v]:
                deg[v] -= 1
                if deg[v] < target_k - 1:
                    q.append(v)

    core = [i for i in range(M) if alive[i]]
    if len(core) < target_k:
        return {"r": r, "k": target_k, "Pr": M, "edges": edge_cnt, "core": len(core), "nodes": 0, "result": "UNSAT", "sec": round(time.time() - t0, 3)}

    # Exact DFS on core
    core_set = set(core)
    cadj = {u: sorted(v for v in adj[u] if v in core_set and v > u) for u in core}
    nodes = 0
    found = False

    def dfs(A, cands, F_cur):
        nonlocal nodes, found
        if found:
            return
        need = target_k - len(A)
        if len(cands) < need:
            return
        for idx, v in enumerate(cands):
            if len(cands) - idx < need:
                break
            nodes += 1
            # Collinearity check
            bad_col = False
            for a_i in range(len(A)):
                for b_i in range(a_i + 1, len(A)):
                    if collinear(Pr[A[a_i]], Pr[A[b_i]], Pr[v]):
                        bad_col = True
                        break
                if bad_col:
                    break
            if bad_col:
                continue
            F_new = set(F_cur)
            for u in A:
                F_new |= F_pair[(u, v)]
            if len(F_new) > r:
                continue
            A_new = A + [v]
            h_ed = []
            for p_idx in A_new:
                for e in E_p[Pr[p_idx]]:
                    if e[0] not in F_new and e[1] not in F_new:
                        h_ed.append(e)
            if not exact_mvc_general(h_ed, r - len(F_new)):
                continue
            if len(A_new) == target_k:
                found = True
                return
            next_c = [u for u in cands[idx + 1:] if (v, u) in F_pair]
            dfs(A_new, next_c, F_new)

    for u in core:
        nodes += 1
        dfs([u], cadj[u], set())
        if found:
            break

    return {
        "r": r,
        "k": target_k,
        "Pr": M,
        "edges": edge_cnt,
        "core": len(core),
        "nodes": nodes,
        "result": "SAT" if found else "UNSAT",
        "sec": round(time.time() - t0, 3),
    }


def main():
    with open(f"{BASE}/data/configs.json") as f:
        configs = json.load(f)

    # 1. Verify C148 SHA-256
    c148_pts = sorted(tuple(p) for p in configs["C148"]["points"])
    sha = hashlib.sha256(json.dumps([list(p) for p in c148_pts], separators=(",", ":")).encode("utf-8")).hexdigest()
    assert sha == "29028d00e3218bb150a45d206bac13a4ee1efdddc9387a826ee4e8fa25e2604d"
    print(f"[VERIFIED] C148 SHA-256 = {sha}")

    for name, cfg in configs.items():
        pts = [tuple(p) for p in cfg["points"]]
        E_p = exact_blocking_pairs(pts)
        print(f"\n=== Independent Pure-Python Verification: {name} ===")
        print(f"  [OK] Proposition 1 (E_p is a matching for all {len(E_p)} free cells), min b(p) = {min(len(v) for v in E_p.values())}")

        # Verify cert_r0
        with open(f"{BASE}/certificates/cert_r0_{name}.json") as f:
            c0 = json.load(f)
        assert len(c0["one_witness_per_free_cell"]) == len(E_p)
        seen_p = set()
        for px, py, i, j in c0["one_witness_per_free_cell"]:
            assert (px, py) in E_p and (px, py) not in seen_p
            seen_p.add((px, py))
            assert i != j and collinear((px, py), pts[i], pts[j])
        print(f"  [VERIFIED] r=0 certificate: all {len(seen_p)} free cells independently checked")

        # Verify cert_r1
        with open(f"{BASE}/certificates/cert_r1_{name}.json") as f:
            c1 = json.load(f)
        assert c1["P1_size"] == 0 and all(len(v) >= 2 for v in E_p.values())
        print(f"  [VERIFIED] r=1 certificate: P_1 = empty (min b = {min(len(v) for v in E_p.values())})")

        # Independent full verification for r = 2, 3, 4, 5 (augmentation) and r = 2, 3, 4, 5 (0-gain swap)
        for r in (2, 3, 4, 5):
            res_aug = independent_verify_r(name, pts, E_p, r, r + 1)
            with open(f"{BASE}/results/aug_{name}_r{r}.json") as f:
                cpp_aug = json.load(f)
            assert res_aug["result"] == cpp_aug["result"] == "UNSAT"
            assert res_aug["Pr"] == cpp_aug["Pr_size"]
            if res_aug["Pr"] >= r + 1:
                assert res_aug["edges"] == cpp_aug["compat_edges"]
                assert res_aug["core"] == cpp_aug["core_size"]
            print(f"  [VERIFIED] aug r={r} (k={r+1}): UNSAT |P_r|={res_aug['Pr']}, edges={res_aug['edges']}, core={res_aug['core']}, py_nodes={res_aug['nodes']} ({res_aug['sec']}s) == C++ EXACT MATCH")

        for r in (2, 3, 4, 5):
            res_sw = independent_verify_r(name, pts, E_p, r, r)
            with open(f"{BASE}/results/swap_{name}_r{r}.json") as f:
                cpp_sw = json.load(f)
            assert res_sw["result"] == cpp_sw["result"] == "UNSAT"
            assert res_sw["Pr"] == cpp_sw["Pr_size"]
            assert res_sw["edges"] == cpp_sw["compat_edges"]
            assert res_sw["core"] == cpp_sw["core_size"]
            print(f"  [VERIFIED] swap r={r} (k={r}): UNSAT |P_r|={res_sw['Pr']}, edges={res_sw['edges']}, core={res_sw['core']}, py_nodes={res_sw['nodes']} ({res_sw['sec']}s) == C++ EXACT MATCH")

    print("\n[ALL INDEPENDENT PURE-PYTHON VERIFICATIONS PASSED 100%!]")


if __name__ == "__main__":
    main()
