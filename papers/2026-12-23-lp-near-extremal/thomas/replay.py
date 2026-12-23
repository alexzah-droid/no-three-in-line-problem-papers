"""Check historical metadata or replay the nine unpruned-root exclusions on T148."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUDGETS = (2, 3, 5, 6, 8, 9, 10, 11, 12)
SOURCE_V4 = '9f0edf57410c7136d9c00f52d485588a4bc41ecf55ce9c4c2c4f5a743fba497b'
SOURCE_V5 = 'fe59bcf229d015b13dd67666f3a82d573bb60e05ca0b96a8d66f382cc8013768'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records():
    data = json.loads((HERE/'exclusions.json').read_text())
    if not (data['input']=='T148.txt' and data['input_sha256']==sha(HERE/'T148.txt')
            and data['solver_commit']=='155c8658c07c3ecf1d8cd98222f36804f9e5f647'
            and data['solver_sha256']==SOURCE_V4
            and sha(HERE.parent/'code/lemma2_solver_v2.cpp')==SOURCE_V5):
        raise ValueError('unexpected input or solver source')
    rows = data['records']
    hist = json.loads((HERE/'local.json').read_text())['geometry']['blockers']
    if len(rows)!=len(BUDGETS):
        raise ValueError('exclusion count')
    for k, (r, row) in enumerate(zip(BUDGETS, rows), 1):
        m = sum(c for b,c in hist.items() if int(b)<=r)
        if (row['r'],row['target_k'],row['Pr_size'],row['result'],row['solutions']) != (r,k,m,'UNSAT',[]):
            raise ValueError(('wrong exclusion',k))
        if m and not (row['total_pairs']==m*(m-1)//2 and 0<=row['compat_edges']<=row['total_pairs']):
            raise ValueError(('graph size',k))
    print('T148: nine exclusion records checked for provenance, support and status')
    return rows


def replay(exe, work, first, last):
    rows = records()
    for k in range(first,last+1):
        r = BUDGETS[k-1]
        path = work/f'k{k}.json'
        if path.exists():
            raise FileExistsError(path)
        cmd = [str(exe), str(HERE/'T148.txt'), str(r), str(k), '1', str(path), '75']
        p = subprocess.run(cmd, check=True, text=True, capture_output=True)
        data = json.loads(path.read_text())
        if (data['r'],data['target_k'],data['result'],data['solutions'])!=(r,k,'UNSAT',[]) or 'RESULT UNSAT' not in p.stdout:
            raise ValueError((k, data))
        # The graph and its peeled vertex set are independent of tie breaking.
        for key in ('Pr_size','compat_edges','total_pairs','core_size'):
            if data.get(key)!=rows[k-1].get(key):
                raise ValueError(('graph mismatch',k,key))
        print(k,r,data['result'],data.get('nodes',0),data['elapsed_sec'],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('solver', type=Path, nargs='?')
    parser.add_argument('work', type=Path, nargs='?')
    parser.add_argument('--records-only', action='store_true')
    parser.add_argument('--first', type=int, default=1)
    parser.add_argument('--last', type=int, default=9)
    args = parser.parse_args()
    if args.records_only:
        if args.solver or args.work:
            parser.error('no solver or output directory expected with --records-only')
        records()
    else:
        if not (args.solver and args.work and 1<=args.first<=args.last<=9):
            parser.error('supply solver and work, with 1 <= first <= last <= 9')
        replay(args.solver.resolve(),args.work,args.first,args.last)
