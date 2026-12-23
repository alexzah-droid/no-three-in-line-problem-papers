"""Reconstruct the two cited records. Optionally compare the complete snapshot."""
import hashlib
from pathlib import Path
import runpy
import sys

records = [
    (431023,'F74_0','1edbee7444e8fe3d9cae838f4da12fc5f7c4367ac1d5966d64d7731c45a56c1c'),
    (431024,'F74_1','47cf45fca9d8fb86dd7fd1f929952ea26c028c7374ad480e16d1e23caa8aa5f9'),
]
alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#$%&@?!()[]<>'
boards = runpy.run_path(str(Path(__file__).with_name('verify_all.py')))['load_all_boards']()
lines = None
if len(sys.argv)>1:
    payload = Path(sys.argv[1]).read_bytes()
    expected = '40951f87a20bc206462bdd531f55c85a1ef0616e13dae857cf6afd141cbee8a0'
    if hashlib.sha256(payload).hexdigest()!=expected:
        raise ValueError('Different all_known_solutions snapshot')
    lines = payload.split(b'\n')
for row,key,digest in records:
    pts = boards[key][1]
    record = 'o'+''.join(alphabet[y] for x,y in sorted(pts))
    raw = record.encode('ascii')
    if len(raw)!=149 or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(key)
    if lines is not None and lines[row-1]!=raw:
        raise ValueError(row)
    coords = sorted((i//2,alphabet.index(c)) for i,c in enumerate(record[1:]))
    if coords!=pts:
        raise ValueError(key)
    print(row,key,'all 148 coordinates agree', 'with snapshot' if lines else '(record digest only)')
