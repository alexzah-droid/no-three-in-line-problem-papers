"""Finite exact controls for the rectangular axis extension, including zero residual."""
from fractions import Fraction as Q
from itertools import product


def check(k, m, n, data):
    rows = [sum(data[i*n:(i+1)*n]) for i in range(m)]
    cols = [sum(data[j::n]) for j in range(n)]
    scale = Q(2*k, max(rows+cols))
    a, b = Q(m,k), Q(n,k)
    mass = scale*sum(data)/(k*k)
    u = [2-scale*r/k for r in rows]
    v = [2-scale*c/k for c in cols]
    P, R = sum(u)/k, sum(v)/k
    g = max(0,2*(1-a-b)+mass)
    s,t = 2*(1-b)-g,2*(1-a)-g

    def fill(i,j):
        if i<m and j<n:
            return scale*data[i*n+j]
        if i<m:
            return s*u[i]/(P*(1-b)) if P else 0
        if j<n:
            return t*v[j]/(R*(1-a)) if R else 0
        return g/((1-a)*(1-b))

    cells = [[fill(i,j) for j in range(k)] for i in range(k)]
    if (min(map(min,cells))<0 or max(map(sum,cells))>2*k
            or max(map(sum,zip(*cells)))>2*k
            or sum(map(sum,cells))!=k*k*min(2,mass+2*(2-a-b))
            or sum(sum(r[n:]) for r in cells[m:])!=k*k*g):
        raise ArithmeticError((k,m,n,data))
    return g>0, not P or not R


if __name__ == "__main__":
    cases = 0
    flags = set()
    for k in range(2,6):
        for m,n in product(range(1,k),repeat=2):
            if m*n>9:
                continue
            for values in product(range(2),repeat=m*n):
                if any(values):
                    flags.add(check(k,m,n,values))
                    cases += 1
    # P=0 implies g=2(1-b)>0, and likewise for the other residual.
    if flags != {(True,False),(True,True),(False,False)}:
        raise ArithmeticError(flags)
    print("PASS rectangular axis controls",cases)
