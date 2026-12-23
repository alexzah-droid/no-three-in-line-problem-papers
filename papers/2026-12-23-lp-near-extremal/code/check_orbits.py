"""Reconstruct retained orbits, candidate counts and incumbent geometry."""
import json
from pathlib import Path
import runpy

root = Path(__file__).resolve().parents[1]
core = runpy.run_path(str(root/'code/verify_all.py'))
check = core['check']
seed = core['load_rle'](root/'phase7/green80.rle')[1]
core['verify_t0'](80,seed)
trials = json.loads((root/'certificates/lns_and_polishing_summary.json').read_text())
solved = 0
rows = trials['c4_lns_padded_trials']
check(len(rows)==54)
for t in rows:
    n = t['n']
    h = n//2
    shift = h-40
    original = {(y+shift,x+shift) for x,y in seed}
    def orbit(i):
        x,y = divmod(i,h)
        return {(x,y),(n-1-y,x),(n-1-x,n-1-y),(y,n-1-x)}
    keep = set(t['kept_oids'])
    fixed = set().union(*(orbit(i) for i in keep))
    check(len(fixed)==4*len(keep)==4*t['keep_m'] and fixed<=original)
    blocked = set()
    for line in core['precompute_pair_lines'](n,sorted(fixed)).values():
        blocked.update(divmod(z,n) for z in line)
    candidates = {i for i in range(h*h) if not orbit(i)&blocked}
    check(len(candidates)==t['cand_orbs'],(t['n'],len(candidates),t['cand_orbs']))
    if len(candidates)>350:
        check(t['status']=='TOO_WIDE')
        continue
    chosen = set(t['selected_cand_oids'])
    check(chosen<=candidates and not chosen&keep)
    points = fixed.union(*(orbit(i) for i in chosen))
    check(len(points)==t['total_points']==4*t['total_orbits'])
    core['verify_t0'](n,sorted(points))
    solved += 1
check(solved==28 and len(trials['c4_lns_D88_trials'])==15)
print(f'{len(rows)} retained sets and candidate counts, {solved} valid incumbents. D88: 15 rows counted only. No optimality replay.')
