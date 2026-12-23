"""Deterministic pruning with prescribed cyclic orders, independent of prefix scores."""
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
START = {'C148':111,'F74_1':145,'D90':127,'P92':149,'D94':152,'D96':153}


def reconstruct(boards,propagate,lines):
    result = {}
    for key,j in START.items():
        n,pts = boards[key]
        old = set(pts)
        pts = sorted(old)
        def closure(c):
            return propagate(n,len(old),c,lines[key])[0]
        core = old.copy()
        for p in pts[j:]+pts[:j]:
            if closure(core-{p})==old:
                core.remove(p)
        if closure(core)!=old:
            raise ValueError(key)
        gains = []
        for p in sorted(core):
            recovered = closure(core-{p})
            if not core-{p}<=recovered<old:
                raise ValueError((key,p))
            gains.append(len(recovered)-len(core)+1)
        result[key] = dict(start=j,size=len(core),points=sorted(map(list,core)),gains=gains)
        print(f'  {key}: start {j}, core {len(core)}, partial cascades {sum(v>0 for v in gains)}')
    return result


if __name__=='__main__':
    core = runpy.run_path(str(ROOT/'code/verify_all.py'))
    boards = core['load_all_boards']()
    lines = {k:core['precompute_pair_lines'](*boards[k]) for k in START}
    result = reconstruct(boards,core['deterministic_propagate'],lines)
    with Path(sys.argv[1]).open('x') as out:
        json.dump(result,out,separators=(',',':'))
        out.write('\n')
