#!/usr/bin/env python3
"""Exact arbitrary-precision verifier for No-Three-In-Line RLE configurations."""
import hashlib, math, re, sys
from pathlib import Path

def parse_rle(text: str):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    m = re.search(r"x\s*=\s*(\d+)\s*,\s*y\s*=\s*(\d+)", lines[0])
    nx, ny = int(m.group(1)), int(m.group(2))
    assert nx == ny, f"Non-square grid {nx}x{ny}"
    body = "".join(lines[1:])
    pts, x, y, num = [], 0, 0, ""
    for ch in body:
        if ch.isdigit(): num += ch
        elif ch == "b": x += int(num) if num else 1; num = ""
        elif ch == "o":
            for _ in range(int(num) if num else 1): pts.append((x, y)); x += 1
            num = ""
        elif ch == "$": y += int(num) if num else 1; x = 0; num = ""
        elif ch == "!": break
    return nx, sorted(pts)

def verify_exact(n: int, pts: list[tuple[int, int]]):
    if len(pts) != len(set(pts)):
        raise ValueError("Duplicate point")
    for x, y in pts:
        if not (0 <= x < n and 0 <= y < n):
            raise ValueError(f"Out of bounds: ({x}, {y}) for n={n}")
    k = len(pts)
    # Exact O(k^2) reduced-direction hash (arbitrary-precision Python ints)
    for i in range(k):
        x1, y1 = pts[i]
        seen = {}
        for j in range(i + 1, k):
            x2, y2 = pts[j]
            dx, dy = x2 - x1, y2 - y1
            g = math.gcd(abs(dx), abs(dy))
            dx //= g; dy //= g
            if dx < 0 or (dx == 0 and dy < 0):
                dx, dy = -dx, -dy
            if (dx, dy) in seen:
                p3 = seen[(dx, dy)]
                raise ValueError(f"Collinear triple: ({x1},{y1}), {p3}, ({x2},{y2})")
            seen[(dx, dy)] = (x2, y2)

def main():
    if not __debug__:
        raise SystemExit("Run without -O so validation is enabled")
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        paths = sorted((Path(__file__).resolve().parents[1]/"data/records").glob("*.rle"))
    if not paths:
        raise SystemExit("No RLE files found")
    for p in paths:
        n, pts = parse_rle(p.read_text())
        verify_exact(n, pts)
        sha = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
        print(f"OK  {p.name:24s}  n={n:3d}  k={len(pts):3d}  T=0  sha256={sha}")
    print(f"All {len(paths)} RLE files verified T=0.")

if __name__ == "__main__":
    main()
