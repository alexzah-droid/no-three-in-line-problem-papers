"""Finite integer step of the proof in Appendix B. Python 3.9+, no dependencies."""
from collections import defaultdict


def survivors(full=False, *, use_six_bound=True):
    for h in range(16):
        for m in range(16 - h, (77 - 5*h)//2 + 1):
            s = m + h - 16
            for x in range(min(m, s) + 1):
                for y in range(m - x + 1):
                    z = m - x - y
                    if 5*h + 2*x + 3*y + 4*z > 77 or 7*x + 3*y > 7*s:
                        continue
                    R = 14*s - 5*x - 4*y - 3*z
                    L = 2*(20*x + 13*y + 7*z - 35*s)
                    # R = a + b + c + 2r. A negative R gives an empty range.
                    for r in range(R//2 + 1):
                        if use_six_bound and s == 6 and r > 2*h:
                            continue
                        q = R - 2*r
                        for a in range(min(5*x, q) + 1):
                            e = 5*x - a
                            p = z - e + x*(x - 1)//2
                            if p < 0:
                                continue
                            for b in range(min(4*y, q - a) + 1):
                                c = q - a - b
                                # f counts YZ edges, g counts ZZ ends, all tight.
                                for f in range(min(4*y - b, 3*z - e - c) + 1):
                                    g = 3*z - e - c - f
                                    if g % 2 or (4*y - b - f) % 2:
                                        continue
                                    # Equal labels, then ordered pairs of indices.
                                    if 2*x + 3*y > s*r + 3*(b + c) + min(f, g, (f+g)//3):
                                        continue
                                    if 2*x + 6*y > 6*r + 3*b + 2*c + 2*f - max(0, f - 3*p):
                                        continue
                                    # Triple projections and the triangle bound.
                                    T = (5*g + 2*f)//9
                                    W = 20*x + 18*y - 8*a - 9*b - 4*c - f + 4*e
                                    if 9*L <= W + 6*T:
                                        if full:
                                            yield (h, s, x, y, z, e, f, a, b, c, r)
                                        else:
                                            yield (h, m, s, x, y, z), e


def main():
    profiles = defaultdict(set)
    tuples = list(survivors(full=True))
    relaxed = list(survivors(use_six_bound=False))
    counts = len(tuples), len(relaxed), len({profile for profile, _ in relaxed})
    if counts != (175, 375, 13):
        raise ValueError(f"Unexpected enumeration counts {counts}")
    special = [(e, f, 3*z-c-e-f, a, c, b, r)
               for h, s, x, y, z, e, f, a, b, c, r in tuples
               if (x, y, z) == (0, 15, 8)]
    if sorted(special) != sorted((0, 24, 0, 0, 0, 14-2*r, r) for r in range(3, 8)):
        raise ValueError("Unexpected exceptional tuples")
    print("Tuples", counts[0])
    print("Without the s=6 bound:", counts[1], "tuples in", counts[2], "profiles")
    for profile, e in survivors():
        profiles[profile].add(e)
    print("h m s x y z | e")
    for profile in sorted(profiles):
        print(*profile, "|", *sorted(profiles[profile]))
    if profiles != {(0, 23, 7, 0, 15, 8): {0},
                    (0, 23, 7, 3, 9, 11): {10, 11, 12},
                    (0, 23, 7, 4, 7, 12): set(range(12, 19))}:
        raise ValueError("Unexpected profiles")


if __name__ == "__main__":
    main()
