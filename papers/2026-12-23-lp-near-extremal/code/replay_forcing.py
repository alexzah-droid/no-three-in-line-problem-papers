"""Re-solve all ten uniqueness models, failing on a timeout or alternative solution."""
from pathlib import Path
import runpy
import argparse

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workers", type=int, default=1)
    cli.add_argument("--timeout", type=float, default=300.0)
    args = cli.parse_args()
    checks = runpy.run_path(str(Path(__file__).with_name("verify_all.py")))
    boards = checks["load_all_boards"]()
    checks["suite6"](boards, checks["suite1"](boards), True, args.workers, args.timeout)
