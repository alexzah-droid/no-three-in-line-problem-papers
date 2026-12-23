"""Negative controls for RLE and LP cross-record checks."""
from pathlib import Path
import runpy
import tempfile

checks = runpy.run_path(str(Path(__file__).with_name('verify_all.py')))

def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('Malformed input accepted')

with tempfile.TemporaryDirectory() as work:
    f = Path(work)/'input.rle'
    for text in ['x = 3, y = 4\no!', 'bogusx = 3, my = 3\no!'] + [
            'x = 3, y = 3\n'+s for s in ('o!o','o','4b!','4o!','3$o!','0o!','o2!','oX!')]:
        f.write_text(text)
        reject(checks['load_rle'], f)
    f.write_text('x = 3, y = 3\n2bo2$o!')
    if checks['load_rle'](f)!=(3,[(0,2),(2,0)]):
        raise ValueError('valid file rejected')

bounds = {'C148':{'r_sat':7,'lp_rho_lb':6}}
checks['compare_bounds'](bounds,bounds)
for key in bounds['C148']:
    other = {'C148':dict(bounds['C148'])}
    other['C148'][key] += 1
    reject(checks['compare_bounds'],bounds,other)
print('Rejected 10 invalid RLE inputs and both single-field LP mutations.')

# Compare the pruning, skip recursion and cover enumeration to brute force.
from itertools import combinations
from random import Random

graph = runpy.run_path(str(Path(__file__).with_name('clique_bounds.py')))
check = checks['check']
rng = Random(23)
count = 0
for n in range(1,10):
    for trial in range(20):
        adj = [0]*n
        labels = [rng.randrange(6) for _ in adj]
        for i,j in combinations(range(n),2):
            if labels[i]!=labels[j] and rng.getrandbits(1):
                adj[i] |= 1<<j
                adj[j] |= 1<<i
        groups = [sum(1<<i for i in range(n) if labels[i]==c) for c in range(6)]
        pool = (1<<n)-1
        cliques = [t for k in range(n+1) for t in combinations(range(n),k)
                   if all(adj[i] & (1<<j) for i,j in combinations(t,2))]
        largest = max(map(len,cliques))
        maximal = {t for t in cliques if not any(all(adj[i] & (1<<j) for j in t)
                                                for i in range(n))}
        check(maximal==set(graph['maximal']((),pool,0,adj)))
        for k in range(1,7):
            check(graph['possible'](groups,6-k,adj)==(largest>=k))
            keep = graph['peel'](pool,adj,k-1)
            for t in cliques:
                if len(t)>=k:
                    check(all(keep & (1<<i) and not graph['colors_below'](keep & adj[i],adj,k-1)
                              for i in t))
            count += 1
print(count,'clique threshold checks on 180 small graphs agree with direct enumeration.')
