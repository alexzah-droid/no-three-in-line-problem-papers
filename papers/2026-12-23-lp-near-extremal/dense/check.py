"""Direct integer determinant check, independent of all search pruning.
Check both bounds by finding a feasible set of size k and ruling out k+1.
"""
import json
from ast import literal_eval
from itertools import combinations as choose
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def col(p, q, r):
    return (p[0]-r[0])*(q[1]-r[1]) == (p[1]-r[1])*(q[0]-r[0])


def verify(n, old, new, costs):
    old, new = list(map(tuple, old)), list(map(tuple, new))
    require(len(old) in (2*n, 2*n-2) and len(new) == 7, 'cardinality')
    require(len(set(old+new)) == len(old)+7, 'repetition')
    require(all(len(p) == 2 and all(type(t) == int and 0 <= t < n for t in p)
                for p in old+new), 'coordinates')
    for points in (old, new):
        require(not any(col(*t) for t in choose(points, 3)), 'collinear input')
    require(len(costs) == 8 and max(costs[:7]) <= 11, 'faces')
    for omit, cost in enumerate(costs):
        face = new[:omit]+new[omit+1:]
        valid = [p for p in old if not any(col(p, *t) for t in choose(face, 2))]

        def possible(k):
            return any(not any(col(p, q, a) for p, q in choose(keep, 2) for a in face)
                       for keep in choose(valid, k))

        k = len(old)-cost
        require(possible(k) and not possible(k+1), (n, omit, cost))
    if n == 8 and len(old) == 16:
        for y in (0, 5):
            require(all(sum(p[1] == y for p in pts) == 2 for pts in (old, new)), 'rows')
        saved = [[4,7,10,13,14], [1,3,6,11,14], [2,4,7,12,15], [5,9,11,12,14],
                 [1,7,9,11,14], [0,2,5,11,15], [0,3,7,14,15], [7,14]]
        for i, ids in enumerate(saved):
            pts = new[:i]+new[i+1:]+[old[j] for j in ids]
            require(not any(col(*t) for t in choose(pts, 3)), 'saved points')
    print(n, len(old), *costs)


def main():
    lines = (HERE/'full_small.txt').read_text().splitlines()
    seen = set()
    for i, line in enumerate(lines):
        if line.startswith('found '):
            n = int(line.split()[1].split('=')[1])
            s, a = map(json.loads, lines[i+1:i+3])
            c = list(map(int, lines[i+3].split()))
            require(len(s) == 2*n and c[-1] == (13 if n == 7 else 14), 'full witness')
            verify(n, s, a, c)
            seen.add(n)
            if n in (8, 9):
                verify(n+1, s, a, c)
    require({7,8,9,10} == seen, 'missing witness')
    _, a, s = (HERE/'near8.txt').read_text().splitlines()
    verify(8, literal_eval(s), literal_eval(a), [11]*7+[14])


if __name__ == '__main__':
    main()
