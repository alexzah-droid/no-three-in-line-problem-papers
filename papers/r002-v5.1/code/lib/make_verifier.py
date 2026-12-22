"""Generate a stage-B continuation of DualverseAI M83 in the style of Prellberg's patch.py."""
from pathlib import Path
from hashlib import sha256
import sys
if not __debug__: raise RuntimeError("Disable -O")
p=Path(sys.argv[1])
assert sha256(p.read_bytes()).hexdigest()=='27e51d1f164eae279a32493dc6ded58fabad8945cc5d5dab96599760c8e8c42a'
cut=int(sys.argv[2])
assert 1960002<=cut<2156940
src=p.read_text()
for old,new in [
    ('constexpr int K=96;', 'constexpr int K=192;'),
    ('grid size must be 96','grid size must be 192'),
    ('int mask=F.seeds ? 3 : 2;\n        I total_roots','int mask=2;\n        I total_roots'),
    ('state.jobs.push_back({x,y,u,mask});', 'if (maximum(F.get(x,y,u,d).t)>I(%d)*d) state.jobs.push_back({x,y,u,mask});'%cut),
    ('bool pass=r.num<r.den;', 'bool pass=r.num*1000000000LL<r.den*999999999LL;'),
    ('PASS lattice','PASS subcells B cut %d'%cut)]:
    assert src.count(old)==1,old
    src=src.replace(old,new)
with Path(sys.argv[3]).open('x') as out:out.write(src)
