"""Real frozen inputs, test-only score receipts. No judge or candidate dispatch."""
from copy import deepcopy
import shutil

import pytest

from src import cli_case_session, general_work_revision as rev, unified_reports as reports
from src.e2e.artifacts import inventory
from src.e2e import handoff
from src.e2e.common import atomic_json, digest, file_sha256, read_json
from src.e2e.dataset_assets import frozen_dataset
from src.utils.task_parser import parse_task_md
from tests.general_e2e.test_local_scoring_runtime import Fixture, RUNTIME


def reference(path):
    return {'path': str(path), 'sha256': file_sha256(path)}


@pytest.fixture(scope='module')
def documents(tmp_path_factory):
    root = tmp_path_factory.mktemp('general-work-revisions').resolve()
    for version in (rev.V6, rev.V7):
        manifest, members = frozen_dataset(rev.REPO, version, allow_archived_document=True)
        assert manifest == rev.release(version)
        for member in members:
            if member.kind == 'file' and (member.path.endswith('/task.md') or
                                          member.path.startswith('tasks/' + rev.TASK + '/')):
                file = root / version / member.path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(member.data)
        del members
    return root


@pytest.fixture
def upgraded(documents, tmp_path):
    case = Fixture(tmp_path, grading_type='hybrid', task_id=rev.TASK)
    source = tmp_path / 'frozen'
    folder = documents / rev.V6 / 'tasks' / rev.TASK
    shutil.copytree(folder / 'private-scoring/gt', source / 'workspace/gt')
    shutil.copyfile(folder / 'task.md', source / 'task.md')
    before = inventory(source)
    task = parse_task_md(source / 'task.md')
    task['dataset_selection'] = {'release_id': rev.V6, 'dataset_digest': rev.identity(rev.V6)['digest']}
    scope = cli_case_session._scoring_package(source, task, {
        'cli_dataset': rev.LIBRARY, 'cli_dataset_release': rev.V6}, tmp_path, case.identity)
    assert inventory(source) == before
    assert scope['dataset'] == rev.identity(rev.V6) and scope['scoring_revision'] == rev.binding()
    case.scoring_package = tmp_path / 'scoring.zip'
    atomic_json(case.unit_root / 'manifest.json', scope)
    atomic_json(case.execution_record, {**read_json(case.execution_record), 'dataset': scope['dataset']})
    initial = file_sha256(case.execution_record)
    attempt = case.prepare()
    assert file_sha256(case.execution_record) == initial
    assert RUNTIME.verify_attempt(attempt, require_runtime=False)['status'] == 'PASS'
    return attempt


def test_only_reviewed_private_files_change(upgraded, documents):
    target = documents / rev.V7 / 'tasks' / rev.TASK
    for f in ('task.md', 'contract.json'):
        actual = upgraded / 'private' / f
        assert actual.read_bytes() == (target / (f if f == 'task.md' else 'private-scoring/' + f)).read_bytes()
    assert {p.relative_to(upgraded / 'private/gt'): file_sha256(p)
            for p in (upgraded / 'private/gt').rglob('*') if p.is_file()} == {
        p.relative_to(target / 'private-scoring/gt'): file_sha256(p)
        for p in (target / 'private-scoring/gt').rglob('*') if p.is_file()}
    assert read_json(upgraded / 'attempt-manifest.json')['source']['scoring_revision'] == rev.binding()
    with pytest.raises(RUNTIME.ScoringRuntimeError, match='SCORING_REVISION_INVALID'):
        RUNTIME._check_scoring_revision(rev.binding(), rev.identity(rev.V6), rev.TASK, 'old', 'old', 'old')


def test_no_other_release_or_task_is_rewritten(tmp_path):
    for tid in rev.revisions()[rev.V6]:
        if tid != rev.TASK:
            assert rev.upgrade_private_package(tmp_path / 'absent', rev.identity(rev.V6), tid) is None
    assert rev.upgrade_private_package(tmp_path / 'absent', rev.identity(rev.V7), rev.TASK) is None
    with pytest.raises(ValueError, match='SOURCE_DRIFT'):
        rev.upgrade_private_package(tmp_path / 'absent', {'id': rev.V6, 'digest': 'wrong'}, rev.TASK)


def test_derived_package_rejects_foreign_source(upgraded):
    path = upgraded.parents[3] / 'scoring.zip'
    original = file_sha256(path)
    with pytest.raises(ValueError, match='SOURCE_DRIFT'):
        rev.upgrade_private_package(path, rev.identity(rev.V6), rev.TASK)
    assert file_sha256(path) == original


def test_desktop_new_score_only_preserves_archived_export(documents, tmp_path, monkeypatch):
    source = tmp_path / 'source'
    original = documents / rev.V6 / 'tasks' / rev.TASK
    shutil.copytree(original / 'private-scoring/gt', source / 'workspace/gt')
    shutil.copyfile(original / 'task.md', source / 'task.md')
    task = parse_task_md(source / 'task.md')
    identity = {'batch_id':'test','unit_id':'unit','task_id':rev.TASK}
    # Supply the original, unmodified one-task package at the collector boundary.
    monkeypatch.setattr(cli_case_session, 'upgrade_private_package', lambda *_: None)
    cli_case_session._scoring_package(source, task, {
        'cli_dataset':rev.LIBRARY,'cli_dataset_release':rev.V6}, tmp_path, identity)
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
            {**identity, 'dataset':rev.identity(rev.V6),'scene':'general'}, {'task_ids':[rev.TASK]},
            {'identity':identity, 'backup_sha256':'old'},destination,None,
            current_scoring=current,verified_source=(source,))
        copied = destination / hand['scoring_package']
        assert (file_sha256(copied) != file_sha256(original_zip)) == current
        assert hand.get('scoring_revision') == (rev.binding() if current else None)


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
    for tid, locked in rev.revisions()[version].items():
        if not whole and tid != rev.TASK:
            continue
        path = root / (version + '-' + kind) / tid
        path.mkdir(parents=True)
        origin = documents / version / 'tasks' / tid
        task = origin / 'task.md'
        use_new = upgraded is not None and tid == rev.TASK
        number = .75 if use_new else .25
        item = {'task_id': tid, 'run_index': 1, 'execution_version': 1, 'score_version': 2 if use_new else 1,
                'score_status': 'valid', 'total_score': number, 'execution_status': 'completed',
                'metadata': {k: locked[k] for k in ('name','category','difficulty','modality')}}
        if kind == 'cli':
            prov = {'task_id':tid, 'provenance_status':'complete', 'task_sha256':file_sha256(task),
                    **rev.materials(locked)}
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
            'dataset':{'id':rev.LIBRARY,'release':version},'harness':{'id':kind,'version':None},
            'model':{'requested_id':'fixture'},'scorer':{'harness':'judge'},'selection':{'kind':kind},'rows':records}


def test_mixed_report_uses_v7_and_keeps_69_scores(tmp_path, documents, upgraded):
    v6 = unit(tmp_path, rev.V6, documents, upgraded=upgraded, whole=True)
    v7 = unit(tmp_path, rev.V7, documents, whole=True)
    spec = {'schema': reports.SPEC,'name':'兼容回归','units':[v7,v6]}
    snapshot = reports.prepare(spec)
    assert snapshot['dataset']['release'] == rev.V7
    original = snapshot['units'][1]
    assert original['dataset']['release'] == rev.V6
    assert sum(row['total_score'] == .25 for row in original['rows']) == 69
    upgraded_row, = [r for r in original['rows'] if r['task_id'] == rev.TASK]
    assert upgraded_row['total_score'] == .75 and upgraded_row['execution_version'] == 1
    assert upgraded_row['lineage']['scoring_revision'] == rev.binding()
    assert reports.prepare({**spec,'units':[v6,v7]})['dataset'] == snapshot['dataset']
    assert reports.generate(snapshot,tmp_path/'report')['snapshot_sha256'] == snapshot['snapshot_sha256']
    assert '检索 004' in (tmp_path / 'report/report.md').read_text()
    broken = deepcopy(snapshot)
    next(r for r in broken['units'][1]['rows'] if r['task_id']==rev.TASK)['lineage'].pop('scoring_revision')
    broken.pop('snapshot_sha256')
    broken['snapshot_sha256'] = digest(broken)
    with pytest.raises(ValueError,match='REGRADING_REQUIRED'):
        reports.validate_snapshot(broken)


def test_desktop_and_cli_share_reference_but_keep_attempts(tmp_path, documents, upgraded):
    desktop = unit(tmp_path, rev.V6, documents, upgraded=upgraded, kind='e2e')
    current = unit(tmp_path, rev.V7, documents)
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


def test_mixed_report_rejects_stale_reference_and_preserves_v6_only(tmp_path, documents):
    previous = unit(tmp_path, rev.V6, documents)
    spec = {'schema':reports.SPEC,'name':'历史对比','units':[previous]}
    assert reports.prepare(spec)['dataset']['release'] == rev.V6
    spec['units'].append(unit(tmp_path, rev.V7, documents))
    with pytest.raises(ValueError, match='REGRADING_REQUIRED'):
        reports.prepare(spec)
    previous['dataset']['release']='general-custom70-v5'
    with pytest.raises(ValueError, match='DATASET_VERSION_MISMATCH'):
        reports.prepare(spec)


def test_wrong_release_digest_does_not_qualify_for_upgrade(tmp_path, documents, upgraded):
    previous = unit(tmp_path, rev.V6, documents, upgraded=upgraded, kind='e2e')
    previous['dataset']['original'] = {'id': rev.V6, 'digest':'0' * 64}
    with pytest.raises(ValueError, match='VERSION_MISMATCH'):
        reports.prepare({'schema':reports.SPEC,'name':'wrong release','units':[previous]})
