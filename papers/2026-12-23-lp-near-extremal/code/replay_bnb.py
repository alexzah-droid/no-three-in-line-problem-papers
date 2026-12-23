"""Replay the ten-board exclusions. For the other nine tests see thomas/replay.py."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import runpy

ROOT = Path(__file__).resolve().parents[1]
# Successive entries are the budgets for k=1,2,... in the deletion-cost table,
# followed by the additional exclusions needed for the radius bounds.
BUDGETS = {"C148": [1,3,4,6,7,8,10,11,12],
           "F74_0_emb_0_0": [1,3,5,6,8,9,10,11,12],
           "F74_1_emb_0_0": [1,3,5,6,8,9,11,12]}

LARGE = {"D90":10, "P90":11, "D92":10, "P92":11, "D94":11, "D96":10, "D98":11}
for label, bound in LARGE.items():
    BUDGETS[label] = list(range(bound))

def run(job):
    name, k, r = job
    n = int(name[1:]) if name in LARGE else 75
    data = Path("data", name + ".txt")
    with tempfile.TemporaryDirectory() as work:
        result = Path(work, "result.json")
        cmd = [binary, str(data), str(r), str(k), "1", str(result), str(n)]
        proc = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, OMP_NUM_THREADS="1"),
                              capture_output=True, check=True, text=True)
        record = json.loads(result.read_text())
        if (record["result"], record["r"], record["target_k"]) != ("UNSAT",r,k) or record.get("solutions") or "RESULT UNSAT" not in proc.stdout:
            raise RuntimeError((job,record))
        elapsed = record.pop("elapsed_sec")
        record["input"] = str(data)
        record["sha256"] = hashlib.sha256((ROOT/data).read_bytes()).hexdigest()
        record["grid_n"] = n
        print(name, k, r, record["result"], record.get("nodes",0), elapsed, flush=True)
        return record

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("solver", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args()
    binary = str(args.solver.resolve(strict=True))
    boards = runpy.run_path(str(ROOT / "code/verify_all.py"))["load_all_boards"]()
    for name in LARGE:
        coords = (ROOT / "data" / (name+".txt")).read_text()
        if coords != "".join(f"{x} {y}\n" for x,y in sorted(boards[name][1])):
            raise ValueError(f"{name} text input differs from RLE")
    tasks = [(s,k,r) for s,rs in BUDGETS.items() for k,r in enumerate(rs,1)]
    tasks.sort(key=lambda t:(-t[2],-t[1]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run, tasks))
    args.output.write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    print(f"All {len(results)} exclusion searches returned UNSAT.")
