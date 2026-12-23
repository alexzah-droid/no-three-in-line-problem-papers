"""Optional second enumeration of the inequalities and exhaustive lower-bound check."""
from collections import Counter
from pathlib import Path
from runpy import run_path
from itertools import combinations

from ortools.sat.python import cp_model as cp


def arithmetic():
    # yy, zz count edges, unlike g in the main check, which counts ZZ ends.
    # Budget + star inequality imply 64+h+5s/3 <= 77, hence s <= 7.
    # Thus r <= 49, s*r <= 343, x <= 7, and all counts fit in 512.
    model = cp.CpModel()
    h, s, x, y, z, e, f, a, b, c, r, yy, zz, u, t, p, pairs = (
        model.new_int_var(0, 512, k)
        for k in "h s x y z e f a b c r yy zz u t p pairs".split())
    model.add(s + 16 == h + x + y + z)
    model.add(5*h + 2*x + 3*y + 4*z <= 77)
    model.add(7*x + 3*y <= 7*s)
    model.add(5*x == a + e)
    model.add(4*y == b + 2*yy + f)
    model.add(3*z == c + e + f + 2*zz)
    model.add(7*s == a + b + c + e + yy + f + zz + r)
    six = model.new_bool_var("six")
    model.add(s != 6).only_enforce_if(six.negated())
    model.add(s == 6).only_enforce_if(six)
    model.add(r <= 2*h).only_enforce_if(six)
    model.add_allowed_assignments([x, pairs], [(i, i*(i-1)//2) for i in range(39)])
    model.add(p == z - e + pairs)
    model.add_multiplication_equality(u, [s, r])
    lost = 2*x + 3*y - 3*b - 3*c - u
    model.add(lost <= f)
    model.add(lost <= 2*zz)
    model.add(3*lost <= f + 2*zz)
    model.add(2*x + 6*y <= 6*r + 3*b + 2*c + 2*f)
    model.add(2*x + 6*y <= 6*r + 3*b + 2*c + f + 3*p)
    model.add_division_equality(t, 10*zz + 2*f, 9)
    model.add(18*(20*x + 13*y + 7*z - 35*s) <=
              2*(9*yy + 8*e + 6*f + 4*zz) - 20*x - 18*y - 12*z + 6*t)

    class Collect(cp.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.profiles = Counter()
            self.rows = Counter()

        def on_solution_callback(self):
            self.rows[tuple(self.value(k) for k in (h,s,x,y,z,e,f,a,b,c,r))] += 1
            self.profiles[tuple(self.value(k) for k in (h, s, x, y, z, e))] += 1

    out = Collect()
    solver = cp.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.enumerate_all_solutions = True
    solver.parameters.random_seed = 1
    status = solver.solve(model, out)
    if status != cp.OPTIMAL:
        raise RuntimeError(solver.status_name(status))
    print("arithmetic", sum(out.profiles.values()))
    for row in sorted(out.profiles):
        print(*row, "|", out.profiles[row])
    # Compare complete parameter tuples, including multiplicities.
    direct = run_path(str(Path(__file__).with_name("sharp.py")))["survivors"]
    expected = Counter(direct(full=True))
    if out.rows != expected or len(out.rows) != 175:
        raise ValueError("arithmetic mismatch")


def witness():
    new = [(50,64),(34,40),(64,34),(62,30),(26,40),(52,12),(42,32)]
    old = [((a+c)//2, (b+d)//2)
           for (i,(a,b)), (j,(c,d)) in combinations(enumerate(new), 2)
           if j-i not in (1, 6) and (i,j) != (0,2)]
    old += [(40,64),(60,64),(59,57),(69,11)]
    if len(set(new+old)) != 24 or any(t not in range(75) for p in new+old for t in p):
        raise ValueError("invalid input")
    costs = []
    for omit in range(8):
        points = old + [p for i,p in enumerate(new) if i != omit]
        constraints = []
        for triple in combinations(range(len(points)), 3):
            (a,b), (c,d), (e,f) = (points[j] for j in triple)
            if a*d+c*f+e*b == a*f+c*b+e*d:
                indices = [j for j in triple if j < len(old)]
                if len(indices) not in (1, 2):
                    raise ValueError("collinear triple within one set")
                constraints.append(sum(1 << j for j in indices))
        costs.append(min(bin(mask).count("1") for mask in range(1 << len(old))
                         if all(mask & clause for clause in constraints)))
    print("costs", *costs)
    if costs != [11]*7 + [15]:
        raise ValueError("witness mismatch")


if __name__ == "__main__":
    arithmetic()
    witness()
