"""Run weighted Windows scoring and display module points; no AI judge."""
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
    evidence = args.evidence_dir.resolve() if args.evidence_dir else Path(tempfile.mkdtemp(prefix='wf50-score-'))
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
            parts = [{'id': p['id'], 'name': p['name'], 'weight_points': p['weight_points'],
                      'total': len(p['expected_nodeids']), 'passed': 0, 'pass_rate': 0.0,
                      'earned_points': 0.0} for p in config['weighted_parts']]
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
