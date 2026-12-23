"""Cross-check all 72 decisions on the full four-by-four example by brute force."""
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

S = {(0,0),(0,2),(1,2),(1,3),(2,0),(2,1),(3,1),(3,3)}
outside = set(product(range(4),repeat=2))-S

def valid(P):
    return all((a-x)*(d-y)!=(b-y)*(c-x)
               for (x,y),(a,b),(c,d) in combinations(P,3))

with tempfile.TemporaryDirectory() as work:
    src = Path(work,'input.txt')
    dst = Path(work,'output.json')
    src.write_text(''.join(f'{x} {y}\n' for x,y in sorted(S)))
    for k in range(1,9):
        optimum = min((r for r in range(9) for A in combinations(outside,k)
                       for R in combinations(S,r) if valid((S-set(R))|set(A))),default=9)
        for r in range(9):
            subprocess.run([sys.argv[1],str(src),str(r),str(k),'1',str(dst),'4'],
                           check=True,stdout=subprocess.DEVNULL)
            data = json.loads(dst.read_text())
            dst.unlink()
            if data['result']!=('SAT' if r>=optimum else 'UNSAT'):
                raise ValueError((k,r,optimum,data))
            if r>=optimum:
                sol, = data['solutions']
                A,R = (set(map(tuple,sol[key])) for key in ('A','R'))
                if not (len(A)==k and A<=outside and R<=S and len(R)<=r and valid((S-R)|A)):
                    raise ValueError(sol)
print('G4: 72/72 decisions agree with direct enumeration. SAT witnesses checked.')
