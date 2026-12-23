"""Recompute the three catalogue columns from records.json, without running downloaded code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REVISIONS = [
    ("5537561d6a5e891808a0e0b4fa58a826c81aff73", "d3c6a60f818841f9d6622f373416887149f7c9389b0a3211f7e861a3361cbd10"),
    ("0aa9c0f4aa77feec603d71913caca59687b10322", "479d421756b9d9b6b28a88e9c36037c9516724bd21a5b2906e1be7114f093f62"),
    ("3834f5d2da1010ee143f48594851db405c1d09c5", "23ae903796dd5613a655d6d7c92d76571059ff288794e912e1d3ed3ee95e812e"),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(text):
    lines = [s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith("#")]
    h = re.fullmatch(r"x\s*=\s*(\d+)\s*,\s*y\s*=\s*(\d+)", lines[0])
    require(h and h[1] == h[2], "Invalid square header")
    n = int(h[1])
    body = "".join("".join(lines[1:]).lower().split())
    require(body.endswith("!"), "Missing end marker")
    pos = x = y = 0
    points = set()
    for match in re.finditer(r"([1-9]\d*)?([bo$])", body[:-1]):
        require(match.start() == pos, "Illegal run")
        size, token = int(match[1] or 1), match[2]
        pos = match.end()
        if token == "$":
            x, y = 0, y + size
            require(y <= n, "Row overflow")
        else:
            require(y < n and x + size <= n, "Column overflow")
            if token == "o":
                points.update((a, y) for a in range(x, x + size))
            x += size
    require(pos == len(body)-1, "Trailing data")
    return n, points


def column(rows):
    # Smallest side at which each point enters a square anchored at a corner.
    high = [0]*201
    direct = set()
    for r in rows:
        n, points = decode(r["rle"])
        require((n, len(points)) == (r["n"], r["k"]), (n, r["k"]))
        if n <= 200:
            direct.add((n, frozenset(points)))
        for sx in (False, True):
            for sy in (False, True):
                freq = [0]*201
                for x, y in points:
                    m = max(n-x if sx else x+1, n-y if sy else y+1)
                    if m <= 200:
                        freq[m] += 1
                value = 0
                for m in range(1,201):
                    value += freq[m]
                    high[m] = max(high[m], value)
    return high, direct


def rebuild(paths):
    cols, direct = [], []
    for i, (rev, sha) in enumerate(REVISIONS):
        if paths:
            raw = paths[i].read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/ThomasPrellberg/ntil/{rev}/data/records.json"
            with urllib.request.urlopen(url, timeout=120) as f:
                raw = f.read()
        require(hashlib.sha256(raw).hexdigest() == sha, f"Unexpected bytes at {rev}")
        rows = json.loads(raw)
        high, explicit = column(rows)
        print(rev[:7], len(rows), "source configurations")
        cols.append(high)
        direct.append(explicit)
        if i == 0:
            for path in (ROOT/"data/seeds").glob("[0-9]*.rle"):
                seed = max((r for r in rows if r["n"] == int(path.stem)), key=lambda r:r["k"])
                require(path.read_bytes() == seed["rle"].encode(), path)
    new = direct[2] - direct[1]
    require(len(new) == 24 and direct[1] <= direct[2], "PR additions")
    for n, points in new:
        require(any(decode(p.read_text())[1] == points for p in (ROOT/"data/records").glob(f"n{n}_*.rle")), n)
    lines = ["n,snapshot,before,merged,added_file"]
    for n in range(60,201):
        lines.append(",".join(map(str,[n, *(c[n] for c in cols), int(any(m == n for m,_ in new))])))
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--local", nargs=3, type=Path, help="Three records.json files in chronological order")
    args = cli.parse_args()
    require(rebuild(args.local) == (ROOT/"data/catalogue.csv").read_text(), "Catalogue table mismatch")
    print("All 141 rows and 24 newly deposited point sets agree.")
