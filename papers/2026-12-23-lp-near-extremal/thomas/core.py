"""Reconstruct T148 thresholds and propagation cores. All coordinates start at 0."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
from math import comb, gcd, lcm
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


n, N = 75, 148
grid = set(product(range(n), repeat=2))
digest = '09ecc04d526c9fb3c6d6d0cf48f15de28dccdff6a54d08f9031c8cee965827b5'


def secant(a, b):
    x, y = a
    u, v = b[0]-x, b[1]-y
    g = gcd(u, v)
    u, v = u//g, v//g
    for sign in (-1, 1):
        i, j = x + sign*u, y + sign*v
        while 0 <= i < n and 0 <= j < n:
            if (i, j) != b:
                yield i, j
            i, j = i + sign*u, j + sign*v


def threshold(pairs):
    hist = Counter(map(len, pairs.values()))
    prev = None
    for r in range(1, N+1):
        num = sum(count * sum((-1)**j * comb(b, j) * comb(N-2*j, r)
                              for j in range(b+1)) for b, count in hist.items())
        exp = Fraction(num, comb(N, r))
        if exp >= r:
            return dict(rcrit=r, previous=str(prev), at=str(exp))
        prev = exp
    raise ValueError("unreached threshold")


def greedy(pts, pairs):
    # Recompute the inverse-square scores from scratch in exact integers.
    scale = lcm(*range(1, max(map(len, pairs.values()))+1))**2
    alive = set(pts)
    edges = list(pairs.values())
    drop = []
    while alive:
        score = dict.fromkeys(alive, 0)
        for group in edges:
            if group:
                w = scale // len(group)**2
                for a, b in group:
                    score[a] += w
                    score[b] += w
        p = min(alive, key=lambda a: (score[a], a))
        drop.append(p)
        alive.remove(p)
        edges = [[e for e in group if p not in e] for group in edges if group]
    return list(reversed(drop))


def replay(pts, source):
    old = set(pts)
    lines = defaultdict(dict)
    pairs = {p: [] for p in grid-old}
    for a, b in combinations(pts, 2):
        line = set(secant(a, b))
        check(line.isdisjoint(old), "old triple")
        lines[a][b] = lines[b][a] = line
        for p in line:
            pairs[p].append((a, b))

    def close(seed):
        # The two rules use the same available cells in each round.
        known = set(seed)
        available = grid-known
        for p, q in combinations(known, 2):
            available.difference_update(lines[p][q])
        rounds = []
        while len(known) < N:
            forced = set(available) if len(known)+len(available) == N else set()
            for axis in (0, 1):
                count = Counter(p[axis] for p in known | available)
                if sum(max(0, 2-count[i]) for i in range(n)) == 2*n-N:
                    forced.update(p for p in available if count[p[axis]] <= 2)
            if not forced:
                break
            check(forced <= old, "incorrect forcing")
            rounds.append(len(forced))
            available.difference_update(forced)
            for p in forced:
                for q in known:
                    available.difference_update(lines[p][q])
                known.add(p)
        return len(known), rounds

    def prune(order):
        core = set(order)
        for p in order:
            if close(core-{p})[0] == N:
                core.remove(p)
        return core

    def certify(core):
        size, rounds = close(core)
        check(size == N, "recovery failed")
        gains = [close(core-{p})[0]-len(core)+1 for p in sorted(core)]
        check(all(g < N-len(core)+1 for g in gains), "redundant seed")
        return dict(size=len(core), points=[list(p) for p in sorted(core)],
                    round_sizes=rounds, gains=gains,
                    partial=sum(g > 0 for g in gains), max_gain=max(gains))

    order = greedy(pts, pairs)
    lo, hi = 0, N
    while lo+1 < hi:
        mid = (lo+hi)//2
        if close(order[:mid])[0] == N:
            hi = mid
        else:
            lo = mid
    before = close(order[:lo])[0]
    check(before < N and close(order[:hi])[0] == N, "prefix threshold")
    prefix = certify(prune(sorted(order[:hi])))
    j = source['start']
    check(type(j) is int and 0 <= j < N, "cyclic start")
    cyclic = certify(prune(pts[j:]+pts[:j]))
    best = [tuple(p) for p in source['best']['points']]
    check(len(best) == len(set(best)) and set(best) <= old, "bad seed")
    return dict(sha256=digest, **threshold(pairs), c_pref=hi, g_pref=before-lo,
                prefix=prefix, start=j, cyclic=cyclic, best=certify(set(best)))


def cp_sat(pts, seed):
    from ortools.sat.python import cp_model
    # Alternative-completion model. Rebuild the eligible cells by checking
    # directions to all seed points, independently of the secant routine.
    def direction(a, b):
        x, y = b[0]-a[0], b[1]-a[1]
        g = gcd(x, y)
        if x < 0 or (not x and y < 0):
            g = -g
        return x//g, y//g

    old, core = set(pts), set(map(tuple, seed))
    candidates = sorted(p for p in grid-core
                        if len({direction(p, q) for q in core}) == len(core))
    model = cp_model.CpModel()
    z = {p: model.new_bool_var('') for p in candidates}
    model.add(sum(z.values()) == N-len(core))
    model.add(sum(z[p] for p in candidates if p not in old) >= 1)
    # Redundant axial capacities with explicit deficit variables. The sums
    # are fixed by the prescribed total, even before any cells are forced.
    for axis in (0, 1):
        gap = [model.new_int_var(0, 2, '') for _ in range(n)]
        model.add(sum(gap) == 2*n-N)
        for i in range(n):
            fixed = sum(p[axis] == i for p in core)
            model.add(fixed + sum(z[p] for p in candidates if p[axis] == i) + gap[i] == 2)
    # Every line through a seed point contains at most one selected candidate.
    for a in sorted(core):
        rays = defaultdict(list)
        for p in candidates:
            rays[direction(a, p)].append(z[p])
        for ray in rays.values():
            if len(ray) >= 2:
                model.add_at_most_one(ray)
    # Every line containing three candidates is seen in full from its first.
    for i, p in enumerate(candidates):
        rays = defaultdict(list)
        for q in candidates[i+1:]:
            rays[direction(p, q)].append(z[q])
        for ray in rays.values():
            if len(ray) >= 2:
                model.add(sum(ray) + z[p] <= 2)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 1
    solver.parameters.linearization_level = 2
    solver.parameters.max_time_in_seconds = 120
    status = solver.solve(model)
    print("CP-SAT", len(core), len(candidates), solver.status_name(status))
    check(status == cp_model.INFEASIBLE, "uniqueness not confirmed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('T148.txt'))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--check', type=Path)
    modes.add_argument('--search-log', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--cp-sat', action='store_true')
    args = parser.parse_args()
    pts = [tuple(map(int, row.split())) for row in args.input.read_text().splitlines()]
    payload = json.dumps(pts, separators=(',', ':')).encode()
    check(hashlib.sha256(payload).hexdigest() == digest, "wrong T148 coordinates")
    if args.search_log:
        rows = [s.split() for s in args.search_log.read_text().splitlines()]
        cyclic = [s for s in rows if s[0] == 'cyclic'][-1]
        best = rows[-1]
        check(best[0] == 'best' and len(best) == int(best[2])+3, "bad search log")
        source = dict(start=int(cyclic[1]), best=dict(points=[pts[int(i)] for i in best[3:]]))
    else:
        source = json.loads((args.check or Path('core.json')).read_text())
    result = replay(pts, source)
    if args.search_log:
        check(result['cyclic']['points'] == [list(pts[int(i)]) for i in cyclic[3:]],
              "cyclic search mismatch")
    else:
        check(result == source, "certificate mismatch")
    if args.output:
        with args.output.open('x') as out:
            json.dump(result, out, sort_keys=True, separators=(',', ':'))
            out.write('\n')
    print("rcrit, c_pref, g_pref", result['rcrit'], result['c_pref'], result['g_pref'])
    for name in ('prefix', 'cyclic', 'best'):
        row = result[name]
        print(name, row['size'], row['partial'], row['max_gain'], row['round_sizes'])
    if args.cp_sat:
        cp_sat(pts, result['best']['points'])


if __name__ == '__main__':
    main()
