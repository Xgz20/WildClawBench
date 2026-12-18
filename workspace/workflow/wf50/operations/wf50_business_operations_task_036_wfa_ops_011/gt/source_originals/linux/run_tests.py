"""Run this case's native scorer against a completed results/project tree."""
from pathlib import Path
import argparse
import contextlib
import json
import runpy
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    try:
        with contextlib.redirect_stdout(sys.stderr):
            scorer = runpy.run_path(str(Path(__file__).with_name('grader.py')))
            scores = scorer['grade'](workspace_path=str(args.workspace.resolve()))
        print(json.dumps({'status': 'graded', 'scores': scores}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'evaluation_error', 'error': f'{type(exc).__name__}: {exc}'}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
