"""Check the finite intersections behind the overlap corollary.

Optional argument: data/records.json from a cited snapshot of ThomasPrellberg/ntil.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import runpy
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
core = runpy.run_path(str(root/'code/verify_all.py'))
check = core['check']
boards = core['load_all_boards']()

boards['T148']=core['load_rle'](root/'thomas/T148.rle')

def orbit(key):
    n,pts = boards[key]
    return {frozenset((n-1-x if h else x,n-1-y if v else y)
                      for a,b in pts for x,y in [(b,a) if t else (a,b)])
            for h,v,t in product([False,True],repeat=3)}

images = set.union(*(orbit(key) for key in ('C148','F74_0','F74_1','T148')))
overlaps = Counter(len(u&v) for u,v in combinations(images,2))
check(len(orbit('T148'))==2 and len(images)==26 and sum(overlaps.values())==325 and max(overlaps)==9)
print('26 distinct seeds. Pair counts for overlaps 0 through 9:',
      [overlaps[i] for i in range(10)])
for key,other,bound in [('D90','P90',162),('D92','P92',169)]:
    points = set(boards[key][1])
    target = max(orbit(other),key=lambda T:len(T&points))
    check(len(target)>len(points) and len(points-target)==bound)
    core['verify_t0'](boards[key][0],sorted(target))
    print(key, 'overlap',len(points&target),'radius at most',bound)

n95, source = core['load_rle'](root/'phase7/source95.rle')
check(n95==95 and len(source)==182)
core['verify_t0'](95,source)
for n,transformed,count,bound in [
        (90,((y-1,x) for x,y in boards['P90'][1]),170,158),
        (92,((x-2,y-3) for x,y in source),173,164)]:
    target = {(x,y) for x,y in transformed if 0<=x<n and 0<=y<n}
    old = set(boards['D'+str(n)][1])
    check(len(target)==count>len(old) and len(old-target)==bound)
    core['verify_t0'](n,sorted(target))
    print('D'+str(n), 'cropped size',count,'overlap',len(old&target),'radius at most',bound)

if len(sys.argv)>1:
    records = {row['n']:row for row in json.loads(Path(sys.argv[1]).read_bytes())}
    check(75 not in records)
    check(records[95]['rle']==(root/'phase7/source95.rle').read_text())
    check(all(records[n]['k']==2*n for n in range(2,75)))
    check({n for n in records if n>=75 and records[n]['k']==2*n}=={76,78,80})
    pairs = {74:'F74_0',89:'P90',90:'D90',91:'P92',92:'D92',94:'D94',96:'D96',98:'D98'}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/'input.rle'
        for n,key in pairs.items():
            path.write_text(records[n]['rle'])
            side,pts = core['load_rle'](path)
            if n==74:
                pts = sorted((y,x) for x,y in pts)
            check(side==n and pts==boards[key][1],key)
    check(records[80]['rle']==(root/'phase7/green80.rle').read_text())
    print('Catalogue matches all eight source boards plus the orbit and crop sources.')
