"""Compare the three complete strict runs with the archived wide run."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "lib"))
import audit


def extract(lines):
    # Extract only M83 output, ignoring compiler diagnostics and temporary paths.
    sources = [s for s in lines if s.startswith("SOURCE ")]
    addresses = [s for s in lines if s.startswith("ADDRESS ")]
    if len(sources) != 3 or len(addresses) != 4:
        raise ValueError("incomplete sources or addresses")
    trees = []
    pos = 0
    for label, levels, count in (("y7",7,8662), ("y77",7,159975), ("base",10,9794528)):
        pos = lines.index(next(s for s in sources if s.startswith("SOURCE "+label+" ")), pos)
        start = next(i for i in range(pos,len(lines)) if lines[i].startswith("mass "))
        end = next(i for i in range(start,len(lines)) if lines[i].startswith("triangles "))
        rows = audit.normalize_lines(lines[start:end+4])
        audit.tree(label, rows)
        sizes = [int(s.split()[-1]) for s in rows if re.fullmatch(r"D \d+ N \d+ count \d+",s)]
        if len(sizes) != levels or sum(sizes) != count:
            raise ValueError((label,sizes))
        trees.append(rows)
        pos = end+4
    return sources, addresses, trees


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    reference = (ROOT/"data/logs/audit/wide.txt").read_text().splitlines()
    current = Path(sys.argv[1]).read_text().splitlines()
    if current[-1] != "DONE strict" or extract(current) != extract(reference):
        raise ValueError("strict replay missing or differs from wide run")
    print("PASS 3 sources, 24 levels, 9963165 nodes, 4 peak addresses")
