"""Reconstruct local witnesses, check geometry, and count higher-order tests."""
import argparse
import hashlib
import json
import runpy
from collections import Counter, defaultdict
from itertools import combinations, product
from math import gcd
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(items):
    return hashlib.sha256(json.dumps(items, separators=(',', ':')).encode()).hexdigest()


def rot(i):
    return 75*(74-i%75) + i//75


def orbit(a):
    for _ in range(4):
        yield tuple(sorted(a))
        a = [rot(x) for x in a]


def direction(p, q):
    x, y = q[0]-p[0], q[1]-p[1]
    d = gcd(x, y)
    if x < 0 or (x == 0 and y < 0):
        d = -d
    return x//d, y//d


def general(pts):
    for i, p in enumerate(pts):
        others = pts[i+1:]
        if len(set(direction(p, q) for q in others)) != len(others):
            return False
    return True


def geometry(paper):
    global old, lines, count, graph, cover, kind, extend
    decoder = runpy.run_path(str(paper/'code/verify_rle.py'))['load_rle']
    n, points = decoder('T148.rle')
    check(n == 75 and points == sorted(set(points)) and len(points) == 148, 'RLE')
    check(''.join(f'{x} {y}\n' for x, y in points) == Path('T148.txt').read_text(), 'coordinates')
    check(sha(points) == '09ecc04d526c9fb3c6d6d0cf48f15de28dccdff6a54d08f9031c8cee965827b5', 'digest')
    old = set(points)
    local = runpy.run_path(str(paper/'code/local_checks.py'))
    compat = runpy.run_path(str(paper/'code/compatibility.py'))
    graph, cover = local['graphs'](old), local['cover']
    kind, extend = compat['kind'], compat['extend']
    check(not any(local['col'](*t) for t in combinations(points, 3)), 'collinear triple')
    check({(74-y, x) for x, y in points} == old, 'rotation')
    check(len(old & {(74-x, y) for x, y in points}) == 4, 'reflection')
    overlap = {}
    for path in sorted((paper/'data').glob('*_n75_k148.rle')):
        _, ref = decoder(str(path))
        overlap[path.stem.split('_n')[0]] = [len(old & set(ref)), len(old & {(74-x,y) for x,y in ref})]
    check(len(overlap) == 3, 'comparison boards')
    lines = {}
    count = {}
    for p in sorted(set(product(range(75), repeat=2)) - old):
        directions = defaultdict(list)
        for q in points:
            directions[direction(p, q)].append(q)
        pairs = [tuple(e) for e in directions.values() if len(e) == 2]
        count[p] = len(pairs)
        lines[p] = (directions, pairs)
    hist = Counter(count.values())
    return dict(sha256=sha(points), overlaps=overlap, blockers=dict(sorted(hist.items())),
                mean=sum(count.values())/len(count), singletons=[
                    [i for i in range(75) if sum(p[a]==i for p in points)==1] for a in range(2)])


def cost(a):
    f, e = graph(tuple(a))
    return len(f)+cover(e), kind(e)


def validate(a, r):
    check(len(set(a))==len(a) and all(p in count for p in a), 'insertions')
    check(len(set(r))==len(r) and set(r)<=old, 'deletions')
    check(general(sorted((old-set(r)) | set(a))), 'invalid exchange')
    check(cost(a)[0]==len(r), 'nonminimal witness')


def decode(ids):
    return [divmod(v, 75) for v in ids]


def parse(path, budget, cutoff):
    best, reps, family = {}, {}, defaultdict(set)
    with path.open() as stream:
        first = next(stream).split()
        check(first == ['support',str(sum(b<=budget for b in count.values()))], 'support')
        for line in stream:
            tag, *nums = line.split()
            nums = list(map(int,nums))
            if tag == 'best':
                k, d, *ids = nums
                a, r = decode(ids[:k]), decode(ids[k:])
                check(len(r)==d<=budget and len(a)==k, 'witness size')
                best[k] = dict(d=d, A=sorted(a), R=sorted(r))
            elif tag == 'set':
                check(len(nums)>=cutoff, 'unexpected set')
                family[len(nums)].update(orbit(nums))
            elif tag == 'level':
                k,d,total = nums
                check(best[k]['d']==d and total>0 and k not in reps, 'level')
                reps[k]=total
            elif tag == 'done':
                check(not nums and stream.read()=='', 'trailing data')
                break
            else:
                raise ValueError('unknown record')
        else:
            raise ValueError('unfinished search')
    check(list(reps)==list(range(1,1+len(best))) and set(reps)==set(best), 'levels')
    check(set(family)==set(range(cutoff,1+len(best))), 'families')
    for s in best.values():
        validate(s['A'],s['R'])
    return dict(best=best, visits=reps),family


def joins(families):
    result = {}
    for k,family in sorted(families.items()):
        h = hashlib.sha256()
        for a in sorted(family):
            h.update((' '.join(map(str,a))+'\n').encode())
        counts = [len(family)]
        while family:
            last = family
            family = set(extend(family))
            counts.append(len(family))
        largest = sorted(last)
        examples = [decode(a) for a in largest]
        row = dict(counts=counts, sha256=h.hexdigest(), example=examples[0],
                   example_cost=cost(examples[0])[0])
        if k==6:
            check(last==families[7], 'six-test differs from feasible sevens')
        if len(last)<2000:
            row['costs'] = dict(sorted(Counter(cost(a)[0] for a in examples).items()))
        result[k]=row
        print(k,counts,row.get('costs'),flush=True)
    return result


def census(work):
    a,f = parse(work/'11.txt',11,5)
    print('costs', [v['d'] for k,v in sorted(a['best'].items())],flush=True)
    a['tests'] = joins(f)
    a['sevens'] = []
    for ids in sorted(f[7]):
        points = decode(ids)
        d,t = cost(points)
        check(general(points) and d==a['best'][7]['d'], 'seven set')
        a['sevens'].append(dict(A=points, kind=t))
    print('seven sets', Counter(v['kind'] for v in a['sevens']),flush=True)
    return a


def color():
    # A lower bound for pair cost. Delete forced points and greedily
    # cover a matching of remaining disjoint edges from first p then q.
    masks = {p: [sum(1 << (x*75+y) for x,y in e) for e in l[1]] for p,l in lines.items()}
    def conflict(p,q):
        if count[p]+count[q]<11:
            return False
        forced = lines[p][0].get(direction(p,q), ())
        if len(forced)!=1 and count[p]+count[q]==11:
            return False
        used = sum(1 << (x*75+y) for x,y in forced)
        need = 12-len(forced)
        for group in (masks[p],masks[q]):
            for edge in group:
                if not used & edge:
                    used |= edge
                    need -= 1
                    if not need:
                        return True
        return False

    palette = [[p] for p in count if count[p]<=5]
    sixth = {p: [i for i,g in enumerate(palette) if conflict(p,g[0])]
             for p in count if count[p]==6}
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    classes = defaultdict(dict)
    for p,opts in sixth.items():
        for i in opts:
            classes[i][p] = model.new_bool_var('')
        model.add_exactly_one(classes[i][p] for i in opts)
    for group in classes.values():
        for p,q in combinations(group,2):
            if not conflict(p,q):
                model.add_at_most_one(group[p],group[q])
    s = cp_model.CpSolver()
    s.parameters.num_search_workers=1
    s.parameters.random_seed=1
    status=s.solve(model)
    check(status in (cp_model.FEASIBLE,cp_model.OPTIMAL),s.status_name(status))
    for i,group in classes.items():
        palette[i].extend(p for p,z in group.items() if s.value(z))
    for p in sorted((p for p in count if 7<=count[p]<=11),key=lambda p:(count[p],p)):
        for group in sorted(palette,key=len):
            if all(conflict(p,q) for q in group):
                group.append(p)
                break
        else:
            raise ValueError("could not extend coloring")
    print("colors",len(palette),flush=True)
    return palette


def verify_palette(palette):
    groups = [[tuple(p) for p in row] for row in palette]
    flat = [p for row in groups for p in row]
    check(set(flat)=={p for p in count if count[p]<=11} and len(flat)==len(set(flat)), 'color domain')
    clique = [p for p in count if count[p]<=5]
    check(len(clique)==len(groups)==444, 'color/clique bounds')
    # For each pair, remove forced points first. Components of two
    # matchings are paths or even cycles and need ceil(e/2) deletions.
    def pair(p,q):
        forced = set(lines[p][0].get(direction(p,q), ()))
        edges = defaultdict(list)
        for a,b in lines[p][1]+lines[q][1]:
            if a not in forced and b not in forced:
                edges[a].append(b)
                edges[b].append(a)
        seen = set()
        total = len(forced)
        for a in edges:
            if a in seen:
                continue
            stack = [a]
            seen.add(a)
            degrees = 0
            while stack:
                v = stack.pop()
                degrees += len(edges[v])
                for b in edges[v]:
                    if b not in seen:
                        seen.add(b)
                        stack.append(b)
            total += (degrees//2+1)//2
        return total
    check(all(pair(p,q)<=11 for p,q in combinations(clique,2)), 'clique')
    check(all(pair(p,q)>11 for row in groups for p,q in combinations(row,2)), 'coloring')
    print('verified clique and colors',len(groups),flush=True)


def example(points, t):
    check(general(points) and set(points)<=set(count), 'example points')
    hist = Counter(cost(a)[0] for a in combinations(points,t))
    check(max(hist)<=11, 'test')
    return dict(A=points, hist=dict(sorted(hist.items())), joint=cost(points)[0])


def lower_orders(work):
    triple = []
    for p,b in count.items():
        if b==3 and general(triple+[p]) and all(cost([p,q,r])[0]<=11 for q,r in combinations(triple,2)):
            triple.append(p)
        if len(triple)==13:
            break
    check(len(triple)==13,'triple example')
    rows = (work/'quad-check.txt').read_text().splitlines()
    check(len(rows)==11 and rows[-1].startswith('example '),'quadruple records')
    counts = dict(tuple(map(int,s.split())) for s in rows[:-1])
    points = decode(map(int,rows[-1].split()[1:]))
    check(set(counts)==set(range(4,14)) and all((v>0 if k<=len(points) else v==0)
                                                for k,v in counts.items()), 'quadruple counts')
    return {3:example(triple,3),4:dict(counts=counts,**example(points,4))}


def costs_and_counts(work):
    a = census(work)
    a['tests'].update(lower_orders(work))
    b, family = parse(work/'12.txt',12,8)
    check([a['best'][k]['d'] for k in range(1,8)]==[3,4,6,7,9,10,11], 'curve at 11')
    check([b['best'][k]['d'] for k in range(1,9)]==[3,4,6,7,9,10,11,12], 'curve at 12')
    check(len(a['best'])==7 and len(b['best'])==8, 'augmentation bounds')
    b['eights'] = []
    for ids in sorted(family[8]):
        pts = decode(ids)
        d,t = cost(pts)
        check(general(pts) and d==12, 'eight set')
        b['eights'].append(dict(A=pts,kind=t,rotations=len(set(orbit(ids)))))
    check(len(a['sevens'])==24 and len(b['eights'])==5,'family sizes')
    return {11:a,12:b}


def cross_check(work, data):
    for k,name in [(7,'sevens'),(8,'eights')]:
        record = json.loads((work/f'cross{k}.json').read_text())
        check(record['r']==k+4 and record['target_k']==k and record['result']=='SAT'
              and 0<len(record['solutions'])<1000, 'cross-check search')
        expected = {tuple(tuple(p) for p in row['A']) for row in data[str(k+4)][name]}
        found = set()
        for row in record['solutions']:
            a = [tuple(p) for p in row['A']]
            r = [tuple(p) for p in row['R']]
            validate(a,r)
            check(len(a)==k and len(r)==k+4,'size')
            found.update(tuple(decode(s)) for s in orbit([75*x+y for x,y in a]))
        check(found==expected, 'rotated family')
        print('matched graph search', k, len(found))


def points(values):
    check(all(len(p)==2 and all(type(v) is int for v in p) for p in values), 'coordinates')
    result = list(map(tuple, values))
    check(len(set(result))==len(result), 'repeated cell')
    return result


def witnesses(base):
    """Check individual examples without inferring exhaustiveness from stored counts."""
    data = json.loads(Path('local.json').read_text())
    check(data['geometry']==json.loads(json.dumps(base)), 'geometry')
    check(count[37,37]==74 and len(old)==148, 'central blockers')
    costs = [3,4,6,7,9,10,11,12]
    for budget,key,total in [(11,'sevens',24),(12,'eights',5)]:
        row = data[str(budget)]
        size = budget-4
        check(set(row['best'])==set(map(str,range(1,size+1))), 'curve domain')
        for k in range(1,size+1):
            w = row['best'][str(k)]
            a, r = points(w['A']), points(w['R'])
            check(len(a)==k and len(r)==w['d']==costs[k-1], 'curve example')
            validate(a,r)
        family = set()
        for w in row[key]:
            a = points(w['A'])
            check(len(a)==size and set(a)<=count.keys() and general(a), 'listed set')
            check(cost(a)==(budget,w['kind']), 'reduced graph')
            ids = tuple(sorted(x*75+y for x,y in a))
            if size==8:
                check(len(set(orbit(ids)))==w['rotations'], 'orbit length')
            family.add(ids)
        check(len(family)==len(row[key])==total, 'family size')
        check(all(set(orbit(a))<=family for a in family), 'rotation closure')
        if size==7:
            # Join from the listed sevens only. Establishing that they exhaust
            # the feasible sevens requires the census or the graph search.
            test = joins({7:family})[7]
            check(json.loads(json.dumps(test))==row['tests']['7'], 'seven-set join')
    for t, size, joint in [(3,13,34),(4,10,20),(5,7,12),(6,7,11),(7,7,11)]:
        record = data['11']['tests'][str(t)]
        a = points(record['A' if t<=4 else 'example'])
        checked = example(a,t)
        check(len(a)==size and checked['joint']==joint, 'test example')
        if t<=4:
            check(record['hist']==json.loads(json.dumps(checked['hist'])) and
                  record['joint']==joint, 'subset costs')
        else:
            check(record['example_cost']==joint, 'example cost')
    print('T148: geometry, insertion witnesses, 29 reduced graphs and subset examples verified')


def write_new(path, data):
    with path.open('x') as out:
        json.dump(data,out,separators=(',',':'))
        out.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paper', type=Path, nargs='?', default=Path('..'))
    parser.add_argument('work', type=Path, nargs='?')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--generate',action='store_true')
    mode.add_argument('--cross',action='store_true')
    mode.add_argument('--witnesses',action='store_true')
    args = parser.parse_args()
    if not args.witnesses and not args.work:
        parser.error('specify paper and work for replay, or use --witnesses')
    base = geometry(args.paper)
    print(base,flush=True)
    colors = Path('colors.json')
    result = Path('local.json')
    if args.generate:
        palette = color()
        verify_palette(palette)
        write_new(args.work/colors,palette)
    else:
        verify_palette(json.loads(colors.read_text()))
    if args.witnesses:
        witnesses(base)
        raise SystemExit(0)
    data = dict(geometry=base)
    data.update(costs_and_counts(args.work))
    if args.generate:
        write_new(args.work/result,data)
    else:
        saved = json.loads(result.read_text())
        check(json.loads(json.dumps(data))==saved,'local result')
        if args.cross:
            cross_check(args.work,saved)
    print('OK')
