"""Cross-check all 72 decisions on the full four-by-four example by brute force."""
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

S = {(0,0),(0,2),(1,2),(1,3),(2,0),(2,1),(3,1),(3,3)}
outside = set(product(range(4),repeat=2))-S

def valid(P):
    return all((a-x)*(d-y)!=(b-y)*(c-x)
               for (x,y),(a,b),(c,d) in combinations(P,3))

with tempfile.TemporaryDirectory() as work:
    src = Path(work,'input.txt')
    dst = Path(work,'output.json')
    src.write_text(''.join(f'{x} {y}\n' for x,y in sorted(S)))
    for k in range(1,9):
        optimum = min((r for r in range(9) for A in combinations(outside,k)
                       for R in combinations(S,r) if valid((S-set(R))|set(A))),default=9)
        for r in range(9):
            subprocess.run([sys.argv[1],str(src),str(r),str(k),'1',str(dst),'4'],
                           check=True,stdout=subprocess.DEVNULL)
            data = json.loads(dst.read_text())
            dst.unlink()
            if data['result']!=('SAT' if r>=optimum else 'UNSAT'):
                raise ValueError((k,r,optimum,data))
            if r>=optimum:
                sol, = data['solutions']
                A,R = (set(map(tuple,sol[key])) for key in ('A','R'))
                if not (len(A)==k and A<=outside and R<=S and len(R)<=r and valid((S-R)|A)):
                    raise ValueError(sol)
print('G4: 72/72 decisions agree with direct enumeration. SAT witnesses checked.')

# With r=1 only pairs on the occupied row are incompatible. The three
# vertices of degree 20 start the queue, then the other 20 cross below 22.
# Further decrements must not enqueue any of them again.
with tempfile.TemporaryDirectory() as work:
    src = Path(work,'input.txt')
    dst = Path(work,'output.json')
    src.write_text('0 0\n1 0')
    proc = subprocess.run([sys.argv[1],str(src),'1','23','1',str(dst),'5'],
                          check=True,text=True,capture_output=True)
    data = json.loads(dst.read_text())
    if (data['result'],data['reason'],data['Pr_size'],data['compat_edges'],data['core_size']) != (
            'UNSAT','core_empty',23,250,0) or 'peeled 23 vertices, 23 queue entries)' not in proc.stdout:
        raise ValueError((data,proc.stdout))
print('G5: each of the 23 peeled vertices was queued exactly once.')

# Independent check on C148. For a fixed insertion set, every triple
# with one new point requires a deletion from a pair, and every triple
# with two new points requires a particular deletion. Branch on the first
# uncovered requirement, using Python sets of coordinates, not bit masks.
from math import gcd
from random import Random

def direction(p,q):
    a,b = p[0]-q[0],p[1]-q[1]
    d = gcd(a,b)
    if a<0 or (a==0 and b<0):
        d = -d
    return a//d,b//d

def hit(edges,r):
    if not edges:
        return True
    if r<=0:
        return False
    return any(hit([e for e in edges if v not in e],r-1) for v in edges[0])

base = Path(__file__).resolve().parents[1]
old = [tuple(map(int,row.split())) for row in (base/'data/C148.txt').read_text().splitlines()]
pairs = {}
rays = {}
for p in product(range(75),repeat=2):
    if p in old:
        continue
    groups = {}
    for q in old:
        groups.setdefault(direction(p,q),[]).append(q)
    edges = [g for g in groups.values() if len(g)==2]
    if len(edges)<=4:
        pairs[p],rays[p] = edges,groups

def fits(points):
    if not valid(points):
        return False
    forced = {z for p,q in combinations(points,2) for z in rays[p].get(direction(p,q),())}
    edges = [e for p in points for e in pairs[p] if forced.isdisjoint(e)]
    return len(forced)<=4 and hit(edges,4-len(forced))

compatible = {p:set() for p in pairs}
for p,q in combinations(pairs,2):
    if fits((p,q)):
        compatible[p].add(q)
        compatible[q].add(p)
triple = any(fits((p,q,t)) for p in pairs for q in compatible[p] if p<q
             for t in compatible[p]&compatible[q] if q<t)
if len(pairs)!=123 or not any(compatible.values()) or triple:
    raise ValueError('unexpected independent C148 result')
rng = Random(23)
with tempfile.TemporaryDirectory() as work:
    src = Path(work,'input.txt')
    dst = Path(work,'output.json')
    for _ in range(5):
        rng.shuffle(old)
        src.write_text(''.join(f'{x} {y}\n' for x,y in old))
        for k,expected in [(2,'SAT'),(3,'UNSAT')]:
            subprocess.run([sys.argv[1],str(src),'4',str(k),'1',str(dst),'75'],
                           check=True,stdout=subprocess.DEVNULL)
            data = json.loads(dst.read_text())
            dst.unlink()
            if data['result']!=expected:
                raise ValueError(data)
            if k==2:
                sol, = data['solutions']
                A,R = (set(map(tuple,sol[key])) for key in ('A','R'))
                if not (len(A)==2 and A<=pairs.keys() and R<=set(old)
                        and len(R)<=4 and valid((set(old)-R)|A)):
                    raise ValueError(sol)
    print('C148: 10/10 decisions agree with the independent pair and triple test.')
    for tail in ('2147483648','9999999999999','-','3','3.5','ab','1+2','1 999999999999'):
        src.write_text('0 0\n1 1\n'+tail)
        if subprocess.run([sys.argv[1],str(src),'0','1','1',str(dst),'3'],
                          capture_output=True).returncode!=2 or dst.exists():
            raise ValueError(tail)
    src.write_text('0 0\n1 1')
    for arg in ('2.5','1x','-','2147483648','999999999999'):
        if subprocess.run([sys.argv[1],str(src),arg,'1','1',str(dst),'3'],
                          capture_output=True).returncode!=2 or dst.exists():
            raise ValueError(arg)
    print('Rejected eight malformed coordinate files and five invalid arguments.')

    # These three larger exclusion decisions are regression cases, not
    # comparisons against a second search. Use the last shuffled order.
    unusual = Path(work,'a"b\\c.txt')
    unusual.write_text(''.join(f'{x} {y}\n' for x,y in old))
    for r,k in [(0,1),(6,4),(7,5),(8,6)]:
        subprocess.run([sys.argv[1],str(unusual),str(r),str(k),'1',str(dst),'75'],
                       check=True,stdout=subprocess.DEVNULL)
        data = json.loads(dst.read_text())
        dst.unlink()
        if (data['r'],data['target_k'],data['result'],data['solutions'])!=(r,k,'UNSAT',[]):
            raise ValueError(data)
        if not r and (data['reason']!='P_r_too_small' or 'coords_file' in data):
            raise ValueError(data)
    print('C148: JSON round trip with quote and backslash, exclusions (6,4), (7,5), (8,6).')
