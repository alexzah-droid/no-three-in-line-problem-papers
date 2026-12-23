#!/usr/bin/env python3
"""Check the exact certificates, archived solver records and English manuscript.
See REPRODUCE.md and thomas/README.md for the separate solver replays.
"""
from itertools import combinations, product
from functools import lru_cache
import argparse
import subprocess
import glob
import runpy
from pathlib import Path
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import defaultdict
from fractions import Fraction

def check(cond, msg="Verification check failed"):
    if not cond:
        raise ValueError(msg)

def check_int(v, msg="Expected exact int"):
    if type(v) is not int:
        raise ValueError(f"{msg}: got {type(v).__name__} ({v!r})")
    return v

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_txt(path):
    pts = []
    with open(path) as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            a, b = s.split()
            pts.append((int(a), int(b)))
    return 75, pts


load_rle = runpy.run_path(str(Path(__file__).with_name("verify_rle.py")))["load_rle"]


def canonical_sha256(pts):
    s = json.dumps(sorted([list(p) for p in pts]), separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def verify_t0(n, pts):
    check(len(set(pts)) == len(pts), "Duplicate coordinates!")
    for x, y in pts:
        check(isinstance(x, int) and isinstance(y, int) and 0 <= x < n and 0 <= y < n)
    for i in range(len(pts)):
        x1, y1 = pts[i]
        dirs = set()
        for j in range(i + 1, len(pts)):
            dx = pts[j][0] - x1
            dy = pts[j][1] - y1
            g = math.gcd(abs(dx), abs(dy))
            dx //= g; dy //= g
            if dx < 0 or (dx == 0 and dy < 0):
                dx, dy = -dx, -dy
            check((dx, dy) not in dirs, f"Collinear triple through ({x1},{y1}) dir ({dx},{dy})")
            dirs.add((dx, dy))


def compute_blocking_counts(n, S_pts):
    S_set = set(S_pts)
    b = [[0] * n for _ in range(n)]
    N = len(S_pts)
    for i in range(N):
        x1, y1 = S_pts[i]
        for j in range(i + 1, N):
            x2, y2 = S_pts[j]
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            x, y = x1, y1
            while 0 <= x - sx < n and 0 <= y - sy < n:
                x -= sx; y -= sy
            while 0 <= x < n and 0 <= y < n:
                if (x, y) not in S_set:
                    b[x][y] += 1
                x += sx; y += sy
    free_b = [b[x][y] for x in range(n) for y in range(n) if (x, y) not in S_set]
    return b, free_b


def precompute_pair_lines(n, S_pts):
    pl = {}
    for i in range(len(S_pts)):
        px, py = S_pts[i]
        for j in range(i + 1, len(S_pts)):
            qx, qy = S_pts[j]
            dx, dy = qx - px, qy - py
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            x, y = px, py
            while 0 <= x - sx < n and 0 <= y - sy < n:
                x -= sx; y -= sy
            cells = []
            while 0 <= x < n and 0 <= y < n:
                cells.append(x * n + y)
                x += sx; y += sy
            key = (S_pts[i], S_pts[j]) if S_pts[i] < S_pts[j] else (S_pts[j], S_pts[i])
            pl[key] = tuple(cells)
    return pl


def deterministic_propagate(n, N, C_pts, pair_lines=None, rule_le2=True):
    K = set(C_pts)
    K_int = {x * n + y for x, y in K}
    blocked = bytearray(n * n)
    K_list = list(K)
    for i in range(len(K_list)):
        pi = K_list[i]
        for j in range(i + 1, len(K_list)):
            pj = K_list[j]
            if pair_lines is not None:
                key = (pi, pj) if pi < pj else (pj, pi)
                cells = pair_lines[key]
            else:
                px, py = pi; qx, qy = pj
                dx, dy = qx - px, qy - py
                g = math.gcd(abs(dx), abs(dy))
                sx, sy = dx // g, dy // g
                x, y = px, py
                while 0 <= x - sx < n and 0 <= y - sy < n:
                    x -= sx; y -= sy
                cells = []
                while 0 <= x < n and 0 <= y < n:
                    cells.append(x * n + y)
                    x += sx; y += sy
            for c in cells:
                blocked[c] = 1
    Delta = 2 * n - N
    rounds = 0
    while True:
        rounds += 1
        avail = [c for c in range(n * n) if not blocked[c] and c not in K_int]
        forced = set()
        if len(K_int) + len(avail) == N:
            forced.update(avail)
        fixed_x = [0] * n; fixed_y = [0] * n
        for c in K_int:
            fixed_x[c // n] += 1; fixed_y[c % n] += 1
        avail_x = [[] for _ in range(n)]; avail_y = [[] for _ in range(n)]
        for c in avail:
            avail_x[c // n].append(c); avail_y[c % n].append(c)
        deficit_x = 0; deficit_y = 0
        for i in range(n):
            v = 2 - (fixed_x[i] + len(avail_x[i]))
            if v > 0: deficit_x += v
            v = 2 - (fixed_y[i] + len(avail_y[i]))
            if v > 0: deficit_y += v
        if deficit_x == Delta:
            for i in range(n):
                s_ra = fixed_x[i] + len(avail_x[i])
                if ((s_ra <= 2) if rule_le2 else (s_ra == 2)) and avail_x[i]:
                    forced.update(avail_x[i])
        if deficit_y == Delta:
            for j in range(n):
                s_ca = fixed_y[j] + len(avail_y[j])
                if ((s_ca <= 2) if rule_le2 else (s_ca == 2)) and avail_y[j]:
                    forced.update(avail_y[j])
        if not forced:
            break
        for c in forced:
            p = (c // n, c % n)
            for q in K:
                key = (p, q) if p < q else (q, p)
                if pair_lines is not None and key in pair_lines:
                    cells = pair_lines[key]
                else:
                    px, py = p; qx, qy = q
                    dx, dy = qx - px, qy - py
                    g = math.gcd(abs(dx), abs(dy))
                    sx, sy = dx // g, dy // g
                    x, y = px, py
                    while 0 <= x - sx < n and 0 <= y - sy < n:
                        x -= sx; y -= sy
                    cells = []
                    while 0 <= x < n and 0 <= y < n:
                        cells.append(x * n + y)
                        x += sx; y += sy
                for bc in cells:
                    blocked[bc] = 1
            K.add(p)
            K_int.add(c)
        if len(K_int) == N:
            break
    return K, rounds


BOARDS = [
    ("C148",  "txt", "data/C148.txt",               "29028d00e321", 75, 148, 8.68, 19,  4, 405),
    ("F74_0", "txt", "data/F74_0_emb_0_0.txt",      "88548b69d099", 75, 148, 9.09, 17,  2, 338),
    ("F74_1", "txt", "data/F74_1_emb_0_0.txt",      "1210ef0b677f", 75, 148, 9.10, 18,  4, 330),
    ("D90",   "rle", "data/D90_n90_k168.rle",       "e782120b4c19", 90, 168, 8.46, 18, 12, 900),
    ("P90",   "rle", "data/P90_n90_k172.rle",       "85d75cc7d5ec", 90, 172, 8.83, 86, 22, 643),
    ("D92",   "rle", "data/D92_n92_k172.rle",       "e28b5d5af459", 92, 172, 8.47, 18,  4, 872),
    ("P92",   "rle", "data/P92_n92_k174.rle",       "cb936d10361d", 92, 174, 8.64, 87, 18, 693),
    ("D94",   "rle", "data/D94_n94_k180.rle",       "1eea53fbedb3", 94, 180, 8.88, 18,  8, 620),
    ("D96",   "rle", "data/D96_n96_k184.rle",       "3de1d3a2ce2d", 96, 184, 8.67, 18,  6, 774),
    ("D98",   "rle", "data/D98_n98_k188.rle",       "f98cd676b119", 98, 188, 9.01, 20, 12, 628),
]


def load_all_boards():
    loaded = {}
    for label, fmt, rel, sha12, n_exp, N_exp, bm_exp, bmax_exp, p2_exp, p5_exp in BOARDS:
        full = os.path.join(REPO_ROOT, rel)
        n, pts = load_txt(full) if fmt == "txt" else load_rle(full)
        loaded[label] = (n, pts)
    return loaded


def suite1(loaded):
    print("\n=== SUITE 1: Coordinates, T(S)=0, SHA-256, Table 1 Profiles & Near-Twin Rotations ===")
    profiles = {}
    for label, fmt, rel, sha12, n_exp, N_exp, bm_exp, bmax_exp, p2_exp, p5_exp in BOARDS:
        n, pts = loaded[label]
        check(n == n_exp and len(pts) == N_exp)
        verify_t0(n, pts)
        sha = canonical_sha256(pts)
        check(sha.startswith(sha12), f"{label} SHA mismatch: {sha[:12]} != {sha12}")
        b_grid, free_b = compute_blocking_counts(n, pts)
        b_min = min(free_b)
        b_mean = round(Fraction(100*sum(free_b),len(free_b)))
        b_max = max(free_b)
        p2 = sum(1 for v in free_b if v <= 2)
        p5 = sum(1 for v in free_b if v <= 5)
        check(b_min == 2, f"{label} b_min={b_min}")
        check(b_mean == Fraction(str(bm_exp))*100, f"{label} b_mean={b_mean//100}.{b_mean%100:02d} != {bm_exp}")
        check(b_max == bmax_exp, f"{label} b_max={b_max} != {bmax_exp}")
        check(p2 == p2_exp and p5 == p5_exp, f"{label} P2/P5 mismatch")
        profiles[label] = (b_grid, free_b)
        print(f"  [OK] {label:5s}: n={n}, N={len(pts)}, sha={sha[:12]}, b_mean={b_mean//100}.{b_mean%100:02d}, b_max={b_max}, |P2|={p2}, |P5|={p5}")

    # Near-twin rotations: R_91 on P92 and R_96 on D96
    S_p92 = set(loaded["P92"][1])
    R_p92 = {(90 - y, x) for (x, y) in S_p92}
    verify_t0(92, list(R_p92))
    check(len(S_p92 - R_p92) == 2 and len(R_p92 - S_p92) == 2)
    S_d96 = set(loaded["D96"][1])
    R_d96 = {(95 - y, x) for (x, y) in S_d96}
    verify_t0(96, list(R_d96))
    check(len(S_d96 - R_d96) == 4 and len(R_d96 - S_d96) == 4)
    print("  [OK] Near-twin rotations verified: |P92 \\ R_91(P92)| = 2, |D96 \\ R_96(D96)| = 4")

    def detect_sym(n, pts):
        S = set(pts)
        r90 = {(n - 1 - y, x) for (x, y) in S} == S
        r180 = {(n - 1 - x, n - 1 - y) for (x, y) in S} == S
        ref = any({f(x, y) for (x, y) in S} == S for f in [
            lambda x, y: (y, x),
            lambda x, y: (n - 1 - x, y),
            lambda x, y: (x, n - 1 - y),
            lambda x, y: (n - 1 - y, n - 1 - x),
        ])
        if r90 and ref: return "D4"
        if r90: return "C4"
        if r180 and ref: return "D2"
        if r180: return "C2"
        if ref: return "D1"
        return "trivial"

    exp_sym = {
        "C148": "trivial", "F74_0": "trivial", "F74_1": "trivial",
        "D90": "C4", "P90": "trivial", "D92": "C4", "P92": "trivial",
        "D94": "C4", "D96": "C2", "D98": "C4",
    }
    for label, exp in exp_sym.items():
        n, pts = loaded[label]
        got = detect_sym(n, pts)
        check(got == exp, f"Symmetry mismatch on {label}: got {got}, expected {exp}")
    print("  [OK] Exact symmetry groups verified for the original ten boards (Table 1)!")

    exp_sec = {"C148": 6417, "F74_0": 6598, "F74_1": 6680}
    for label, exp_cnt in exp_sec.items():
        n, pts = loaded[label]
        sec_lines = set()
        for i in range(len(pts)):
            x1, y1 = pts[i]
            for j in range(i + 1, len(pts)):
                x2, y2 = pts[j]
                dx, dy = x2 - x1, y2 - y1
                g = math.gcd(abs(dx), abs(dy))
                sx, sy = dx // g, dy // g
                if sx < 0 or (sx == 0 and sy < 0):
                    sx, sy = -sx, -sy
                x, y = x1, y1
                while 0 <= x - sx < n and 0 <= y - sy < n:
                    x -= sx; y -= sy
                cnt = 0
                cx, cy = x, y
                while 0 <= cx < n and 0 <= cy < n:
                    cnt += 1
                    cx += sx; cy += sy
                if cnt >= 3:
                    sec_lines.add((sx, sy, sx * y1 - sy * x1))
        check(len(sec_lines) == exp_cnt, f"Secant count mismatch on {label}: {len(sec_lines)} != {exp_cnt}")
    print("  [OK] Exact two-point secant counts verified on G_75: 6,417 (C148), 6,598 (F74_0), 6,680 (F74_1)!")
    return profiles


def suite2(loaded):
    print("\n=== SUITE 2: Global Line-Incidence LP on G_75 (Pure-Python Exact Integer Check) ===")
    N = 75
    V = N * N
    lim = (N - 1) // 2
    dirs = [(0, 1), (1, 0)]
    for dx in range(1, lim + 1):
        for dy in range(-lim, lim + 1):
            if dy != 0 and math.gcd(dx, abs(dy)) == 1:
                dirs.append((dx, dy))
    lines = []
    for dx, dy in dirs:
        for x in range(N):
            for y in range(N):
                px, py = x - dx, y - dy
                if 0 <= px < N and 0 <= py < N:
                    continue
                if not (0 <= x + 2 * dx < N and 0 <= y + 2 * dy < N):
                    continue
                pts = []
                cx, cy = x, y
                while 0 <= cx < N and 0 <= cy < N:
                    pts.append(cx * N + cy)
                    cx += dx; cy += dy
                lines.append(tuple(pts))
    check(len(lines) == 1336828, f"Expected 1336828 lines, got {len(lines)}")

    certs = json.load(open(os.path.join(REPO_ROOT, "certificates/global_lp_rational_cert_n75.json")))
    for label, cname in [("C148", "C148"), ("F74_0", "F74_0_emb_0_0"), ("F74_1", "F74_1_emb_0_0")]:
        c = certs[cname]
        S_pts = loaded[label][1]
        S_idx = {x * N + y for x, y in S_pts}
        S_mask = bytearray(V)
        for u in S_idx:
            S_mask[u] = 1
        D = c["D"]; gain_int = c["gain_int"]
        check(type(D) is int and type(gain_int) is int and D > 0 and gain_int > 0, f"{label}: invalid D or gain_int")

        z_int = [0] * V
        for u in S_idx:
            z_int[u] = D
        seen_r = set()
        for entry in c["r_int"]:
            check(len(entry) == 2 and type(entry[0]) is int and type(entry[1]) is int, f"{label}: non-int r_int entry")
            u, val = entry
            check(0 <= u < V and u in S_idx, f"{label}: invalid r_int index {u}")
            check(u not in seen_r, f"{label}: duplicate r_int index {u}")
            check(0 <= val <= gain_int and val <= D, f"{label}: r_int box bound violated at {u}")
            seen_r.add(u)
            z_int[u] = D - val
        seen_y = set()
        for entry in c["y_int"]:
            check(len(entry) == 2 and type(entry[0]) is int and type(entry[1]) is int, f"{label}: non-int y_int entry")
            v, val = entry
            check(0 <= v < V and v not in S_idx, f"{label}: invalid y_int index {v}")
            check(v not in seen_y, f"{label}: duplicate y_int index {v}")
            check(0 <= val <= gain_int and val <= D, f"{label}: y_int box bound violated at {v}")
            seen_y.add(v)
            z_int[v] = val

        sum_r = sum(D - z_int[u] for u in S_idx)
        sum_y = sum(z_int[v] for v in range(V) if not S_mask[v])
        check(sum_y - sum_r == gain_int, f"{label}: gain mismatch {sum_y - sum_r} != {gain_int}")

        two_gain = 2 * gain_int
        for ln in lines:
            sc = 0
            zs = 0
            for v in ln:
                if S_mask[v]:
                    sc += 1
                zs += z_int[v]
            delta = zs - sc * D
            if sc == 2:
                if delta > 0:
                    raise ValueError(f"{label}: 2-pt secant violated: delta={delta}")
            elif sc == 1:
                if delta >= gain_int:
                    raise ValueError(f"{label}: 1-pt line lacks strict slack: delta={delta}")
            else:
                if delta >= two_gain:
                    raise ValueError(f"{label}: 0-pt line lacks strict slack: delta={delta}")

        active, weighted = {"C148": (147,510), "F74_0": (146,375), "F74_1": (146,381)}[label]
        check(sum(v > 0 for _,v in c["r_int"]) == active and len(c["dual_2pt_weights"]) == weighted)
        check(max(v for _,v in c["r_int"])*100000 <= 2108*gain_int)
        check(max(v for _,v in c["y_int"])*1000 < 24*gain_int)
        primal_ub = Fraction(sum_r, gain_int)
        check(primal_ub == Fraction(c["rho_LP_upper_frac"]), f"{label}: primal_ub mismatch")

        load_u = [0] * V
        cov_p = [0] * V
        seen_duals = set()
        for entry in c["dual_2pt_weights"]:
            check(len(entry) == 3 and all(type(x) is int for x in entry), f"{label}: non-int dual entry")
            u, v, w = entry
            check(u in S_idx and v in S_idx and u != v and w > 0, f"{label}: invalid dual entry")
            pk = (u, v) if u < v else (v, u)
            check(pk not in seen_duals, f"{label}: duplicate dual pair {pk}")
            seen_duals.add(pk)
            ux, uy = divmod(u, N); vx, vy = divmod(v, N)
            dx, dy = vx - ux, vy - uy
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            cx, cy = ux, uy
            while 0 <= cx - sx < N and 0 <= cy - sy < N:
                cx -= sx; cy -= sy
            while 0 <= cx < N and 0 <= cy < N:
                cell = cx * N + cy
                if S_mask[cell]:
                    load_u[cell] += w
                else:
                    cov_p[cell] += w
                cx += sx; cy += sy

        min_cov = min(cov_p[v] for v in range(V) if not S_mask[v])
        max_load = max(load_u[u] for u in S_idx)
        check(min_cov > 0 and max_load > min_cov, f"{label}: invalid dual bounds")
        dual_lb = Fraction(min_cov, max_load - min_cov)
        check(dual_lb == Fraction(c["rho_LP_lower_frac"]), f"{label}: dual_lb mismatch")
        check(dual_lb <= primal_ub, f"{label}: contradictory bounds {dual_lb} > {primal_ub}")
        print(f"  [OK] {label:5s}: rho_LP in [{dual_lb}, {primal_ub}] ({float(dual_lb):.7f}..{float(primal_ub):.7f}) [pure Python exact, 1,336,828 lines]")

def suite3(loaded, profiles):
    print("\n=== SUITE 3: Support-Restricted LP Duals (10/10) & Exact Rational Saturation (10/10) ===")
    # 3A. 10 rational dual certificates for n=75
    duals = json.load(open(os.path.join(REPO_ROOT, "certificates/support_lp_rational_dual_n75.json")))
    expected_keys = {
        ("C148", 2), ("C148", 3), ("C148", 4), ("C148", 5),
        ("F74_0", 2), ("F74_0", 3), ("F74_0", 4),
        ("F74_1", 2), ("F74_1", 3), ("F74_1", 4),
    }
    proved = {}
    for name in duals:
        check(min(profiles[name][1]) >= 2, name)
    found_keys = set()
    for label, r_map in duals.items():
        n = 75
        pts = sorted(loaded[label][1])
        N = len(pts)
        pt_set = set(pts)
        b_grid, _ = profiles[label]
        # Build secants in canonical (i, j) order with deduplication
        seen = set()
        sec = []
        for i in range(N):
            x1, y1 = pts[i]
            for j in range(i + 1, N):
                x2, y2 = pts[j]
                dx, dy = x2 - x1, y2 - y1
                g = math.gcd(abs(dx), abs(dy))
                dx //= g; dy //= g
                if dx < 0 or (dx == 0 and dy < 0):
                    dx, dy = -dx, -dy
                key = (dx, dy, dy * x1 - dx * y1)
                if key in seen:
                    continue
                seen.add(key)
                fcells = []
                for sgn in (1, -1):
                    k = 1
                    while 0 <= x1 + sgn * k * dx < n and 0 <= y1 + sgn * k * dy < n:
                        p = (x1 + sgn * k * dx, y1 + sgn * k * dy)
                        if p not in pt_set:
                            fcells.append(p)
                        k += 1
                sec.append((i, j, fcells))
        free_all = [(x, y) for x in range(n) for y in range(n) if (x, y) not in pt_set]
        for r_str, cert in r_map.items():
            r = int(r_str)
            found_keys.add((label, r))
            D = check_int(cert["D"], "dual D")
            check(D > 0)
            P_r = [p for p in free_all if b_grid[p[0]][p[1]] <= r]
            p_idx = {p: N + idx for idx, p in enumerate(P_r)}
            n_vars = N + len(P_r)
            row_defs = [([(i, 1) for i in range(N)], r)]
            row_S = defaultdict(list); col_S = defaultdict(list)
            for i, (x, y) in enumerate(pts):
                row_S[y].append(i); col_S[x].append(i)
            row_P = defaultdict(list); col_P = defaultdict(list)
            for idx, (x, y) in enumerate(P_r):
                row_P[y].append(N + idx); col_P[x].append(N + idx)
            for y in range(n):
                if row_P[y] or row_S[y]:
                    row_defs.append(([(j, 1) for j in row_P[y]] + [(i, -1) for i in row_S[y]], 2 - len(row_S[y])))
            for x in range(n):
                if col_P[x] or col_S[x]:
                    row_defs.append(([(j, 1) for j in col_P[x]] + [(i, -1) for i in col_S[x]], 2 - len(col_S[x])))
            for i, j, fcells in sec:
                if pts[i][0] == pts[j][0] or pts[i][1] == pts[j][1]:
                    continue
                active_p = [p_idx[p] for p in fcells if p in p_idx]
                if not active_p:
                    continue
                row_defs.append(([(jp, 1) for jp in active_p] + [(i, -1), (j, -1)], 0))
            ATu = [0] * n_vars
            bTu = 0
            seen_rids = set()
            for rid, u_val in cert["sparse_u"]:
                check_int(rid, "sparse_u rid")
                check_int(u_val, "sparse_u val")
                check(rid not in seen_rids, f"duplicate sparse_u rid {rid}")
                seen_rids.add(rid)
                check(0 <= rid < len(row_defs) and u_val >= 0)
                entries, rhs_i = row_defs[rid]
                bTu += rhs_i * u_val
                for col_j, coeff in entries:
                    ATu[col_j] += coeff * u_val
            v_sum = sum((D - ATu[j]) if j >= N and D > ATu[j] else (-ATu[j] if j < N and 0 > ATu[j] else 0) for j in range(n_vars))
            exact_ub = Fraction(bTu + v_sum, D)
            check_int(cert["exact_ub_num"], "exact_ub_num")
            check(exact_ub == Fraction(cert["exact_ub_num"], D))
            check(exact_ub < r + 1)
            if r <= 4:
                check(exact_ub < r)
            else:
                check(exact_ub == Fraction(5684074, 1000000))
    check(found_keys == expected_keys, f"Dual keys mismatch: {found_keys} != {expected_keys}")
    for label in duals:
        budgets = sorted(r for name,r in found_keys if name==label)
        check(budgets==list(range(2,max(budgets)+1)))
        proved[label] = {'lp_rho_lb':max(budgets)+1}
    print("  [OK] All 10 expected rational dual certificates verified in exact Fraction arithmetic!")

    # 3A-bis. Exact rational dual certificates for ALL 7 high-n boards (n >= 90, Table 6 LP rho >=)
    hd_path = os.path.join(REPO_ROOT, "certificates/high_n_lp_rational_duals.json")
    hd = json.load(open(hd_path))
    exp_highn_rho = {"D90": 4, "P90": 5, "D92": 4, "P92": 5, "D94": 5, "D96": 4, "D98": 5}
    for label, exp_rho in exp_highn_rho.items():
        n, S_pts = loaded[label]
        N = len(S_pts); S_set = set(S_pts)
        b_grid, _ = profiles[label]
        count_x = [0] * n; count_y = [0] * n
        for x, y in S_pts:
            count_x[x] += 1; count_y[y] += 1
        non_ax_secs = []
        for i in range(N):
            x1, y1 = S_pts[i]
            for j in range(i + 1, N):
                x2, y2 = S_pts[j]
                if x1 == x2 or y1 == y2:
                    continue
                dx, dy = x2 - x1, y2 - y1
                g = math.gcd(abs(dx), abs(dy))
                sx, sy = dx // g, dy // g
                x, y = x1, y1
                while 0 <= x - sx < n and 0 <= y - sy < n:
                    x -= sx; y -= sy
                cells = []
                while 0 <= x < n and 0 <= y < n:
                    if (x, y) not in S_set:
                        cells.append((x, y))
                    x += sx; y += sy
                non_ax_secs.append((i, j, cells))
        for r in range(0, exp_rho):
            c = hd[label][str(r)]
            D = c["D"]
            check(type(D) is int and D > 0 and c["r"] == r, f"{label} r={r}: invalid header")
            P_pts = [(x, y) for x in range(n) for y in range(n) if (x, y) not in S_set and b_grid[x][y] <= r]
            M = len(P_pts)
            check(M == c["P_r"], f"{label} r={r}: |P_r| mismatch")
            if M == 0:
                check(c["exact_ub_num"] == 0, f"{label} r={r}: non-zero ub for empty P_r")
                continue
            P_idx = {p: idx for idx, p in enumerate(P_pts)}
            active_secants = []
            for u, v, cells in non_ax_secs:
                p_on = [P_idx[cell] for cell in cells if cell in P_idx]
                if p_on:
                    active_secants.append((u, v, p_on))
            base = 2 * n + 1
            ncon = base + len(active_secants)
            u_int = [0] * ncon
            seen_u = set()
            for idx, val in c["sparse_u"]:
                check(type(idx) is int and type(val) is int and 0 <= idx < ncon and val > 0 and idx not in seen_u,
                      f"{label} r={r}: invalid dual entry")
                seen_u.add(idx)
                u_int[idx] = val
            ATu = [0] * (M + N)
            for pi, (x, y) in enumerate(P_pts):
                ATu[pi] += u_int[x] + u_int[n + y]
            for si, (x, y) in enumerate(S_pts):
                ATu[M + si] += -u_int[x] - u_int[n + y] + u_int[2 * n]
            for idx, (u_s, v_s, p_on) in enumerate(active_secants):
                ui = u_int[base + idx]
                if ui == 0: continue
                for pi in p_on: ATu[pi] += ui
                ATu[M + u_s] -= ui; ATu[M + v_s] -= ui
            ub_num = (
                sum(u_int[i] * (2 - count_x[i]) for i in range(n))
                + sum(u_int[n + j] * (2 - count_y[j]) for j in range(n))
                + u_int[2 * n] * r
                + sum(max(0, D - ATu[pi]) for pi in range(M))
                + sum(max(0, -ATu[M + si]) for si in range(N))
            )
            check(ub_num == c["exact_ub_num"], f"{label} r={r}: ub_num mismatch")
            check(Fraction(ub_num, D) < r + 1, f"{label} r={r}: fails k_LP < r+1")
        proved[label] = {'lp_rho_lb':exp_rho}
    print("  [OK] All 32 exact rational duals verified for n >= 90 (Table 6 LP rho >= 4/5 from rational inequalities)!")

    # 3B. Exact rational saturation certificates across ALL 10 boards
    sat_data = json.load(open(os.path.join(REPO_ROOT, "certificates/saturation_rational_certs_10boards.json")))["boards"]
    full = runpy.run_path(str(Path(__file__).with_name("full_lines.py")))
    endpoints = json.loads(Path(REPO_ROOT,"certificates/full_line_endpoints.json").read_text())
    check(set(endpoints)==set(sat_data)==set(loaded))
    check(len(sat_data) == 10)
    for label, _, _, _, n, N, *_ in BOARDS:
        S_pts = loaded[label][1]
        S_set = set(S_pts)
        b_grid, _ = profiles[label]
        c = sat_data[label]
        Delta = 2 * n - N
        r_sat = check_int(c["r_sat"])
        D = check_int(c["D"])
        check(D > 0 and c["Delta"] == Delta)

        count_x = [0] * n; count_y = [0] * n
        for x, y in S_pts:
            count_x[x] += 1; count_y[y] += 1

        # Build P_{r_sat} and non-axial 2-pt secants
        P_sat = {(x, y) for x in range(n) for y in range(n) if (x, y) not in S_set and b_grid[x][y] <= r_sat}
        P_prev = {(x, y) for x in range(n) for y in range(n) if (x, y) not in S_set and b_grid[x][y] <= r_sat - 1}
        non_ax_secs = []
        for i in range(N):
            x1, y1 = S_pts[i]
            for j in range(i + 1, N):
                x2, y2 = S_pts[j]
                if x1 == x2 or y1 == y2:
                    continue
                dx, dy = x2 - x1, y2 - y1
                g = math.gcd(abs(dx), abs(dy))
                sx, sy = dx // g, dy // g
                x, y = x1, y1
                while 0 <= x - sx < n and 0 <= y - sy < n:
                    x -= sx; y -= sy
                cells = []
                while 0 <= x < n and 0 <= y < n:
                    if (x, y) not in S_set:
                        cells.append((x, y))
                    x += sx; y += sy
                non_ax_secs.append((i, j, cells))

        check_int(D, "sat D")
        check_int(r_sat, "sat r_sat")
        # Verify primal at r = r_sat
        x_int = [0] * N
        seen_x = set()
        for idx, val in c["primal_at_rsat"]["x_int"]:
            check_int(idx, "x_int idx"); check_int(val, "x_int val")
            check(idx not in seen_x, f"duplicate x_int idx {idx}")
            seen_x.add(idx)
            check(0 <= idx < N and 0 <= val <= D)
            x_int[idx] = val
        check(sum(x_int) == r_sat * D)
        y_map = {}
        insert_x = [0] * n; insert_y = [0] * n
        for x, y, val in c["primal_at_rsat"]["y_int"]:
            check_int(x, "y_int x"); check_int(y, "y_int y"); check_int(val, "y_int val")
            check((x, y) not in y_map, f"duplicate y_int cell {(x, y)}")
            check((x, y) in P_sat and 0 < val <= D)
            y_map[(x, y)] = val
            insert_x[x] += val; insert_y[y] += val
        check(sum(y_map.values()) == (r_sat + Delta) * D)
        delete_x = [0] * n; delete_y = [0] * n
        for i, (x, y) in enumerate(S_pts):
            delete_x[x] += x_int[i]; delete_y[y] += x_int[i]
        for i in range(n):
            check(insert_x[i] - delete_x[i] <= (2 - count_x[i]) * D)
            check(insert_y[i] - delete_y[i] <= (2 - count_y[i]) * D)
        for u, v, cells in non_ax_secs:
            s_val = sum(y_map.get(p, 0) for p in cells)
            check(s_val <= x_int[u] + x_int[v])

        full["verify"](label,n,S_pts,b_grid,r_sat,D,x_int,y_map,endpoints[label])

        # Verify primal at x === 1 on P_{r_sat}
        y1_map = {}
        r1 = [0] * n; c1 = [0] * n
        for x, y, val in c["primal_at_x1"]["y_int"]:
            check_int(x, "y1_int x"); check_int(y, "y1_int y"); check_int(val, "y1_int val")
            check((x, y) not in y1_map, f"duplicate y1_int cell {(x, y)}")
            check((x, y) in P_sat and 0 < val <= D)
            y1_map[(x, y)] = val
            r1[x] += val; c1[y] += val
        check(sum(y1_map.values()) == 2 * n * D)
        for i in range(n):
            check(r1[i] <= 2 * D and c1[i] <= 2 * D)
        for u, v, cells in non_ax_secs:
            check(sum(y1_map.get(p, 0) for p in cells) <= 2 * D)

        # Verify dual at r_sat - 1 proving k_LP^ax(S, r_sat - 1) < (r_sat - 1) + Delta
        dp = c["dual_at_rsat_minus_1"]
        Dd = check_int(dp["D"], "dual_prev D"); mu_d = check_int(dp["mu"], "dual_prev mu")
        check_int(dp["r"], "dual_prev r")
        check(Dd > 0 and mu_d >= 0 and dp["r"] == r_sat - 1)
        ar = [check_int(v, "alpha_row") for v in dp["alpha_row"]]
        ac = [check_int(v, "alpha_col") for v in dp["alpha_col"]]
        check(len(ar) == n and len(ac) == n and all(v >= 0 for v in ar) and all(v >= 0 for v in ac))
        P_prev_list = sorted(P_prev)
        P_prev_idx = {p: idx for idx, p in enumerate(P_prev_list)}
        sec_lookup = {(u, v): cells for u, v, cells in non_ax_secs}
        lhs_y = [ar[x] + ac[y] for (x, y) in P_prev_list]
        load_x = [ar[x] + ac[y] for (x, y) in S_pts]
        seen_beta = set()
        for u, v, w in dp["beta_sec"]:
            check_int(u, "beta u"); check_int(v, "beta v"); check_int(w, "beta w")
            check((u, v) not in seen_beta, f"duplicate beta_sec {(u, v)}")
            seen_beta.add((u, v))
            check(w > 0)
            load_x[u] += w; load_x[v] += w
            for p in sec_lookup[(u, v)]:
                if p in P_prev_idx:
                    lhs_y[P_prev_idx[p]] += w
        gamma_sum = sum(max(0, Dd - v) for v in lhs_y)
        delta_sum = sum(max(0, v - mu_d) for v in load_x)
        rhs = (
            sum(ar[i] * (2 - count_x[i]) for i in range(n))
            + sum(ac[j] * (2 - count_y[j]) for j in range(n))
            + mu_d * (r_sat - 1) + gamma_sum + delta_sum
        )
        ub_prev = Fraction(rhs, Dd)
        check(ub_prev < (r_sat - 1) + Delta)
        proved[label]['r_sat'] = r_sat
        print(f"  [OK] {label:5s}: exact rational saturation at r_sat={r_sat} (primal r_sat & x=1 exact; dual(r_sat-1)={float(ub_prev):.6f} < {(r_sat-1)+Delta})")

    return proved


def compare_bounds(proved, records):
    check(set(proved)==set(records), 'different board sets')
    for label, bounds in proved.items():
        for key in ('r_sat','lp_rho_lb'):
            check(check_int(records[label][key])==bounds[key], f"{label} {key} mismatch")


def check_dimensions(record, n, N):
    for field,value in [('n',n),('N',N),('Delta',2*n-N)]:
        check(check_int(record[field])==value, f'figure field {field}')


def check_graph_summary(record, clique, n_colors):
    check(check_int(record['omega_lb'])==clique, 'budget-eleven clique summary')
    check(check_int(record['chi_ub'])==n_colors, 'budget-eleven coloring summary')
    check(record['exact'] is True, 'budget-eleven status')


def suite4(loaded, profiles):
    print("\n=== SUITE 4: Compatibility Graphs Gamma_r(C_148) (r=2..11 Cliques, Colorings, & Exact Edges) ===")
    S_pts = loaded["C148"][1]
    S_set = set(S_pts)
    b_grid, _ = profiles["C148"]

    # Precompute blocking pairs for all free cells of G_75
    ep = defaultdict(list)
    N = len(S_pts)
    for i in range(N):
        x1, y1 = S_pts[i]
        for j in range(i + 1, N):
            x2, y2 = S_pts[j]
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            sx, sy = dx // g, dy // g
            x, y = x1, y1
            while 0 <= x - sx < 75 and 0 <= y - sy < 75:
                x -= sx; y -= sy
            while 0 <= x < 75 and 0 <= y < 75:
                if (x, y) not in S_set:
                    ep[(x, y)].append((i, j))
                x += sx; y += sy

    # Matchings E(p), E(q) can share vertices. Discarding at most one
    # edge per shared endpoint leaves a matching in their union. Every
    # feasible deletion set, including F, has to hit this matching.
    masks = {p: sum(1 << v for edge in es for v in edge) for p, es in ep.items()}

    def direction(p, q):
        x, y = q[0] - p[0], q[1] - p[1]
        g = math.gcd(x,y)
        if x < 0 or (x == 0 and y < 0):
            g = -g
        return x//g, y//g

    @lru_cache(maxsize=256)
    def through(p):
        lines = defaultdict(set)
        for i, original in enumerate(S_pts):
            lines[direction(p, original)].add(i)
        return lines

    def pair_cost(p, q, r_lim):
        common = masks[p] & masks[q]
        if len(ep[p])+len(ep[q])-bin(common).count("1") > r_lim:
            return r_lim+1
        F = through(p).get(direction(p,q), ())
        # Residual edges (union of 2 matchings -> paths & even cycles)
        adj = defaultdict(set)
        for u, v in ep[p]:
            if u not in F and v not in F:
                adj[u].add(v); adj[v].add(u)
        for u, v in ep[q]:
            if u not in F and v not in F:
                adj[u].add(v); adj[v].add(u)
        vis = set()
        tau = 0
        for v in list(adj.keys()):
            if v in vis:
                continue
            stk = [v]; vis.add(v); deg_sum = 0
            while stk:
                u = stk.pop()
                deg_sum += len(adj[u])
                for nb in adj[u]:
                    if nb not in vis:
                        vis.add(nb); stk.append(nb)
            e_cnt = deg_sum // 2
            tau += (e_cnt + 1) // 2
        return len(F) + tau

    # A clique as large as a proper coloring has one representative
    # from each color. Partition by the next representative and retain
    # all compatible vertices of the other classes. An empty class
    # rules out the branch. This is exhaustive even with tied sizes.
    def transversal(groups, r):
        if not groups:
            return True
        first, *rest = sorted(groups, key=len)
        for p in first:
            reduced = []
            for group in rest:
                allowed = [q for q in group if pair_cost(p, q, r) <= r]
                if not allowed:
                    break
                reduced.append(allowed)
            else:
                if transversal(reduced, r):
                    return True
        return False

    # 4A. Verify g11_C148_405_cert.json completely
    g11 = json.load(open(os.path.join(REPO_ROOT, "certificates/g11_C148_405_cert.json")))
    P11_true = {(x, y) for x in range(75) for y in range(75) if (x, y) not in S_set and b_grid[x][y] <= 11}
    P5_true = {(x, y) for x in range(75) for y in range(75) if (x, y) not in S_set and b_grid[x][y] <= 5}
    verts = [tuple(p) for p in g11["vertices"]]
    colors = g11["coloring"]
    check(len(verts) == len(set(verts)) == len(P11_true) == 4857)
    check(set(verts) == P11_true, "Vertex set mismatch with P_11(C_148)!")
    bounds = runpy.run_path(str(Path(__file__).with_name("clique_bounds.py")))
    bounds["check_colors"](colors,len(verts),405)
    clique_pts = {verts[i] for i in g11["clique_indices"]} if "clique_indices" in g11 else {tuple(p) for p in g11["clique_vertices"]}
    check(clique_pts == P5_true and len(clique_pts) == 405)
    # Verify proper coloring across all 662,600 same-color pairs
    by_col = defaultdict(list)
    for idx, c in enumerate(colors):
        by_col[c].append(verts[idx])
    same_pairs = 0
    for c, vlist in by_col.items():
        for i in range(len(vlist)):
            for j in range(i + 1, len(vlist)):
                same_pairs += 1
                check(pair_cost(vlist[i], vlist[j], 11) > 11, f"Invalid coloring edge in color {c}!")
    check(same_pairs == 662600)
    P11_list = sorted(P11_true)
    M11 = len(P11_list)
    b11 = [len(ep[p]) for p in P11_list]
    mask11 = []
    for p in P11_list:
        mk = 0
        for u, v in ep[p]:
            mk |= (1 << u) | (1 << v)
        mask11.append(mk)
    # Precompute all pairs of P_11 points that are collinear with at least one s in S
    P11_idx = {p: idx for idx, p in enumerate(P11_list)}
    col_with_S = [set() for _ in range(M11)]
    for sx, sy in S_pts:
        by_dir = defaultdict(list)
        for idx, (px, py) in enumerate(P11_list):
            dx, dy = px - sx, py - sy
            g = math.gcd(abs(dx), abs(dy))
            dx //= g; dy //= g
            if dx < 0 or (dx == 0 and dy < 0):
                dx, dy = -dx, -dy
            by_dir[(dx, dy)].append(idx)
        for idxs in by_dir.values():
            if len(idxs) >= 2:
                for a in range(len(idxs)):
                    ia = idxs[a]
                    for b in range(a + 1, len(idxs)):
                        ib = idxs[b]
                        if ia < ib:
                            col_with_S[ia].add(ib)
                        else:
                            col_with_S[ib].add(ia)
    edge_cnt = 0
    for i in range(M11):
        bi = b11[i]; mi = mask11[i]; pi = P11_list[i]; col_i = col_with_S[i]
        for j in range(i + 1, M11):
            bs = bi + b11[j]
            if (mi & mask11[j]) == 0:
                if bs <= 10:
                    edge_cnt += 1
                elif bs == 11 and j not in col_i:
                    edge_cnt += 1
            else:
                if bs <= 10:
                    edge_cnt += 1
                elif pair_cost(pi, P11_list[j], 11) <= 11:
                    edge_cnt += 1
    check(edge_cnt == 1002915, f"Gamma_11(C_148) edge count mismatch: {edge_cnt} != 1002915")
    print(f"  [OK] Gamma_11(C_148): set(vertices)==P_11 (4,857), |E|={edge_cnt:,} exact, clique==P_5 (405), proper 405-coloring across all {same_pairs:,} same-color pairs!")

    # 4B. Verify gr_clique_bounds_C148.json for r = 2..10
    gr = json.load(open(os.path.join(REPO_ROOT, "certificates/gr_clique_bounds_C148.json")))["series"]
    check_graph_summary(gr['11'],len(clique_pts),len(by_col))
    expected_omega = {2: (1, 1), 3: (1, 1), 4: (4, 4), 5: (7, 8), 6: (23, 23), 7: (37, 37), 8: (76, 77), 9: (126, 129), 10: (216, 250)}
    for r in range(2, 11):
        entry = gr[str(r)]
        Pr_true = {(x, y) for x in range(75) for y in range(75) if (x, y) not in S_set and b_grid[x][y] <= r}
        vs = [tuple(p) for p in entry["vertices"]]
        cs = entry["colors"]
        cq = [tuple(p) for p in entry["clique_vertices"]]
        check(len(vs) == len(set(vs)) == len(Pr_true))
        check(set(vs) == Pr_true)
        check((entry["omega_lb"], entry["chi_ub"]) == expected_omega[r])
        check(len(cq) == len(set(cq)) == entry["omega_lb"])
        # Verify clique pairwise compatibility
        for i in range(len(cq)):
            check(cq[i] in Pr_true)
            for j in range(i + 1, len(cq)):
                check(pair_cost(cq[i], cq[j], r) <= r, f"Invalid clique edge at r={r}!")
        # Verify proper coloring
        bounds["check_colors"](cs,len(vs),entry["chi_ub"])
        by_c = defaultdict(list)
        for p, c in zip(vs, cs):
            by_c[c].append(p)
        if r in (5,8):
            check(not transversal(list(by_c.values()), r), f"Larger clique at {r}")
            print(f"  [OK] r={r}: no clique meets all {len(by_c)} colors, omega={len(cq)}")
        for vlist in by_c.values():
            for i in range(len(vlist)):
                for j in range(i + 1, len(vlist)):
                    check(pair_cost(vlist[i], vlist[j], r) > r, f"Invalid coloring at r={r}!")
        if r in (9,10):
            bounds["verify"](
                r, entry, ep, masks, pair_cost)
    print("  [OK] Gamma_r(C_148) for r=2..10: all cliques & supplied proper colorings independently verified!")


    # The 13-point set in Section 5 has no pair forcing a deletion.
    def col(p,q,z):
        return (p[0]-z[0])*(q[1]-z[1]) == (q[0]-z[0])*(p[1]-z[1])
    B = [(0,3),(1,11),(2,67),(5,71),(6,74),(12,45),(59,1),
         (64,64),(65,0),(68,4),(70,69),(73,68),(74,70)]
    check(len(set(B))==13 and set(B)<=P5_true and max(len(ep[p]) for p in B)==3)
    check(not any(col(p,q,z) for p,q in combinations(B,2) for z in S_set))
    for triple in combinations(B,3):
        check(not col(*triple))
        removed = {i for p in triple for i,j in ep[p]}
        check(len(removed)<=9 and all(i in removed or j in removed
                                      for p in triple for i,j in ep[p]))
    tex = open(os.path.join(REPO_ROOT,"lp_near_extremal_en.tex")).read()
    block = tex.split(r"\label{res:triple}")[1].split(r"\end{compresult}")[0]
    check([(int(x),int(y)) for x,y in re.findall(r"\((\d+),(\d+)\)",block)] == B)
    print("  [OK] All 286 triples in B are separately insertable within nine deletions.")

    # Small counterexample in the concluding discussion. Use direct
    # enumeration of all retained sets, independent of the cover solver.
    S = {(0,0),(0,2),(1,2),(1,3),(2,0),(2,1),(3,1),(3,3)}
    free = set(product(range(4), repeat=2)) - S
    def valid(T):
        return not any(col(*t) for t in combinations(T,3))
    check(valid(S) and min(sum(col(p,u,v) for u,v in combinations(S,2)) for p in free)==2)
    costs = {}
    triangles = set()
    for A in combinations(sorted(free),5):
        if not valid(A):
            continue
        costs[A] = next(d for d in range(9) if any(valid(set(A)|set(K))
                        for K in combinations(S,8-d)))
        remaining = {s for s in S if not any(col(s,p,q) for p,q in combinations(A,2))}
        H = {frozenset((u,v)) for u,v in combinations(remaining,2) if any(col(p,u,v) for p in A)}
        if any(all(frozenset(e) in H for e in combinations(t,2)) for t in combinations(remaining,3)):
            triangles.add(A)
        if A == ((0,1),(0,3),(1,0),(2,2),(3,2)):
            check(H == set(map(frozenset, combinations([(1,3),(3,1),(3,3)],2))))
    best = {A for A,d in costs.items() if d == min(costs.values())}
    check((min(costs.values()),len(best),len(best & triangles)) == (6,26,6))
    check(((0,1),(0,3),(1,0),(2,2),(3,2)) in best)
    print("  [OK] G4: 26 minimizers at cost six, six with a triangle.")


def suite5(loaded):
    print("\n=== SUITE 5: 23 forest representatives and two cyclic witnesses ===")
    anat = json.load(open(os.path.join(REPO_ROOT, "certificates/minimizer_anatomy_n75.json")))
    cnt = 0
    for bname, prefix in [("C148", "C148"), ("F74_0", "F74_0_emb_0_0"), ("F74_1", "F74_1_emb_0_0")]:
        S_pts = loaded[bname][1]
        S_set = set(S_pts)
        for k_str, rec in anat[bname].items():
            k = int(k_str)
            d = json.load(open(os.path.join(REPO_ROOT, rec["file"])))
            sol = d["solutions"][0]
            A = [tuple(p) for p in sol["A"]]
            R = [tuple(p) for p in sol["R"]]
            check(len(A) == len(set(A)) == k)
            check(len(R) == len(set(R)) == rec["d"])
            for x, y in A:
                check(0 <= x < 75 and 0 <= y < 75 and (x, y) not in S_set)
            for p in R:
                check(p in S_set)
            verify_t0(75, list((S_set - set(R)) | set(A)))
            # Recompute F(A), H_A, forest, tau
            F = set()
            for i in range(k):
                for j in range(i + 1, k):
                    for idx, (sx, sy) in enumerate(S_pts):
                        if (A[j][0] - A[i][0]) * (sy - A[i][1]) == (A[j][1] - A[i][1]) * (sx - A[i][0]):
                            F.add(idx)
            edges = set()
            sum_b = 0
            for px, py in A:
                by_dir = defaultdict(list)
                for idx, (sx, sy) in enumerate(S_pts):
                    dx, dy = sx - px, sy - py
                    g = math.gcd(abs(dx), abs(dy))
                    dx //= g; dy //= g
                    if dx < 0 or (dx == 0 and dy < 0):
                        dx, dy = -dx, -dy
                    by_dir[(dx, dy)].append(idx)
                for idxs in by_dir.values():
                    if len(idxs) == 2:
                        sum_b += 1
                        u, v = min(idxs), max(idxs)
                        if u not in F and v not in F:
                            edges.add((u, v))
            verts = {u for e in edges for u in e}
            adj = defaultdict(list)
            for u, v in edges:
                adj[u].append(v); adj[v].append(u)
            vis = set(); comps = 0
            for v in verts:
                if v not in vis:
                    comps += 1; stk = [v]; vis.add(v)
                    while stk:
                        u = stk.pop()
                        for nb in adj[u]:
                            if nb not in vis:
                                vis.add(nb); stk.append(nb)
            check(len(edges) == len(verts) - comps, f"Cycle in {bname} k={k}!")
            vis2 = set(); tau = 0
            def dp(u, par):
                vis2.add(u)
                inc, exc = 1, 0
                for nb in adj[u]:
                    if nb == par: continue
                    ci, ce = dp(nb, u)
                    inc += min(ci, ce); exc += ci
                return inc, exc
            for v in verts:
                if v not in vis2:
                    ci, ce = dp(v, -1)
                    tau += min(ci, ce)
            check(len(F) + tau == rec["d"] and len(verts) == rec["V_plus"] and len(edges) == rec["E"])
            check(sum_b - rec["d"] == rec["savings"])
            cnt += 1
    check(cnt == 23)
    examples = runpy.run_path(str(Path(__file__).with_name("local_checks.py")))
    examples["validate"](loaded)
    census = json.loads(Path(REPO_ROOT,"certificates/compatibility.json").read_text())
    runpy.run_path(str(Path(__file__).with_name("compatibility.py")))["verify"](census,set(loaded["C148"][1]))
    tex = Path(REPO_ROOT,"lp_near_extremal_en.tex").read_text()
    rec = json.loads(Path(REPO_ROOT,"certificates/local_examples.json").read_text())
    for key,start,end in [("Q",r"\label{eq:quad}",r"\end{equation}"),
                          ("B",r"\label{res:triple}",r"\end{compresult}")]:
        block = tex.split(start)[1].split(end)[0]
        check([[int(a),int(b)] for a,b in re.findall(r"\((\d+),(\d+)\)",block)]==rec[key])
    runpy.run_path(str(Path(__file__).with_name("check_orbits.py")))
    unsat_log = open(os.path.join(REPO_ROOT, "phase3/dmin_unsat_k1_to_7.txt")).read()
    expected_unsat_tuples = set()
    bname_to_log = {"C148": "C148", "F74_0": "F74_0_emb_0_0", "F74_1": "F74_1_emb_0_0"}
    for bname, log_b in bname_to_log.items():
        for k in range(1, 8):
            d_val = anat[bname][str(k)]["d"]
            expected_unsat_tuples.add((log_b, d_val - 1, k))
    found_unsat_tuples = set()
    blocks = re.split(r"^===\s+", unsat_log, flags=re.M)[1:]
    for blk in blocks:
        m_hdr = re.match(r"(\S+)\s+r=(\d+)\s+k=(\d+)\b", blk)
        check(m_hdr is not None, f"Malformed UNSAT log block header: {blk[:60]}")
        b_tok, r_tok, k_tok = m_hdr.group(1), int(m_hdr.group(2)), int(m_hdr.group(3))
        m_info = re.search(rf"^INFO\s+r={r_tok}\s+target_k={k_tok}\b", blk, re.M)
        m_res = re.search(r"^RESULT\s+UNSAT\b", blk, re.M)
        check(m_info is not None and m_res is not None, f"Incomplete UNSAT block for {(b_tok, r_tok, k_tok)}")
        found_unsat_tuples.add((b_tok, r_tok, k_tok))
    check(found_unsat_tuples == expected_unsat_tuples,
          f"UNSAT tuple-set mismatch: missing={expected_unsat_tuples - found_unsat_tuples}, extra={found_unsat_tuples - expected_unsat_tuples}")

    decisive_k8_9 = {
        ("C148", 11, 8): "phase2/dmin_C148_k8_r11.json",
        ("F74_0_emb_0_0", 11, 8): "phase2/dmin_F74_0_emb_0_0_k8_r11.json",
        ("F74_1_emb_0_0", 12, 8): "phase2/dmin_F74_1_emb_0_0_k8_r12.json",
        ("C148", 12, 9): "phase3/dmin_C148_k9_r12.json",
        ("F74_0_emb_0_0", 12, 9): "phase3/dmin_F74_0_k9_r12.json",
    }
    savings = [row["savings"] for board in anat.values() for row in board.values()]
    check(sum(v > 0 for v in savings) == 19 and max(savings) == anat["F74_0"]["8"]["savings"] == 22)
    replay = json.load(open(os.path.join(REPO_ROOT, "verification/bnb.json")))
    expected = expected_unsat_tuples | set(decisive_k8_9)
    driver = runpy.run_path(str(Path(__file__).with_name("replay_bnb.py")))
    for label,bound in driver["LARGE"].items():
        expected.update((label,r,r+1) for r in range(bound))
        check(Path(REPO_ROOT,"data",label+".txt").read_text() ==
              "".join(f"{x} {y}\n" for x,y in sorted(loaded[label][1])))
    planned = {(name,r,k) for name,rs in driver["BUDGETS"].items() for k,r in enumerate(rs,1)}
    check(len(replay) == len(expected) == 100 and planned == expected, "Exclusion schedule mismatch")
    check({(j["input"], j["r"], j["target_k"]) for j in replay}
          == {("data/"+b+".txt",r,k) for b,r,k in expected}, "Archived case mismatch")
    for j in replay:
        with open(os.path.join(REPO_ROOT,j["input"]), "rb") as f:
            check(hashlib.sha256(f.read()).hexdigest() == j["sha256"])
        name = Path(j["input"]).stem
        check(j["grid_n"] == loaded[name.split("_emb")[0]][0] and j["result"] == "UNSAT" and j["solutions"] == [])
        key = (name, check_int(j["r"]), check_int(j["target_k"]))
        if key in decisive_k8_9:
            raw = json.loads(Path(REPO_ROOT, decisive_k8_9[key]).read_text())
            # Historical runs can have different timings. All search counters must match.
            raw.pop("elapsed_sec")
            check(all(type(v) is int for k,v in raw.items() if k not in ("result", "solutions")))
            check(raw == {k:v for k,v in j.items() if k not in ("input", "grid_n", "sha256")},
                  f"Decisive UNSAT JSON mismatch in {decisive_k8_9[key]}")
    print(f"  [OK] {len(replay)} archived exclusions: cases, input digests and recorded statuses checked.")
    print("  [OK] 24 attainable entries, two explicit cycles. Optimality requires exclusion replay.")


def check_prefix(record,reconstructed):
    check(check_int(record["c_pref"])==reconstructed, "plotted prefix length mismatch")


def suite6(loaded, profiles, verify_cpsat=False, cpsat_workers=1, cpsat_timeout=120.0):
    print("\n=== SUITE 6: thresholds, proposed forcing sets, propagation and removal trials ===")
    # 6A. Exact integer inclusion-exclusion r_crit
    stats = {}
    expected_rcrit = {"C148": 46, "F74_0": 49, "F74_1": 49, "D90": 45, "P90": 49, "D92": 47, "P92": 50, "D94": 53, "D96": 51, "D98": 54}
    for label, _, _, _, n, N, *_ in BOARDS:
        _, free_b = profiles[label]
        hist = defaultdict(int)
        for v in free_b:
            hist[v] += 1
        rc = None
        for r in range(1, N + 1):
            denom = math.comb(N, r)
            num = 0
            for bval, cnt in hist.items():
                s = 0
                for j in range(bval + 1):
                    if N - 2 * j < r:
                        break
                    term = math.comb(bval, j) * math.comb(N - 2 * j, r)
                    s += term if j % 2 == 0 else -term
                num += cnt * s
            if num >= r * denom:
                rc = r
                break
        stats[label] = [rc]
        check(rc == expected_rcrit[label], f"{label} r_crit={rc} != {expected_rcrit[label]}")
    print("  [OK] All 10 exact integer inclusion-exclusion r_crit values verified!")

    # 6B. All 10 strong forcing certificates (subset validity + distinctness + optional CP-SAT)
    forcing_files = {
        "C148":  ("phase4/forcing_set_C148_size67.json", 67),
        "F74_0": ("phase4/forcing_set_F74_0_emb_0_0_size65.json", 65),
        "F74_1": ("phase4/forcing_set_F74_1_emb_0_0_size65.json", 65),
        "D90":   ("phase7/forcing_set_n90_k168_direct_size87.json", 87),
        "P90":   ("phase7/forcing_set_n90_k172_pad89_size90.json", 90),
        "D92":   ("phase7/forcing_set_n92_k172_direct_size91.json", 91),
        "P92":   ("certificates/forcing_set_P92_size92.json", 92),
        "D94":   ("phase7/forcing_set_n94_k180_direct_size92.json", 92),
        "D96":   ("phase7/forcing_set_n96_k184_direct_size96.json", 96),
        "D98":   ("phase7/forcing_set_n98_k188_direct_size92.json", 92),
    }
    cpsat_results = {}
    for label, (rel, exp_sz) in forcing_files.items():
        n, S_pts = loaded[label]
        S_set = set(S_pts)
        fj = json.load(open(os.path.join(REPO_ROOT, rel)))
        C_raw = fj.get("C_points") or fj.get("anchor_points") or fj.get("C_pts") or fj.get("forcing_set") or fj.get("points") or fj.get("C")
        C = [tuple(p) for p in C_raw]
        check(len(C) == len(set(C)) == exp_sz, f"{label} forcing size mismatch")
        check(set(C) < S_set, f"{label}: forcing subset must be proper here")
        stats[label].append(len(C))
        if verify_cpsat:
            from ortools.sat.python import cp_model
            C_set = set(C)
            blocked = bytearray(n * n)
            for i in range(len(C)):
                x1, y1 = C[i]
                for j in range(i + 1, len(C)):
                    x2, y2 = C[j]
                    dx, dy = x2 - x1, y2 - y1
                    g = math.gcd(abs(dx), abs(dy))
                    sx, sy = dx // g, dy // g
                    x, y = x1, y1
                    while 0 <= x - sx < n and 0 <= y - sy < n:
                        x -= sx; y -= sy
                    while 0 <= x < n and 0 <= y < n:
                        blocked[x * n + y] = 1
                        x += sx; y += sy
            Q = [(x, y) for x in range(n) for y in range(n) if (x, y) not in C_set and not blocked[x * n + y]]
            model = cp_model.CpModel()
            z = [model.NewBoolVar(f"z_{i}") for i in range(len(Q))]
            model.Add(sum(z) == len(S_pts) - len(C))
            model.Add(sum(z[i] for i, p in enumerate(Q) if p not in S_set) >= 1)
            for cx, cy in C:
                by_dir = defaultdict(list)
                for i, (qx, qy) in enumerate(Q):
                    dx, dy = qx - cx, qy - cy
                    g = math.gcd(abs(dx), abs(dy))
                    dx //= g; dy //= g
                    if dx < 0 or (dx == 0 and dy < 0):
                        dx, dy = -dx, -dy
                    by_dir[(dx, dy)].append(i)
                for idxs in by_dir.values():
                    if len(idxs) >= 2:
                        model.Add(sum(z[i] for i in idxs) <= 1)
            lines_q = defaultdict(set)
            for i in range(len(Q)):
                x1, y1 = Q[i]
                for j in range(i + 1, len(Q)):
                    x2, y2 = Q[j]
                    dx, dy = x2 - x1, y2 - y1
                    g = math.gcd(abs(dx), abs(dy))
                    sx, sy = dx // g, dy // g
                    if sx < 0 or (sx == 0 and sy < 0):
                        sx, sy = -sx, -sy
                    lk = (sx, sy, sx * y1 - sy * x1)
                    lines_q[lk].add(i); lines_q[lk].add(j)
            for idxs in lines_q.values():
                if len(idxs) >= 3:
                    model.Add(sum(z[i] for i in idxs) <= 2)
            anchor_x = [0] * n; anchor_y = [0] * n
            for cx, cy in C: anchor_x[cx] += 1; anchor_y[cy] += 1
            pool_x = defaultdict(list); pool_y = defaultdict(list)
            for i, (qx, qy) in enumerate(Q): pool_x[qx].append(i); pool_y[qy].append(i)
            for r_i, idxs in pool_x.items(): model.Add(sum(z[i] for i in idxs) <= 2 - anchor_x[r_i])
            for c_i, idxs in pool_y.items(): model.Add(sum(z[i] for i in idxs) <= 2 - anchor_y[c_i])
            solver = cp_model.CpSolver()
            solver.parameters.random_seed = 1
            solver.parameters.linearization_level = 2
            solver.parameters.num_search_workers = cpsat_workers
            solver.parameters.max_time_in_seconds = cpsat_timeout
            st = solver.Solve(model)
            cpsat_results[label] = (solver.StatusName(st), round(solver.WallTime(), 2))
            print(f"    [CP-SAT] {label:5s}: {cpsat_results[label][0]} ({cpsat_results[label][1]}s)")
    if verify_cpsat:
        check(len(cpsat_results) == 10, f"Expected 10 CP-SAT solves, got {len(cpsat_results)}")
        bad = {k: v for k, v in cpsat_results.items() if v[0] != "INFEASIBLE"}
        check(not bad, f"CP-SAT non-INFEASIBLE boards: {bad}")
    print(f"  [OK] 10 proposed forcing sets (membership, size and distinctness" + ("; 10/10 CP-SAT INFEASIBLE" if verify_cpsat else "") + ")!")

    # 6C. Inclusion-minimal propagation cores across ALL 10 boards (full recovery + single-point minimality)
    im = json.load(open(os.path.join(REPO_ROOT, "certificates/inclusion_minimal_prop_cores_10boards.json")))["boards"]
    pl_cache = {}
    for label, _, _, _, n, N, *_ in BOARDS:
        S_pts = loaded[label][1]
        S_set = set(S_pts)
        pl = precompute_pair_lines(n, S_pts)
        pl_cache[label] = pl
        core = [tuple(p) for p in im[label]["core_pts"]]
        check(len(core) == len(set(core)) == im[label]["minimal_core_size"])
        check(set(core).issubset(S_set))
        fk, _ = deterministic_propagate(n, N, core, pl, rule_le2=True)
        check(fk == S_set, f"{label} minimal core failed full recovery!")
        partial = []
        for i in range(len(core)):
            sub = core[:i] + core[i + 1:]
            fk_sub, _ = deterministic_propagate(n, N, sub, pl, rule_le2=True)
            check(len(fk_sub) < N, f"{label} core not inclusion-minimal at index {i}!")
            gain = len(fk_sub)-len(sub)
            if gain:
                partial.append({"removed":list(core[i]),"gain":gain,"final_size":len(fk_sub)})
        check(partial == im[label]["single_pt_partial_cases"])
        check(len(partial)==im[label]["single_pt_partial_count"])
        check(len(core)-len(partial)==im[label]["single_pt_zero_gain"])
        check(max((t["gain"] for t in partial),default=0)==im[label]["single_pt_max_partial_gain"])
    check(sum(v["single_pt_partial_count"] for v in im.values())==74)
    check(sum(v["single_pt_zero_gain"] for v in im.values())==805)
    print("  [OK] Final cores: 805 stalls and 74 partial cascades after 879 single removals.")
    print("  [OK] All 10 inclusion-minimal propagation cores verified (full recovery + single-point minimality)!")

    s12_all = json.load(open(os.path.join(REPO_ROOT, "phase7/step1_2a_results.json")))
    exp_pref = {
        "C148": (88, 0), "F74_0": (89, 0), "F74_1": (97, 0),
        "D90": (124, 0), "P90": (143, 0), "D92": (132, 0), "P92": (161, 12),
        "D94": (141, 0), "D96": (152, 0), "D98": (133, 0),
    }
    s12_key = {
        "D90": "n90_k168_direct", "P90": "n90_k172_pad89", "D92": "n92_k172_direct",
        "P92": "n92_k174_pad91", "D94": "n94_k180_direct", "D96": "n96_k184_direct", "D98": "n98_k188_direct",
    }
    for label,key in s12_key.items():
        entry = s12_all[key]
        path = Path(REPO_ROOT,entry["rle_file"])
        check(hashlib.sha256(path.read_bytes()).hexdigest()==entry["rle_sha256"])
        check(load_rle(str(path))==loaded[label])
    for label, (exp_cp, exp_gp) in exp_pref.items():
        n, S_pts = loaded[label]
        N = len(S_pts); S_set = set(S_pts); pl = pl_cache[label]
        # Exact integer-scaled greedy order with lexicographic tie-breaking on ALL 10 boards
        free_pairs = defaultdict(list)
        for i in range(N):
            x1, y1 = S_pts[i]
            for j in range(i + 1, N):
                x2, y2 = S_pts[j]
                dx, dy = x2 - x1, y2 - y1
                g = math.gcd(abs(dx), abs(dy))
                sx, sy = dx // g, dy // g
                x, y = x1, y1
                while 0 <= x - sx < n and 0 <= y - sy < n:
                    x -= sx; y -= sy
                while 0 <= x < n and 0 <= y < n:
                    if (x, y) not in S_set:
                        free_pairs[(x, y)].append((i, j))
                    x += sx; y += sy
        b_max = max(len(v) for v in free_pairs.values())
        L = 1
        for b in range(1, b_max + 1):
            L = math.lcm(L, b)
        L2 = L * L
        W = [0] + [L2 // (b * b) for b in range(1, b_max + 1)]
        cell_pairs = list(free_pairs.values())
        cur_b = [len(pairs) for pairs in cell_pairs]
        pt_to_cells = [[] for _ in range(N)]
        scores = [0] * N
        for ci, pairs in enumerate(cell_pairs):
            wb = W[cur_b[ci]]
            for u, v in pairs:
                pt_to_cells[u].append((ci, v))
                pt_to_cells[v].append((ci, u))
                scores[u] += wb
                scores[v] += wb
        alive = [True] * N
        drop_ord = []
        for _ in range(N):
            best_i = None; best_key = None
            for i in range(N):
                if not alive[i]: continue
                key = (scores[i], S_pts[i])
                if best_key is None or key < best_key:
                    best_key = key; best_i = i
            alive[best_i] = False
            drop_ord.append(best_i)
            affected = defaultdict(int)
            for ci, other in pt_to_cells[best_i]:
                if alive[other]:
                    affected[ci] += 1
            for ci, dec in affected.items():
                old_b = cur_b[ci]
                new_b = old_b - dec
                cur_b[ci] = new_b
                old_w = W[old_b]
                new_w = W[new_b] if new_b > 0 else 0
                delta = new_w - old_w
                for u, v in cell_pairs[ci]:
                    if u == best_i:
                        if alive[v]: scores[v] -= old_w
                    elif v == best_i:
                        if alive[u]: scores[u] -= old_w
                    elif alive[u] and alive[v]:
                        scores[u] += delta; scores[v] += delta
        check(sorted(drop_ord) == list(range(N)), f"{label}: invalid greedy permutation")
        if label in s12_key:
            arch_ord = s12_all[s12_key[label]]["drop_order"]
            check(drop_ord == arch_ord, f"{label}: archived drop_order deviates from exact lexicographic greedy order!")
        pref_ord = [S_pts[i] for i in reversed(drop_ord)]
        fk_c, _ = deterministic_propagate(n, N, pref_ord[:exp_cp], pl, rule_le2=True)
        check_prefix(im[label],exp_cp)
        check(fk_c == S_set, f"{label}: prefix {exp_cp} failed recovery")
        fk_m1, _ = deterministic_propagate(n, N, pref_ord[:exp_cp - 1], pl, rule_le2=True)
        check(len(fk_m1) < N, f"{label}: prefix {exp_cp - 1} unexpectedly recovered full board")
        gain_m1 = len(fk_m1) - (exp_cp - 1)
        check(gain_m1 == exp_gp, f"{label}: g_pref mismatch {gain_m1} != {exp_gp}")
        # Reconstruct ascending-lexicographic pruning from C_pref (single pass suffices by monotonicity of Phi)
        pruned = sorted(pref_ord[:exp_cp])
        kept = []
        for idx_p, pt in enumerate(pruned):
            cand = kept + pruned[idx_p + 1:]
            fk_p, _ = deterministic_propagate(n, N, cand, pl, rule_le2=True)
            if fk_p != S_set:
                kept.append(pt)
        pruned = kept
        stats[label].extend([exp_cp, gain_m1, len(pruned)])
        arch_core = sorted(tuple(p) for p in im[label]["core_pts"])
        check(pruned == arch_core, f"{label}: reconstructed ascending-lexicographic core (len {len(pruned)}) != archived core (len {len(arch_core)})!")
    print("  [OK] All 10 exact integer-scaled lexicographic greedy orders, (c_pref, g_pref), and deterministic ascending-lexicographic C_inc reconstructions verified!")

    cyclic = runpy.run_path(str(Path(__file__).with_name("cyclic_cores.py")))
    rebuilt = cyclic["reconstruct"](loaded,deterministic_propagate,pl_cache)
    check(rebuilt==json.loads(Path(REPO_ROOT,"certificates/cyclic_cores.json").read_text()))
    check(all(x["size"]<im[k]["minimal_core_size"] for k,x in rebuilt.items()))
    print("  [OK] Six cyclic orders, cores and all single deletions verified.")

    # 6D. Exhaustive 790 single-point removal cascades on the 7 archived single-pass pruned cores
    s12 = json.load(open(os.path.join(REPO_ROOT, "phase7/step1_2a_results.json")))
    casc = json.load(open(os.path.join(REPO_ROOT, "certificates/single_point_cascades.json")))["boards"]
    total_rem = 0
    for label, rec in casc.items():
        n, S_pts = loaded[label]
        N = len(S_pts)
        pl = pl_cache[label]
        core = [S_pts[i] for i in s12[rec["key"]]["percolation_rowcol"]["core_indices"]]
        zero = 0; full = 0; partial = []
        for i, pt in enumerate(core):
            sub = core[:i] + core[i + 1:]
            fk, _ = deterministic_propagate(n, N, sub, pl, rule_le2=True)
            gain = len(fk) - len(sub)
            if gain == 0:
                zero += 1
            elif len(fk) == N:
                full += 1
            else:
                partial.append((list(pt), gain, len(fk)))
        check(zero == rec["zero_gain"] and full == rec["full_recovery"])
        exp_part = [(x["removed"], x["gain"], x["final_size"]) for x in rec["partial_cascades"]]
        check(partial == exp_part, f"{label} cascade mismatch")
        total_rem += len(core)
    check(total_rem == 790)
    print("  [OK] Exhaustive 790 single-point removal cascades verified against certificates/single_point_cascades.json!")
    return stats


def detect_sym_t1(n, pts):
    S = set(pts)
    r90 = {(n - 1 - y, x) for (x, y) in S} == S
    r180 = {(n - 1 - x, n - 1 - y) for (x, y) in S} == S
    ref = any({f(x, y) for (x, y) in S} == S for f in [
        lambda x, y: (y, x), lambda x, y: (n - 1 - x, y),
        lambda x, y: (x, n - 1 - y), lambda x, y: (n - 1 - y, n - 1 - x)])
    if r90 and ref: return "D4"
    if r90: return "C4"
    if r180 and ref: return "D2"
    if r180: return "C2"
    if ref: return "D1"
    return "trivial"


def suite7(loaded, profiles, proved, stats):
    print("\n=== SUITE 7: Manuscript vs. records and metadata ===")
    tex = open(os.path.join(REPO_ROOT, "lp_near_extremal_en.tex")).read()

    m_tab1 = re.search(r"\\label\{tab:master\}.*?\\bottomrule", tex, re.S)
    check(m_tab1 is not None, "Table 1 not found in lp_near_extremal_en.tex")
    tab1_body = m_tab1.group(0)
    base = Path(REPO_ROOT,'thomas')
    t_local = json.loads((base/'local.json').read_text())
    t_core = json.loads((base/'core.json').read_text())
    t_lp = json.loads((base/'thomas_lp.json').read_text())
    t_board = load_rle(base/'T148.rle')
    loaded = dict(loaded, T148=t_board)
    profiles = dict(profiles, T148=compute_blocking_counts(*t_board))
    check(detect_sym_t1(*t_board)=='C4', 'rotation group')
    t1_patterns = [
        ("T148", r"\$T_\{148\}\$"),
        ("C148", r"\$C_\{148\}\$"), ("F74_0", r"\$F_\{74,0\}\$"), ("F74_1", r"\$F_\{74,1\}\$"),
        ("D90", r"\$\\Dboard\{90\}\$"), ("P90", r"\$\\Pboard\{90\}\$"),
        ("D92", r"\$\\Dboard\{92\}\$"), ("P92", r"\$\\Pboard\{92\}\$"),
        ("D94", r"\$\\Dboard\{94\}\$"), ("D96", r"\$\\Dboard\{96\}\$"), ("D98", r"\$\\Dboard\{98\}\$"),
    ]
    exp_sym_tex = {
        "T148": "$C_4$",
        "C148": "trivial", "F74_0": "trivial", "F74_1": "trivial",
        "D90": "$C_4$", "P90": "trivial", "D92": "$C_4$", "P92": "trivial",
        "D94": "$C_4$", "D96": "$C_2$", "D98": "$C_4$",
    }
    for label, bpat in t1_patterns:
        row_m = re.search(rf"^\s*{bpat}\s*&([^\n]+?)\\\\", tab1_body, re.M)
        check(row_m is not None, f"Table 1 row {label} not found")
        cols = [c.strip() for c in row_m.group(1).split("&")]
        check(len(cols) >= 7, f"Table 1 row {label} column count < 7: {cols}")
        n, pts = loaded[label]
        N = len(pts); Delta = 2 * n - N
        b_grid, free_b = profiles[label]
        b_mean = round(Fraction(100*sum(free_b),len(free_b)))
        b_max = max(free_b)
        p2 = sum(1 for v in free_b if v <= 2)
        p5 = sum(1 for v in free_b if v <= 5)
        check(int(cols[0]) == n, f"Table 1 n mismatch {label}")
        check(int(cols[1]) == N, f"Table 1 N mismatch {label}")
        check(int(cols[2]) == Delta, f"Table 1 Delta mismatch {label}")
        check(cols[3] == f"{b_mean//100}.{b_mean%100:02d}", f"Table 1 b_mean mismatch {label}: {cols[3]} != {b_mean//100}.{b_mean%100:02d}")
        check(int(cols[4]) == b_max, f"Table 1 b_max mismatch {label}: {cols[4]} != {b_max}")
        m_p25 = re.match(r"(\d+)\s*/\s*(\d+)", cols[5])
        check(m_p25 is not None and int(m_p25.group(1)) == p2 and int(m_p25.group(2)) == p5,
              f"Table 1 |P2|/|P5| mismatch {label}: {cols[5]} != {p2}/{p5}")
        m_pad = re.fullmatch(r"pad \(\$(C_\d|D_\d)\$\)", cols[6])
        if m_pad:
            # Padded board: trivial full-grid symmetry; the cited group is that of the
            # embedded (n-1)x(n-1) source square [0, n-2]^2 holding the original configuration.
            check(exp_sym_tex[label] == "trivial", f"Table 1 sym mismatch {label}: padded board must be trivial on G_n")
            inner = [(x, y) for (x, y) in pts if x <= n - 2 and y <= n - 2]
            g_inner = detect_sym_t1(n - 1, inner)
            check(g_inner == m_pad.group(1).replace("_", ""),
                  f"Table 1 embedded sym mismatch {label}: {cols[6]} vs embedded {g_inner}")
        else:
            check(cols[6] == exp_sym_tex[label], f"Table 1 sym mismatch {label}: {cols[6]} != {exp_sym_tex[label]}")
        check(len(cols) == 9, f"Table 1 row {label} expected 9 data columns, got {len(cols)}")
        m_sha = re.fullmatch(r"\\texttt\{([0-9a-f]{12})\}", cols[8])
        exp_sha12 = canonical_sha256(pts)[:12]
        check(m_sha is not None and m_sha.group(1) == exp_sha12,
              f"Table 1 SHA-256 mismatch {label}: {cols[8]} != {exp_sha12}")
    print("  [OK] Table 1 numerical, symmetry and digest fields verified (11/11 rows: n, N, Delta, b_mean, b_max, |P2|/|P5|, sym, SHA-256)!")

    ulp = json.load(open(os.path.join(REPO_ROOT, "certificates/unified_support_lp_ax.json")))
    compare_bounds(proved, ulp)
    for name in ulp:
        check_dimensions(ulp[name],loaded[name][0],len(loaded[name][1]))
    cyclic = json.loads(Path(REPO_ROOT,'certificates/cyclic_cores.json').read_text())
    cyclic['T148'] = t_core['cyclic']
    proved = dict(proved,T148={'lp_rho_lb':6,'r_sat':6})
    ulp['T148'] = dict(proved['T148'],by_r={})
    for r in range(2,8):
        if r==2:
            opt = 0
        elif r==7:
            opt = r+2
        else:
            rec = t_lp[str(r)]
            opt = sum(w for p,w in rec['Y'])/rec['D']
        ulp['T148']['by_r'][str(r)] = dict(k_LP_ax=opt,P_r=sum(b<=r for b in profiles['T148'][1]))
    m_tab2 = re.search(r"\\label\{tab:lp_n75\}.*?\\bottomrule", tex, re.S)
    check(m_tab2 is not None, "Table 2 not found in lp_near_extremal_en.tex")
    tab2_body = m_tab2.group(0)
    for label,bpat in t1_patterns[:4]:
        row_m = re.search(rf"^\s*{bpat}\s*&([^\n]+?)\\\\", tab2_body, re.M)
        check(row_m is not None, f"Table 2 row {label} not found")
        cols = [c.strip() for c in row_m.group(1).split("&")]
        check(len(cols) == 6, f"Table 2 row {label} col count != 6")
        r_sat_b = ulp[label]["r_sat"]
        max_dag = proved[label]["lp_rho_lb"]-1
        for idx, r in enumerate(range(2, 8)):
            m_cell = re.fullmatch(r"\$([0-9]+\.[0-9]{3})(\^\{\\(?:dagger|ddagger)\})?\$\s*\((\d+)\)", cols[idx])
            check(m_cell is not None, f"Table 2 parse error {label} r={r}: {cols[idx]}")
            val_str, marker, pr_int = m_cell.group(1), m_cell.group(2) or "", int(m_cell.group(3))
            exp_marker = r"^{\dagger}" if r <= max_dag else (r"^{\ddagger}" if r == r_sat_b - 1 else "")
            check(marker == exp_marker, f"Table 2 marker mismatch {label} r={r}: {marker!r} != {exp_marker!r}")
            ref = ulp[label]["by_r"][str(r)]
            exp_val_str = f"{ref['k_LP_ax']:.3f}"
            check(val_str == exp_val_str, f"Table 2 k_LP mismatch {label} r={r}: {val_str} != {exp_val_str}")
            check(pr_int == ref["P_r"], f"Table 2 |P_r| mismatch {label} r={r}: {pr_int} != {ref['P_r']}")
    print("  [OK] Table 2: 24 entries agree with stored numerical values, support sizes and markers.")

    anat = json.load(open(os.path.join(REPO_ROOT, "certificates/minimizer_anatomy_n75.json")))
    m_tab3 = re.search(r"\\label\{tab:dmin\}.*?\\bottomrule", tex, re.S)
    check(m_tab3 is not None, "Table 4 not found in lp_near_extremal_en.tex")
    tab3_body = m_tab3.group(0)
    t_graph = runpy.run_path(str(Path(REPO_ROOT,'code/local_checks.py')))['graphs'](set(t_board[1]))
    for k in range(1, 9):
        row_re = re.search(rf"^\s*{k}\s*&([^\n]+?)\\\\", tab3_body, re.M)
        check(row_re is not None, f"Table 4 row k={k} not found")
        cols = [c.strip() for c in row_re.group(1).split("&")]
        check(len(cols) == 8, f"Table 4 row k={k} col count != 8")
        for idx, bname in enumerate(["C148", "F74_0", "F74_1"]):
            if str(k) in anat[bname]:
                rec = anat[bname][str(k)]
                check(int(cols[2 * idx]) == rec["d"], f"Table 4 d_min mismatch {bname} k={k}")
                vp_e = re.match(r"\(\s*(\d+)\s*,\s*(\d+)\s*\)", cols[2 * idx + 1])
                check(vp_e is not None, f"Table 4 parse error {bname} k={k}: {cols[2*idx+1]}")
                check((int(vp_e.group(1)), int(vp_e.group(2))) == (rec["V_plus"], rec["E"]),
                      f"Table 4 (|V+|,|E|) mismatch {bname} k={k}")
            else:
                check((bname,k)==("F74_1",8))
                check(cols[2*idx:2*idx+2]==["13","(37, 30)"])
        entry = t_local['12']['best'][str(k)]
        _,edges = t_graph(tuple(map(tuple,entry['A'])))
        n_vertices = len(set(v for e in edges for v in e))
        check(cols[6:]==[str(entry['d']), f'({n_vertices}, {len(edges)})'],f'T148 cost row {k}')
    check(r"\rho(C_{148}) \ge 13" in tab3_body and r"\rho(F_{74,0}) \ge 13" in tab3_body and r"\rho(F_{74,1}) \ge 13" in tab3_body and r"\rho(T_{148}) \ge 13" in tab3_body,
          "Table 4 rho lower bounds mismatch")
    print("  [OK] Table 4 in lp_near_extremal_en.tex verified cell-by-cell (32 witness costs and graph sizes, stated radius bounds)!")

    im = json.load(open(os.path.join(REPO_ROOT, "certificates/inclusion_minimal_prop_cores_10boards.json")))["boards"]
    m_tab4 = re.search(r"\\label\{tab:forcing\}.*?\\bottomrule", tex, re.S)
    check(m_tab4 is not None, "Table 6 not found in lp_near_extremal_en.tex")
    tab4_body = m_tab4.group(0)
    radii = dict.fromkeys(("C148", "F74_0", "F74_1", "T148"), 13)
    radii.update(runpy.run_path(str(Path(__file__).with_name("replay_bnb.py")))["LARGE"])
    im['T148'] = dict(minimal_core_size=t_core['prefix']['size'],single_pt_partial_count=t_core['prefix']['partial'])
    stats = dict(stats,T148=(t_core['rcrit'],t_core['forcing']['size'],t_core['c_pref'],t_core['g_pref'],t_core['prefix']['size']))
    for label, bpat in t1_patterns:
        row_m = re.search(rf"^\s*{bpat}\s*&([^\n]+?)\\\\", tab4_body, re.M)
        check(row_m is not None, f"Table 6 row {label} not found")
        cols = [c.strip() for c in row_m.group(1).split("&")]
        n, pts = loaded[label]
        N = len(pts)
        delta = 2*n-N
        lp, sat = proved[label]['lp_rho_lb'], proved[label]['r_sat']
        crit,U,pref,gain,inc = stats[label]
        check(lp==ulp[label]["lp_rho_lb"] and sat==ulp[label]["r_sat"])
        check(inc==im[label]["minimal_core_size"])
        check(cols[-1]==(str(cyclic[label]["size"]) if label in cyclic else "--"), label)
        check(list(map(int,cols[:-1]))==[n,N,delta,lp,radii[label],sat,crit,U,pref,gain,inc,
                                   im[label]["single_pt_partial_count"]],label)
    print("  [OK] Table 6: eleven rows, including cyclic cores and partial counts.")

    # Table 3 counts come from the cost histograms validated in suite 5.
    rows = tex.split(r"\label{tab:subsets}")[1].split(r"\bottomrule")[0]
    examples = json.loads(Path(REPO_ROOT,"certificates/local_examples.json").read_text())
    for name in ('B','Q'):
        hist = examples[name+'_costs']
        counts = [sum(v for d,v in hist[str(t)].items() if int(d)<=11) for t in range(3,8)]
        check('$'+name+'$&'+'&'.join(map(str,counts))+r'\\' in rows, name)
    check(r'$\binom{13}{t}$&'+'&'.join(str(math.comb(13,t)) for t in range(3,8))+r'\\' in rows)
    # Timings combine three batches. Match all case identifiers and node counts.
    events = Path(REPO_ROOT,"verification/timings.txt").read_text().splitlines()
    check(len(events)==101 and events[-1]=='All 100 exclusion searches returned UNSAT.')
    t_events = (base/'timings.txt').read_text().splitlines()
    check(len(t_events)==9)
    times = {}
    for event in events[:-1]+t_events:
        name,k,r,result,nodes,seconds = event.split()
        key = (name,int(r),int(k))
        check(result=='UNSAT' and key not in times and 0<=float(seconds)<math.inf)
        times[key] = (int(nodes),float(seconds))
    archived = json.loads(Path(REPO_ROOT,"verification/bnb.json").read_text())
    # The new C148 case comes first in replay order and last in the timing log.
    added = ('C148',12,9)
    historical = [z for z in archived if (Path(z['input']).stem,z['r'],z['target_k']) != added]
    check(len(historical)==99)
    check(sum(z.get('prune_color',0) for z in historical)==1579 and '1,579' in tex)
    check(sum(z.get('nodes',0) for z in historical)==76479151 and '76,479,151' in tex)
    check(times[added][1]==json.loads(Path(REPO_ROOT,"phase3/dmin_C148_k9_r12.json").read_text())["elapsed_sec"])
    archived += [dict(z,input='T148.txt') for z in json.loads((base/'exclusions.json').read_text())['records']]
    check({key:x[0] for key,x in times.items()} ==
          {(Path(z['input']).stem,z['r'],z['target_k']):z.get('nodes',0) for z in archived})
    rejected = {(Path(z['input']).stem,z['r'],z['target_k']):z.get('prune_mvc',0) for z in archived}
    check(len(archived)==len(times)==109)
    for counter in ('nodes', 'prune_color'):
        total = sum(check_int(z.get(counter,0)) for z in archived)
        check(f'{total:,}' in tex, f'Missing total for {counter}: {total:,}')
    timing_body = tex.split(r"\label{tab:times}")[1].split(r"\bottomrule")[0]
    for name,math_name,r,k in [('C148','C_{148}',11,8),('C148','C_{148}',12,9),
                                ('F74_0_emb_0_0','F_{74,0}',11,8),
                                ('F74_0_emb_0_0','F_{74,0}',12,9),('F74_1_emb_0_0','F_{74,1}',12,8),
                                ('T148','T_{148}',12,9)]:
        nodes,seconds = times[name,r,k]
        check(f'$'+math_name+f'$ & $({r},{k})$ & {nodes:,} & {rejected[name,r,k]:,} & {seconds:.1f}'+r'\\' in timing_body, name)
    print("  [OK] Table 3 subset counts, Table 5 runtimes and 109 archived node counts.")


    glp = json.load(open(os.path.join(REPO_ROOT, "certificates/global_lp_rational_cert_n75.json")))
    for cname in ["C148", "F74_0_emb_0_0", "F74_1_emb_0_0"]:
        lo_n, lo_d = glp[cname]["rho_LP_lower_frac"].split("/")
        hi_n, hi_d = glp[cname]["rho_LP_upper_frac"].split("/")
        check(f"\\tfrac{{{lo_n}}}{{{lo_d}}}" in tex and f"\\tfrac{{{hi_n}}}{{{hi_d}}}" in tex,
              f"Global LP rational endpoints missing for {cname}")
    # Verify Appendix A coordinates match data/C148.txt in exact order
    m_app = re.search(r"\\label\{app:c148\}.*?\\endgroup", tex, re.S)
    check(m_app is not None, "Appendix A not found in lp_near_extremal_en.tex")
    app_coords = [(int(a), int(b)) for a, b in re.findall(r"\((\d+),(\d+)\)", m_app.group(0))]
    starts = [int(x) for x in re.findall(r"\\makebox\[2\.2em\]\[r\]\{(\d+)\}",m_app.group(0))]
    check(starts==list(range(1,149,9)), "Appendix A row numbering")
    check(app_coords == loaded["C148"][1], f"Appendix A coordinates mismatch data/C148.txt (len {len(app_coords)})")

    # Verify key inline numerical claims directly against certificate JSON values
    gr_c = json.load(open(os.path.join(REPO_ROOT, "certificates/gr_clique_bounds_C148.json")))["series"]
    g11_c = json.load(open(os.path.join(REPO_ROOT, "certificates/g11_C148_405_cert.json")))
    lns_c = json.load(open(os.path.join(REPO_ROOT, "certificates/lns_and_polishing_summary.json")))

    # Check omega(Gamma_r) sequence r=2..9 and r=11 from gr_clique_bounds_C148.json
    om_seq = ",\\, ".join(str(gr_c[str(r)]["omega_lb"]) for r in range(2, 10))
    check(f"({om_seq})" in tex, f"omega(Gamma_r) sequence ({om_seq}) missing from lp_near_extremal_en.tex")
    check(r"\omega(\Gamma_{11}(C_{148}))=\chi(\Gamma_{11}(C_{148}))=405" in tex
          and len(g11_c['clique_indices'])==405, 'omega at eleven')
    check(r"\omega(\Gamma_{10}(C_{148}))=216" in tex, 'bounds at ten')
    check(f"{gr_c['11']['n_edges']:,}".replace(",", "{,}") in tex, "Gamma_11 edge count missing from lp_near_extremal_en.tex")
    col_cnts = defaultdict(int)
    for c_id in g11_c["coloring"]:
        col_cnts[c_id] += 1
    same_col_pairs = sum(v * (v - 1) // 2 for v in col_cnts.values())
    check(f"{same_col_pairs:,}".replace(",", "{,}") in tex, f"same-color pairs {same_col_pairs} missing from lp_near_extremal_en.tex")

    # Check global LP gap ratios strictly from glp certificate
    m_gaps = re.search(
        r"\\frac\{\\rho\(C_\{148\}\)\}\{\\rhoLP\(C_\{148\}\)\}\s*\\ge\s*([0-9]+\.[0-9]+).*?"
        r"\\frac\{\\rho\(F_\{74,0\}\)\}\{\\rhoLP\(F_\{74,0\}\)\}\s*\\ge\s*([0-9]+\.[0-9]+).*?"
        r"\\frac\{\\rho\(F_\{74,1\}\)\}\{\\rhoLP\(F_\{74,1\}\)\}\s*\\ge\s*([0-9]+\.[0-9]+)",
        tex, re.S,
    )
    check(m_gaps is not None, "Global LP gap ratios display missing from lp_near_extremal_en.tex")
    for idx_g, cname in enumerate(["C148", "F74_0_emb_0_0", "F74_1_emb_0_0"], 1):
        rho_lb = radii[cname.split("_emb")[0]]
        hi_f = Fraction(glp[cname]["rho_LP_upper_frac"])
        hundredths = 100*rho_lb*hi_f.denominator//hi_f.numerator
        exp_gap_trunc = f"{hundredths//100}.{hundredths%100:02d}"
        check(m_gaps.group(idx_g) == exp_gap_trunc, f"Gap ratio mismatch {cname}: {m_gaps.group(idx_g)} != {exp_gap_trunc}")

    # Check polishing totals and LNS n=86 FEASIBLE range from lns_and_polishing_summary.json
    trials = lns_c["c4_lns_padded_trials"]
    check(len(trials) == 54 and len({(t["n"],t["keep_m"],t["trial"]) for t in trials}) == 54)
    check(sum(t.get("cpsat_status")=="OPTIMAL" for t in trials) == 15)
    check(sum(t.get("cpsat_status")=="FEASIBLE" for t in trials) == 13)
    check(sum(t["status"]=="TOO_WIDE" for t in trials) == 26)
    for keep, summary in lns_c["c4_lns_padded_summary_by_keep"].items():
        group = [t for t in trials if t["keep_m"] == int(keep)]
        check(len(group) == summary["trials"] == 9)
        check(sum(t["status"]=="OPTIMAL_160_TRAPPED" for t in group) == summary["optimal_trapped"])
        check(sum(t.get("cpsat_status")=="FEASIBLE" for t in group) == summary["feasible_without_optimality_proof"])
        check(sum(t["cand_orbs"]>350 for t in group) == summary["too_wide"])
    pol_tot = lns_c["polishing_summary"]
    for v in pol_tot.values():
        check(v["attempts"] == v["sat"]+v["unsat"]+v["trivial_unsat"]+v["unknown"] == 62)
    tot_unsat = sum(pol_tot[g]["unsat"] for g in ["n86", "n88", "n90"])
    tot_triv = sum(pol_tot[g]["trivial_unsat"] for g in ["n86", "n88", "n90"])
    tot_unk = sum(pol_tot[g]["unknown"] for g in ["n86", "n88", "n90"])
    check((tot_unsat,tot_triv,tot_unk)==(170, 7, 9))
    census = json.loads(Path(REPO_ROOT,"certificates/compatibility.json").read_text())
    for t in (5,6,7):
        counts = census[str(t)]["counts"]
        check(',\\, '.join(f'{z:,}'.replace(',', '{,}') for z in counts) in tex, 'test counts')
    check(r'(M_5,M_6,M_7)=(9,7,7)' in tex and r'228-169=59' in tex)
    check('164 forests, four cyclic bipartite graphs and one nonbipartite graph' in tex)
    witness = tex.split(r'\label{eq:nine}')[1].split(r'\end{equation}')[0]
    check([[int(a),int(b)] for a,b in re.findall(r"\((\d+),(\d+)\)",witness)]
          ==[[1,11],[3,61],[5,43],[5,71],[9,11],[10,65],[12,45],[21,42],[63,10]])
    cyclic = json.loads(Path(REPO_ROOT,"certificates/cyclic_cores.json").read_text())
    for name in ('start','size'):
        check(','.join(str(cyclic[k][name]) for k in ('C148','F74_1','D90','P92','D94','D96')) in tex)
    removals = sum(x['minimal_core_size'] for x in im.values())
    partial = sum(x['single_pt_partial_count'] for x in im.values())
    check(f"{removals-partial} stalls" in tex and f"{partial} partial cascades" in tex and f"{removals} single" in tex)
    g = t_lp['global']
    sx,sy = (sum(w for p,w in g[z]) for z in ('X','Y'))
    frac = Fraction(sx,sy-sx)
    check(r'\tfrac{%d}{%d}'%(frac.numerator,frac.denominator) in tex, 'T148 global LP')
    check(r'(M_3,M_4,M_5,M_6,M_7)=(13,10,7,7,7)' in tex, 'T148 tests')
    check(r'\omega(\Gamma_{11}(T_{148}))=\chi(\Gamma_{11}(T_{148}))=444' in tex)
    check('26 excluded neighborhoods' in tex and '325 pairs' in tex)
    seed = t_core['forcing']
    core = t_core['best']
    check(f"{core['size']} points" in tex and
          f"{len(core['round_sizes'])} synchronous rounds" in tex, 'T148 propagation')
    removed = ' and '.join(f'$({x},{y})$' for x,y in seed['removed'])
    check(f"Removing {removed} leaves a set of {seed['size']} points." in ' '.join(tex.split()),
          'T148 smaller forcing set')
    check(r'\fcp(T_{148})\le' + str(seed['size']) in ''.join(tex.split()), 'T148 forcing bound')
    for t in (4,5,6,7):
        row = t_local['11']['tests'][str(t)]['counts']
        if t==4:
            row = [row[str(k)] for k in range(4,12)]
        check(r',\ '.join(f'{v:,}'.replace(',','{,}') for v in row) in tex, f'T148 order {t}')
    metadata = Path(REPO_ROOT,"arxiv/metadata.txt").read_text()
    abstract = tex.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
    check(abstract.split()==metadata.split("Abstract\n")[1].split(),"Abstract mismatch")
    print("  [OK] Appendix A (148/148 coords), metadata abstract and selected inline numbers verified.")

def run_thomas(script, verify_cpsat, workers, timeout):
    cmd = [sys.executable, '-I', '-B', str(Path(REPO_ROOT, 'thomas', script))]
    if verify_cpsat:
        cmd.extend(['--cp-sat', '--cpsat-workers', str(workers), '--cpsat-timeout', str(timeout)])
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-cpsat", action="store_true", help="Re-solve 12 alternative-completion models on 11 boards, including both T148 seeds")
    ap.add_argument("--cpsat-workers", type=int, default=1, help="Number of CP-SAT search workers when --verify-cpsat is enabled (default: 1)")
    ap.add_argument("--cpsat-timeout", type=float, default=120.0, help="Per-solve CP-SAT timeout in seconds when --verify-cpsat is enabled (default: 120.0)")
    args = ap.parse_args()
    if args.cpsat_workers < 1 or not (math.isfinite(args.cpsat_timeout) and args.cpsat_timeout > 0):
        ap.error("expected a positive worker count and positive finite timeout")
    t0 = time.time()
    loaded = load_all_boards()
    profiles = suite1(loaded)
    suite2(loaded)
    proved = suite3(loaded, profiles)
    suite4(loaded, profiles)
    suite5(loaded)
    stats = suite6(loaded, profiles, verify_cpsat=args.verify_cpsat, cpsat_workers=args.cpsat_workers, cpsat_timeout=args.cpsat_timeout)
    suite7(loaded, profiles, proved, stats)
    run_thomas('verify.py', args.verify_cpsat, args.cpsat_workers, args.cpsat_timeout)
    print(f"\nSeven suites and T148 checks completed in {time.time()-t0:.2f}s.")
    print("Directly verified: geometry, explicit costs, rational inequalities, cliques, colorings and propagation.")
    print("Stored records only: exclusions, numerical LP table, historical summaries,")
    print("budget-ten independent-set exclusion and completeness of the t-set families.")
    print("Solver replays: branch-and-bound NOT RUN, GLOP NOT RUN, CP-SAT " +
          ("12/12 INFEASIBLE on 11 boards" if args.verify_cpsat else "NOT RUN"))


if __name__ == "__main__":
    main()
