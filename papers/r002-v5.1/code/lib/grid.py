"""Refine Y77 by two without changing the piecewise affine clock order."""
from pathlib import Path
from hashlib import sha256
import sys,json
if not __debug__: raise RuntimeError("Disable -O")
K=192
offset=2000000
def read(p):
    p=Path(p)
    assert sha256(p.read_bytes()).hexdigest()=='71b3d76d3c1e74c493f9c643091919439728c16df07bf655badf2acf5d85206b'
    rows=[list(map(int,l.split())) for l in p.read_text().splitlines()]
    assert rows[0]==[96,17,1,4,1,100000,1000000]
    def up(f):return [[f[i//2][j//2] for j in range(K)] for i in range(K)]
    T=rows[193:]
    # At a new midpoint use the two original vertices of the containing edge.
    t=[[T[i//2][j//2]+T[(i+1)//2][(j+1)//2]-offset for j in range(K+1)] for i in range(K+1)]
    return up(rows[1:97]),up(rows[97:193]),t
def apply(p,f,out):
    x,y,t=read(p)
    patch=json.loads(Path(f).read_text())
    seen=set()
    for i,j,h in patch:
        assert all(type(v)==int for v in (i,j,h)), "non-integer"
        assert 0<=i<=j<K, "transposed or outside"
        assert (i,j) not in seen, "duplicate"
        assert h, "zero change"
        for a,b in {(i,j),(j,i)}:
            seen.add((a,b))
            y[a][b]+=h
            assert y[a][b]>=0, "negative"
    cut=min(t[i+a][j+b] for i,j in seen for a in range(2) for b in range(2))
    assert cut>=2131900, "early"
    m=sum(map(sum,x+y))
    print("cells",len(seen),"cut",cut,"twice original time",cut+offset,"mass",m,"gain",m-4*1445370150)
    with Path(out).open('x') as file:
        print(K,17,1,4,1,100000,1000000,file=file)
        for row in x+y+t:print(*row,file=file)
    return cut
if __name__=='__main__':apply(*sys.argv[1:])
