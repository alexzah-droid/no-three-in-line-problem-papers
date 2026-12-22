"""Independent fixed-receiver integration by polygon clipping and events.
No M83 hinges, angular envelopes, sampling weights or midpoint quadrature.
All operations, including the directed rounding of rational functions, are exact.
"""
from collections import defaultdict
from fractions import Fraction as Q
from math import floor, ceil

STEP = 10**12


def clock(t, x, y):
    i, j = min(len(t)-2, floor(x)), min(len(t)-2, floor(y))
    u, v = x-i, y-j
    if u >= v:
        return (1-u)*t[i][j]+(u-v)*t[i+1][j]+v*t[i+1][j+1]
    return (1-v)*t[i][j]+(v-u)*t[i][j+1]+u*t[i+1][j+1]


def clip(triangle, t, limit):
    out = []
    for (x,y),(a,b) in zip(triangle, triangle[1:]+triangle[:1]):
        left, right = t[x][y]-limit, t[a][b]-limit
        if left <= 0:
            out.append((x,y))
        if left*right < 0:
            z = Q(left, left-right)
            out.append((x+(a-x)*z, y+(b-y)*z))
    return out


def edge_events(events, a, b, weight, sign, lo, hi):
    # The oriented crossing from below to above is the right endpoint.
    x,y = a
    u,v = b
    c = x*v-y*u
    if not c:
        return  # the x displacement of this intersection is zero a.e.
    den = -sign*(u-x)
    pole = Q(y-v,den) if den else None
    scale = Q(c*weight, den if den else v-y)
    for dx,dy,side in ((x,y,-1),(u,v,1)):
        z = side*scale
        rho = Q(dy,sign*dx) if dx else None
        if dx and lo < rho < hi:
            if sign*dx > 0:
                events[lo][pole] += z
                events[rho][pole] -= z
            else:
                events[rho][pole] += z
        elif 2*dy > sign*(lo+hi)*dx:
            events[lo][pole] += z


def pieces(data, point, sign, field, lo, hi):
    x, y, t = data
    k = len(x)
    px, py = point
    limit = clock(t, px, py)
    events = defaultdict(lambda: defaultdict(int))
    events[lo]
    events[hi]
    for i in range(k):
        # The two extreme projected heights are attained at rectangle corners.
        heights = [py+sign*m*(z-px) for m in (lo,hi) for z in (i,i+1)]
        for j in range(max(0,ceil(min(heights))-1), min(k,floor(max(heights))+1)):
            square = [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]

            def add(poly, weight):
                if not weight or len(poly)<3:
                    return
                points = [(a-px,b-py) for a,b in poly]
                for a,b in zip(points,points[1:]+points[:1]):
                    edge_events(events,a,b,weight,sign,lo,hi)

            if field == 1:
                add(square, x[i][j])
            weight = (x if field==0 else y)[i][j]
            if not weight:
                continue
            times = [t[a][b] for a,b in square]
            if min(times) >= limit:
                continue
            if max(times) <= limit:
                add(square, weight)
            else:
                for tri in (square[:3], [square[0],square[2],square[3]]):
                    add(clip(tri, t, limit), weight)
    terms = defaultdict(int)
    cuts = sorted(events)
    for l,r in zip(cuts,cuts[1:]):
        for pole, delta in events[l].items():
            terms[pole] += delta
            if not terms[pole]:
                del terms[pole]
        yield l,r,dict(terms)


def enclose(l,r,terms):
    """Integral of the squared sum. Jensen below, affine envelope above."""
    a = b = lower = 0
    for pole,c in terms.items():
        if pole is None:
            va = vb = mid = c
        else:
            assert pole < l or r < pole
            va, vb = c/(l-pole), c/(r-pole)
            mid = 2*c/(l+r-2*pole)
        if pole is None or va >= 0:  # constant or convex, use secant above and tangent below
            left, right, low = va, vb, mid
        else:
            # concave, use the tangent at the midpoint above
            offset = mid*(r-l)/(l+r-2*pole)
            left, right, low = mid+offset, mid-offset, (va+vb)/2
        a += ceil(STEP*left)
        b += ceil(STEP*right)
        lower += floor(STEP*low)
    assert a>=0 and b>=0
    return ((r-l)*Q(max(0,lower)**2, STEP**2),
            (r-l)*Q(a*a+a*b+b*b, 3*STEP**2))


def check(data, point, sign, field, n, j, cap):
    slabs = list(pieces(data,point,sign,field,Q(j,n),Q(j+1,n)))
    unit = n*Q(10,len(data[0]))**2
    for depth in range(9):
        low, high = map(sum,zip(*(enclose(*s) for s in slabs)))
        low, high = low*unit, high*unit
        assert 0 <= low <= high
        if low > cap:
            raise ValueError(f"strict counterexample {point} {sign} {field} {j} {low} > {cap}")
        if high <= cap:
            return low, high, depth, len(slabs)
        slabs = [(a,b,terms) for l,r,terms in slabs for a,b in ((l,(l+r)/2),((l+r)/2,r))]
    raise ArithmeticError(f"inconclusive {point} {sign} {field} {j}, no pass")


def tests():
    # A unit square, unit density, causal triangle x<px and a rational pole outside.
    data = ([[100000]], [[100000]], [[0,0],[1,1]])
    for p in (Q(1,2), Q(1,3)):
        for sign in (-1,1):
            for j in (0,1,7):
                exact = 10**12*p*p
                low,high,*_ = check(data,(p,Q(1,2)),sign,0,16,j,ceil(exact))
                assert low <= exact <= high and high-low < Q(1,1000)
    for sign in (-1,1):
        for f,density in enumerate((Q(1,2),Q(3,2),Q(1,2))):
            low,high,*_ = check(data,(Q(1,2),Q(1,2)),sign,f,16,15,10**12*density**2)
            assert low==high==10**12*density**2
    # From the origin a clipped square x+y<1 gives length 1/(1+m).
    a,b = Q(1,3),Q(2,3)
    shape = ([[1]],[[1]],[[0,1],[1,2]])
    assert len(clip([(0,0),(1,0),(1,1)],shape[2],Q(1))) == 3
    lo,hi = enclose(a,b,{Q(-1):Q(1)})
    assert lo < 1/(1+a)-1/(1+b) < hi
    lo,hi = enclose(a,b,{None:Q(-1),Q(-1):Q(2)})
    assert 0<lo<hi
    # A receiver on both seams of the refined unit square.
    seam = ([[100000]*2]*2, [[100000]*2]*2, [[i]*3 for i in range(3)])
    for sign in (-1,1):
        lo,hi,*_ = check(seam,(Q(1),Q(1)),sign,0,16,15,250000000000)
        assert lo==hi==250000000000
    try:
        check(data,(Q(1,2),Q(1,2)),1,0,16,0,0)
    except ValueError as err:
        assert "strict counterexample" in str(err)
    else:
        raise AssertionError("accepted false zero")
    print("PASS analytic controls")


if __name__ == "__main__":
    tests()
