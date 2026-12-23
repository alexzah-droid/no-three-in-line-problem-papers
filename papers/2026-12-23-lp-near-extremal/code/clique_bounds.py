"""Check the stronger C148 bounds using the pair-cost oracle of suite 4."""
import hashlib
from collections import Counter
from itertools import combinations

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def check_colors(colors,n,k):
    check(type(k) is int and 0<=k<=n and len(colors)==n, 'invalid coloring dimensions')
    check(all(type(c) is int for c in colors) and set(colors)==set(range(k)),
          'color labels must be integers from 0 to k-1')

def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask ^= bit

def size(mask):
    return bin(mask).count('1')

def peel(vertices, adj, degree):
    while True:
        keep = sum(1 << i for i in bits(vertices) if size(adj[i] & vertices) >= degree)
        if keep == vertices:
            return keep
        vertices = keep

def possible(groups, skip, adj):
    # At most one representative from each class. Empty classes consume skips.
    if len(groups) <= skip:
        return True
    j = min(range(len(groups)), key=lambda i: size(groups[i]))
    rest = groups[:j] + groups[j+1:]
    for i in bits(groups[j]):
        reduced = [mask & adj[i] for mask in rest]
        if reduced.count(0) <= skip and possible(reduced, skip, adj):
            return True
    return skip > 0 and possible(rest, skip-1, adj)

def colors_below(pool, adj, limit):
    for _ in range(limit-1):
        eligible = pool
        while eligible:
            bit = eligible & -eligible
            pool ^= bit
            eligible ^= bit
            eligible &= ~adj[bit.bit_length()-1]
        if not pool:
            return True
    return False

def maximal(prefix, candidates, excluded, adj):
    # Enumerate maximal cliques of the incompatibility graph with no duplicates.
    if not candidates and not excluded:
        yield prefix
    while candidates:
        bit = candidates & -candidates
        v = bit.bit_length()-1
        candidates ^= bit
        yield from maximal(prefix+(v,), candidates & adj[v], excluded & adj[v], adj)
        excluded |= bit

def verify(r, entry, ep, masks, pair_cost):
    vs = list(map(tuple, entry['vertices']))
    check(vs == sorted(vs), 'lexicographic order required')
    d = entry['omega_lb']
    n = len(vs)
    check_colors(entry["colors"],n,entry["chi_ub"])
    # First peel a supergraph using the matching lower bound. Then compute
    # every remaining edge exactly. Neither peeling can lose a (d+1)-clique.
    weights = [len(ep[p]) for p in vs]
    endpoints = [masks[p] for p in vs]
    adj = [0]*n
    for i in range(n):
        b, m = weights[i]-r, endpoints[i]
        for j in range(i):
            need = b + weights[j]
            if need > 0:
                common = m & endpoints[j]
                if not common or size(common) < need:
                    continue
            adj[i] |= 1 << j
            adj[j] |= 1 << i
    pool = peel((1<<n)-1, adj, d)
    for i in bits(pool):
        for j in bits(pool & adj[i] & ((1<<i)-1)):
            if pair_cost(vs[i],vs[j],r) > r:
                adj[i] ^= 1 << j
                adj[j] ^= 1 << i
    pool = peel(pool, adj, d)
    if r == 9:
        groups = [0]*entry['chi_ub']
        for i in bits(pool):
            groups[entry['colors'][i]] |= 1<<i
        check(size(pool)==407 and not possible(groups, len(groups)-d-1, adj), '127-clique search')
        check(entry['exact'] and entry['omega_ub']==d==126, 'budget nine bounds')
        print('  [OK] r=9: 407 core vertices, no 127-clique with up to two skipped colors. Maximum 126.')
        return
    check(list(bits(pool))==[i for i,b in enumerate(weights) if b<=6], 'core differs from P6')
    counts = [size(pool)]
    for _ in range(2):
        pool = sum(1<<i for i in bits(pool) if not colors_below(adj[i] & pool, adj, d))
        counts.append(size(pool))
    check(counts==[985,412,405], counts)
    check(list(bits(pool))==[i for i,b in enumerate(weights) if b<=5], 'survivors differ from P5')
    five = [i for i in bits(pool) if weights[i]==5]
    bad = [sum(1<<j for j,v in enumerate(five) if u!=v and not adj[u] & (1<<v)) for u in five]
    sets = sorted(maximal((),(1<<len(five))-1,0,bad))
    check(Counter(map(len,sets))=={2:767,3:178,4:10}, 'incompatibility cliques')
    cover = [sets[i] for i in bits(int(entry['cover_hex'],16))]
    check(len(cover)==109 and set().union(*cover)==set(range(282)), 'incomplete cover')
    check(entry['cover_ub']==size(pool)-len(five)+len(cover)==232, 'cover bound')
    check(entry['omega_ub']==d==216 and entry['exact'] is True, 'budget ten record')
    edges = [(i,j) for i,mask in enumerate(bad) for j in bits(mask) if i<j]
    check((len(five),len(edges))==(282,1246),'incompatibility graph')
    data = '282 1246 94\n'+''.join(f'{i} {j}\n' for i,j in edges)
    check(hashlib.sha256(data.encode()).hexdigest()==entry['mis_sha256'],'MIS input digest')
    clique = list(map(tuple,entry['clique_vertices']))
    check({vs[i] for i in bits(pool) if weights[i]<5}<=set(clique)<={vs[i] for i in bits(pool)},
          'clique must contain P4 and lie in P5')
    hist = Counter(pair_cost(p,q,10) for p,q in combinations(clique,2))
    check([hist[i] for i in range(4,11)]==[26,234,1375,4465,7627,6772,2721], 'clique costs')
    print('  [OK] r=10: 216-clique, pruning 985 -> 412 -> 405, 109 incompatible classes cover 282 cells. Cover bound 232. Exact upper bound 216 requires replay_mis.py.')
