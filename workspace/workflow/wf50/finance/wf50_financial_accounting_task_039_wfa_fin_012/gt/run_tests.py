"""Run question 39 and display its independent 45/45/10 component points."""
from pathlib import Path
import argparse
import contextlib
import json
import runpy
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--python', type=Path)
    parser.add_argument('--evidence-dir', type=Path)
    args = parser.parse_args()
    evidence = args.evidence_dir.resolve() if args.evidence_dir else Path(tempfile.mkdtemp(prefix='wf50-fin39-'))
    try:
        private = Path(__file__).resolve().parent
        with contextlib.redirect_stdout(sys.stderr):
            scores = runpy.run_path(str(private / 'grader.py'))['grade'](
                workspace_path=str(args.workspace.resolve()), python_executable=args.python,
                evidence_dir=evidence)
        file = evidence / 'outcome.json'
        if file.is_file():
            outcome = json.loads(file.read_text(encoding='utf-8'))
            parts = outcome['diagnostics']['parts']
            full = outcome['full_success']
        else:
            config = json.loads((private / 'score-contract.json').read_text(encoding='utf-8'))
            parts = [{'id': k, 'weight_points': w, 'pass_rate': 0.0, 'earned_points': 0.0}
                     for k, w in config['quality_weights'].items()]
            full = False
        print(json.dumps({'status': 'graded', 'scores': scores,
                          'quality_score_100': scores['overall_score'] * 100,
                          'parts': parts, 'full_success': full, 'evidence': str(evidence)}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'evaluation_error', 'error': str(exc)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
