"""Verify T148 certificates, optionally replaying both CP-SAT uniqueness tests."""
import argparse
from math import isfinite
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable, '-I', '-B', script, *args], cwd=HERE, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exhaustive', action='store_true',
                        help='also enumerate every maximal line for the global LP witness')
    parser.add_argument('--cp-sat', '--verify-cpsat', action='store_true')
    parser.add_argument('--cpsat-workers', type=int, default=1)
    parser.add_argument('--cpsat-timeout', type=float, default=120.0,
                        help='seconds per T148 seed')
    args = parser.parse_args()
    if args.cpsat_workers < 1 or not (isfinite(args.cpsat_timeout) and args.cpsat_timeout > 0):
        parser.error('expected a positive worker count and positive finite timeout')
    run('replay.py', '--records-only')
    run('local.py', '--witnesses')
    run('structure.py')
    run('thomas_lp.py', *(['--exhaustive'] if args.exhaustive else []))
    options = ['--cp-sat', '--cpsat-workers', str(args.cpsat_workers),
               '--cpsat-timeout', str(args.cpsat_timeout)] if args.cp_sat else []
    run('core.py', *options)
    print('T148 certificates passed. Search completeness requires the separate replays.')
