#!/usr/bin/env python3
"""Command-line entry point. Every run writes to a new directory."""
import argparse
import hashlib
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
if not __debug__:
    raise SystemExit("Run without -O")
sys.dont_write_bytecode = True


def manifest():
    entries = (DATA / "SHA256SUMS").read_text().splitlines()
    for entry in entries:
        digest, name = entry.split()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Local checksum mismatch: {name}")
    print("OK local SHA256", len(entries), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["strict", "strict-sample", "quick", "smoke", "refined", "parent", "tails", "base", "full", "legacy-full"])
    parser.add_argument("--source", type=Path, help="Local copy of lower-bound-1.5682883")
    parser.add_argument("--threads", type=int, default=2, choices=range(1, 5))
    parser.add_argument("--work-root", type=Path, help="Existing, writable parent for a new run directory")
    args = parser.parse_args()
    manifest()
    sys.path.insert(0, str(ROOT / "code" / "lib"))
    import audit
    import prepare
    from controls import controls
    try:
        work = Path(tempfile.mkdtemp(prefix="mod17-", dir=args.work_root)).resolve()
    except OSError as err:
        parser.error(f"--work-root {args.work_root or '(system temp)'}: {err.strerror}")
    print("WORK", work, flush=True)
    prepare.prepare(args.source, work)
    audit.run(work)
    controls(work)
    sys.stdout.flush()
    all_trees = ("y7", "y77", "base")
    strict = {"strict": all_trees, "full": all_trees, "strict-sample": all_trees,
              "base": ("base",), "refined": ("y7",), "parent": ("y77",),
              "tails": ("y7", "y77")}
    if args.mode in strict:
        import trace as replay
        for label in strict[args.mode]:
            replay.run(work, label, args.threads, sample=args.mode == "strict-sample")
        print("DONE", args.mode)
        return
    modes = {"quick": (), "smoke": ("y7", "y77"), "legacy-full": all_trees}
    files = {"base": ("base/m83_verify_int128.cpp", "base/m85_p17_cert_final_96.dat",
                      work / "base/replays/h4_ubsan_32t_replay.log"),
             "y77": ("verify77.cpp", "y77.dat", DATA / "logs/y77.log"),
             "y7": ("verify7.cpp", "y7.dat", DATA / "logs/y7.log")}
    for label in modes[args.mode]:
        cpp, dat, reference = files[label]
        exe = work / ("run-"+label)
        subprocess.run([os.environ.get("CXX", "clang++"), "-std=c++20", "-O3",
                        "-ftrapv", "-pthread", cpp, "-o", str(exe)], cwd=work, check=True)
        d, ns, *_ = audit.SPECS[label]
        # Never continue past the certified range on a divergent run.
        stop = audit.SPECS[label][5]
        # M83 doubles the last N up to 16384 after a supplied schedule ends.
        if label == "base":
            ns = ns[:-1]
        smoke = args.mode == "smoke"
        cmd = [str(exe), dat, str(args.threads), str(d), str(ns[0]), str(d if smoke else stop),
               "--schedule", ",".join(map(str, ns))]
        log = work / (label+".log")
        print("RUN", *cmd, flush=True)
        start = time.monotonic()
        with log.open("x") as out:
            run = subprocess.run(cmd, cwd=work, stdout=out)
        print("elapsed seconds", round(time.monotonic()-start, 3), flush=True)
        got = audit.normalize(log)
        ref = audit.normalize(reference)
        if smoke:
            audit.smoke_result(label, got, ref, run.returncode)
            print("OK first level only, expected INCOMPLETE", label)
        else:
            assert run.returncode == 0, f"Replay exit {run.returncode}: {log}"
            audit.compare_replay(got, ref)
            audit.tree(label, got)
            print("PASS replay matches all non-timing lines", label, flush=True)
    print("DONE", args.mode)


if __name__ == "__main__":
    main()
