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

dims = dict(n=75,N=148,Delta=2)
checks['check_dimensions'](dims,75,148)
for field in dims:
    reject(checks['check_dimensions'],dict(dims,**{field:dims[field]+1}),75,148)
summary = dict(omega_lb=405,chi_ub=405,exact=True)
checks['check_graph_summary'](summary,405,405)
for field in summary:
    reject(checks['check_graph_summary'],dict(summary,**{field:False}),405,405)
reject(checks['check_graph_summary'],dict(summary,omega_lb=404),405,405)
print('Rejected inconsistent board dimensions, clique values and graph status.')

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

# Distinct dictionary keys -1 and 128 alias the same list slot.
import json
root = Path(__file__).resolve().parents[1]
def cert(name):
    return json.loads((root/'certificates'/name).read_text())

entry = cert('gr_clique_bounds_C148.json')['series']['9']
cs = entry['colors']
graph['check_colors'](cs,len(cs),129)
# Permute two colors onto -1 and 128 without changing the dictionary partition.
bad = [{124:-1,86:128,128:86}.get(c,c) for c in cs]
check(len(set(bad))==len(set(cs))==129)
reject(graph['check_colors'],bad,len(cs),129)
reject(graph['check_colors'],[False,1],2,2)
reject(graph['check_colors'],[0,1.0],2,2)
indices = cert('local_examples.json')['Q_deletions_one_based']
tex = (root/'lp_near_extremal_en.tex').read_text()
compare = runpy.run_path(str(root/'code/local_checks.py'))['check_deletions']
compare(tex,indices)
reject(compare,tex.replace('4,12,20,21,22,28,','5,12,20,21,22,28,'),indices)
record = cert('inclusion_minimal_prop_cores_10boards.json')['boards']['C148']
checks['check_prefix'](record,88)
reject(checks['check_prefix'],dict(record,c_pref=89),88)
print('Rejected aliased and non-integer colors, a printed index mutation and a plot prefix mutation.')

# All compatible subsets must be found once, even with missing faces.
join = runpy.run_path(str(root/'code/compatibility.py'))['extend']
for t in range(2,8):
    for density in (0.25,0.5,0.95,1):
        faces = {f for f in combinations(range(10),t) if rng.random()<density}
        expected = [a for a in combinations(range(10),t+1) if set(combinations(a,t))<=faces]
        check(sorted(join(faces))==expected)
print('24 subset joins agree with direct enumeration.')

# The only overloaded line here is a descending nonaxial line. The total
# mass, box constraints and every row and column capacity remain exact.
full = runpy.run_path(str(root/'code/full_lines.py'))
witness = {(0,2):1,(1,1):1,(2,0):1,(0,1):1,(1,0):1,(2,2):1}
reject(full['check_lines'],witness,1,3)
full['check_lines']({p:1 for p in [(0,0),(0,1),(1,0),(1,2),(2,1),(2,2)]},1,3)
print('All-line check distinguishes equal axial totals with and without a diagonal violation.')
