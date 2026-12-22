"""Look for overlooked peaks. Results are numerical diagnostics only."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import numpy as np
import explore as e
cut=int(sys.argv[1])
for i,j,h in json.loads(Path(sys.argv[2]).read_text()):
    e.Y[i,j]+=h/1e5
    e.Y[j,i]=e.Y[i,j]
e.n=0
e.idx=np.zeros_like(e.Y,dtype=np.int32)
def assess(p,N,k):
    r=e.gram(p,N)[:,0,0]
    print('tested',len(p),'N',N,'peak',r.max(),'at',p[r.argmax()],flush=True)
    return p[np.argsort(-r)[:k]]
p=assess(e.grid(cut,4),512,80)
for step,N,k in [(8,1024,50),(16,1536,35),(32,2048,25),(64,4096,18),(128,8192,10)]:
    z=np.unique((p[:,None,:]+np.array([(x,y) for x in (-1,0,1) for y in (-1,0,1)])/step).reshape(-1,2),axis=0)
    z=z[(z[:,0]<=z[:,1])&(z[:,1]<=96)]
    p=assess(z,N,k)
print('final',p.tolist())
