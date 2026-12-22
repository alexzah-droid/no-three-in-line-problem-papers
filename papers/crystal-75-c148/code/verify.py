#!/usr/bin/env python3
"""Independent exact-integer verifier for the pure crystal C148 on the 75x75 grid."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

N = 75
EXPECTED_M = 148
EXPECTED_SHA256 = "29028d00e3218bb150a45d206bac13a4ee1efdddc9387a826ee4e8fa25e2604d"


def load_coords(path: Path) -> list[tuple[int, int]]:
    pts: list[tuple[int, int]] = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"Line {lineno}: expected 'x y', got {raw!r}")
        pts.append((int(parts[0]), int(parts[1])))
    return pts


def check_gcd_directions(pts: list[tuple[int, int]]) -> int:
    """Method 1: reduce each directed pair (dx, dy) by gcd(|dx|, |dy|) to a coprime
    direction (dx/g, dy/g) and verify no two points share the same reduced line from p_i."""
    collinear_hits = 0
    for i, (x1, y1) in enumerate(pts):
        seen: set[tuple[int, int]] = set()
        for j, (x2, y2) in enumerate(pts):
            if i == j:
                continue
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            ux, uy = dx // g, dy // g
            assert math.gcd(abs(ux), abs(uy)) == 1
            # Normalize undirected slope sign
            if ux < 0 or (ux == 0 and uy < 0):
                ux, uy = -ux, -uy
            if (ux, uy) in seen:
                collinear_hits += 1
            seen.add((ux, uy))
    return collinear_hits


def check_all_triples(pts: list[tuple[int, int]]) -> tuple[int, int]:
    """Method 2: exhaustive check of all C(m, 3) triples via exact integer cross product."""
    total = 0
    collinear = 0
    for (x1, y1), (x2, y2), (x3, y3) in combinations(pts, 3):
        total += 1
        if (x2 - x1) * (y3 - y1) == (y2 - y1) * (x3 - x1):
            collinear += 1
    return total, collinear


def check_d4_automorphisms(pts_set: set[tuple[int, int]], n: int) -> int:
    transforms = [
        lambda x, y: (x, y),
        lambda x, y: (y, n - 1 - x),
        lambda x, y: (n - 1 - x, n - 1 - y),
        lambda x, y: (n - 1 - y, x),
        lambda x, y: (n - 1 - x, y),
        lambda x, y: (x, n - 1 - y),
        lambda x, y: (y, x),
        lambda x, y: (n - 1 - y, n - 1 - x),
    ]
    return sum(1 for t in transforms if {t(x, y) for x, y in pts_set} == pts_set)


def main() -> int:
    default_path = Path(__file__).resolve().parent.parent / "data" / "c148_coords.txt"
    coord_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    pts = load_coords(coord_path)

    assert len(pts) == EXPECTED_M, f"Expected {EXPECTED_M} points, got {len(pts)}"
    pts_set = set(pts)
    assert len(pts_set) == EXPECTED_M, "Duplicate points detected"
    assert all(0 <= x < N and 0 <= y < N for x, y in pts), "Coordinate out of [0, 74]"

    canon = json.dumps([[x, y] for x, y in sorted(pts)], separators=(",", ":"))
    sha = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    assert sha == EXPECTED_SHA256, f"SHA-256 mismatch: {sha}"

    # Method 1: GCD reduced-direction check
    gcd_hits = check_gcd_directions(pts)
    assert gcd_hits == 0, f"GCD direction check found {gcd_hits} collinear hits"

    # Method 2: Exhaustive triple check
    total_triples, triple_hits = check_all_triples(pts)
    assert total_triples == math.comb(EXPECTED_M, 3)
    assert triple_hits == 0, f"Exhaustive check found {triple_hits} collinear triples"

    # Row & column degrees + irreducibility in 74x74
    row_deg = Counter(x for x, _ in pts)
    col_deg = Counter(y for _, y in pts)
    assert len(row_deg) == N and all(row_deg[r] >= 1 for r in range(N)), "Empty row found"
    assert len(col_deg) == N and all(col_deg[c] >= 1 for c in range(N)), "Empty col found"
    deg1_rows = sorted(r for r in range(N) if row_deg[r] == 1)
    deg1_cols = sorted(c for c in range(N) if col_deg[c] == 1)
    assert deg1_rows == [36, 41], f"Unexpected degree-1 rows: {deg1_rows}"
    assert deg1_cols == [37, 42], f"Unexpected degree-1 cols: {deg1_cols}"
    assert all((r, c) not in pts_set for r in deg1_rows for c in deg1_cols), (
        "Intersection of degree-1 lines is occupied"
    )

    aut_order = check_d4_automorphisms(pts_set, N)
    assert aut_order == 1, f"Expected |Aut_D4| = 1, got {aut_order}"

    print(f"PASS: C148 on {N}x{N} verified.")
    print(f"  Points:          {len(pts)} (= 2*{N} - 2), all distinct in [0, {N-1}]^2")
    print(f"  Canonical SHA256:{sha}")
    print(f"  GCD check:       0 collinear hits (all reduced direction vectors coprime & distinct per anchor)")
    print(f"  Triple check:    0 collinear triples across all {total_triples:,} triples")
    print(f"  Rows / Cols:     all {N} rows and {N} cols non-empty (73 of deg 2, 2 of deg 1)")
    print(f"  Irreducibility:  {{36,41}} x {{37,42}} disjoint from C148 -> deleting any row & col leaves <= 146 pts")
    print(f"  Symmetry:        |Aut_D4(C148)| = {aut_order}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
