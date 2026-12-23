"""Direct checks of the seven-point examples in Section 5. No solver required."""
from collections import Counter
from itertools import combinations as choose
from pathlib import Path
import json
import runpy

ROOT = Path(__file__).resolve().parents[1]
tools = runpy.run_path(str(ROOT / 'code/local_checks.py'))
line = tools['col']
check = tools['require']


def gp(points):
    return not any(line(*triple) for triple in choose(points, 3))


def small():
    S = [(0,0),(0,2),(1,1),(1,2),(2,5),(2,6),(3,1),(3,4),(4,0),
         (4,6),(5,3),(5,4),(6,3),(6,5)]
    A = [(0,1),(0,3),(1,4),(4,1),(4,2),(6,2),(6,4)]
    check(len(set(S + A)) == 21 and gp(S) and gp(A))
    check(all(0 <= x < 7 and 0 <= y < 7 for x,y in S+A))
    for i in range(7):
        B = A[:i]+A[i+1:]
        check(any(gp(B+list(t)) for t in choose(S,3)))
        check(not any(gp(B+list(t)) for t in choose(S,4)))
    check([p for p in S if gp(A+[p])] == [(2,6)])
    print('G7: 14 old points, each six costs 11, all seven cost 13.')


def sparse():
    A = [(50,64),(34,40),(64,34),(62,30),(26,40),(52,12),(42,32)]
    pairs = [(i,j) for i,j in choose(range(7),2)
             if j-i not in (1,6) and (i,j) != (0,2)]
    S = [tuple((a+b)//2 for a,b in zip(A[i],A[j])) for i,j in pairs]
    S.extend([(40,64),(60,64),(59,57),(69,11)])
    check(len(set(S + A)) == 24 and gp(S) and gp(A))
    check(all(0 <= x < 75 and 0 <= y < 75 for x,y in S+A))
    triples = [q for q in choose(S+A, 3) if line(*q)]
    # Each conflict requires one deletion. The old parts are disjoint.
    check(len(triples) == 15 and all(sum(p in q for q in triples) == 4 for p in A))
    check(all(sum(p in q for q in triples) == 1 for p in S))
    print('G75: 17 old points, each six costs 11, all seven cost 15.')


def matching(edges, size):
    """Try disjoint edges, including or excluding the first edge at each step."""
    if not size:
        return True
    if len(edges) < size or len({p for e in edges for p in e}) < 2*size:
        return False
    u, v = edges[0]
    rest = [e for e in edges if u not in e and v not in e]
    return matching(rest, size-1) or matching(edges[1:], size)


def asymmetric():
    board = {tuple(map(int, row.split())) for row in (ROOT/'data/C148.txt').read_text().splitlines()}
    check(len(board) == 148 and gp(board))
    graph = tools['graphs'](board)

    def cost(a):
        forced, edges = graph(a)
        return len(forced) + tools['cover'](edges)

    sets = json.loads((ROOT/'certificates/compatibility.json').read_text())['6']['largest']
    family = {tuple(sorted(map(tuple,a))) for a in sets}
    check(len(family) == len(sets) == 228)
    for a in family:
        check(len(set(a)) == len(a) == 7 and gp(a) and board.isdisjoint(a))
        check(all(0 <= x < 75 and 0 <= y < 75 for x,y in a))
        check(all(cost(b) <= 11 for b in choose(a,6)))
    A = ((0,3),(5,71),(9,11),(10,65),(12,45),(19,73),(37,71))
    check(A in family and cost(A) == 12 and all(cost(b) == 11 for b in choose(A,6)))
    check(Counter(map(cost, family)) == {11:169,12:59})
    unforced = [graph(a)[1] for a in family if cost(a) == 12 and not graph(a)[0]]
    check(len(unforced) == 39 and all(matching(e, 12) for e in unforced))
    print('C148: 39 of 59 false positives satisfy the matching condition.')
    print('C148: 169 at cost 11 and 59 at cost 12. The listed example has seven costs 11.')


if __name__ == '__main__':
    small()
    sparse()
    asymmetric()
