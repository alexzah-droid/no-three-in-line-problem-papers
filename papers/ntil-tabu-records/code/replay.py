"""Re-run the recorded successful construction stages from local inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
JOBS = json.loads((ROOT/"data/jobs.json").read_text())


def invoke(cmd, expected_step):
    out = subprocess.run(list(map(str,cmd)), cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True).stdout
    hits = re.findall(r"\bstep=(\d+)",out)
    if (int(hits[-1]) if hits else 0) != expected_step:
        raise RuntimeError(f"Unexpected stopping step {hits}, expected {expected_step}")


def replay(job, binaries):
    n,k,t = job["n"],job["k"],job["step"]
    with tempfile.TemporaryDirectory() as work:
        out = Path(work)/"case"
        source = job["input"]
        if n == 151:
            invoke([binaries/"sym_tabu",151,2,268,267,0,out,job["rotation_seed"],
                    job["rotation_step"],268],job["rotation_step"])
            source = Path(work)/"case_clean_n151_k268.rle"
        invoke([binaries/"asym_tabu",source,n,k,0,out,job["seed"],t,k],t)
        p = Path(work)/f"case_n{n}_k{k}.rle"
        reference, = (ROOT/"data/records").glob(f"n{n}_k{k}_*.rle")
        if p.read_bytes() != reference.read_bytes():
            raise ValueError(f"{n} differs from archive")
        return f"{n} {k} {job['seed']} {t} {sha256(p.read_bytes()).hexdigest()}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bin_dir", type=Path)
    parser.add_argument("--size", type=int, choices=[j["n"] for j in JOBS])
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    binaries = args.bin_dir.resolve()
    cases = [j for j in JOBS if args.size in (None,j["n"])]
    print("n k seed step sha256")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for line in pool.map(lambda j:replay(j,binaries),cases):
            print(line,flush=True)
    print(f"Byte-identical files: {len(cases)}")


if __name__=="__main__":
    main()
