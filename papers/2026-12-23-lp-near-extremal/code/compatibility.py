"""Verify C148 solution lists, join compatible subsets and classify seven-sets."""
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
from itertools import combinations, groupby
import json
from math import gcd
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
local = runpy.run_path(str(ROOT/'code/local_checks.py'))
require = local['require']
CAP = 400000


def extend(family):
    # The two faces missing the last and penultimate vertices determine
    # a unique potential extension. Test all other faces by table lookup.
    for prefix,group in groupby(sorted(family),key=lambda a:a[:-1]):
        tails = [a[-1] for a in group]
        for x,y in combinations(tails,2):
            a = prefix+(x,y)
            if all(a[:i]+a[i+1:] in family for i in range(len(prefix))):
                yield a


def kind(edges):
    adj = defaultdict(set)
    for u,v in edges:
        adj[u].add(v)
        adj[v].add(u)
    colors = {}
    components = 0
    for v in adj:
        if v in colors:
            continue
        components += 1
        colors[v] = 0
        stack = [v]
        while stack:
            u = stack.pop()
            for w in adj[u]:
                if w not in colors:
                    colors[w] = 1-colors[u]
                    stack.append(w)
                elif colors[w]==colors[u]:
                    return 'odd'
    return 'forest' if len(edges)==len(adj)-components else 'even'


def direction(p,q):
    a,b = p[0]-q[0],p[1]-q[1]
    g = gcd(a,b)
    if a<0 or (a==0 and b<0):
        g = -g
    return a//g,b//g


def read_family(path,t,old):
    record = json.loads(path.read_text())
    require((record['r'],record['target_k'],record['result'])==(11,t,'SAT'))
    require(0<len(record['solutions'])<CAP)
    # Check every supplied deletion witness independently of the solver.
    @lru_cache(None)
    def rays(p):
        lines = defaultdict(set)
        for q in old:
            lines[direction(p,q)].add(q)
        return dict(lines),[e for e in lines.values() if len(e)==2]

    family = set()
    for sol in record['solutions']:
        a = tuple(sorted(tuple(p) for p in sol['A']))
        r = set(map(tuple,sol['R']))
        require(len(r)==len(sol['R'])<=11 and r<=old)
        require(len(a)==len(set(a))==t and old.isdisjoint(a))
        require(all(0<=x<75 and 0<=y<75 for x,y in a))
        for i,p in enumerate(a):
            lines,pairs = rays(p)
            require(all(not e.isdisjoint(r) for e in pairs))
            seen = set()
            for q in a[i+1:]:
                d = direction(p,q)
                require(d not in seen and (d not in lines or lines[d]<=r))
                seen.add(d)
        family.add(tuple(75*x+y for x,y in a))
    require(len(family)==len(record['solutions']))
    return family


def decode(a):
    return [list(divmod(p,75)) for p in a]


def census(folder,old):
    result = {}
    for t in (7,6,5):
        family = read_family(folder/f'{t}.json',t,old)
        digest = hashlib.sha256()
        for a in sorted(family):
            digest.update((' '.join(map(str,a))+'\n').encode())
        counts = [len(family)]
        while family:
            last = family
            family = set(extend(family))
            counts.append(len(family))
        result[str(t)] = {'counts':counts,'sha256':digest.hexdigest()}
        result[str(t)]['largest'] = [decode(a) for a in sorted(last)]
        print(t,counts,digest.hexdigest(),flush=True)
    return result


def verify(record,old):
    graph = local['graphs'](old)
    for t,counts in [(5,[368955,32156,3003,181,4,0]),(6,[13309,228,0]),(7,[169,0])]:
        require(record[str(t)]['counts']==counts)
    for t,k,num in [(5,9,4),(6,7,228),(7,7,169)]:
        family = {tuple(map(tuple,a)) for a in record[str(t)]['largest']}
        require(len(family)==len(record[str(t)]["largest"])==num)
        types = Counter()
        feasible = set()
        for a in sorted(family):
            require(len(a)==len(set(a))==k and list(a)==sorted(a) and old.isdisjoint(a))
            require(all(0<=x<75 and 0<=y<75 for x,y in a))
            require(not any(local['col'](*triple) for triple in combinations(a,3)))
            for face in combinations(a,t):
                f,e = graph(face)
                require(len(f)+local['cover'](e)<=11)
            f,e = graph(a)
            if t==6 and len(f)+local['cover'](e)<=11:
                feasible.add(a)
            if t==7:
                require(len(f)+local['cover'](e)==11)
                category = kind(e)
                types[category] += 1
                if category=='odd':
                    rec = json.loads((ROOT/'certificates/local_examples.json').read_text())
                    require(set(a)==set(map(tuple,rec['C148']['A'])))
        if t==7:
            require(types=={'forest':164,'even':4,'odd':1})
            require(not list(extend(family)))
            print('  [OK] 169 seven-sets: 164 forests, 4 cyclic bipartite, 1 nonbipartite.')
        elif t==6:
            require(feasible=={tuple(map(tuple,a)) for a in record['7']['largest']})
            require(not list(extend(family)))
            print('  [OK] 228 seven-sets pass the six-point test, 59 fail jointly.')
        else:
            print('  [OK] Four nine-sets pass every five-point test.')
    witness = [(1,11),(3,61),(5,43),(5,71),(9,11),(10,65),(12,45),(21,42),(63,10)]
    require([list(p) for p in witness] in record['5']['largest'])
    f,e = graph(witness)
    require(len(f)+local['cover'](e)==15)


if __name__=='__main__':
    core = runpy.run_path(str(ROOT/'code/verify_all.py'))
    old = set(core['load_all_boards']()['C148'][1])
    result = census(Path(sys.argv[1]),old)
    verify(result,old)
    with Path(sys.argv[2]).open('x') as out:
        json.dump(result,out,separators=(',',':'))
        out.write('\n')
