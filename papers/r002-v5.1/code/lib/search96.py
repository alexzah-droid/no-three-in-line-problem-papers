"""Numerical search on top of Prellberg's gram.cpp and explore.py. No certificate."""
from pathlib import Path
import sys, json, time
sys.path.insert(0,str(Path.cwd()))
import explore as e
import numpy as np
from scipy.optimize import linprog
cut, q, N, margin, depth = map(int,sys.argv[1:6])
out = Path(sys.argv[6])
out.mkdir()
start=time.monotonic()
e.setup(cut)
def clock(p):
    x,y=p.T
    i,j=np.minimum(95,p.astype(int)).T
    a,b=x-i,y-j
    return ((1-np.maximum(a,b))*e.T[i,j]+np.minimum(a,b)*e.T[i+1,j+1]
            +np.maximum(a-b,0)*e.T[i+1,j]+np.maximum(b-a,0)*e.T[i,j+1])
def solve(g,h,limit,init):
    # Rebuild supporting planes at each iterate. Retain violated cuts.
    x=init
    A=e.axis
    b=e.ub+1e-10
    for it in range(25):
        z=np.r_[1,x]
        m=g@z
        f=m@z
        keep=(f>1-h+1e-10) if it else np.ones(len(g),dtype=bool)
        if not keep.any():break
        grad=2*m[keep,1:]
        A=np.vstack([A,1e3*grad])
        b=np.r_[b,1e3*(1-h-f[keep]+grad@x)]
        res=linprog(-e.W,A,b,bounds=np.c_[-e.b0,np.full(e.n,limit)],method='highs')
        if not res.success: return None
        x=res.x
    return x
def output(name,var):
    v=np.maximum(-np.rint(e.b0*1e5),np.floor(var*1e5+1e-6)).astype(int)
    patch=[[i,j,int(d)] for (i,j),d in sorted(zip(e.cells,v)) if d]
    (out/(name+'.json')).write_text(json.dumps(patch)+'\n')
    return v
G=e.grid(cut,q)
g=e.gram(G,N)
print("receivers",len(G),"N",N,"base_peak",g[:,0,0].max(),flush=True)
x=np.zeros(e.n)
for r in range(depth+1):
    if r==0:
        v=solve(g,0,10,x)
        if v is not None:
            v=output('coarse',v)
            print('coarse delta',e.W@v,'limit=10 margin=0',flush=True)
    x=solve(g,margin/1e6,.65,x)
    if x is None:
        print("infeasible within search parameters")
        break
    v=output('r%d'%r,x)
    z=np.r_[1,v/1e5]
    risk=(g@z)@z
    print('step',r,len(G),'delta',e.W@v,'peak',risk.max(),'at',G[risk.argmax()],
          'seconds',round(time.monotonic()-start,2),flush=True)
    if r==depth:break
    d=q*2**(r+1)
    pick=[]
    for i in np.argsort(-risk):
        if len(pick)>=max(35,e.n) or risk[i]<1-(margin+120)/1e6:break
        if not pick or np.min(np.max(np.abs(G[pick]-G[i]),axis=1))>=1.8/d:
            pick.append(i)
    if not pick:break
    moves=np.array([(i,j) for i in (-1,0,1) for j in (-1,0,1)])/d
    cand=(G[pick,None,:]+moves).reshape(-1,2)
    cand=cand[(cand[:,0]>=0)&(cand[:,0]<=cand[:,1])&(cand[:,1]<=96)]
    new=np.array(sorted(set(map(tuple,cand[clock(cand)>=cut]))-set(map(tuple,G))))
    if not len(new): break
    g=np.concatenate([g,e.gram(new,max(N,1024))])
    G=np.vstack([G,new])
