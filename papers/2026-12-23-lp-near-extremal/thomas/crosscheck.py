"""Cross-check the optimal families with the paper's separate graph-based DFS."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def orbit(a):
    for _ in range(4):
        yield tuple(sorted(map(tuple,a)))
        a = [(74-y, x) for x,y in a]


def run(paper, work):
    src = (paper/'code/lemma2_solver_v2.cpp').read_bytes()
    if hashlib.sha256(src).hexdigest() != 'fe59bcf229d015b13dd67666f3a82d573bb60e05ca0b96a8d66f382cc8013768':
        raise ValueError('unexpected solver version')
    old = set(tuple(map(int, row.split())) for row in Path('T148.txt').read_text().splitlines())
    if not all(set(row) == old for row in orbit(old)):
        raise ValueError('not C4-invariant')
    # Rotate any solution so its earliest vertex over all rotations
    # occurs in it. That root cannot have an earlier rotated image.
    marker = '            if ((int)c_fwd[i].size() < target_k - 1) {'
    insert = """
            bool earlier=false;
            for (int j=0;j<i;++j) {
                Pt p=Cpts[i];
                for (int turn=0;turn<3;++turn) {
                    p={74-p.y,p.x};
                    if (p.x==Cpts[j].x && p.y==Cpts[j].y) earlier=true;
                }
            }
            if (earlier) continue;
"""
    code = src.decode()
    if code.count(marker)!=1:
        raise ValueError('unexpected root loop')
    target = work/'rotated.cpp'
    with target.open('x') as out:
        out.write(code.replace(marker,insert+marker))
    exe = work/'rotated'
    subprocess.run(['c++','-O3','-std=c++17',str(target),'-o',str(exe)],check=True)
    for k in (7,8):
        r = k+4
        path = work/f'cross{k}.json'
        if path.exists():
            raise FileExistsError(path)
        subprocess.run([str(exe),'T148.txt',str(r),str(k),'1000',str(path),'75'],check=True)
        data = json.loads(path.read_text())
        if not (data['result']=='SAT' and 0<len(data['solutions'])<1000):
            raise ValueError('no solutions or search cap reached')
        family = set()
        for row in data['solutions']:
            family.update(orbit(row['A']))
        print('expanded', k, len(family), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paper', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    run(args.paper,args.work.resolve())
