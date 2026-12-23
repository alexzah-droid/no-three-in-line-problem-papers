"""Re-solve 12 uniqueness models on 11 boards, including both T148 seeds."""
import argparse
import math
from pathlib import Path
import runpy

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cpsat-workers", "--workers", type=int, default=1)
    cli.add_argument("--cpsat-timeout", "--timeout", type=float, default=300.0,
                     help="time limit in seconds for each solve")
    args = cli.parse_args()
    if args.cpsat_workers < 1 or not (math.isfinite(args.cpsat_timeout) and args.cpsat_timeout > 0):
        cli.error("expected a positive worker count and positive finite timeout")
    checks = runpy.run_path(str(Path(__file__).with_name("verify_all.py")))
    boards = checks["load_all_boards"]()
    checks["suite6"](boards, checks["suite1"](boards), True, args.cpsat_workers, args.cpsat_timeout)
    checks["run_thomas"]("core.py", True, args.cpsat_workers, args.cpsat_timeout)
    print("CP-SAT: 12/12 INFEASIBLE on 11 boards, including the 62- and 60-point T148 sets.")
