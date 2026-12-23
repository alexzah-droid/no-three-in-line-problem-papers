"""Check all optimal 7- and 8-insertion sets and enumerate their minimum covers."""
from collections import Counter
from itertools import combinations
import argparse
import json
from pathlib import Path


def check(ok, label):
    if not ok:
        raise ValueError(label)


def turn(p):
    return 74-p[1], p[0]


def col(a,b,c):
    return (a[0]-c[0])*(b[1]-c[1]) == (b[0]-c[0])*(a[1]-c[1])


def covers(edges, limit):
    # Disjoint cases: include v, or omit v and take all its neighbours.
    if limit<0:
        return
    if not edges:
        yield set()
        return
    deg = Counter(p for e in edges for p in e)
    v = max(deg, key=deg.get)
    nb = {p for e in edges if v in e for p in e if p!=v}
    for chosen in ({v},nb):
        rest = [e for e in edges if chosen.isdisjoint(e)]
        for sub in covers(rest,limit-len(chosen)):
            yield chosen | sub


def orbit(*reps):
    result = set()
    for p in reps:
        for _ in range(4):
            result.add(p)
            p = turn(p)
    return result


def analyse(old, a, r):
    check(len(a)==r-4 and old.isdisjoint(a), 'new set')
    check(all(0<=x<75 and 0<=y<75 for x,y in a), 'out of bounds')
    check(not any(col(*t) for t in combinations(a,3)), 'collinear')
    forced = {p for x,y in combinations(a,2) for p in old if col(x,y,p)}
    edges = [e for e in combinations(sorted(old-forced),2) if any(col(*e,q) for q in a)]
    # An uncovered old pair or a missed forced point would leave a triple.
    solutions = [sorted(forced|c) for c in covers(edges,r-len(forced))]
    check(solutions and all(len(c)==r for c in solutions), 'wrong minimum')
    check(len(solutions)==len(set(map(tuple,solutions))), 'duplicate deletion')
    adj = {p:set() for e in edges for p in e}
    for x,y in edges:
        adj[x].add(y)
        adj[y].add(x)
    triangles = sorted({tuple(sorted((p,q,s))) for p,q in edges for s in adj[p]&adj[q]})
    row = dict(A=sorted(a), forced=sorted(forced), multiplicity=len(solutions),
               R=min(solutions), triangles=triangles)
    if {turn(p) for p in a}==a:
        hubs = {p for p in adj if len(adj[p])==2}
        check(a==orbit((8,62),(14,21)), 'insertion orbits')
        check(hubs==orbit((8,51),(12,14),(21,33)), 'deletion orbits')
        check(not forced and len(hubs)==12 and len(adj)==36 and len(edges)==24,'paths')
        check(all(len(adj[q])==1 for p in hubs for q in adj[p]),'not disjoint paths')
        check(solutions==[sorted(hubs)] and {turn(p) for p in hubs}==hubs,'unique optimum')
        row['paths'] = [[min(adj[p]),p,max(adj[p])] for p in sorted(hubs)]
    return row


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate', type=Path)
    args = parser.parse_args()
    data = json.loads(Path('local.json').read_text())
    old = set(tuple(map(int,line.split())) for line in Path('T148.txt').read_text().splitlines())
    check(len(old)==148 and not any(col(*t) for t in combinations(old,3)), 'old set')
    result = {}
    for r,key,n in [(11,'sevens',24),(12,'eights',5)]:
        rows = data[str(r)][key]
        all_a = {tuple(tuple(p) for p in row['A']) for row in rows}
        check(len(rows)==len(all_a)==n, 'family size')
        check({tuple(sorted(map(turn,a))) for a in all_a}==all_a, 'rotation')
        values = [analyse(old,set(a),r) for a in sorted(all_a)]
        result[key] = values
        print(key, 'multiplicity', Counter(v['multiplicity'] for v in values),
              'exchanges',sum(v['multiplicity'] for v in values),
              'triangle sets',sum(bool(v['triangles']) for v in values))
    check(sum('paths' in v for v in result['eights'])==1,'symmetric eight')
    if args.generate:
        with args.generate.open('x') as out:
            json.dump(result,out,separators=(',',':'))
            out.write('\n')
    else:
        check(json.loads(json.dumps(result))==json.loads(Path('structure.json').read_text()),'certificate')
