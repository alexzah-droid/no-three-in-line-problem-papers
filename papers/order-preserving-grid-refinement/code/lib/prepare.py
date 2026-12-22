"""Reconstruct the two witnesses and generate the *local* M83 checks from a pinned file."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import grid

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
UPSTREAM = "https://raw.githubusercontent.com/dualverse-ai/no-three-in-line/a200c690514e8dbcd07d8a47d8d9a77e4a69cdce/lower-bound-1.5682883"
if not __debug__:
    raise SystemExit("Run without -O")


def verified(data, digest, name):
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA256 mismatch: {name}")
    return data


def prepare(base, dst):
    for line in (DATA / "UPSTREAM.sha256").read_text().splitlines():
        digest, name = line.split()
        if base:
            data = (Path(base) / name).read_bytes()
        else:
            data = subprocess.check_output([
                "curl", "--fail", "--silent", "--show-error", "--retry", "3",
                "--max-time", "90", "--proto", "=https", UPSTREAM + "/" + name])
        target = dst / "base" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(verified(data, digest, name))
        print("OK", name, flush=True)

    original = dst / "base/m85_p17_cert_final_96.dat"
    rows = [list(map(int, row.split())) for row in original.read_text().splitlines()]
    assert rows[0] == [96, 17, 1, 4, 1, 100000, 1000000]
    changes = json.loads((DATA / "y77.json").read_text())
    seen = set()
    for x, y, h in changes:
        assert all(type(u) is int for u in (x, y, h))
        assert 0 <= x <= y < 96 and h and (x, y) not in seen
        for i, j in {(x, y), (y, x)}:
            seen.add((i, j))
            rows[97+i][j] += h
            assert rows[97+i][j] >= 0
    assert len(seen) == 77
    threshold = min(rows[193+i+u][j+v] for i, j in seen for u in (0, 1) for v in (0, 1))
    assert threshold == 1980001
    with (dst / "y77.dat").open("x") as out:
        for row in rows:
            print(*row, file=out)
    grid.apply(dst / "y77.dat", DATA / "y7.json", dst / "y7.dat")

    # Generate exactly the four edits used in the PrimeTail98a replay of Y77.
    m83 = dst / "base/m83_verify_int128.cpp"
    source = m83.read_text()
    edits = [
        ("int mask=F.seeds ? 3 : 2;\n        I total_roots", "int mask=2;\n        I total_roots"),
        ("state.jobs.push_back({x,y,u,mask});",
         "if (maximum(F.get(x,y,u,d).t) > I(1980001)*d) state.jobs.push_back({x,y,u,mask});"),
        ("bool pass=r.num<r.den;", "bool pass=r.num*1000000000LL < r.den*999999999LL;"),
        ("PASS lattice", "PASS tail")]
    for before, after in edits:
        assert source.count(before) == 1
        source = source.replace(before, after)
    (dst / "verify77.cpp").write_text(source)
    subprocess.run([sys.executable, "-B", str(ROOT / "code/lib/make_verifier.py"),
                    str(m83), "2131900", str(dst / "verify7.cpp")], check=True)
    for line in (DATA / "GENERATED.sha256").read_text().splitlines():
        digest, name = line.split()
        verified((dst / name).read_bytes(), digest, name)
        print("OK", name)


if __name__ == "__main__":
    prepare(sys.argv[2] if len(sys.argv) > 2 else None, Path(sys.argv[1]))
