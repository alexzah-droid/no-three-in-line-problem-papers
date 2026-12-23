"""Rebuild the budget-ten incompatibility graph and exclude an independent 94-set."""
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
from random import Random
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def encode(n, edges, target):
    return f'{n} {len(edges)} {target}\n' + ''.join(f'{u} {v}\n' for u,v in edges)


def run(binary, data):
    return subprocess.run([binary], input=data, text=True, capture_output=True,
                          check=True).stdout.splitlines()


def regression(binary):
    rng = Random(23)
    cases = []
    answers = []
    for n in range(1,13):
        for density in (0,0.2,0.4,0.6,0.8,1):
            for _ in range(20):
                edges = {(a,b) for a,b in combinations(range(n),2) if rng.random()<density}
                opt = next(k for k in range(n,0,-1) if any(
                    all(e not in edges for e in combinations(t,2)) for t in combinations(range(n),k)))
                for k,answer in ((opt,'SAT'),(opt+1,'UNSAT')):
                    cases.append(encode(n,sorted(edges),k))
                    answers.append(answer)
    # Exercise all five words with disjoint paths and cycles, interleaving indices.
    for n in (63,64,65,191,256,282,320):
        order = list(range(n))
        rng.shuffle(order)
        edges = list(zip(order,order[1:]))
        for opt in ((n+1)//2,n//2):
            for k,answer in ((opt,'SAT'),(opt+1,'UNSAT')):
                cases.append(encode(n,edges,k))
                answers.append(answer)
            edges.append((order[-1],order[0]))
    if [row.split()[0] for row in run(binary,''.join(cases))]!=answers:
        raise ValueError('independent-set regression failed')
    print(len(cases),'independent-set decisions checked',flush=True)


def rebuild():
    core = runpy.run_path(str(ROOT/'code/verify_all.py'))
    local = runpy.run_path(str(ROOT/'code/local_checks.py'))
    n,pts = core['load_all_boards']()['C148']
    counts,_ = core['compute_blocking_counts'](n,pts)
    graph = local['graphs'](set(pts))
    five = [(x,y) for x in range(n) for y in range(n)
            if (x,y) not in pts and counts[x][y]==5]
    hist = Counter()
    bad = []
    for i,j in combinations(range(len(five)),2):
        forced,edges = graph((five[i],five[j]))
        cost = len(forced)+local['cover'](edges)
        hist[cost] += 1
        if cost>10:
            bad.append((i,j))
    if len(five)!=282 or len(bad)!=1246:
        raise ValueError('wrong graph size')
    print('Pair costs:',sorted(hist.items()))
    return encode(len(five),bad,94)


if __name__=='__main__':
    binary = str(Path(sys.argv[1]).resolve(strict=True))
    regression(binary)
    data = rebuild()
    digest = hashlib.sha256(data.encode('ascii')).hexdigest()
    print('Graph and target SHA-256:',digest,flush=True)
    entry = json.loads((ROOT/'certificates/gr_clique_bounds_C148.json').read_text())['series']['10']
    if digest!=entry['mis_sha256']:
        raise ValueError('graph mismatch')
    answer, = run(binary,data)
    result,calls = answer.split()
    if result!='UNSAT' or int(calls)<1:
        raise ValueError(answer)
    print('Independent set of size 94:',result,'calls:',calls)
