"""Recompute the four rational bounds and check the printed upper decimals."""
import argparse
from fractions import Fraction
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent import envelope, read


def check(work, kernel, tex):
    names = {"M85":"base", "Y77":"y77", "Y7":"y7"}
    table = tex.split(r"\label{ind}")[1].split(r"\end{tabular}")[0]
    rows = re.findall(r"^(M85|Y77|Y7) & ([AB]) & (\d+) & (\d+) & (\d+) & (\d+) & (0\.\d{6})", table, re.M)
    if [(r[0],r[1]) for r in rows] != [("M85","A"),("M85","B"),("Y77","B"),("Y7","B")]:
        raise ValueError("unexpected set of boxes")
    for label, stage, *args, decimal in rows:
        result = envelope(read(work,names[label]),stage,*map(int,args),kernel=kernel)
        if not Fraction(decimal)-Fraction(1,10**6) < result <= Fraction(decimal):
            raise ValueError((label, stage, result, decimal))
        print("PASS",label,stage,*args,result,"<=",decimal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("--kernel",type=Path)
    args = parser.parse_args()
    check(args.work,args.kernel,(Path(__file__).resolve().parents[2] / "mod17.tex").read_text())
