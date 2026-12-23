"""Small exact checks independent of the C++ cover routine."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, product
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def col(a,b,c):
    return (a[0]-c[0])*(b[1]-c[1]) == (b[0]-c[0])*(a[1]-c[1])

def require(ok):
    if not ok:
        raise ValueError("Invalid local certificate")

@lru_cache(maxsize=50000)
def cover(edges):
    if not edges:
        return 0
    # In some minimum cover a leaf's neighbour is selected.
    deg = Counter(v for e in edges for v in e)
    u,v = min(edges, key=lambda e: min(deg[e[0]],deg[e[1]]))
    choices = (v,) if deg[u]==1 else (u,) if deg[v]==1 else (u,v)
    return 1 + min(cover(tuple(e for e in edges if x not in e)) for x in choices)

def graphs(S):
    @lru_cache(None)
    def blockers(p):
        return {e for e in combinations(sorted(S),2) if col(p,*e)}
    @lru_cache(None)
    def forced(p,q):
        return {z for z in S if col(p,q,z)}
    def graph(A):
        F = set().union(*(forced(p,q) for p,q in combinations(A,2)))
        edges = set().union(*(blockers(p) for p in A))
        return F, tuple(sorted(e for e in edges if not F.intersection(e)))
    return graph

def stats(A,graph):
    def cost(T):
        F,E = graph(T)
        return len(F) + cover(E)
    return {t:dict(sorted(Counter(cost(T) for T in combinations(A,t)).items()))
            for t in (3,4,5,6,7,len(A))}

def check_forest(edges):
    # Repeatedly discard a leaf. If no leaf
    # remains and the graph is nonempty, it contains a cycle.
    while edges:
        degrees = Counter(v for e in edges for v in e)
        edge = next((e for e in edges if min(degrees[v] for v in e)==1),None)
        require(edge is not None)
        leaf = next(v for v in edge if degrees[v]==1)
        # Discard only the leaf in the acyclicity check.
        edges = [e for e in edges if leaf not in e]

def greedy_triples(S,counts,graph):
    rng = random.Random(23)
    pool = [(x,y) for x in range(75) for y in range(75)
            if (x,y) not in S and counts[x][y]<=4]
    def fits(triple):
        if col(*triple):
            return False
        F,E = graph(triple)
        return len(F)+cover(E)<=11
    chosen = []
    for p in sorted(pool,key=lambda p:counts[p[0]][p[1]]+1.25*rng.random()):
        if all(fits((p,q,r)) for q,r in combinations(chosen,2)):
            chosen.append(p)
    return sorted(chosen)

def matching_size(edges):
    count = 0
    while edges:
        degrees = Counter(v for e in edges for v in e)
        u,v = next(e for e in edges if min(degrees[x] for x in e)==1)
        edges = [e for e in edges if u not in e and v not in e]
        count += 1
    return count

def check_deletions(tex,indices):
    proof = tex.partition(r'\label{eq:quad}')[2].partition(r'\end{proof}')[0]
    block = re.findall(r'\\begin\{gathered\}(.+?)\\end\{gathered\}',proof,re.S)
    require(len(block)==1)
    seq = ''.join(block[0].replace(r'\\','').split())
    require(seq==','.join(map(str,indices))+'.')

def validate(boards):
    tex = (ROOT/'lp_near_extremal_en.tex').read_text()
    witness_text = tex.split('Cyclic optimal witnesses]')[1].split(r"\end{proof}")[0]
    coords = [tuple(map(int,m)) for m in re.findall(r"\((\d+),(\d+)\)",witness_text)]
    expected = []

    records = json.loads((ROOT/'certificates/local_examples.json').read_text())
    for name,k,d,f,n,m,length in [('C148',7,11,0,31,23,5),('F74_1',8,13,2,37,30,4)]:
        S = set(boards[name][1])
        rec = records[name]
        A,R,C = [list(map(tuple,rec[key])) for key in ('A','R','cycle')]
        require(len(A)==len(set(A))==k and len(R)==len(set(R))==d)
        require(not S.intersection(A) and set(R)<=S and all(0<=x<75 for p in A for x in p))
        require(not any(col(*t) for t in combinations((S-set(R))|set(A),3)))
        F,E = graphs(S)(A)
        require((len(F),len(set().union(*E)),len(E),cover(E))==(f,n,m,d-f))
        require(len(C)==len(set(C))==length and all(tuple(sorted(e)) in E for e in zip(C,C[1:]+C[:1])))
        expected.extend(A)
        expected.extend(sorted(F))
        expected.extend(C)
        print(f"  {name}: k={k}, d={d}, forced={f}, edges={m}, cover={d-f}, cycle length={length}")
    # The last two pairs are the (budget, size) exclusion parameters.
    require(coords==expected+[(10,7),(12,8)])
    S = set(boards['C148'][1])
    graph = graphs(S)
    for key in ('B','Q','T'):
        A = list(map(tuple,records[key]))
        require(len(A)==len(set(A))==(32 if key=='T' else 13))
        require(not S.intersection(A) and all(0<=x<75 for p in A for x in p))
        require(not any(col(*t) for t in combinations(A,3)))
        if key=='T':
            import runpy
            counts = runpy.run_path(str(ROOT/'code/verify_all.py'))['compute_blocking_counts'](75,sorted(S))[0]
            require(A==greedy_triples(S,counts,graph))
            for t in combinations(A,3):
                F,E = graph(t)
                require(len(F)+cover(E)<=11)
            print("T: all 4960 triples cost at most 11")
        else:
            overloaded = []
            for axis in (0,1):
                freq = Counter(p[axis] for p in list(S)+A)
                excess = {j:v-2 for j,v in freq.items() if v>2}
                require(sum(excess.values())==(12 if key=='Q' else 13))
                overloaded.append(set(excess))
            shared = S.intersection(product(*overloaded))
            require(shared==({(44,65)} if key=='Q' else set()))
            if key=='Q':
                indices = records['Q_deletions_one_based']
                check_deletions(tex,indices)
                removed = {sorted(S)[i-1] for i in indices}
                require(len(removed)==len(indices)==23 and min(indices)>=1)
                require(not any(col(*t) for t in combinations((S-removed)|set(A),3)))
            hist = stats(A,graph)
            passing = [sum(v for cost,v in hist[t].items() if cost<=11) for t in range(3,8)]
            require("$"+key+"$&"+"&".join(map(str,passing)) in tex)
            print(f"  {key}: passing counts {passing}, joint cost {min(hist[13])}")
            require(hist=={int(t):{int(x):v for x,v in h.items()} for t,h in records[key+'_costs'].items()})
            if key=='B':
                F,E = graph(A)
                check_forest(E)
                require(not F and matching_size(E)==30)
                require(hist[3]=={6:3,7:34,8:127,9:122})
                require(hist[13]=={30:1} and min(hist[6])==12 and min(hist[5])<=11)
            else:
                require(max(hist[4])<=11 and hist[13]=={23:1})

if __name__ == '__main__':
    import runpy
    validate(runpy.run_path(str(ROOT/'code/verify_all.py'))['load_all_boards']())
