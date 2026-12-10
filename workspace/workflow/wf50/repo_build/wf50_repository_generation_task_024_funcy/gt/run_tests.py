"""Run the Windows-native scorer for this case; no Docker or AI judge."""
from pathlib import Path
import argparse
import contextlib
import json
import runpy
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--python',type=Path)
    parser.add_argument('--evidence-dir',type=Path)
    args=parser.parse_args()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            result=runpy.run_path(str(Path(__file__).with_name('grader.py')))['grade'](
                workspace_path=str(args.workspace.resolve()),python_executable=args.python,evidence_dir=args.evidence_dir)
        print(json.dumps({'status':'graded','scores':result},ensure_ascii=False));return 0
    except Exception as exc:
        print(json.dumps({'status':'evaluation_error','error':str(exc)},ensure_ascii=False));return 2


if __name__=='__main__':sys.exit(main())
