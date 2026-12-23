"""Exact line checks and optional CP-SAT construction of the second endpoints."""
from collections import Counter
import json
from math import gcd
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]


def check_lines(mass, denominator, n):
    # At most two positive entries cannot violate a line. On every other
    # line the first positive cell sees all others in one primitive direction.
    if sum(mass.values()) != 2*n*denominator:
        raise ValueError('incorrect total occupancy')
    pts = sorted(p for p in mass if mass[p])
    for i,(x,y) in enumerate(pts):
        sums = Counter()
        for u,v in pts[i+1:]:
            g = gcd(u-x,v-y)
            key = (u-x)//g,(v-y)//g
            sums[key] += mass[u,v]
        if mass[x,y] + max(sums.values(),default=0) > 2*denominator:
            raise ValueError(('overloaded line through',x,y))


def verify(label,n,old,counts,r0,D,x_int,y_map,record):
    mass = {p:D-x for p,x in zip(old,x_int)}
    mass.update(y_map)
    check_lines(mass,D,n)
    radius = r0 + (n==75)
    new = {}
    occupied = set(old)
    for x,y,z in record:
        if not (all(type(v) is int for v in (x,y,z)) and
                0<=x<n and 0<=y<n and 1<=z<=4 and
                (x,y) not in occupied and (x,y) not in new and counts[x][y]<=radius):
            raise ValueError((label,x,y,z))
        new[x,y] = z
    check_lines(new,4,n)
    print(f'  [OK] {label}: all lines at {r0} and N, {len(new)} endpoint sites in P{radius}.')


def construct(label,n,pts,counts,r0):
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    old = set(pts)
    support = [(i,j) for i in range(n) for j in range(n)
               if (i,j) not in old and counts[i][j]<=r0+(n==75)]
    nx,ny = (Counter(p[a] for p in support) for a in range(2))
    cap = {(x,y):1+int(label=='F74_0' and min(nx[x],ny[y])<8) for x,y in support}
    z = {p:model.new_int_var(0,cap[p],'') for p in support}
    for a in range(2):
        for i in range(n):
            model.add(sum(z[p] for p in support if p[a]==i)==8)
    # A violated nonaxial line needs at least floor(8/max(cap))+1 sites.
    limit = (n-1)//(8//max(cap.values()))
    for dx in range(1,limit+1):
        for dy in range(-limit,limit+1):
            if not dy or gcd(dx,dy)!=1:
                continue
            lines = {}
            for x,y in support:
                lines.setdefault(x*dy-y*dx,[]).append((x,y))
            for line in lines.values():
                if sum(cap[p] for p in line)>8:
                    model.add(sum(z[p] for p in line)<=8)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 1
    solver.parameters.linearization_level = 2
    if solver.solve(model) not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
        raise ValueError(label)
    weights = {p:solver.value(v) for p,v in z.items() if solver.value(v)}
    check_lines(weights,4,n)
    return [[x,y,w] for (x,y),w in weights.items()]


if __name__=='__main__':
    core = runpy.run_path(str(ROOT/'code/verify_all.py'))
    cert = json.loads((ROOT/'certificates/saturation_rational_certs_10boards.json').read_text())
    out = {}
    for key,(n,pts) in core['load_all_boards']().items():
        b,_ = core['compute_blocking_counts'](n,pts)
        out[key] = construct(key,n,pts,b,cert['boards'][key]['r_sat'])
        print(key,len(out[key]),flush=True)
    with Path(sys.argv[1]).open('x') as f:
        json.dump(out,f,separators=(',',':'))
        f.write('\n')
