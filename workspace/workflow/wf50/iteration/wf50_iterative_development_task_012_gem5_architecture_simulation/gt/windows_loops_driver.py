"""Frozen-checkpoint, module-weighted LoopsBench scoring on native Windows."""
from pathlib import Path
import argparse
import ast
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from windows_path_loader import Loader


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class CheckpointRecorder:
    def __init__(self):
        self.collected = []
        self.reports = {}
        self.collection_errors = []

    def pytest_collection_modifyitems(self, items):
        self.collected = [item.nodeid for item in items]

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append({'nodeid': report.nodeid, 'error': str(report.longrepr)})

    def pytest_runtest_logreport(self, report):
        self.reports.setdefault(report.nodeid, {})[report.when] = report.outcome

    def passed(self):
        return sorted(node for node, phases in self.reports.items()
                      if all(phases.get(p) == 'passed' for p in ('setup', 'call', 'teardown')))


def run_unit(a, config):
    """Keep original assertions; only translate paths and isolate collection."""
    import pytest
    bash = shutil.which('bash') or r'C:\Program Files\Git\bin\bash.exe'
    if not Path(bash).is_file():
        raise RuntimeError('Git for Windows Bash is required')
    upstream = a.logs / 'trusted-upstream'
    shutil.copytree(a.private / 'upstream', upstream)
    manifest = json.loads((a.private / 'test_manifest.json').read_text(encoding='utf-8'))
    for row in manifest['assets']:
        if row['path'].startswith('upstream/'):
            target = upstream / row['path'].removeprefix('upstream/')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(a.private / 'hidden_tests' / row.get('storage_path', row['path']), target)
    tests = a.logs / 'tests'
    shutil.copytree(upstream / 'tests', tests)
    mapping = {'/opt/test-venv/bin/python': sys.executable.replace('\\', '/'),
               '/__astudio_logs': a.logs.as_posix(), '/__astudio_upstream': upstream.as_posix(),
               '/workspace': a.project.as_posix(), '/tests': tests.as_posix(),
               '/app': a.project.as_posix(), '/tmp': (a.logs / 'tmp').as_posix()}
    (a.logs / 'tmp').mkdir()
    loader = Loader(tests, mapping)
    receipts = []
    for path in tests.rglob('*.py'):
        raw = path.read_bytes()
        tree = ast.parse(raw)
        changes = []

        class Paths(ast.NodeTransformer):
            def visit_Constant(self, node):
                if isinstance(node.value, str):
                    for old, new in mapping.items():
                        if node.value == old or node.value.startswith(old + '/'):
                            changes.append({'line': node.lineno, 'original': node.value,
                                            'mapped': new + node.value[len(old):]})
                            return ast.copy_location(ast.Constant(new + node.value[len(old):]), node)
                return node

        tree = Paths().visit(tree)
        if changes:
            import hashlib
            receipts.append({'path': str(path), 'source_sha256': hashlib.sha256(raw).hexdigest(),
                             'replacements': changes})
            path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + '\n', encoding='utf-8')
    scripts = Path(sys.executable).parent
    alias = scripts / 'python3.exe'
    if not alias.exists():
        shutil.copyfile(sys.executable, alias)
    git_root = Path(bash).parent.parent
    os.environ.update(WORKSPACE=a.project.as_posix(), WORK_DIR=a.project.as_posix(),
                      RESULTS_FILE=(a.project / 'results.json').as_posix(), PYTHONUTF8='1',
                      PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(a.project), PIP_NO_INDEX='1',
                      PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    os.environ.pop('PYTEST_ADDOPTS', None)
    os.environ['PATH'] = os.pathsep.join([str(scripts), str(Path(bash).parent),
                                        str(git_root / 'usr/bin'), os.environ.get('PATH', '')])
    os.chdir(a.project)
    sys.path.insert(0, str(a.project))
    original_run = subprocess.run
    shell_receipts = []

    def transported_run(command, *args, **kwargs):
        temporary = None
        if isinstance(command, (tuple, list)) and command:
            command = list(map(str, command))
            if Path(command[0]).name.lower() in {'bash', 'bash.exe'}:
                command[0] = str(bash)
                if len(command) > 2 and command[1] in {'-c', '-lc'}:
                    command[2] = command[2].replace('/workspace', a.project.as_posix()).replace('/app', a.project.as_posix())
                elif len(command) > 1:
                    script = Path(command[1])
                    if not script.is_absolute():
                        script = Path(kwargs.get('cwd', a.project)) / script
                    if script.is_file():
                        source = script.read_text(encoding='utf-8')
                        translated = source.replace('/workspace', a.project.as_posix()).replace('/app', a.project.as_posix())
                        if translated != source:
                            f = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                                            prefix='.windows-launch-', suffix='.sh',
                                                            dir=script.parent, delete=False)
                            with f:
                                f.write(translated)
                            temporary = Path(f.name)
                            command[1] = str(temporary)
                            shell_receipts.append({'source': str(script), 'path_prefixes_only': True})
        try:
            return original_run(command, *args, **kwargs)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()

    subprocess.run = transported_run
    native = loader.execute(a.private / 'native.py', name='original_native_import')
    recorder = CheckpointRecorder()
    ini = a.logs / 'pytest.ini'
    ini.write_text('[pytest]\n', encoding='utf-8')

    def execute_original(command, cwd, timeout, **kwargs):
        if 'pytest' not in command:
            raise RuntimeError('Unexpected provisioning command')
        out, err = io.StringIO(), io.StringIO()
        start = command.index('pytest') + 1
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = int(pytest.main([*command[start:], '--rootdir=' + str(tests),
                                   '-c', str(ini), '--noconftest'], plugins=[recorder]))
        (a.logs / 'pytest.stdout.log').write_text(out.getvalue(), encoding='utf-8')
        (a.logs / 'pytest.stderr.log').write_text(err.getvalue(), encoding='utf-8')
        return code

    native['run'] = execute_original
    unit_config = {**config, 'unit_ids': [a.unit]}
    values, full, diagnostics = native['loops_score'](unit_config, a.project)
    result = {'status': 'graded', 'unit': a.unit, 'original_acceptance': full,
              'collected': recorder.collected, 'passed': recorder.passed(),
              'reports': recorder.reports, 'collection_errors': recorder.collection_errors,
              'diagnostics': diagnostics, 'trusted_test_path_transport': receipts,
              'shell_path_transport': shell_receipts}
    dump(a.logs / 'unit-result.json', result)
    return 0


def weighted_result(config, unit_results):
    parts, scores = [], {}
    strict = True
    if sum(part['weight_points'] for part in config['weighted_parts']) != 100:
        raise ValueError('Module weights must sum to 100')
    for part in config['weighted_parts']:
        expected = set(part['expected_nodeids'])
        if not expected or len(expected) != len(part['expected_nodeids']):
            raise ValueError('Empty or duplicate frozen checkpoint inventory')
        actual = unit_results[part['id']]
        passed = expected.intersection(actual.get('passed', []))
        # Missing, skipped, failed and collection-error checkpoints all remain
        # in the frozen denominator. Unexpected identities earn no credit.
        rate = len(passed) / len(expected)
        complete = (rate == 1 and actual.get('original_acceptance', False)
                    and set(actual.get('collected', [])) == expected
                    and not actual.get('collection_errors'))
        strict = strict and complete
        scores['part_' + part['id']] = rate
        parts.append({'id': part['id'], 'name': part['name'], 'weight_points': part['weight_points'],
                      'passed': len(passed), 'total': len(expected), 'pass_rate': rate,
                      'earned_points': part['weight_points'] * rate, 'complete': complete,
                      'missing_or_not_passed': sorted(expected - passed),
                      'unexpected_collected': sorted(set(actual.get('collected', [])) - expected),
                      'collection_errors': actual.get('collection_errors', []),
                      'execution_status': actual.get('status', 'unknown')})
    points = sum(part['earned_points'] for part in parts)
    scores.update(native_acceptance=float(strict), overall_score=points / 100)
    return {'status': 'graded', 'backend': 'windows-native', 'scoring_version': 'loops-weighted-v2',
            'scores': scores, 'quality_score_100': points, 'full_success': strict,
            'diagnostics': {'parts': parts, 'frozen_denominator': True,
                            'independent_module_processes': True}}


def run_all(a, config):
    import pytest  # Missing scorer dependencies are infrastructure errors.
    results = {}
    deadline = time.monotonic() + config['test_timeout_seconds']
    for part in config['weighted_parts']:
        logs = a.logs / part['id']
        logs.mkdir()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            results[part['id']] = {'status': 'task_test_timeout', 'passed': []}
            continue
        with tempfile.TemporaryDirectory(prefix='wf50-part-', ignore_cleanup_errors=True) as temp:
            project = Path(temp) / 'project'
            shutil.copytree(a.project, project, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', '.git', '.venv'))
            command = [sys.executable, '-X', 'utf8', '-B', str(Path(__file__).resolve()),
                       '--private', str(a.private), '--project', str(project), '--logs', str(logs),
                       '--unit', part['id']]
            env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONDONTWRITEBYTECODE='1')
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            try:
                stdout, stderr = process.communicate(timeout=max(1, remaining))
            except subprocess.TimeoutExpired:
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True, timeout=30)
                else:
                    process.kill()
                stdout, stderr = process.communicate(timeout=30)
                results[part['id']] = {'status': 'task_test_timeout', 'passed': []}
            else:
                file = logs / 'unit-result.json'
                if file.is_file():
                    result = json.loads(file.read_text(encoding='utf-8'))
                    if result['status'] == 'infrastructure_error':
                        raise RuntimeError(result['error'])
                    results[part['id']] = result
                else:
                    results[part['id']] = {'status': 'candidate_process_failed', 'passed': [],
                                           'returncode': process.returncode}
            (logs / 'driver.stdout.log').write_bytes(stdout)
            (logs / 'driver.stderr.log').write_bytes(stderr)
    dump(a.logs / 'outcome.json', weighted_result(config, results))
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--private', type=Path, required=True)
    p.add_argument('--project', type=Path, required=True)
    p.add_argument('--logs', type=Path, required=True)
    p.add_argument('--unit')
    a = p.parse_args()
    a.private, a.project, a.logs = a.private.resolve(), a.project.resolve(), a.logs.resolve()
    a.logs.mkdir(parents=True, exist_ok=True)
    config = json.loads((a.private / 'score-contract.json').read_text(encoding='utf-8'))
    try:
        if a.unit:
            if a.unit not in config['unit_ids']:
                raise ValueError('Unknown module')
            return run_unit(a, config)
        return run_all(a, config)
    except Exception as exc:
        name = 'unit-result.json' if a.unit else 'outcome.json'
        dump(a.logs / name, {'status': 'infrastructure_error', 'error': str(exc),
                            'traceback': traceback.format_exc()})
        return 2


if __name__ == '__main__':
    sys.exit(main())
