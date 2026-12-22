"""Integer bounds for the pinned M83 replays only. See docs/RANGES.md."""
from itertools import groupby

N, R, UNIT = 16384, 8, 10**6
I, W = 2**63-1, 2**127-1


def variation(field, t):
    events = []
    for i, row in enumerate(field):
        for j, value in enumerate(row):
            if value:
                high = max(t[i][j], t[i][j+1], t[i+1][j], t[i+1][j+1])
                events.append((high, i, j, value))
    corners = {}
    total = peak = 0
    for _, group in groupby(sorted(events), key=lambda e: e[0]):
        for _, i, j, value in group:
            for a, b, sign in ((0,0,-1), (0,1,1), (1,0,1), (1,1,-1)):
                key = i+a, j+b
                prior = corners.get(key, 0)
                corners[key] = prior + sign*value
                total += abs(corners[key])-abs(prior)
        peak = max(total, peak)
    assert total == sum(map(abs, corners.values()))
    return peak, total


def check(label, data):
    x, y, t = data
    k = len(x)
    sx, sy = sum(map(sum, x)), sum(map(sum, y))
    peak = max(x[i][j]+y[i][j] for i in range(k) for j in range(k))
    g = max(abs(row[j+1]-row[j]) for row in t for j in range(k))  # t symmetric
    assert 1 <= g <= 118304 and 700000 < peak <= 776189
    assert not any(abs(t[i+a][j+b]-t[i][j]) == abs(t[i+a][j+b]-t[i+1][j+1]) == 1
                   for i in range(k) for j in range(k) for a,b in ((0,1),(1,0)))
    assert 4*peak < 2**31
    assert 4*(sx+sy)*(80*k+1) <= I and k*100000*40**2 <= I
    assert k*peak*UNIT <= I
    vx, full = variation(x, t)
    vy, _ = variation(y, t)
    print("variation", label, "g", g, "peak", peak, "X", vx, "full", full, "Y", vy)

    for stage in (["A", "B"] if label == "base" else ["B"]):
        d = 4096 if stage == "A" else 256
        m = k*d*N
        assert max(2*k*d, 2*N, k*k*4, 80*k+1) < 2**31
        geom = 2*k*d
        clock = d*(6000000 + 2*k*g)
        assert 12*m <= I and 4*g*N <= I
        assert max(3*clock*4*N, 3*geom*4*g*N) <= I
        assert (clock+geom*g)*(2*N+1) <= I
        # Both coefficients of absolute value 1 occur only on geometric faces.
        unit_face = geom
        assert max(12000*8*R*N**3, unit_face*N**2*R, (4*N)**2) <= I
        assert max(8*R*g*N**3*clock, (4*g*N)**2) <= W
        endpoint = max(2**56, clock*R*N, unit_face*N**2*R, 2*12000*N*N*R)
        assert endpoint*12 <= I
        v, mass = (vx, sx) if stage == "A" else (vy+full, sy)
        mov = 4*v*m*R + 12*d*N*R*mass
        assert mov <= I
        assert 8*10**18 + max(m*R, 3*N) < 2**64
        print("range", label, stage, "D", d, "mov", mov, "endpoint", endpoint)

    cap = (8*UNIT)**2
    assert 3*(4*cap+(4*cap+2)//3) <= I and 8*10**18 <= I
    # The loose sum needs the separate wide-run check before conversion.
    wide_score = 12*N*cap
    assert wide_score <= W
    assert 303964*max(17*18, 17*16**2+17**2)*wide_score*10**9 <= W
    assert 303964*(17*16**2+17**2)*I*10**9 <= W
    assert 18*16**2*N*UNIT**3*10**9 <= W
    print("PASS static ranges", label, "score requires separate wide check")
