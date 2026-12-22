"""Upper bounds over receiver boxes by signed column jumps, independent of M83."""
import argparse
import subprocess
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path

TABLES = {
    "base": (96, "base/m85_p17_cert_final_96.dat", "127c4572142f9c31c8d2f7108703abc0988fb321e1c0295275a39b2cf9283e3b"),
    "y77": (96, "y77.dat", "71b3d76d3c1e74c493f9c643091919439728c16df07bf655badf2acf5d85206b"),
    "y7": (192, "y7.dat", "bc33e4bb91e0294ccada1bb287a2f49083acbca10894bb098e1597fed8e59458"),
}


def read(work, name):
    k, file, digest = TABLES[name]
    raw = (work / file).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("table digest")
    rows = [list(map(int, row.split())) for row in raw.splitlines()]
    if rows.pop(0) != [k,17,1,4,1,100000,1000000] or len(rows) != 3*k+1:
        raise ValueError("header or shape")
    fields = rows[:k], rows[k:2*k], rows[2*k:]
    for f in fields:
        if f != [list(col) for col in zip(*f)]:
            raise ValueError("transposition symmetry")
    X, Y, _ = fields
    if any(a<0 or b<0 or a+b>800000 for r,t in zip(X,Y) for a,b in zip(r,t)):
        raise ValueError("field range")
    return fields


def clock(t, x, y, d):
    k = len(t)-1
    i, j = min(k-1,x//d), min(k-1,y//d)
    u, v = x-d*i, y-d*j
    return ((d-max(u,v))*t[i][j] + min(u,v)*t[i+1][j+1]
            + max(0,u-v)*t[i+1][j] + max(0,v-u)*t[i][j+1])


def envelope(fields, stage, x, y, d, n, kernel=None):
    """Cover the entire closed receiver square with lower corner (x,y)/d.
    n bins per octant. All quantities are integer.
    """
    for field in fields:
        if field != [list(col) for col in zip(*field)]:
            raise ValueError("transposition symmetry")
    X, Y, T = fields
    k = len(X)
    if not (0 <= x < k*d and 0 <= y < k*d and min(d,n)>0 and stage in ("A","B")):
        raise ValueError("invalid box or resolution")
    # Aligned grid: a clock diagonal cuts a box only along its own diagonal.
    time = max(clock(T,x+i,y+j,d) for i in (0,1) for j in (0,1))
    f, g = [], []
    for i in range(k):
        a, b = [], []
        for j in range(k):
            early = d*min(T[i][j],T[i+1][j],T[i][j+1],T[i+1][j+1]) < time
            z = Y[i][j] if early else 0
            a.append((X[i][j] if early else 0) if stage=="A" else X[i][j]+z)
            b.append(z if stage=="B" else 0)
        f.append(a)
        g.append(b)

    first = second = 0
    for px, py in ((x,y),(y,x)):
        for flip in (False,True):
            ordinate = k*d-py-1 if flip else py
            first += chart([r[::-1] for r in f] if flip else f,px,ordinate,d,n,kernel)
            if stage=="B":
                second += chart([r[::-1] for r in g] if flip else g,px,ordinate,d,n,kernel)
    cost = 17*first if stage=="A" else Q(17,18)*first + Q(289,4608)*second
    return Q(303964,10**6)*cost


def chart(rows, px, py, d, n, kernel=None):
    """Bound each signed step by its own extremal projected length."""
    k = len(rows)
    scale = 10**10
    if kernel:
        data = f"{k} {px} {py} {d} {n}\n" + "\n".join(" ".join(map(str,r)) for r in rows)
        out = subprocess.run([kernel],input=data,text=True,capture_output=True,check=True)
        values = list(map(int,out.stdout.split()))
        if len(values)!=n or min(values)<0:
            raise ValueError("incomplete chart")
        return Q(sum(v*v for v in values),n*(k*scale*100000)**2)
    score = 0
    z = d*n
    for j in range(n):
        total = 0
        for i, row in enumerate(rows):
            l = i*d-px-1
            r = (i+1)*d-px
            low = (n*py+j*l+min(0,l))//z
            high = (n*(py+1)+j*r+max(0,r))//z
            if high<0 or low>=k:
                continue
            if j == 0:
                total += scale*max(row[max(0,low):min(k,high+1)])
                continue
            # Include the jumps to and from zero at the outer boundary.
            prev = row[low] if low>=0 else 0
            total += prev*scale
            for b in range(max(0,low+1),min(k,high)+1):
                cur = row[b] if b<k else 0
                delta = cur-prev
                prev = cur
                if delta == 0:
                    continue
                # Length above b = clip(i+1-px+(py-b)/m, 0, 1).
                # For a negative jump minimize this length before weighting.
                positive = delta>0
                v = py+positive-b*d
                t = j if (v>=0)==positive else j+1
                top = (r-(not positive))*t+v*n
                den = d*t
                total -= (-delta*scale*min(den,max(0,top)))//den
        if total < 0:
            raise ArithmeticError("negative envelope")
        score += min(total,k*800000*scale)**2
    return Q(score,n*(k*scale*100000)**2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("table",choices=TABLES)
    parser.add_argument("stage",choices=["A","B"])
    parser.add_argument("box",nargs=3,type=int,metavar="X_Y_D")
    parser.add_argument("--bins",type=int,default=128)
    parser.add_argument("--kernel",type=Path)
    args = parser.parse_args()
    q = envelope(read(args.work,args.table),args.stage,*args.box,args.bins,args.kernel)
    print(args.table,args.stage,*args.box,"upper",q,"decimal",float(q))
    if q > 1:
        raise SystemExit("INCONCLUSIVE: upper bound exceeds one")
    print("PASS normalized cost <= 1 on this box only")


if __name__ == "__main__":
    main()
