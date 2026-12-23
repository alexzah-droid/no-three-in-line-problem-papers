"""Small generic-solver baseline. Build the binary line model independently."""
from math import gcd
from pathlib import Path
from time import monotonic
from ortools.sat.python import cp_model

S = {tuple(map(int,line.split())) for line in
     (Path(__file__).resolve().parents[1]/'data/C148.txt').read_text().splitlines()}

def direction(p,q):
    dx,dy = p[0]-q[0],p[1]-q[1]
    g = gcd(dx,dy)
    if dx<0 or (dx==0 and dy<0):
        g = -g
    return dx//g,dy//g

def solve(r,k):
    start = monotonic()
    # Group old points by their line through p. Every repeated direction
    # requires a distinct deletion as S is in general position.
    candidates = []
    for i in range(75):
        for j in range(75):
            p = (i,j)
            if p not in S and len(S)-len({direction(p,q) for q in S})<=r:
                candidates.append(p)
    sites = sorted(S)+candidates
    model = cp_model.CpModel()
    z = {p:model.new_bool_var('') for p in sites}
    model.add(sum(z[p] for p in S)>=len(S)-r)
    model.add(sum(z[p] for p in candidates)==k)
    # First point on each line sees every later point of that line.
    for i,p in enumerate(sites):
        groups = {}
        for q in sites[i+1:]:
            groups.setdefault(direction(p,q),[]).append(q)
        for group in groups.values():
            if len(group)>=2:
                model.add(z[p]+sum(z[q] for q in group)<=2)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 1
    solver.parameters.max_time_in_seconds = 30
    status = solver.solve(model)
    print(r,k,len(candidates),solver.status_name(status),
          f'{solver.wall_time:.3f}',f'{monotonic()-start:.3f}',flush=True)
    if status == cp_model.UNKNOWN:
        print('Inconclusive at this time limit.',flush=True)
    if status not in (cp_model.INFEASIBLE,cp_model.UNKNOWN):
        raise RuntimeError('Unexpected CP-SAT result')

if __name__=='__main__':
    print('r k support status solve_seconds total_seconds')
    for case in [(4,3),(6,4),(7,5)]:
        solve(*case)
