"""Run original WorkflowArena Python verifiers/rewards on a Windows scratch tree."""
from pathlib import Path
import argparse
import contextlib
import io
import json
import os
import re
import shutil
import sys
import traceback
from windows_path_loader import Loader
from fin39_score import apply_weights


def main():
    p = argparse.ArgumentParser();p.add_argument('--config', type=Path, required=True)
    p.add_argument('--tests', type=Path, required=True);p.add_argument('--project', type=Path, required=True)
    p.add_argument('--native', type=Path, required=True);p.add_argument('--logs', type=Path, required=True)
    a = p.parse_args();a.logs.mkdir(parents=True, exist_ok=True)
    config = json.loads(a.config.read_text(encoding='utf-8'))
    loader = Loader(a.tests, {'/logs/verifier': a.logs.as_posix(), '/workspace': a.project.as_posix(),
                              '/tests': a.tests.as_posix(), '/tmp': (a.logs/'tmp').as_posix()})
    (a.logs/'tmp').mkdir(exist_ok=True)
    loader.install();os.chdir(a.project)
    def execute(script, args):
        out = io.StringIO();err = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                loader.execute(a.tests/script, args)
            code = 0
        except BaseException as exc:
            code = exc.code if isinstance(exc, SystemExit) and isinstance(exc.code, int) else 1
            err.write(traceback.format_exc())
        (a.logs/(script+'.stdout.log')).write_text(out.getvalue(), encoding='utf-8')
        (a.logs/(script+'.stderr.log')).write_text(err.getvalue(), encoding='utf-8')
        return code
    details = a.logs/'details.json';family = config['score_family']
    def verifier(submission, output):
        if family == 'W1':
            return execute('grade_entry.py', [a.project/'state.db', submission, '--json', output])
        if family == 'W2':
            return execute('verify.py', ['--submission', submission, '--log-dir', a.logs])
        if family == 'W3':
            return execute('verify.py', [submission, '--json-out', output])
        if family == 'W4':
            return execute('verify.py', [submission, '--json', output])
        if family == 'W5':
            return execute('verify.py', ['--submission', submission, '--out', output])
        if family == 'W6':
            return execute('verify.py', ['--submission', submission, '--reference', a.tests/'reference', '--json', output])
        raise RuntimeError('Unsupported original score family: '+family)
    def run_original_entry(*args, **kwargs):
        submission = a.project/'submission'
        if family == 'W2':
            submission = a.project/'output/submission.json'
        elif family == 'W5':
            submission = submission/'judgment.json'
        code = verifier(submission, details)
        if code and family in {'W3','W5'}:
            original_logs = {p: p.read_bytes() for p in a.logs.glob('verify.py.*.log')}
            reference = a.tests/'reference' if family == 'W3' else a.tests/'controls/positive_gold.submission.json'
            gold = a.logs/'gold-check.json'
            check_code = verifier(reference, gold)
            for path, raw in original_logs.items():
                path.write_bytes(raw)
            if check_code or not json.loads(gold.read_text(encoding='utf-8'))['full_success']:
                return code
            args = ['--submission-error', a.logs/'verify.py.stderr.log'] if family == 'W3' else ['--submission-error']
            code = execute('reward.py', args)
        elif code == 0 and family in {'W3','W4','W5','W6'}:
            code = execute('reward.py', [details])
        if code:
            return code
        script = (a.tests/'test.sh').read_text(encoding='utf-8')
        form = re.search(r'normalize_score\.py\s+(\S+)', script)
        if form:
            code = execute('normalize_score.py', [form[1].strip('"\''), '0'])
        return code
    native = loader.execute(a.native, name='original_native_import')
    native['run'] = run_original_entry
    try:
        # The original function retains candidate-state checks, output aliases,
        # checkpoint budgets and exact score formulas. Only bash dispatch changes.
        scores, full, diagnostics = native['wfa_score'](config, a.project)
        if config.get('windows_score_version') == 'fin39-additive-v1':
            if config['source_id'] != 'WFA-FIN-012':
                raise RuntimeError('Question 39 weights applied to a different task')
            diagnostics['legacy_overall_score'] = scores['overall_score']
            scores, parts = apply_weights(scores, config)
            diagnostics.update(parts=parts, scoring_version='fin39-additive-v1',
                               quality_score_100=scores['overall_score']*100)
        outcome = {'status': 'graded', 'scores': scores, 'full_success': full, 'diagnostics': diagnostics}
    except KeyError as exc:
        original = json.loads(details.read_text(encoding='utf-8')) if details.exists() else {}
        if family == 'W2' and original.get('status') == 'missing_or_invalid_submission':
            outcome = {'status': 'graded', 'scores': {k: 0.0 for k in [*config['score_keys'], 'overall_score']},
                       'full_success': False, 'diagnostics': {'original_missing_submission': original}}
        else:
            outcome = {'status': 'infrastructure_error', 'error': repr(exc), 'traceback': traceback.format_exc()}
    except Exception as exc:
        outcome = {'status': 'infrastructure_error', 'error': repr(exc), 'traceback': traceback.format_exc()}
    outcome['path_transport'] = loader.receipts
    outcome['backend'] = 'windows-native'
    (a.logs/'outcome.json').write_text(json.dumps(outcome, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0 if outcome['status'] == 'graded' else 2


if __name__ == '__main__':
    sys.exit(main())
