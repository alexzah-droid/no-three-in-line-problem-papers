"""Theorem 7. Exact finite LP controls, independent of the strip construction."""
from fractions import Fraction as Q
from random import Random


def optimize(rows, rhs, cost, secondary):
    """Maximize two linear forms lexicographically with x >= 0 and Ax <= b.
    Slack basis, Bland pivots. Nonnegative RHS, no phase I needed.
    """
    n = len(cost)
    basic = list(range(n, n+len(rows)))
    a = [[*map(Q, row), *(Q(i == j) for j in range(len(rows))), Q(b)]
         for i, (row, b) in enumerate(zip(rows, rhs))]
    if any(row[-1] < 0 for row in a):
        raise ValueError("infeasible origin")
    z, w = [[*map(Q, c), *([Q(0)]*(len(rows)+1))] for c in (cost, secondary)]
    while True:
        j = next((j for j in range(len(z)-1) if (z[j], w[j]) > (0, 0)), None)
        if j is None:
            return -z[-1], -w[-1]
        _, _, i = min((r[-1]/r[j], basic[i], i) for i, r in enumerate(a) if r[j] > 0)
        basic[i] = j
        pivot = a[i] = [v/a[i][j] for v in a[i]]
        for row in a + [z, w]:
            if row is not pivot and row[j]:
                row[:] = [v-row[j]*p for v, p in zip(row, pivot)]


def check(k, f):
    m, n = len(f), len(f[0])
    loads = list(map(sum, f)) + list(map(sum, zip(*f)))
    scale = Q(2*k, max(loads))
    total = sum(map(sum, f))
    mass = scale*total/(k*k)
    raw = 2*(1-Q(m+n, k)) + mass
    expected = min(Q(2), mass+2*(2-Q(m+n, k)))
    # Density variables for exterior cells. Each line has density budget 2k.
    outside = [(i,j) for i in range(k) for j in range(k) if i>=m or j>=n]
    lines = [[int(cell[d] == i) for cell in outside] for d in (0,1) for i in range(k)]
    inner = loads[:m]+[0]*(k-m)+loads[m:]+[0]*(k-n)
    ones = [1]*len(outside)
    free, _ = optimize([r+[b] for r,b in zip(lines,inner)], [2*k]*(2*k),
                       ones+[total], [0]*(len(outside)+1))
    # With scale fixed, maximize exterior mass first, then minus corner mass.
    ext, neg_corner = optimize(lines, [2*k-scale*b for b in inner], ones,
                               [-int(i>=m and j>=n) for i,j in outside])
    if free != expected*k*k or ext+scale*total != free or -neg_corner != max(0,raw)*k*k:
        raise ArithmeticError((k, f, free, ext, neg_corner))
    return (raw > 0)-(raw < 0)


def cases():
    yield 4, [[1,3],[2,0],[0,1]]
    yield 4, [[1],[1]]
    yield 3, [[2],[2]]
    yield 3, [[3,3]]
    yield 3, [[1,1],[1,1]]
    yield 4, [[1,0],[0,1]]
    rng = Random(20261221)
    for _ in range(15):
        k = rng.choice([3,4])
        m, n = rng.randrange(1,k), rng.randrange(1,k)
        f = [[Q(rng.randrange(6), rng.choice([1,2,3])) for j in range(n)] for i in range(m)]
        if not sum(map(sum, f)):
            f[0][0] = Q(1)
        yield k, f
    for rank in (1,2):
        yield 4, [[int(i == j < rank) for j in range(3)] for i in range(3)]


if __name__ == "__main__":
    signs = [check(k,f) for k,f in cases()]
    counts = [signs.count(i) for i in (-1,0,1)]
    if counts != [2,1,20]:
        raise ArithmeticError(counts)
    print("PASS 23 exact LP pairs, raw corner (-,0,+)", counts)
