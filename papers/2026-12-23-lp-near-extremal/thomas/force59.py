"""Verify the 58- or 59-point strong forcing bound for T148, at target size 148."""
import argparse
import hashlib
import json
import runpy
from collections import Counter, defaultdict
from itertools import combinations, product
from math import gcd, isfinite
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(points):
    raw = json.dumps(sorted(points), separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def eligible(seed):
    # Test all cells against the integer equations of the seed secants.
    lines = [(b-d, c-a, a*d-b*c) for (a, b), (c, d) in combinations(sorted(seed), 2)]
    return {(x, y) for x, y in product(range(75), repeat=2)
            if (x, y) not in seed and all(u*x+v*y+w for u, v, w in lines)}


def direction(a, b):
    """Primitive unoriented direction through distinct grid points."""
    x, y = a[0]-b[0], a[1]-b[1]
    d = gcd(x, y)
    if x < 0 or (x == 0 and y < 0):
        d = -d
    return x//d, y//d


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask ^= bit


def count3(mask):
    """Return min(3, population) without a long binary string on Python 3.9."""
    if not mask:
        return 0
    rest = mask & (mask-1)
    if not rest:
        return 1
    return 3 if rest & (rest-1) else 2


def conflicts(points, seed):
    """For each p, forbid p itself and all points on secants p-q."""
    static, pairs = [], []
    for i, p in enumerate(points):
        lines = defaultdict(int)
        for j, q in enumerate(points):
            if i != j:
                lines[direction(p, q)] |= 1 << j
        take = 1 << i
        for q in seed:
            take |= lines.get(direction(p, q), 0)
        static.append(take)
        row = [0]*len(points)
        for mask in lines.values():
            if mask & (mask-1):  # A singleton contains only q, already selected.
                for j in indices(mask):
                    row[j] = mask
        pairs.append(row)
    return static, pairs


def alternative(board, seed, candidates):
    """Return one alternative as a point set or None, with the DFS call count."""
    points = sorted(candidates)
    goal = len(board)-len(seed)
    outside = sum(1 << i for i, p in enumerate(points) if p not in board)
    static, pairs = conflicts(points, seed)
    pop = getattr(int, "bit_count", lambda bits: bin(bits).count("1"))
    impacts = list(map(pop, static))
    axes = []
    for d in (0, 1):
        lanes = []
        for k in range(75):
            room = 2-sum(q[d] == k for q in seed)
            cells = sum(1 << i for i, p in enumerate(points) if p[d] == k)
            if cells:
                lanes.append((cells, min(room, pop(cells))))
        axes.append(lanes)
    columns, rows = axes
    if sum(cap for _, cap in columns) != goal:
        raise ValueError("This search requires tight initial column capacity.")
    slack = sum(cap for _, cap in rows)-goal
    # Lexicographic order packs each column into a short interval of bits.
    columns = [(m, cap, (m & -m).bit_length()-1) for m, cap in columns]
    calls = 0

    def search(order, selected, pool):
        nonlocal calls
        calls += 1
        while (selected | pool) & outside:
            if len(order) == goal:
                return seed | {points[i] for i in order} if selected & outside else None
            # Every column must reach its initial upper bound.
            forced = branch = 0
            best = len(points)+1
            for lane, cap, shift in columns:
                can = lane & pool
                need = cap-count3(lane & selected)
                if need == 0:
                    continue
                count = pop(can >> shift)
                if count < need:
                    return None
                if count == need:
                    forced |= can
                elif count < best:
                    best, branch = count, can
            # A row capacity loss in excess of the initial slack is fatal.
            loss = tight = 0
            remaining = selected | pool
            for lane, cap in rows:
                cells = lane & remaining
                count = count3(cells)
                if count <= cap:
                    loss += cap-count
                    tight |= cells
            if loss > slack:
                return None
            if loss == slack:
                forced |= tight & pool

            if not forced:
                # Branch on the highest-impact cell of a smallest open column.
                i = max(indices(branch), key=impacts.__getitem__)
                forced = 1 << i
                answer = search(order, selected, pool ^ forced)
                if answer is not None:
                    return answer
            # Include all required cells or the single branching cell.
            while forced:
                bit = forced & -forced
                if not pool & bit:
                    return None
                i = bit.bit_length()-1
                ban = static[i]
                for j in order:
                    ban |= pairs[i][j]
                pool &= ~ban
                selected |= bit
                order += (i,)
                forced ^= bit
        return None

    result = search((), 0, (1 << len(points))-1)
    return result, calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--size", type=int, choices=(58, 59), default=59,
                        help="number of fixed cells (default 59 for the original replay)")
    parser.add_argument("--cp-sat", action="store_true", help="also try OR-Tools")
    parser.add_argument("--cpsat-timeout", type=float, default=100.0)
    args = parser.parse_args()
    if not (isfinite(args.cpsat_timeout) and args.cpsat_timeout > 0):
        parser.error("expected a positive finite timeout")
    base = args.dir
    pts = [tuple(map(int, row.split())) for row in (base/"T148.txt").read_text().splitlines()]
    board = set(pts)
    check(len(pts) == len(board) == 148 and digest(pts) ==
          "09ecc04d526c9fb3c6d6d0cf48f15de28dccdff6a54d08f9031c8cee965827b5", "board")
    check(all((a-e)*(d-f) != (b-f)*(c-e)
              for (a, b), (c, d), (e, f) in combinations(pts, 3)), "old triple")
    raw = json.loads((base/"core.json").read_text())["best"]["points"]
    core = set(map(tuple, raw))
    removed = {(55, 46), (74, 43), (69, 50)}
    check(len(raw) == len(core) == 62 and removed <= core < board, "core")
    seed = core - removed
    check(len(seed) == 59 and digest(seed) ==
          "b2daf0464698a417da0346424a9acbce1a1c6d449fdd7ef353a652459aae7628", "seed")
    if args.size == 58:
        seed.remove((4, 65))
        check(len(seed) == 58 and digest(seed) ==
              "c322a58f15d2656b548e4e63285ea71271820f40feb17aab9515cb805de0f083", "seed 58")
    expected = {58: (950, 860), 59: (911, 822)}[args.size]
    known = seed.copy()
    rounds = []
    while True:
        pool = eligible(known)
        if not rounds:
            candidates = pool
            check(board-seed <= pool, "missing target point")
            check((len(pool), len(pool-board)) == expected, "initial pool")
        add = pool.copy() if len(known)+len(pool) == 148 else set()
        for axis in (0, 1):
            counts = Counter(p[axis] for p in known | pool)
            if sum(min(2, counts[i]) for i in range(75)) == 148:
                add.update(p for p in pool if counts[p[axis]] <= 2)
        if not add:
            break
        check(add <= board, "incorrect propagation")
        rounds.append(sorted(add))
        known.update(add)
    check(rounds == [[(24, 69), (50, 5)]] and len(known) == args.size + 2, "closure")
    print("T148", len(seed), "SHA-256", digest(seed))
    print(f"Candidates {len(candidates)}, outside {len(candidates-board)}, closure",
          len(known), "rounds", rounds)
    answer, calls = alternative(board, seed, candidates)
    check(answer is None, "alternative completion found")
    print("No alternative at size 148. DFS calls", calls)
    if args.cp_sat:
        # Start from the seed, without adding the propagation gains.
        solve = runpy.run_path(str(base/"core.py"))["cp_sat"]
        total = solve(pts, sorted(seed), 1, args.cpsat_timeout, linearization_level=0)
        check(total == len(candidates), "CP-SAT pool")


if __name__ == "__main__":
    main()
