"""Real frozen inputs, test-only score receipts. No judge or candidate dispatch."""
from copy import deepcopy
from pathlib import Path
import shutil

import pytest

from src import cli_case_session, scoring_revision as rev, unified_reports as reports
from src.e2e.artifacts import inventory
from src.e2e import handoff
from src.e2e.common import atomic_json, digest, file_sha256, read_json
from src.e2e.dataset_assets import frozen_dataset
from src.utils.task_parser import parse_task_md
from tests.general_e2e.test_local_scoring_runtime import Fixture, RUNTIME


LIBRARY = 'general-work'
V6 = 'general-custom70-v6'
V7 = 'general-custom70-v7'
TASK = '01_Information_Search_Organization_task_004_luxun_national_character_source_comparison'


def release(version):
    return read_json(rev.REPO / 'eval_general_e2e/datasets/manifests' / (version + '.json'))


def dataset_identity(version):
    return {'id': version, 'digest': release(version)['dataset_digest']}


def selection():
    return {'library': LIBRARY, 'release': V7, 'digest': dataset_identity(V7)['digest']}


def materials(row):
    return {'workspace_exec_sha256': rev.path_digest(row['materials']['execution']['entries']),
            'ground_truth_sha256': rev.path_digest(row['materials']['private_scoring']['entries'])}


def reference(path):
    return {'path': str(path), 'sha256': file_sha256(path)}


@pytest.fixture(scope='module')
def documents(tmp_path_factory):
    root = tmp_path_factory.mktemp('general-work-revisions').resolve()
    for version in (V6, V7):
        manifest, members = frozen_dataset(rev.REPO, version, allow_archived_document=True)
        assert manifest == release(version)
        for member in members:
            if member.kind == 'file' and (member.path.endswith('/task.md') or
                                          member.path.startswith('tasks/' + TASK + '/')):
                file = root / version / member.path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(member.data)
        del members
    return root


@pytest.fixture
def upgraded(documents, tmp_path):
    case = Fixture(tmp_path, grading_type='hybrid', task_id=TASK)
    source = tmp_path / 'frozen'
    folder = documents / V6 / 'tasks' / TASK
    shutil.copytree(folder / 'private-scoring/gt', source / 'workspace/gt')
    shutil.copyfile(folder / 'task.md', source / 'task.md')
    before = inventory(source)
    task = parse_task_md(source / 'task.md')
    task['dataset_selection'] = {'release_id': V6, 'dataset_digest': dataset_identity(V6)['digest']}
    scope = cli_case_session._scoring_package(source, task, {
        'cli_dataset': LIBRARY, 'cli_dataset_release': V6, 'scoring_target': selection()}, tmp_path, case.identity)
    assert inventory(source) == before
    assert scope['dataset'] == dataset_identity(V6) and scope['scoring_revision'] == rev.binding(dataset_identity(V6), TASK, selection())[0]
    case.scoring_package = tmp_path / 'scoring.zip'
    atomic_json(case.unit_root / 'manifest.json', scope)
    atomic_json(case.execution_record, {**read_json(case.execution_record), 'dataset': scope['dataset']})
    initial = file_sha256(case.execution_record)
    attempt = case.prepare()
    assert file_sha256(case.execution_record) == initial
    assert RUNTIME.verify_attempt(attempt, require_runtime=False)['status'] == 'PASS'
    return attempt


def test_only_reviewed_private_files_change(upgraded, documents):
    target = documents / V7 / 'tasks' / TASK
    for f in ('task.md', 'contract.json'):
        actual = upgraded / 'private' / f
        assert actual.read_bytes() == (target / (f if f == 'task.md' else 'private-scoring/' + f)).read_bytes()
    assert {p.relative_to(upgraded / 'private/gt'): file_sha256(p)
            for p in (upgraded / 'private/gt').rglob('*') if p.is_file()} == {
        p.relative_to(target / 'private-scoring/gt'): file_sha256(p)
        for p in (target / 'private-scoring/gt').rglob('*') if p.is_file()}
    assert read_json(upgraded / 'attempt-manifest.json')['source']['scoring_revision'] == rev.binding(dataset_identity(V6), TASK, selection())[0]
    with pytest.raises(RUNTIME.ScoringRuntimeError, match='SCORING_REVISION_INVALID'):
        RUNTIME._check_scoring_revision(rev.binding(dataset_identity(V6), TASK, selection())[0], dataset_identity(V6), TASK, 'old', 'old', 'old')


def test_available_scoring_sources_use_frozen_execution_inputs():
    from src.case_catalog import index, same_execution_inputs

    group, = index(rev.REPO, LIBRARY, V7)['datasets']
    assert len(group['cases']) == 70
    assert all(V6 in case['scoring_sources'] for case in group['cases'])
    task = release(V7)['tasks'][0]
    for key in ('prompt_sha256', 'execution_contract_sha256', 'workspace_exec_sha256'):
        changed = deepcopy(task)
        changed['digests'][key] = 'a' * 64
        assert not same_execution_inputs(task, changed)


def test_no_other_release_or_task_is_rewritten(tmp_path):
    assert rev.upgrade_private_package(tmp_path / 'absent', dataset_identity(V6), TASK) is None
    with pytest.raises(ValueError, match='SOURCE_DRIFT'):
        rev.upgrade_private_package(tmp_path / 'absent', {'id': V6, 'digest': 'wrong'}, TASK, selection())
    with pytest.raises(ValueError, match='SOURCE_DRIFT'):
        rev.upgrade_private_package(tmp_path / 'absent', dataset_identity(V6), TASK, {**selection(), 'release':'../path'})


def test_derived_package_rejects_foreign_source(upgraded):
    path = upgraded.parents[3] / 'scoring.zip'
    original = file_sha256(path)
    with pytest.raises(ValueError, match='SOURCE_DRIFT'):
        rev.upgrade_private_package(path, dataset_identity(V6), TASK, selection())
    assert file_sha256(path) == original


def test_desktop_new_score_only_preserves_archived_export(documents, tmp_path, monkeypatch):
    source = tmp_path / 'source'
    original = documents / V6 / 'tasks' / TASK
    shutil.copytree(original / 'private-scoring/gt', source / 'workspace/gt')
    shutil.copyfile(original / 'task.md', source / 'task.md')
    task = parse_task_md(source / 'task.md')
    identity = {'batch_id':'test','unit_id':'unit','task_id':TASK}
    # Supply the original, unmodified one-task package at the collector boundary.
    cli_case_session._scoring_package(source, task, {
        'cli_dataset':LIBRARY,'cli_dataset_release':V6}, tmp_path, identity)
    original_zip = tmp_path / 'scoring.zip'
    def collected(batch, temporary, *args):
        shutil.copyfile(original_zip, temporary / 'scoring.zip')
        return {'scoring_package':'scoring.zip', 'scene':'general'}
    monkeypatch.setattr(handoff, '_general_context', collected)
    (tmp_path / 'execution').mkdir()
    atomic_json(tmp_path / 'execution/execution-ready.json', identity)
    for current in (False, True):
        destination = tmp_path / str(current)
        hand = handoff._materialize_context(tmp_path, {}, {'execution_root':'execution','run_index':1},
            {**identity, 'dataset':dataset_identity(V6),'scene':'general'}, {'task_ids':[TASK]},
            {'identity':identity, 'backup_sha256':'old'},destination,None,
            scoring_target=selection() if current else None,verified_source=(source,))
        copied = destination / hand['scoring_package']
        assert (file_sha256(copied) != file_sha256(original_zip)) == current
        assert hand.get('scoring_revision') == (rev.binding(dataset_identity(V6), TASK, selection())[0] if current else None)


def standard_fixture(attempt):
    manifest = read_json(attempt / 'attempt-manifest.json')
    ident = manifest['identity']
    score = {'identity': {**{k: ident[k] for k in ('batch_id', 'unit_id', 'task_id')},
                          'attempt_id': ident['scoring_attempt_id']},
             'dataset': manifest['dataset'], 'execution': {'attempt_id': ident['execution_attempt_id'],
                 'record_sha256': manifest['digests']['execution_record_sha256']},
             'result': {'valid': True, 'total_score': .75}, 'evaluation': {'status': 'completed'}}
    atomic_json(attempt / 'score.json', score)
    atomic_json(attempt / 'score-audit.json', {'identity': ident, 'status': 'completed',
        'score_sha256': file_sha256(attempt / 'score.json'),
        'source': {'attempt_manifest_sha256': file_sha256(attempt / 'attempt-manifest.json')}})
    return score


def unit(root, version, documents, *, upgraded=None, kind='cli', whole=False):
    records = []
    for tid, locked in ((t['task_id'], t) for t in release(version)['tasks']):
        if not whole and tid != TASK:
            continue
        path = root / (version + '-' + kind) / tid
        path.mkdir(parents=True)
        origin = documents / version / 'tasks' / tid
        task = origin / 'task.md'
        use_new = upgraded is not None and tid == TASK
        number = .75 if use_new else .25
        item = {'task_id': tid, 'run_index': 1, 'execution_version': 1, 'score_version': 2 if use_new else 1,
                'score_status': 'valid', 'total_score': number, 'execution_status': 'completed',
                'metadata': {k: locked[k] for k in ('name','category','difficulty','modality')}}
        if kind == 'cli':
            prov = {'task_id':tid, 'provenance_status':'complete', 'task_sha256':file_sha256(task),
                    **materials(locked)}
            atomic_json(path / 'provenance.json', prov)
            atomic_json(path / 'task.json', {**parse_task_md(task), '_contract_provenance': prov})
            manifest = {'files':[{'path':'task.json','sha256':file_sha256(path / 'task.json')}]}
            atomic_json(path / 'manifest.json', manifest)
            score = {'schema':'wildclawbench.cli-score/v1','scores':{'overall_score':number},
                     'source_manifest_sha256':digest(manifest)}
            if use_new:
                target = path / 'attempt'
                shutil.copytree(upgraded, target)
                standard_fixture(target)
                score['scores']['_grading'] = {'protocol':'general-e2e-per-case/v1'}
                score['scoring'] = {'verified_score':'attempt/score.json',
                                    'verified_score_sha256':file_sha256(target / 'score.json')}
            atomic_json(path / 'result.json', score)
            item.update(task_file=reference(path / 'task.json'), task_format='cli-json',
                        provenance_file=reference(path / 'provenance.json'), score_file=reference(path / 'result.json'),
                        input_manifest=reference(path / 'manifest.json'), execution_attempt_id='batch-fixture-execution-attempt')
        else:
            assert use_new
            standard_fixture(upgraded)
            item.update(task_file=reference(task), task_format='markdown', execution_attempt_id='execution-attempt',
                        scoring_attempt_id='score-attempt', score_file=reference(upgraded / 'score.json'),
                        materials={key:{'path':str(folder),'entries':inventory(folder)} for key,folder in (
                            ('workspace_exec_sha256', origin / 'execution/exec'),
                            ('ground_truth_sha256', origin / 'private-scoring/gt'))})
        records.append(item)
    return {'id':version+'-'+kind,'kind':kind,'label':version+'-'+kind,'roots':[str(root),str(documents)],
            'dataset':{'id':LIBRARY,'release':version},'harness':{'id':kind,'version':None},
            'model':{'requested_id':'fixture'},'scorer':{'harness':'judge'},'selection':{'kind':kind},'rows':records}


def test_mixed_report_uses_v7_and_keeps_69_scores(tmp_path, documents, upgraded):
    v6 = unit(tmp_path, V6, documents, upgraded=upgraded, whole=True)
    v7 = unit(tmp_path, V7, documents, whole=True)
    spec = {'schema': reports.SPEC,'name':'兼容回归','units':[v7,v6]}
    snapshot = reports.prepare(spec)
    assert snapshot['dataset']['releases'] == [V6, V7]
    original = snapshot['units'][1]
    assert original['dataset']['release'] == V6
    assert sum(row['total_score'] == .25 for row in original['rows']) == 69
    upgraded_row, = [r for r in original['rows'] if r['task_id'] == TASK]
    assert upgraded_row['total_score'] == .75 and upgraded_row['execution_version'] == 1
    assert upgraded_row['lineage']['scoring_revision'] == rev.binding(dataset_identity(V6), TASK, selection())[0]
    assert reports.prepare({**spec,'units':[v6,v7]})['dataset'] == snapshot['dataset']
    assert reports.generate(snapshot,tmp_path/'report')['snapshot_sha256'] == snapshot['snapshot_sha256']
    assert '用例版本差异' in (tmp_path / 'report/report.md').read_text()
    broken = deepcopy(snapshot)
    next(r for r in broken['units'][1]['rows'] if r['task_id']==TASK)['lineage'].pop('scoring_revision')
    broken.pop('snapshot_sha256')
    broken['snapshot_sha256'] = digest(broken)
    with pytest.raises(ValueError,match='VERSION_MISMATCH'):
        reports.validate_snapshot(broken)


def test_desktop_and_cli_share_reference_but_keep_attempts(tmp_path, documents, upgraded):
    desktop = unit(tmp_path, V6, documents, upgraded=upgraded, kind='e2e')
    current = unit(tmp_path, V7, documents)
    spec = {'schema':reports.SPEC,'name':'混合对比','units':[desktop,current]}
    snapshot = reports.prepare(spec)
    assert snapshot['units'][0]['rows'][0]['execution_attempt_id'] == 'execution-attempt'
    assert reports.preflight(snapshot)['snapshot_sha256'] == snapshot['snapshot_sha256']
    mismatch = deepcopy(spec)
    mismatch['units'][0]['rows'][0]['execution_attempt_id'] = 'other'
    with pytest.raises(ValueError, match='IDENTITY_MISMATCH'):
        reports.prepare(mismatch)
    audit = upgraded / 'score-audit.json'
    atomic_json(audit,{**read_json(audit),'score_sha256':'0'*64})
    with pytest.raises(ValueError,match='REVISION_INVALID'):
        reports.prepare(spec)


def test_mixed_report_keeps_every_original_score_and_only_advises(tmp_path, documents):
    previous = unit(tmp_path, V6, documents, whole=True)
    spec = {'schema':reports.SPEC,'name':'历史对比','units':[previous]}
    assert reports.prepare(spec)['dataset']['release'] == V6
    current = unit(tmp_path, V7, documents, whole=True)
    spec['units'].append(current)
    snapshot = reports.prepare(spec)
    change, = snapshot['version_comparison']['differences']
    assert change['task_id'] == TASK and '私有评分材料' in change['fields']
    assert all(row['total_score'] == .25 for u in snapshot['units'] for row in u['rows'])
    reports.preflight(snapshot)
    reports.generate(snapshot, tmp_path/'unmodified')
    assert TASK in (tmp_path/'unmodified/report.md').read_text()
    current['dataset']['release'] = 'future'
    missing = current['rows'].pop()
    snapshot = reports.prepare(spec)
    assert any(d['task_id'] == missing['task_id'] and d['missing_in'] == [current['id']]
               for d in snapshot['version_comparison']['differences'])
    assert len(snapshot['task_ids']) == 70
    reports.preflight(snapshot)


def test_wrong_release_digest_does_not_qualify_for_upgrade(tmp_path, documents, upgraded):
    previous = unit(tmp_path, V6, documents, upgraded=upgraded, kind='e2e')
    previous['dataset']['original'] = {'id': V6, 'digest':'0' * 64}
    with pytest.raises(ValueError, match='VERSION_MISMATCH'):
        reports.prepare({'schema':reports.SPEC,'name':'wrong release','units':[previous]})


def test_request_grader_reads_chosen_rules_and_preserves_workspace(tmp_path, documents, monkeypatch):
    from src import cli_scoring
    folder = documents / V6 / 'tasks' / TASK
    source, output = tmp_path / 'source', tmp_path / 'output'
    shutil.copytree(folder / 'private-scoring/gt', source / 'workspace/gt')
    (source / 'workspace/submission.md').write_text('candidate')
    shutil.copyfile(folder / 'task.md', source / 'task.md')
    task = parse_task_md(source / 'task.md')
    atomic_json(source / 'task.json', task)
    (source / 'transcript.jsonl').write_text('{"role":"assistant","content":"done"}\n')
    atomic_json(source / 'manifest.json', {'schema':'wildclawbench.cli-scoring-input/v1', 'image':'frozen',
                                           'files': inventory(source)})
    before = inventory(source)
    new = documents / V7 / 'tasks' / TASK

    def grade(**options):
        assert options['automated_checks'] == parse_task_md(new / 'task.md')['automated_checks']
        assert (output / 'grading-workspace/submission.md').read_text() == 'candidate'
        assert inventory(output / 'grading-workspace/gt') == inventory(new / 'private-scoring/gt')
        return {'overall_score': .8}

    monkeypatch.setattr(cli_scoring, 'docker', lambda *a, **kw: '')
    monkeypatch.setattr('src.utils.grading.run_grading', grade)
    cli_scoring.score(source, output, {'transport': 'docker-cli', 'harness': 'codex', 'model': 'judge',
        'cli_dataset': LIBRARY, 'cli_dataset_release': V6, 'timeout_seconds': 120,
        'judge_session_mode': 'per_request', 'scoring_target': selection()})
    assert inventory(source) == before
    result = read_json(output / 'result.json')
    assert result['scoring']['scoring_revision']['scoring_dataset'] == dataset_identity(V7)
    assert not (output / 'grading-workspace').exists()
    previous = unit(tmp_path, V6, documents)
    row = previous['rows'][0]
    row['total_score'] = .8
    result['source_manifest_sha256'] = digest(read_json(Path(row['input_manifest']['path'])))
    atomic_json(output / 'result.json', result)
    row['score_file'] = reference(output / 'result.json')
    snapshot = reports.prepare({'schema':reports.SPEC,'name':'历史对比','units':[previous]})
    assert snapshot['version_comparison']['sources'][0]['scoring_releases'] == [V7]
