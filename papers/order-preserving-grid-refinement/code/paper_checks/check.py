"""Exact arithmetic for the mod-17 note. Input is a verify.py quick directory."""
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
S = Q("1.00000073888263036")
DEN = 96**2 * 100000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def fields(work, name, k, manifest="GENERATED.sha256"):
    data = (work / name).read_bytes()
    require(f"{sha256(data).hexdigest()}  {name}" in
            (DATA / manifest).read_text().splitlines(), name)
    rows = [list(map(int, row.split())) for row in data.splitlines()]
    require(rows[0] == [k, 17, 1, 4, 1, 100000, 1000000], "header")
    t = rows[2*k+1:]
    for i in range(k):
        for j in range(k):
            a, b = t[i][j:j+2]
            c, d = t[i+1][j:j+2]
            require(a != d or (a != b and a != c), f"flat triangle {name} {i} {j}")
    return rows[1:k+1], rows[k+1:2*k+1], rows[2*k+1:]


def root_counts(t, cut):
    """Count D=4 roots on both sides of the diagonal, including threshold ties."""
    above, ties = set(), set()
    for i in range(len(t)-1):
        for j in range(len(t)-1):
            a, b = t[i][j:j+2]
            c, d = t[i+1][j:j+2]
            if max(a, b, c, d) < cut:
                continue
            # Keep four times the integer clock. No division at the cutoff.
            def clock(u, v):
                return ((4-max(u, v))*a + min(u, v)*d
                        + max(v-u, 0)*b + max(u-v, 0)*c)

            for u in range(4):
                for v in range(4):
                    ends = max(clock(u, v), clock(u+1, v+1))
                    for side in (0, 1):
                        peak = max(ends, clock(u+1-side, v+side))
                        address = (4*i+u, 4*j+v, side)
                        if peak > 4*cut:
                            above.add(address)
                        elif peak == 4*cut:
                            ties.add(address)
    for group in (above, ties):
        require(group == {(j, i, 1-side) for i, j, side in group}, "root reflection")
    # M83 keeps the upper triangle on diagonal squares.
    half = sum(i < j or (i == j and side == 1) for i, j, side in above)
    return len(above), half, len(ties)


def atan_sum(q, count):
    return sum(Q((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(count))


def check(work):
    fields(work / "base", "m85_p17_cert_final_96.dat", 96, "UPSTREAM.sha256")
    x, y, t = fields(work, "y77.dat", 96)
    u, v, refined = fields(work, "y7.dat", 192)
    counts = root_counts(t, 1980001), root_counts(refined, 2131900)
    print("roots (full, half, excluded ties)", *counts)
    require(counts == ((3614, 1807, 4), (396, 198, 0)), "strict root cutoffs")
    m77, m7 = sum(map(sum, x+y)), sum(map(sum, u+v))
    require((m77-1445334499, m7-4*m77) == (35651, 24047), "mass increments")
    lower = S * Q(m7, 4*DEN)
    require(lower == Q(144537722971334025348082073, 92160000000000000000000000)
            and lower > Q("1.568334667657704"), "scaled mass")
    require(m7 - 4*1445362690 == 53887, "comparison with the 48-cell table")
    print("mass", lower, "gain", S*Q(53887, 4*DEN))

    # Conditional on the unscaled bounds. These rational checks do not run M83.
    q = Q(4423679998341573347235636, 4423680000000000000000000)
    pi_lo = 16*atan_sum(5, 22) - 4*atan_sum(239, 9)
    slack = 1 - 3*S*S*q/(Q(303964, 10**6)*pi_lo**2)
    require(slack > Q(56, 10**19) and S*Q(2499, 1250) < 2, "strict margins")
    print("risk slack exceeds", slack.numerator*10**19//slack.denominator, "units of 1e-19")

    # The complement of [0,92)^2 can be replaced arbitrarily. In coarse
    # coordinates the fixed chord is (3t,175/3-5t), 0 <= t <= 175/15.
    interior = sum(sum(row[:92]) for row in x[:92]+y[:92])
    chord = Q(17, 96*15*100000) * sum(
        x[(2*i+1)//10][(1750-5*(2*i+1))//30] for i in range(175))
    require(interior == 1292162340 and chord == Q(71959657, 36000000), "fixed region")
    cap = (2/chord)*Q(interior, DEN) + Q(16, 96)
    require(cap == Q(774469433, 493437648) and cap < Q("1.569538595483"), "strip cap")
    print("interior numerator", interior, "chord", chord, "strip cap", cap)
    print("PASS paper arithmetic")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -B code/paper_checks/check.py WORK")
    check(Path(sys.argv[1]))
