"""Decode the two 74-square records of the cited external archive."""
import hashlib
from pathlib import Path
import runpy
import sys

payload = Path(sys.argv[1]).read_bytes()
expected = '40951f87a20bc206462bdd531f55c85a1ef0616e13dae857cf6afd141cbee8a0'
if hashlib.sha256(payload).hexdigest() != expected:
    raise ValueError('Different all_known_solutions snapshot')
boards = runpy.run_path(str(Path(__file__).with_name('verify_all.py')))['load_all_boards']()
alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#$%&@?!()[]<>'
lines = payload.split(b'\n')
for row,key in enumerate(('F74_0','F74_1'),431023):
    record = lines[row-1].decode('ascii')
    if len(record)!=149 or record[0]!='o':
        raise ValueError(row)
    coords = sorted((i//2,alphabet.index(c)) for i,c in enumerate(record[1:]))
    if coords!=boards[key][1]:
        raise ValueError(key)
    print(row,key,'all 148 coordinates agree')
