"""T148 fractional bounds. Certificate verification uses the standard library."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm
from pathlib import Path

N = 75
G = range(N*N)
ROOT = Path(__file__).resolve().parent
DIGEST = '09ecc04d526c9fb3c6d6d0cf48f15de28dccdff6a54d08f9031c8cee965827b5'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def line(u, v):
    x, y = divmod(u, N)
    i, j = divmod(v, N)
    a, b = i-x, j-y
    d = gcd(a, b)
    a //= d
    b //= d
    while 0 <= x-a < N and 0 <= y-b < N:
        x -= a
        y -= b
    while 0 <= x < N and 0 <= y < N:
        yield N*x+y
        x += a
        y += b


def geometry(path):
    points = [tuple(map(int, row.split())) for row in path.read_text().splitlines()]
    payload = json.dumps(sorted(points), separators=(',', ':')).encode()
    require(hashlib.sha256(payload).hexdigest() == DIGEST, 'input')
    old = {x*N+y for x, y in points}
    sec = {}
    counts = Counter()
    for u, v in combinations(sorted(old), 2):
        cells = tuple(line(u, v))
        require(len(old.intersection(cells)) == 2, 'collinear input')
        if len(cells) >= 3:
            sec[cells[0], cells[-1]] = cells
            counts.update(p for p in cells if p not in old)
    require(set(counts) == set(G)-old, 'unblocked site')
    axes = {}
    for i in range(N):
        for u, v in [(N*i, N*i+N-1), (i, N*(N-1)+i)]:
            axes[u, v] = tuple(line(u, v))
    return old, counts, sec, axes


def rotate(p):
    x, y = divmod(p, N)
    return (N-1-y)*N+x


def representative(p):
    q = rotate(p)
    return min(p, q, rotate(q), rotate(rotate(q)))


def linear_system(A, b):
    # Sparse rational elimination for the basis selected by the LP solver.
    n = len(b)
    rows = [dict(row) for row in A]
    rhs = list(map(Fraction, b))
    for j in range(n):
        k = min((k for k in range(j, n) if rows[k].get(j)), key=lambda k: len(rows[k]))
        rows[k], rows[j] = rows[j], rows[k]
        rhs[k], rhs[j] = rhs[j], rhs[k]
        inv = Fraction(1, rows[j].pop(j))
        rows[j] = {q: v*inv for q, v in rows[j].items() if v}
        rhs[j] *= inv
        for k in range(j+1, n):
            value = rows[k].pop(j, 0)
            if value:
                for q, v in rows[j].items():
                    rows[k][q] = rows[k].get(q, 0) - value*v
                rhs[k] -= value*rhs[j]
    for j in reversed(range(n)):
        rhs[j] -= sum(v*rhs[q] for q, v in rows[j].items())
    return rhs


def scaled(entries):
    scale = lcm(*(v.denominator for v in entries.values()))
    return scale, {k: int(v*scale) for k, v in entries.items() if v}


def solve(geo, r):
    # r=None selects the homogeneous secant model with deletion budget one.
    from ortools.linear_solver import pywraplp
    old, counts, sec, axes = geo
    global_lp = r is None
    pool = {p for p, k in counts.items() if global_lp or k <= r}
    model = pywraplp.Solver.CreateSolver('GLOP')
    limit = model.infinity() if global_lp else 1
    z = {p: model.NumVar(0, limit, '') for p in sorted(old | pool) if representative(p) == p}
    x = {p: z[representative(p)] for p in sorted(old)}
    y = {p: z[representative(p)] for p in sorted(pool)}
    budget = model.Add(sum(x.values()) <= (1 if global_lp else r))
    rows = {None: budget}
    for key, cells in (sec if global_lp else {**axes, **sec}).items():
        new = [y[p] for p in cells if p in y]
        if new:
            rows[key] = model.Add(sum(new) + sum(1-x[p] for p in cells if p in x) <= 2)
    model.Maximize(sum(y.values()))
    require(model.Solve() == model.OPTIMAL, 'GLOP')

    # A restricts the tight constraints to the basic variables.
    # Recover exact primal and dual solutions from the same basis.
    free = [p for p, v in z.items() if v.basis_status() == model.BASIC]
    fixed = {p: int(v.basis_status() == model.AT_UPPER_BOUND) for p, v in z.items()
             if v.basis_status() != model.BASIC}
    tight = [(k, row) for k, row in rows.items() if row.basis_status() != model.BASIC]
    require(len(free) == len(tight), 'non-square basis')
    A = []
    b = []
    for _, row in tight:
        A.append({j: int(row.GetCoefficient(z[p])) for j, p in enumerate(free)
                  if row.GetCoefficient(z[p])})
        b.append(int(row.ub()) - sum(int(row.GetCoefficient(z[p])) for p, v in fixed.items() if v))
    primal = dict(fixed)
    primal.update(zip(free, linear_system(A, b)))
    transposed = [{} for _ in free]
    for i, row in enumerate(A):
        for j, v in row.items():
            transposed[j][i] = v
    dual = linear_system(transposed, [int(model.Objective().GetCoefficient(z[p])) for p in free])
    # Expand the orbits so that verification works on the entire board.
    D, mass = scaled({p: primal[representative(p)] for p in sorted(old | pool)})
    result = dict(D=D, X=[[p, v] for p, v in mass.items() if p in old],
                  Y=[[p, v] for p, v in mass.items() if p in pool])
    weights = Counter()
    for (key, _), v in zip(tight, dual):
        if key is None:
            weights[None] = v
        elif v:
            a, b = key
            for _ in range(4):
                weights[min(a,b), max(a,b)] += v/4
                a, b = rotate(a), rotate(b)
    U, w = scaled(weights)
    result.update(U=U, budget=w.pop(None, 0), W=[[a, b, w[a,b]] for a, b in sorted(w)])
    return result


def last_endpoint(counts):
    # Pick 600 sites of mass 1/4. Overloading a nonaxial line needs at least nine.
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    pool = sorted(p for p, k in counts.items() if k <= 7)
    variables = {p: model.new_bool_var('') for p in pool if representative(p) == p}
    y = {p: variables[representative(p)] for p in pool}
    for i in range(N):
        model.add(sum(y[p] for p in pool if p//N == i) == 8)
    d = (N-1)//8
    for a in range(1, d+1):
        for b in range(-d, d+1):
            if not b or gcd(a, b) > 1:
                continue
            groups = defaultdict(list)
            for p in pool:
                x, t = divmod(p, N)
                groups[x*b-t*a].append(y[p])
            for group in groups.values():
                if len(group) >= 9:
                    model.add(sum(group) <= 8)
    solver = cp_model.CpSolver()
    solver.parameters.random_seed = 1
    solver.parameters.num_search_workers = 1
    solver.parameters.linearization_level = 2
    require(solver.solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE), 'endpoint')
    return [p for p in pool if solver.value(y[p])]


def generate(geo):
    result = {str(r): solve(geo, r) for r in (3, 4, 5, 6)}
    result['global'] = solve(geo, None)
    result['quarter'] = last_endpoint(geo[1])
    return result


def check_lines(mass, D):
    # The first positive cell sees all later cells on a line in one direction.
    sites = sorted(p for p, w in mass.items() if w)
    for i, p in enumerate(sites):
        x, y = divmod(p, N)
        sums = Counter()
        for q in sites[i+1:]:
            a, b = divmod(q, N)
            u, v = a-x, b-y
            d = gcd(u, v)
            sums[u//d, v//d] += mass[q]
        require(mass[p] + max(sums.values(), default=0) <= 2*D, ('line', p))


def check_all(mass, D):
    # Optional direct enumeration of all maximal lines of length at least three.
    count = 0
    d = (N-1)//2
    for a in range(d+1):
        for b in range(-d, d+1):
            if (not a and b <= 0) or gcd(a, b) != 1:
                continue
            for x in range(N-2*a):
                for y in range(max(0, -2*b), min(N, N-2*b)):
                    if x >= a and 0 <= y-b < N:
                        continue
                    u, v = x, y
                    total = 0
                    while u < N and 0 <= v < N:
                        total += mass.get(N*u+v, 0)
                        u += a
                        v += b
                    require(total <= 2*D, ('all lines', x, y, a, b))
                    count += 1
    require(count == 1336828, 'line count')
    print('global lines', count)


def vector(entries, allowed, D):
    result = {}
    for p, w in entries:
        require(type(p) is int and p in allowed and p not in result, 'site')
        require(type(w) is int and 0 < w <= D, 'weight')
        result[p] = w
    return result


def confirm(geo, row, r, exhaustive=False):
    old, counts, sec, axes = geo
    global_lp = r is None
    pool = {p for p, k in counts.items() if global_lp or k <= r}
    D, U, budget = row['D'], row['U'], row['budget']
    require(all(type(v) is int and v > 0 for v in (D, U, budget)), 'scales')
    x = vector(row['X'], old, D)
    y = vector(row['Y'], pool, D)
    sx, sy = sum(x.values()), sum(y.values())
    require(sx == (1 if global_lp else r)*D, 'budget')
    scale = sy-sx if global_lp else D
    require(scale > 0 and max(max(x.values()), max(y.values())) <= scale, 'box')
    mass = {p: scale-x.get(p, 0) for p in old}
    mass.update(y)
    check_lines(mass, scale)
    if global_lp and exhaustive:
        check_all(mass, scale)
    loads = Counter()
    seen = set()
    lines = sec if global_lp else {**axes, **sec}
    rhs = 0
    for a, b, w in row['W']:
        require(all(type(q) is int for q in (a, b, w)) and w > 0, 'multiplier')
        require((a, b) in lines and (a, b) not in seen, 'dual line')
        seen.add((a, b))
        cells = lines[a, b]
        rhs += (2-len(old.intersection(cells)))*w
        for p in cells:
            loads[p] += w
    if global_lp:
        c = min(loads[p] for p in pool)
        m = max(loads[p] for p in old)
        require(m == budget > c == U > 0, 'global dual')
        lower, upper = Fraction(c, m-c), Fraction(sx, scale)
        require(lower == upper, 'global gap')
        print('global', lower, float(lower), 'active X/Y/W', len(x), len(y), len(seen))
        return lower
    rhs += r*budget + sum(max(0, loads[p]-budget) for p in old)
    rhs += sum(max(0, U-loads[p]) for p in pool)
    require(rhs*D == sy*U, ('support gap', r))
    return Fraction(sy, D)


def check(geo, data, exhaustive):
    old, counts, sec, axes = geo
    require(min(counts.values()) == 3, 'empty P0..P2')
    opt = [Fraction(0)]*3 + [confirm(geo, data[str(r)], r) for r in range(3, 7)]
    require(opt[5] < 6 and opt[6] == 8, 'threshold')
    quarter = data['quarter']
    require(len(quarter) == len(set(quarter)) == 600, 'endpoint mass')
    require(all(type(p) is int and p in counts and counts[p] <= 7 for p in quarter), 'endpoint support')
    check_lines(dict.fromkeys(quarter, 1), 4)
    # For r >= 7, P_r contains both endpoints. Interpolation gives r+2 through 148.
    print('r  |P_r|  k_ax = k_all')
    for r in range(11):
        print(r, sum(k <= r for k in counts.values()), opt[r] if r <= 6 else r+2)
    print('r_sat = r_sat_all = 6, endpoint r = 148 on P7')
    confirm(geo, data['global'], None, exhaustive)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'T148.txt')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--generate', type=Path)
    mode.add_argument('--verify', type=Path, default=ROOT/'thomas_lp.json')
    parser.add_argument('--exhaustive', action='store_true')
    args = parser.parse_args()
    geo = geometry(args.input)
    result = generate(geo) if args.generate else json.loads(args.verify.read_text())
    check(geo, result, args.exhaustive)
    if args.generate:
        with args.generate.open('x') as out:
            json.dump(result, out, separators=(',', ':'))
            out.write('\n')
