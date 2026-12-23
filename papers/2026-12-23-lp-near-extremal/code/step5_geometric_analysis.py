#!/usr/bin/env python3
"""Step 5: Deep Geometric Obstruction Analysis comparing C148, F74_0, and F74_1."""
import json
import math
from collections import Counter, defaultdict

BASE = "/workspace/c148-structural-research"
N = 75


def collinear(a, b, c) -> bool:
    return (b[0] - a[0]) * (c[1] - a[1]) == (b[1] - a[1]) * (c[0] - a[0])


def compute_E(pts):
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
                        E_p[(x, y)].append((i, j))
                    x += sgn * sx
                    y += sgn * sy
    return E_p


def tau_two_matchings(edges):
    if not edges:
        return 0
    ed = set((min(u, v), max(u, v)) for u, v in edges)
    adj = defaultdict(list)
    for u, v in ed:
        adj[u].append(v)
        adj[v].append(u)
    vis = set()
    tau = 0
    for s in adj:
        if s in vis:
            continue
        comp = []
        st = [s]
        vis.add(s)
        while st:
            u = st.pop()
            comp.append(u)
            for nb in adj[u]:
                if nb not in vis:
                    vis.add(nb)
                    st.append(nb)
        ec = sum(len(adj[u]) for u in comp) // 2
        tau += (ec + 1) // 2
    return tau


def analyze(name, pts):
    pts = [tuple(p) for p in pts]
    E_p = compute_E(pts)
    row_cnt = Counter(x for x, y in pts)
    col_cnt = Counter(y for x, y in pts)
    def_rows = {r for r in range(N) if row_cnt[r] < 2}
    def_cols = {c for c in range(N) if col_cnt[c] < 2}

    # 1. Region breakdown of b(p) and b_oblique(p)
    regions = defaultdict(list)
    for p, edges in E_p.items():
        b = len(edges)
        b_ax = sum(1 for i, j in edges if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1])
        b_ob = b - b_ax
        reg = (
            "def_rc" if (p[0] in def_rows and p[1] in def_cols) else
            "def_r"  if (p[0] in def_rows) else
            "def_c"  if (p[1] in def_cols) else
            "full_rc"
        )
        regions[reg].append((p, b, b_ax, b_ob))

    # 2. Spatial distribution: distance from center (37, 37) vs b_oblique
    rings = defaultdict(list)
    for p, edges in E_p.items():
        b_ax = sum(1 for i, j in edges if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1])
        b_ob = len(edges) - b_ax
        d_inf = max(abs(p[0] - 37), abs(p[1] - 37))
        band = "inner(0-12)" if d_inf <= 12 else "mid(13-25)" if d_inf <= 25 else "outer(26-37)"
        rings[band].append(b_ob)

    # 3. Line length / slope statistics of S
    total_free_hits = sum(len(v) for v in E_p.values())
    slopes = Counter()
    line_free_counts = []
    for i in range(len(pts)):
        x1, y1 = pts[i]
        for j in range(i + 1, len(pts)):
            x2, y2 = pts[j]
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            if sx < 0 or (sx == 0 and sy < 0):
                sx, sy = -sx, -sy
            slopes[(sx, sy)] += 1
            # Count free cells hit by this line
            cnt = 0
            for sgn in (1, -1):
                x, y = x1 + sgn * sx, y1 + sgn * sy
                while 0 <= x < N and 0 <= y < N:
                    if (x, y) != (x2, y2):
                        cnt += 1
                    x += sgn * sx
                    y += sgn * sy
            line_free_counts.append(cnt)

    # 4. Anatomy of compatible pairs at r = 4, 5, 6:
    # Why are two points p, q in P_r compatible? Do they share a row/col, share an edge, share vertices, or have F != empty?
    compat_anatomy = {}
    for r in (4, 5, 6):
        Pr = sorted(p for p, edges in E_p.items() if len(edges) <= r)
        M = len(Pr)
        same_rc = 0
        shared_edge = 0
        nonzero_F = 0
        tot_compat = 0
        v_overlaps = []
        reg_pairs = Counter()
        for i in range(M):
            pi = Pr[i]
            ei = set(E_p[pi])
            vi = {u for e in ei for u in e}
            ri = "def_rc" if (pi[0] in def_rows and pi[1] in def_cols) else ("def_1" if (pi[0] in def_rows or pi[1] in def_cols) else "full")
            for j in range(i + 1, M):
                pj = Pr[j]
                Fij = {w for w in range(len(pts)) if collinear(pi, pj, pts[w])}
                if len(Fij) > r:
                    continue
                ej = set(E_p[pj])
                h_ed = [e for e in ei if e[0] not in Fij and e[1] not in Fij] + [
                    e for e in ej if e[0] not in Fij and e[1] not in Fij
                ]
                tau = tau_two_matchings(h_ed)
                if len(Fij) + tau <= r:
                    tot_compat += 1
                    if pi[0] == pj[0] or pi[1] == pj[1]:
                        same_rc += 1
                    if ei & ej:
                        shared_edge += 1
                    if Fij:
                        nonzero_F += 1
                    vj = {u for e in ej for u in e}
                    v_overlaps.append(len(vi & vj))
                    rj = "def_rc" if (pj[0] in def_rows and pj[1] in def_cols) else ("def_1" if (pj[0] in def_rows or pj[1] in def_cols) else "full")
                    reg_pairs[tuple(sorted((ri, rj)))] += 1
        compat_anatomy[f"r={r}"] = {
            "Pr_size": M,
            "compat_pairs": tot_compat,
            "same_row_or_col": same_rc,
            "share_blocking_edge": shared_edge,
            "nonzero_F": nonzero_F,
            "mean_vertex_overlap": round(sum(v_overlaps) / len(v_overlaps), 2) if v_overlaps else 0,
            "region_pairs": {f"{a}-{b}": c for (a, b), c in reg_pairs.most_common()},
        }

    # 5. Inspect P_2 and P_3 points explicitly
    P2_detail = [
        {"p": list(p), "b": len(E_p[p]),
         "b_ax": sum(1 for i, j in E_p[p] if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1]),
         "b_ob": len(E_p[p]) - sum(1 for i, j in E_p[p] if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1])}
        for p in sorted(E_p) if len(E_p[p]) <= 2
    ]

    out = {
        "name": name,
        "total_free_hits": total_free_hits,
        "mean_b": round(total_free_hits / len(E_p), 4),
        "distinct_slopes": len(slopes),
        "mean_free_hits_per_pair": round(sum(line_free_counts) / len(line_free_counts), 4),
        "regions": {
            reg: {
                "count": len(vals),
                "min_b": min(v[1] for v in vals),
                "max_b": max(v[1] for v in vals),
                "mean_b": round(sum(v[1] for v in vals) / len(vals), 3),
                "min_b_ob": min(v[3] for v in vals),
                "mean_b_ob": round(sum(v[3] for v in vals) / len(vals), 3),
            }
            for reg, vals in sorted(regions.items())
        },
        "radial_b_oblique": {
            band: {"count": len(v), "mean_b_ob": round(sum(v) / len(v), 3), "min_b_ob": min(v), "max_b_ob": max(v)}
            for band, v in sorted(rings.items())
        },
        "P2_points": P2_detail,
        "compat_anatomy": compat_anatomy,
    }
    return out


def main():
    with open(f"{BASE}/data/configs.json") as f:
        configs = json.load(f)
    res = {}
    for name, cfg in configs.items():
        res[name] = analyze(name, cfg["points"])
    with open(f"{BASE}/results/step5_geometric_analysis.json", "w") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
