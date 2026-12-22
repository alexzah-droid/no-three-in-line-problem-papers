"""Recompose every bin and independently bound selected angular contributions."""
from fractions import Fraction as Q
from pathlib import Path
import argparse
import tempfile

import audit
import observe
import polygon
import prepare


def selected(t, px, py, sign, n):
    # Include a bin where a clock denominator changes sign, preferring nearby cells.
    k = len(t)-1
    i,j = min(int(px),k-1), min(int(py),k-1)
    for radius in range(k):
        for x in range(max(0,i-radius), min(k,i+radius+1)):
            for y in range(max(0,j-radius), min(k,j+radius+1)):
                if max(abs(x-i),abs(y-j)) != radius:
                    continue
                a,b,c,d = t[x][y],t[x+1][y],t[x+1][y+1],t[x][y+1]
                for u,v in ((b-a,c-b),(c-d,d-a)):
                    if v:
                        z = Q(-n*u,sign*v)
                        if 1<z<n-1 and z.denominator!=1:
                            return sorted({0,1,n//2,n-1,int(z)}),z
    raise AssertionError("no interior clock sign change")


def verify(data, stage, address, bins, out):
    d,n,x,y,u = address
    corners = [(1,1),(0,1),(0,0)] if u else [(0,0),(1,0),(1,1)]
    points = [(Q(x+a,d),Q(y+b,d)) for a,b in corners]
    points.append(tuple(sum(axis)/3 for axis in zip(*points)))
    count, deepest, total, gap = 0,0,0,None
    for chart in range(4):
        sign = (-1)**(chart%2)
        pts = [p if chart<2 else p[::-1] for p in points]
        chosen,rho = selected(data[2],*pts[3],sign,n)
        print("CHART", chart, "clock_zero_Nm", rho, "bins", *chosen, file=out, flush=True)
        for j in chosen:
            for field in ([1,2] if stage else [0]):
                v = bins[chart,field,j]
                for vertex,point in enumerate(pts):
                    cap = v[vertex] if vertex<3 else Q(sum(v),3)
                    lo,hi,depth,pieces = polygon.check(data,point,sign,field,n,j,cap)
                    # Store outward rounded intervals in millionths of a score unit.
                    start,end = polygon.floor(lo*10**6),polygon.ceil(hi*10**6)
                    slack = polygon.floor((cap-hi)*10**6)
                    assert 0<=start<=end and slack>=0
                    gap = min(slack,gap) if gap is not None else slack
                    print("SAMPLE",chart,j,field,vertex,start,end,cap,depth,pieces,slack,file=out)
                    count += 1
                    deepest = max(depth,deepest)
                    total += pieces
        out.flush()
    return count,deepest,total,gap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("addresses",type=Path)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--work-root",type=Path)
    args = parser.parse_args()
    work = Path(tempfile.mkdtemp(prefix="geometry-",dir=args.work_root)).resolve()
    print("WORK", work, flush=True)
    polygon.tests()
    prepare.prepare(args.source,work)
    cases = {}
    for row in args.addresses.read_text().splitlines():
        tag,label,f,d,n,x,y,u,q = row.split()
        assert tag=="ADDRESS" and (label,int(f)) not in cases
        cases[label,int(f)] = tuple(map(int,(d,n,x,y,u))),Q(q)
    order = [("base",1),("base",0),("y77",1),("y7",1)]
    assert set(cases) == set(order)
    for label,stage in order:
        address,q = cases[label,stage]
        d,n,x,y,u = address
        k = 192 if label=="y7" else 96
        root,ns,*_ = audit.SPECS[label]
        depth = (d//root).bit_length()-1
        assert depth>=0 and d==root*2**depth and n==ns[min(depth,len(ns)-1)]
        assert d<=(256 if stage else 4096) and 0<=x<k*d and 0<=y<k*d and u in (0,1)
        log = (work/"base/replays/cert_full_replay.log" if label=="base"
               else audit.ROOT/("logs/"+label+".log"))
        assert q==audit.tree(label,audit.normalize(log))[stage]
        exe,path = observe.build(work,label,stage)
        bins = observe.observe(exe,path,stage,address,q)
        print("RECOMPOSED",label,stage,*address,q,len(bins),flush=True)
        with (work/(label+str(stage)+".samples")).open("x") as out:
            counts = verify(audit.table(path,k),stage,address,bins,out)
        print("VERIFIED",label,stage,"samples depth pieces min_slack_micro",*counts,flush=True)
    print("DONE geometry")


if __name__=="__main__":
    main()
