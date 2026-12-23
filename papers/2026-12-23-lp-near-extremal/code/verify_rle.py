#!/usr/bin/env python3
"""
Standalone zero-dependency exact-integer verifier for the 11 near-extremal
no-three-in-line configurations analyzed in:
  "Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations"
  by Aleksandr Zakharov (December 23, 2026).

Verifies for every RLE file in ../data/ and ../thomas/:
  1. Valid Life/ntil RLE header (x = n, y = n) and exact grid size n.
  2. Exact point count N, deficit Delta = 2n - N, coordinate bounds, and distinctness.
  3. Zero collinear triples T(S) = 0 via exact integer GCD reduced-direction check
     (and optionally exhaustive O(N^3) cross-product check via --exhaustive).
  4. Canonical SHA-256 prefix matching Table 1 of the manuscript.

Usage:
  python3 -I -B code/verify_rle.py
  python3 -I -B code/verify_rle.py --exhaustive
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys

EXPECTED_BOARDS = [
    ("C148",  "C148_n75_k148.rle",  75, 148, 2,  "29028d00e321"),
    ("F74_0", "F74_0_n75_k148.rle", 75, 148, 2,  "88548b69d099"),
    ("F74_1", "F74_1_n75_k148.rle", 75, 148, 2,  "1210ef0b677f"),
    ("T148",  "T148.rle",           75, 148, 2,  "09ecc04d526c"),
    ("D90",   "D90_n90_k168.rle",   90, 168, 12, "e782120b4c19"),
    ("P90",   "P90_n90_k172.rle",   90, 172, 8,  "85d75cc7d5ec"),
    ("D92",   "D92_n92_k172.rle",   92, 172, 12, "e28b5d5af459"),
    ("P92",   "P92_n92_k174.rle",   92, 174, 10, "cb936d10361d"),
    ("D94",   "D94_n94_k180.rle",   94, 180, 8,  "1eea53fbedb3"),
    ("D96",   "D96_n96_k184.rle",   96, 184, 8,  "3de1d3a2ce2d"),
    ("D98",   "D98_n98_k188.rle",   98, 188, 8,  "f98cd676b119"),
]


def check(cond, msg):
    if not cond:
        raise ValueError(msg)


def load_rle(path):
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    check(len(lines) >= 2, f"{path}: missing RLE header or body")
    hdr = lines[0]
    dimensions = re.fullmatch(r"x\s*=\s*([0-9]+)\s*,\s*y\s*=\s*([0-9]+)", hdr)
    check(dimensions is not None, f"{path}: cannot parse header {hdr!r}")
    nx, ny = map(int, dimensions.groups())
    check(nx == ny and nx > 0, f"{path}: invalid square grid {nx}x{ny}")

    body = "".join(lines[1:])
    pts = []
    x = 0
    y = 0
    num = ""
    found_end = False
    for idx, ch in enumerate(body):
        if ch in "0123456789":
            num += ch
        elif ch in ("b", "o", "$"):
            cnt = int(num) if num else 1
            check(cnt >= 1, f"{path}: zero-length run before {ch!r}")
            num = ""
            if ch == "$":
                check(y + cnt < ny, f"{path}: cursor outside height")
            else:
                check(x + cnt <= nx, f"{path}: run outside width")
            if ch == "b":
                x += cnt
            elif ch == "o":
                for _ in range(cnt):
                    pts.append((x, y))
                    x += 1
            elif ch == "$":
                y += cnt
                x = 0
        elif ch == "!":
            check(num == "", f"{path}: dangling run count {num!r} before '!'")
            trailing = body[idx + 1:].strip()
            check(trailing == "", f"{path}: unexpected trailing content after '!': {trailing!r}")
            found_end = True
            break
        elif ch.isspace():
            continue
        else:
            raise ValueError(f"{path}: unexpected character {ch!r} in RLE body")
    check(found_end, f"{path}: missing '!' terminator")
    return nx, sorted(pts)


def canonical_sha256(pts):
    payload = json.dumps(sorted([list(p) for p in pts]), separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_t0_gcd(n, pts, label):
    check(len(set(pts)) == len(pts), f"{label}: duplicate coordinates")
    for x, y in pts:
        check(type(x) is int and type(y) is int and 0 <= x < n and 0 <= y < n,
              f"{label}: point ({x}, {y}) out of bounds for {n}x{n}")
    for i in range(len(pts)):
        x1, y1 = pts[i]
        dirs = set()
        for j in range(i + 1, len(pts)):
            dx = pts[j][0] - x1
            dy = pts[j][1] - y1
            g = math.gcd(abs(dx), abs(dy))
            dx //= g
            dy //= g
            if dx < 0 or (dx == 0 and dy < 0):
                dx = -dx
                dy = -dy
            check((dx, dy) not in dirs,
                  f"{label}: collinear triple through ({x1}, {y1}) in direction ({dx}, {dy})")
            dirs.add((dx, dy))


def verify_t0_exhaustive(pts, label):
    m = len(pts)
    for i in range(m - 2):
        x1, y1 = pts[i]
        for j in range(i + 1, m - 1):
            dx1 = pts[j][0] - x1
            dy1 = pts[j][1] - y1
            for k in range(j + 1, m):
                if dx1 * (pts[k][1] - y1) == dy1 * (pts[k][0] - x1):
                    raise ValueError(f"{label}: collinear triple {pts[i]}, {pts[j]}, {pts[k]}")


def main():
    parser = argparse.ArgumentParser(description="Verify all 11 near-extremal RLE configurations.")
    parser.add_argument("--exhaustive", action="store_true",
                        help="Also run O(N^3) exhaustive cross-product triple check.")
    args = parser.parse_args()

    paper_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    print(f"Verifying {len(EXPECTED_BOARDS)} RLE configurations ...")
    for label, fname, n_exp, N_exp, delta_exp, sha12_exp in EXPECTED_BOARDS:
        fpath = os.path.join(paper_dir, "thomas" if label == "T148" else "data", fname)
        check(os.path.isfile(fpath), f"Missing file: {fpath}")
        n, pts = load_rle(fpath)
        N = len(pts)
        delta = 2 * n - N
        check(n == n_exp, f"{label}: grid size {n} != expected {n_exp}")
        check(N == N_exp, f"{label}: point count {N} != expected {N_exp}")
        check(delta == delta_exp, f"{label}: deficit {delta} != expected {delta_exp}")
        verify_t0_gcd(n, pts, label)
        if args.exhaustive:
            verify_t0_exhaustive(pts, label)
        sha = canonical_sha256(pts)
        check(sha.startswith(sha12_exp),
              f"{label}: canonical SHA-256 {sha[:12]} != expected {sha12_exp}")
        mode = "GCD+O(N^3)" if args.exhaustive else "GCD"
        print(f"  [PASS] {label:5s}  n={n:2d}  N={N:3d}  Delta={delta:2d}  T=0 ({mode})  sha256={sha[:12]}  ({fname})")

    print(f"ALL {len(EXPECTED_BOARDS)}/{len(EXPECTED_BOARDS)} CONFIGURATIONS VERIFIED (T = 0).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
