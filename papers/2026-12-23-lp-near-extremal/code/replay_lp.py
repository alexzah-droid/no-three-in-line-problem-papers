"""Rebuild the numerical part of Table 2 and Figure 1 from the boards, using GLOP."""
import json
import runpy
from pathlib import Path
from ortools.linear_solver import pywraplp

ROOT = Path(__file__).resolve().parents[1]
core = runpy.run_path(str(ROOT / "code/verify_all.py"))
data = json.loads((ROOT / "certificates/unified_support_lp_ax.json").read_text())
boards = core["load_all_boards"]()
proved = core["suite3"](boards,core["suite1"](boards))
core["compare_bounds"](proved, data)
count = 0
for name, (n, points) in boards.items():
    S = set(points)
    counts, _ = core["compute_blocking_counts"](n, points)
    secants = core["precompute_pair_lines"](n, points)
    ref = data[name]
    threshold = proved[name]["r_sat"]
    for r in range(11):
        row = ref["by_r"][str(r)]
        support = [(i,j) for i in range(n) for j in range(n)
                   if (i,j) not in S and counts[i][j] <= r]
        if len(support) != row["P_r"]:
            raise ValueError((name, r, "wrong support size"))
        if r >= threshold:
            # Proposition 4.1 and the exact certificates checked in suite 3.
            value = r + 2*n - len(S)
        elif not support:
            value = 0
        else:
            model = pywraplp.Solver.CreateSolver("GLOP")
            x = {p: model.NumVar(0,1,"") for p in points}
            y = {p: model.NumVar(0,1,"") for p in support}
            model.Add(sum(x.values()) <= r)
            for axis in (0,1):
                for i in range(n):
                    model.Add(sum(1-z for p,z in x.items() if p[axis]==i)
                              + sum(z for p,z in y.items() if p[axis]==i) <= 2)
            for (p,q),line in secants.items():
                if p[0]==q[0] or p[1]==q[1]:
                    continue
                terms = [y[t] for t in map(lambda v: divmod(v,n),line) if t in y]
                if terms:
                    model.Add(sum(terms) <= x[p]+x[q])
            model.Maximize(sum(y.values()))
            if model.Solve() != pywraplp.Solver.OPTIMAL:
                raise RuntimeError((name,r,"GLOP failed"))
            value = model.Objective().Value()
        if abs(row["k_LP_ax"]-value) > 1e-5 or round(value,3)!=round(row["k_LP_ax"],3):
            raise ValueError((name,r,value,row))
        count += 1
        print(name,r,len(support),f"{value:.8f}")
print("Checked", count, "entries, including the trivial and saturated ranges.")
