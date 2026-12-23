"""Verify T148 certificates without a solver or a search log."""
import argparse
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
    args = parser.parse_args()
    run('replay.py', '--records-only')
    run('local.py', '--witnesses')
    run('structure.py')
    run('thomas_lp.py', *(['--exhaustive'] if args.exhaustive else []))
    run('core.py')
    print('T148 certificates passed. Search completeness requires the separate replays.')
