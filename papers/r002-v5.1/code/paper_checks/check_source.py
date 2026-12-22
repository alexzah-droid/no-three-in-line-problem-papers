"""Check the numbers, formulas and the two signed cell maps printed in mod17.tex.

The rational and decimal claims of the note are recomputed here from the
constants in the source; the machine-generated inputs are checked by check.py.
"""
from fractions import Fraction
import json
from pathlib import Path
import re

PAPER = Path(__file__).resolve().parent
PATCHES = PAPER.parent / "patches"
S = Fraction("1.00000073888263036")
DEN = 96**2 * 100000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def floor_decimal(x, digits=15):
    """The decimal printed in the note: x rounded down at the given digit."""
    return Fraction(x.numerator * 10**digits // x.denominator, 10**digits)


def verify_numbers(tex):
    flat = re.sub(r"\s+", " ", tex.replace(r"\,", ""))
    # Section 1: the three masses, the scaled bounds and the printed theorem.
    masses = {
        "Prellberg": (1445362690, 1.568320049862615),
        "Y77": (1445370150, 1.568328144486651),
        "Y7": (5781504647, 1.568334667657704),
    }
    for name, (numerator, printed) in masses.items():
        den = 3686400000 if name == "Y7" else 921600000
        require(f"{numerator}/{den}" in flat, "mass " + name)
        bound = S * Fraction(numerator, den)
        require(floor_decimal(bound) == Fraction(str(printed)), "bound " + name)
    require(5781504647 - 4 * 1445362690 == 53887, "gain numerator")
    require(1445370150 - 1445362690 == 7460, "Y77 gain numerator")
    gain = S * Fraction(53887, 3686400000)
    require(abs(gain - Fraction("1.462e-5")) < Fraction(1, 10**8), "printed gain")
    final = S * Fraction(5781504647, 3686400000)
    theorem = Fraction(144537722971334025348082073, 92160000000000000000000000)
    require(final == theorem and "144537722971334025348082073}{92160000000000000000000000" in flat,
            "theorem fraction")
    require(theorem > Fraction("1.568334667657704") and floor_decimal(theorem) == Fraction("1.568334667657704"),
            "theorem decimal")
    require("1.00000073888263036" in tex, "scale in the text")
    printed = set(re.findall(r"1\.568\d{9,}", tex))
    expected = {str(v[1]) for v in masses.values()}
    require(printed == expected, "printed decimal bounds " + str(sorted(printed ^ expected)))
    require(tex.count("1.568334667657704") >= 3, "headline bound in abstract, theorem and table")
    # Section 4: the 48-cell and 7-cell changes in the unscaled mass.
    require(1445334499 + 35651 == 1445370150 and 4 * 1445370150 + 24047 == 5781504647,
            "increments")
    # Section 6: the largest unscaled angular value and the strict margins.
    table = [Fraction(71959657, 36000000), Fraction(340845733, 614400000), Fraction(2499, 1250)]
    require(max(table) == Fraction(2499, 1250) and S * Fraction(2499, 1250) < 2, "largest bound")
    q = Fraction(4423679998341573347235636, 4423680000000000000000000)
    require("4423679998341573347235636}{4423680000000000000000000" in flat, "q star")
    pi_minus = 16 * atan_sum(5, 22) - 4 * atan_sum(239, 9)
    slack = 1 - 3 * S * S * q / (Fraction(303964, 10**6) * pi_minus**2)
    require(slack > Fraction(56, 10**19) and "56\\cdot10^{-19}" in flat, "risk slack")
    require(Fraction("3.14159265358979323846") < pi_minus < Fraction("3.14159265358979323846265"), "pi lower approximation")
    stable = Fraction("1.000000738")
    require(stable * Fraction(2499, 1250) < 2 and
            1 - 3*stable**2 / (Fraction(303964, 10**6)*pi_minus**2) > Fraction("1.39e-9")
            and stable * Fraction(5781504647, 3686400000) > Fraction("1.568334666"),
            "stable scale")
    require(tex[:tex.index(r"\end{theorem}")].count("1.568334666") == 2, "stable headline")
    # Proposition 5: the strip cap.
    cap = Fraction(19200000, 19191638) * Fraction(1292162340, 921600000) + Fraction(16, 96)
    require(cap == Fraction(361423861, 230299656) and cap < Fraction("1.569363442732") < Fraction(157, 100),
            "strip cap")
    require("361423861}{230299656" in flat and "1.569363442732" in tex, "strip cap in the text")
    # Section 7: root counts and the 2x relation to the half-square counts.
    require("3\\,614" in tex or "3 614" in flat or "3614" in flat, "root count Y77")
    require(Fraction(3614, 2) == 1807 and 396 // 2 == 198, "half counts")
    # Numbers read from the prose and from the table of Section 7.
    gain_text = re.search(r"about \\\(([0-9.]+)\\times10\^\{-5\}\\\)", flat)
    require(gain_text and abs(gain - Fraction(gain_text.group(1)) / 10**5) < Fraction(1, 2 * 10**8),
            "printed gain in the text")
    net = re.search(r"net gain is \\\((\d+)\\\) fine units", flat)
    require(net and int(net.group(1)) == 5781504647 - 4 * 1445370150 == 24047, "net gain in the text")
    require(re.search(r"4\\cdot1445370150\+24047=5781504647", flat), "net gain identity in the text")
    require(len(re.findall(r"retained the candidate of gain \\\(24047\\\)", flat)) == 1, "retained gain")
    ratios = re.findall(r"(\d+)/1250", flat) + re.findall(r"\\frac\{(\d+)\}\{1250\}", flat)
    require(len(ratios) >= 3 and set(ratios) == {"2499"}, "largest bound in the text")
    # The root counts are recomputed independently in check.py. The text must agree with them.
    require("on the full square gives \\(3614\\) and \\(396\\)" in flat, "full-square root counts")
    require(re.search(r"Y77 & 1807&159975&120433&256&0", flat) and
            re.search(r"Y7 & 198&8662&6546&256&0", flat), "tree table")
    require("starting from 198 receiver triangles" in flat, "root count in the abstract")
    # Reproduction: the pinned revision, short and full.
    full = "0f67a45dd4f0664064bb8aa51b48fce1dfb6100f"
    require(full in tex and "0f67a45" in tex and tex.count("ecdac51") >= 2 and "a6a28a8" not in tex, "pinned revision")


def atan_sum(q, count):
    return sum(Fraction((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(count))


def verify(tex):
    coarse, fine = [json.loads((PATCHES / name).read_text())
                    for name in ("y77.json", "y7.json")]
    # The coarse table has four blocks of triples on each line.
    triples = re.findall(r"(\d+) & (\d+) & \\\(([+-]\d+)\\\)", tex)
    if sorted([int(x) for x in row] for row in triples) != coarse:
        raise ValueError("Y77 table")
    rows = tex.replace(r"\,", "").splitlines()
    def numbers(tag):
        row, = [line for line in rows if line.startswith(tag)]
        return [int(s) for s in re.findall(r"[+-]?\d+", row)]

    ij = numbers(r"\((i,j)\)")
    delta = numbers(r"\(\Delta Y\)")
    if len(ij) != 2*len(fine) or len(delta) != len(fine) or [
            [i, j, h] for i, j, h in zip(ij[::2], ij[1::2], delta)] != fine:
        raise ValueError("Y7 table")
    if numbers("Multiplicity") != [1 if i == j else 2 for i, j, _ in fine]:
        raise ValueError("Y7 multiplicities")

    # Read each sign from its centre in the LaTeX picture, in points.
    marks = re.findall(r"^\\sqedit\{([.\d]+)\}\{([.\d]+)\}\{(\w+)\}\{([+-]+)\}%?$",
                       tex, re.M)
    actual = [(Fraction(x), Fraction(y), colour, sign) for x, y, colour, sign in marks]
    expected = []
    for edits, lo, origin, step in [(coarse, 84, 40, 10), (fine, 180, 220, Fraction(55, 2))]:
        for i, j, h in edits:
            colour, sign = ("teal", "+") if h > 0 else ("rust", "--")
            for a, b in {(i, j), (j, i)}:
                x = origin + Fraction(2*(a-lo)+1, 2)*step
                y = 17 + Fraction(2*(b-lo)+1, 2)*step
                expected.append((x, y, colour, sign))
    if sorted(actual) != sorted(expected):
        raise ValueError("Figure 1")


if __name__ == "__main__":
    source = (PAPER / "mod17.tex").read_text()
    verify(source)
    verify_numbers(source)
    print("PASS 43 + 5 orbits and 77 + 7 signed cells in Figure 1")
    print("PASS main numbers of the note recomputed from, or matched against, the text")
