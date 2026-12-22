"""Numerical LP search for symmetric second-field adjustments. No proof."""
import numpy as np,ctypes as ct,sys,json,time
from pathlib import Path
from scipy.optimize import linprog
from grid import read,K
t0=time.monotonic()
X,Y,T=(np.array(f,float) for f in read(sys.argv[1]))
X/=1e5
Y/=1e5
cut=int(sys.argv[2])-2000000
out=Path(sys.argv[3])
out.mkdir()
lib=ct.CDLL('./gram192.so')
lib.gram.argtypes=[ct.c_void_p]*4+[ct.c_int]*2+[ct.c_double]*2+[ct.c_void_p]
lib.gram.restype=None
ts=[T[i:i+K,j:j+K] for i in range(2) for j in range(2)]
cells=list(map(tuple,np.argwhere(np.triu(np.min(ts,axis=0)>=cut))))
idx=np.zeros((K,K),np.int32)
n=len(cells)
for m,(i,j) in enumerate(cells,1):idx[i,j]=idx[j,i]=m
w=np.bincount(idx.ravel())[1:]
base=np.array([Y[k] for k in cells])
axis=np.array([np.bincount(row,minlength=n+1)[1:] for row in idx])
caps=K*1.9992-(X+Y).sum(axis=1)
assert n>0
def clock(p):
    x,y=p.T
    i,j=np.minimum(K-1,p.astype(int)).T
    a,b=x-i,y-j
    return ((1-np.maximum(a,b))*T[i,j]+np.minimum(a,b)*T[i+1,j+1]+
            np.maximum(a-b,0)*T[i+1,j]+np.maximum(b-a,0)*T[i,j+1])
def gram(points,N):
    g=np.zeros((len(points),n+1,n+1))
    for p,r in zip(points,g):
        lib.gram(*(ct.c_void_p(a.ctypes.data) for a in (T,X,Y,idx)),n+1,N,*p,r.ctypes.data)
    return g
def solve(g,h):
    A=axis
    b=caps+1e-10
    x=np.zeros(n)
    for it in range(32):
        z=np.r_[1,x]
        v=g@z
        f=v@z
        keep=f>1-h+1e-9 if it else np.ones(len(g),dtype=bool)
        if not keep.any():break
        grad=2*v[keep,1:]
        A=np.vstack([A,1e3*grad])
        b=np.r_[b,1e3*(1-h-f[keep]+grad@x)]
        opt=linprog(-w,A,b,bounds=np.c_[-base,np.full(n,.8)],method='highs')
        if not opt.success:return
        x=opt.x
    return np.maximum(-np.rint(base*1e5),np.floor(x*1e5+1e-6)).astype(int)
q=4
pts=set()
for i,j in np.argwhere(np.triu(np.max(ts,axis=0)>=cut)):
    for a in range(q+1):
        for b in range(q+1):
            if i+a/q<=j+b/q:pts.add((i+a/q,j+b/q))
G=np.array(sorted(pts))
G=G[clock(G)>=cut]
g=gram(G,1024)
print('vars',n,'orbits',cells,'grid',len(G),'K0',g[:,0,0].max(),G[g[:,0,0].argmax()],flush=True)
for step in range(6):
    selected=[]
    for gap in (400,250,160,100):
        v=solve(g,gap/1e6)
        if v is None:continue
        z=np.r_[1,v/1e5]
        risk=(g@z)@z
        patch=[[int(i),int(j),int(h)] for (i,j),h in zip(cells,v) if h]
        (out/('r%d_%d.json'%(step,gap))).write_text(json.dumps(patch)+'\n')
        print(step,gap,len(G),int(w@v),risk.max(),G[risk.argmax()].tolist(),round(time.monotonic()-t0,2),flush=True)
        for k in np.argsort(-risk)[:max(12,n)]:
            if risk[k]>1-(gap+100)/1e6:selected.append(G[k])
    if not selected or step==5:break
    q*=2
    new=set()
    for x,y in selected:
        for i in (-1,0,1):
            for j in (-1,0,1):
                if x+i/q<=y+j/q<=K:new.add((x+i/q,y+j/q))
    new=np.array(sorted(new-set(map(tuple,G))))
    if not len(new):break
    new=new[clock(new)>=cut]
    if not len(new):break
    g=np.concatenate((g,gram(new,2048 if q<=32 else 4096)))
    G=np.vstack((G,new))
