#!/usr/bin/env python3
"""Independent exact integer O(m^3) verifier and Prellberg RLE round-trip checker."""
import hashlib
import sys
from pathlib import Path


def parse_rle(text: str):
    lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
    header = lines[0]
    parts = dict(p.split("=") for p in header.replace(" ", "").split(",") if "=" in p)
    n = int(parts["x"])
    assert n == int(parts["y"]), "Non-square RLE"
    data = "".join(lines[1:]).replace(" ", "").lower()
    assert data.endswith("!"), "Missing !"
    pts = []
    x = y = i = 0
    while i < len(data) - 1:
        s = i
        while data[i].isdigit():
            i += 1
        run = int(data[s:i]) if i > s else 1
        c = data[i]
        i += 1
        if c == "$":
            x = 0
            y += run
        elif c == "b":
            x += run
        elif c == "o":
            assert run <= 2, f"run {run} > 2"
            for a in range(x, x + run):
                pts.append((a, y))
            x += run
        else:
            raise ValueError(f"Unexpected RLE char: {c}")
    return n, pts


def encode_rle(n: int, pts) -> str:
    pts_sorted = sorted(pts, key=lambda p: (p[1], p[0]))
    tokens = []

    def push(cnt: int, ch: str):
        if cnt:
            tokens.append((str(cnt) if cnt > 1 else "") + ch)

    x = y = 0
    for a, b in pts_sorted:
        assert 0 <= a < n and 0 <= b < n
        if b != y:
            push(b - y, "$")
            x = 0
            y = b
        assert a >= x
        push(a - x, "b")
        if a == x and tokens and tokens[-1] == "o":
            tokens[-1] = "2o"
        else:
            push(1, "o")
        x = a + 1
    tokens.append("!")
    lines = [f"x = {n}, y = {n}"]
    line = ""
    for t in tokens:
        if len(line) + len(t) > 70:
            lines.append(line)
            line = ""
        line += t
    lines.append(line)
    return "\n".join(lines) + "\n"


def verify_exact_om3(n: int, pts):
    assert len(pts) == len(set(pts)), "Duplicate points"
    for x, y in pts:
        assert 0 <= x < n and 0 <= y < n, f"Out of bounds: {(x, y)}"
    m = len(pts)
    triples = 0
    for i in range(m):
        x1, y1 = pts[i]
        for j in range(i + 1, m):
            dx1 = pts[j][0] - x1
            dy1 = pts[j][1] - y1
            for k in range(j + 1, m):
                if dx1 * (pts[k][1] - y1) == dy1 * (pts[k][0] - x1):
                    triples += 1
    pset = set(pts)
    if all((n - 1 - y, x) in pset for x, y in pts):
        sym = "rot4"
    elif all((n - 1 - x, n - 1 - y) in pset for x, y in pts):
        sym = "rot2"
    else:
        sym = "none"
    return triples, sym


def main():
    if not __debug__:
        raise SystemExit("Run without -O so validation is enabled")
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        paths = sorted((Path(__file__).resolve().parents[1]/"data/records").glob("*.rle"))
    if not paths:
        raise SystemExit("No RLE files found")
    for p in paths:
        try:
            data = p.read_bytes()
        except OSError as exc:
            raise SystemExit(f"Cannot read {p}: {exc.strerror}") from None
        raw = data.decode("utf-8")
        sha = hashlib.sha256(data).hexdigest()
        n, pts = parse_rle(raw)
        triples, sym = verify_exact_om3(n, pts)
        re_enc = encode_rle(n, pts)
        n2, pts2 = parse_rle(re_enc)
        assert n == n2 and set(pts) == set(pts2), "RLE round-trip failed"
        assert triples == 0, f"Non-zero triples: {triples}"
        print(f"OK {p.name}: n={n} k={len(pts)} T={triples} sym={sym} roundtrip_exact={raw == re_enc} sha256={sha}")


if __name__ == "__main__":
    main()
