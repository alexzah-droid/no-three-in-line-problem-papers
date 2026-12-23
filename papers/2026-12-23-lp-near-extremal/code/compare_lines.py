"""Re-solve the axial model and separate all omitted lines on the same support."""
from fractions import Fraction
from math import gcd
from pathlib import Path
import runpy
from ortools.linear_solver import pywraplp

core = runpy.run_path(str(Path(__file__).with_name('verify_all.py')))

def lines(points):
    # Every potentially violated inequality has at least three positive sites.
    # Group collinear neighbours by primitive direction at the first site.
    pts = sorted(points)
    for i,p in enumerate(pts):
        rays = {}
        for q in pts[i+1:]:
            a,b = q[0]-p[0], q[1]-p[1]
            g = gcd(a,b)
            rays.setdefault((a//g,b//g),[]).append(q)
        for (a,b),neighbours in rays.items():
            if len(neighbours)>=2:
                yield (a,b,b*p[0]-a*p[1]), [p]+neighbours

def compare(label,n,pts,r):
    S = set(pts)
    counts,_ = core['compute_blocking_counts'](n,pts)
    lp = pywraplp.Solver.CreateSolver('GLOP')
    x = {p:lp.NumVar(0,1,'') for p in pts}
    y = {(a,b):lp.NumVar(0,1,'') for a in range(n) for b in range(n)
         if (a,b) not in S and counts[a][b]<=r}
    lp.Maximize(sum(y.values()))
    constraints = []
    def add(old,new,rhs):
        row = lp.Add(sum(y[p] for p in new)-sum(x[p] for p in old)<=rhs)
        constraints.append((old,new,rhs,row))
    # Budget multiplier handled separately.
    budget = lp.Add(sum(x.values())<=r)
    for axis in (0,1):
        for i in range(n):
            old = [p for p in pts if p[axis]==i]
            new = [p for p in y if p[axis]==i]
            if new:
                add(old,new,2-len(old))
    for (p,q),line in core['precompute_pair_lines'](n,pts).items():
        if p[0]!=q[0] and p[1]!=q[1]:
            new = [z for z in (divmod(t,n) for t in line) if z in y]
            if new:
                add([p,q],new,0)

    def rational(v):
        return Fraction(v).limit_denominator(100000)
    def verify(expected,full):
        # Recover primal and dual vectors and check weak duality exactly.
        X = {p:rational(z.solution_value()) for p,z in x.items()}
        Y = {p:rational(z.solution_value()) for p,z in y.items()}
        assert_all = lambda values: all(0<=v<=1 for v in values)
        if not (assert_all(X.values()) and assert_all(Y.values()) and
                sum(X.values())<=r and sum(Y.values())==expected):
            raise ValueError('primal')
        w = rational(budget.dual_value())
        if w<0:
            raise ValueError('budget')
        residual = {p:-w for p in x}
        residual.update(dict.fromkeys(y,1))
        bound = r*w
        for old,new,rhs,row in constraints:
            u = rational(row.dual_value())
            if u<0 or sum(Y[p] for p in new)-sum(X[p] for p in old)>rhs:
                raise ValueError('row')
            bound += rhs*u
            for p in old:
                residual[p] += u
            for p in new:
                residual[p] -= u
        if bound + sum(max(0,z) for z in residual.values())!=expected:
            raise ValueError('dual')
        mass = {p:1-v for p,v in X.items()}
        mass.update(Y)
        if full and any(sum(mass[p] for p in line)>2 for _,line in lines(mass)):
            raise ValueError('full model')
        return str(expected)

    axial = None
    while True:
        if lp.Solve()!=pywraplp.Solver.OPTIMAL:
            raise ValueError('GLOP failed')
        value = lp.Objective().Value()
        if axial is None:
            axial = value
            if label=='P92':
                verify(Fraction(203,71),False)
        mass = {p:1-z.solution_value() for p,z in x.items()}
        mass.update({p:z.solution_value() for p,z in y.items() if z.solution_value()>0})
        cuts = set()
        residual = 0.0
        for key,line in lines(mass):
            excess = sum(mass[p] for p in line)-2
            residual = max(residual,excess)
            if excess > 1e-8:
                cuts.add(key)
        if not cuts:
            break
        for a,b,c in sorted(cuts):
            old = [p for p in x if b*p[0]-a*p[1]==c]
            new = [p for p in y if b*p[0]-a*p[1]==c]
            add(old,new,2-len(old))
    if label=='P92':
        verify(Fraction(165,58),True)
        print('P92: rational primal and dual checks passed for 203/71 and 165/58')
    elif abs(axial-value)>1e-7:
        raise ValueError((label,r,axial,value))
    print(label,r,len(y),f'{axial:.9f}',f'{value:.9f}',f'max_excess={residual:.3g}',flush=True)

if __name__=='__main__':
    boards = core['load_all_boards']()
    for name,budgets in [('P92',[3]),('C148',[4,5,6,7]),('F74_0',[5,6]),('F74_1',[6])]:
        for r in budgets:
            compare(name,*boards[name],r)
