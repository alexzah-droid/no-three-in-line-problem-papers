"""Exact line optimum and scale checks. This does not verify M83 geometry."""
from fractions import Fraction as Q
from math import gcd
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256: {path.name}")
    return data


def require(result, name):
    if not result:
        raise ValueError(name)


def atan(q, count):
    return sum(Q((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(count))


def knot_peak(field, a, b):
    # For b > 0 translate q = a*y - b*x by 96*b.
    # Accumulate signed jumps at the trapezoid knots, then integrate twice.
    k, m = len(field), abs(b)
    jumps = [0]*(k*(a+m)+1)
    for i, row in enumerate(field):
        start = (i if b < 0 else k-1-i)*m
        for j, weight in enumerate(row):
            q = start + j*a
            jumps[q] += weight
            jumps[q+a] -= weight
            jumps[q+m] -= weight
            jumps[q+a+m] += weight
    value = slope = peak = 0
    for jump in jumps:
        value += slope
        require(value >= 0, "negative section")
        peak = max(peak, value)
        slope += jump
    require(value == slope == 0, "section endpoints")
    return Q(peak, k*m*a)


def line_tests(x, y, edges, bound):
    # Integer fields with a common denominator A*B.
    A = max(edges)
    B = len(edges)*A - sum(edges)
    require(B == 473468356, "B")
    den = A*B
    u, v = [[0]*96 for _ in range(96)], [[0]*96 for _ in range(96)]
    for i in range(92):
        for j in range(92):
            u[i][j] = 192*B*x[i][j]
            v[i][j] = 192*B*y[i][j]
        for j in range(92, 96):
            v[i][j] = v[j][i] = 192*A*(A-edges[i])
    w = [[a+b for a, b in zip(row, col)] for row, col in zip(u, v)]
    require(Q(sum(map(sum, w)), 96**2 * den) == bound, "attained mass")
    require(max(map(sum, w)) == 2*96*den, "axes")
    for label, field, factor, special in [
            ("U+V", w, Q(1), False), ("17U", u, Q(17), True),
            ("17V/16", v, Q(17, 16), True)]:
        require(field == [list(row) for row in zip(*field)], "field symmetry")
        require(min(map(min, field)) >= 0, "negative field")
        strip = factor*sum(map(max, field))/(96*den)
        h = int(strip/2)+1
        require(strip/h < 2, "large heights")
        count, largest, arg = 0, Q(0), None
        for a in range(1, h):
            for b in range(1-h, h):
                if not b or gcd(a, b) != 1 or ((a+4*b) % 17 == 0) != special:
                    continue
                count += 1
                load = factor*knot_peak(field, a, b)/den
                require(load < 2, (label, a, b, load))
                if load > largest:
                    largest, arg = load, (a, b)
        print(label, "h0", h, "tail", strip/h, "directions", count, "max", largest, arg)


def main(table, patches):
    raw = read(table, "127c4572142f9c31c8d2f7108703abc0988fb321e1c0295275a39b2cf9283e3b")
    y77 = json.loads(read(patches/"y77.json",
                         "c38b959f4c9e294c1849b9e0b50c240de8f8a23bbc57b96d656c0aeef2edba30"))
    y7 = json.loads(read(patches/"y7.json",
                        "9bea7f987989568d3437fef7d2a165c64eb2632022b0daab9a760acead6a7c1a"))
    cells = [list(map(int, row.split())) for row in raw.splitlines()]
    require(cells[0] == [96, 17, 1, 4, 1, 100000, 1000000], "header")
    x, y = cells[1:97], cells[97:193]
    for i, j, h in y77:
        y[i][j] += h
        if i != j:
            y[j][i] += h

    f = [[a+b for a, b in zip(a_row, b_row)] for a_row, b_row in zip(x, y)]
    require(f == [list(row) for row in zip(*f)], "symmetry")
    total = sum(map(sum, f))
    require(total == 1445370150 and min(map(min, x+y)) >= 0, "Y77")
    gain = sum(h*(1 if i == j else 2) for i, j, h in y7)
    require(gain == 24047 and all(max(i, j) < 184 for i, j, _ in y7), "Y7 inside")
    require((4*total + gain) - 4*1445362690 == 53887, "gain over Prellberg table")

    # Interior lines in units of 1/(96*10^5).
    edges = [sum(row[:92]) for row in f[:92]]
    require(edges[1] == max(edges) == 19191638, "peak row")
    require(sum(edges) == 1292162340, "interior sum")
    alpha = Q(2*96*100000, max(edges))
    a, w = Q(92, 96), Q(4, 96)
    mass = alpha * Q(sum(edges), 96**2 * 100000)
    residual = [2-alpha*Q(v, 96*100000) for v in edges]
    d = sum(residual)/96
    require(d == 2*a-mass and d > 2*w, "capacity")
    # Outer extension saturating the axis bound.
    fill = [2*c/d for c in residual]
    require(min(fill) >= 0 and sum(fill)/96 == 2, "exterior lines")
    require(all(w*h <= c for c, h in zip(residual, fill)), "interior lines")
    bound = mass + 4*w
    require(bound == Q(361423861, 230299656) < Q("1.569363442732")
            < Q(774469433, 493437648), "sharp axis-only bound")
    print("axes", alpha, d, bound)
    line_tests(x, y, edges, bound)

    # Assume the four uniform bounds in Section 6 with right side one.
    pi_lower = 16*atan(5, 22) - 4*atan(239, 9)
    gamma = Q(303964, 10**6)
    for s, low, slack in [(Q(1), Q("1.5683335"), Q(147, 10**8)),
                          (Q("1.000000738"), Q("1.568334666"), Q(139, 10**11))]:
        require(s*Q(2499, 1250) < 2, "line")
        require(1-3*s*s/(gamma*pi_lower**2) > slack, "angular slack")
        require(s*Q(4*total+gain, 192**2 * 100000) > low
                > Q("1.00000073888263036")*Q(1445362690, 921600000), "comparison")
    print("PASS conditional scale checks and optimum under all line tests")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -B code/paper_checks/check_optimum.py M85.dat data/")
    main(*map(Path, sys.argv[1:]))
