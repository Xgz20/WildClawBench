"""The one approved reference-only transition for the 70-task general workload.

Keep the execution dataset, prompt, transcript and candidate immutable. Only a
new single-case judge package can receive the revised private materials.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import zipfile

from .e2e.common import digest, read_json


REPO = Path(__file__).resolve().parents[1]
LIBRARY = 'general-work'
V6 = 'general-custom70-v6'
V7 = 'general-custom70-v7'
TASK = '01_Information_Search_Organization_task_004_luxun_national_character_source_comparison'
POLICY = 'wildclawbench.general-work-v6-v7/v1'
# Pin the complete canonical manifests, not just the declared release names.
LOCKS = {
    V6: '3a08912b535587daba00e6bb302158b7ab157217ddb28d89210376ecc86fba05',
    V7: '88303c74c4e56b14cbb9b8e0e67648bfda0202245c6aac1916eb2bdf968eb785',
}
MANIFEST = '.general-e2e/scoring-package-manifest.json'


@lru_cache(maxsize=2)
def release(version):
    doc = read_json(REPO / 'eval_general_e2e/datasets/manifests' / (version + '.json'))
    if doc.get('dataset_id') != version or digest(doc) != LOCKS[version]:
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    return doc


def identity(version):
    return {'id': version, 'digest': release(version)['dataset_digest']}


@lru_cache(maxsize=1)
def revisions():
    old, new = ({t['task_id']: t for t in release(v)['tasks']} for v in (V6, V7))
    if (len(old) != 70 or old.keys() != new.keys()
            or {k for k in old if old[k] != new[k]} != {TASK}):
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    before, after = old[TASK], new[TASK]
    if (any(before['digests'][key] != after['digests'][key] for key in (
            'prompt_sha256', 'execution_contract_sha256', 'workspace_exec_sha256'))
            or any(before[k] != after[k] for k in ('grading_type', 'grading_weights', 'timeout_seconds'))):
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    return {V6: old, V7: new}


def binding():
    return {'schema': POLICY, 'task_id': TASK, 'execution_dataset': identity(V6),
            'scoring_dataset': identity(V7), 'execution_digests': revisions()[V6][TASK]['digests'],
            'scoring_digests': revisions()[V7][TASK]['digests']}


def _path_digest(entries):
    """Reproduce eval_provenance._path_tree_sha256 from a sealed preorder inventory."""
    h = hashlib.sha256(b'wildclaw-path-tree-v1\0')
    for entry in [{'path': '', 'kind': 'directory'}, *entries]:
        name = entry['path'].encode()
        h.update(len(name).to_bytes(8, 'big') + name)
        if entry['kind'] == 'directory':
            h.update(b'D')
        elif entry['kind'] == 'file':
            h.update(b'F' + bytes.fromhex(entry['sha256']))
        else:
            raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    return h.hexdigest()


def materials(row):
    data = row['materials']
    return {'workspace_exec_sha256': _path_digest(data['execution']['entries']),
            'ground_truth_sha256': _path_digest(data['private_scoring']['entries'])}


def _private_files(row):
    root = f'score/tasks/{TASK}/private-scoring'
    return {root + '/task.md': row['digests']['task_sha256'],
            root + '/contract.json': row['digests']['scoring_contract_sha256'],
            **{root + '/gt/' + e['path']: e.get('sha256')
               for e in row['materials']['private_scoring']['entries']}}


def _updated_task(task, row):
    root = f'score/tasks/{TASK}/private-scoring'
    return {**task, 'grading_type': row['grading_type'], 'grading_weights': row['grading_weights'],
            'task': {'path': root + '/task.md', 'sha256': row['digests']['task_sha256']},
            'contract': {'path': root + '/contract.json', 'sha256': row['digests']['scoring_contract_sha256']},
            'private_scoring': {'path': root + '/gt', 'tree_sha256': row['digests']['private_scoring_sha256'],
                                'entries': row['materials']['private_scoring']['entries']}}


def _target_members():
    from .e2e.dataset_assets import frozen_dataset
    lock, members = frozen_dataset(REPO, V7, task_id=TASK)
    if lock != release(V7):
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    files = _private_files(revisions()[V7][TASK])
    result = {}
    for member in members:
        path = 'score/' + member.path.rstrip('/')
        if member.path == f'tasks/{TASK}/task.md':
            path = f'score/tasks/{TASK}/private-scoring/task.md'
        if path not in files:
            continue
        expected = files[path]
        if (path in result or member.kind != ('file' if expected else 'directory')
                or (expected and hashlib.sha256(member.data).hexdigest() != expected)):
            raise ValueError('GENERAL_WORK_TARGET_DRIFT')
        result[path] = member
    if result.keys() != files.keys():
        raise ValueError('GENERAL_WORK_TARGET_INCOMPLETE')
    return result


def upgrade_private_package(package, dataset, task_id):
    """Replace only a new, unpublished one-task ZIP in the scoring staging directory."""
    if task_id != TASK or dataset.get('id') != V6:
        return None
    from eval_general_e2e.datasets import bundle

    before, after = revisions()[V6][TASK], revisions()[V7][TASK]
    if dataset.get('digest') != identity(V6)['digest'] or package.is_symlink():
        raise ValueError('GENERAL_WORK_SOURCE_DRIFT')
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        prefix = names[0].split('/')[0] + '/'
        files = _private_files(before)
        if (len(names) != len(files) + 1 or {n.rstrip('/') for n in names}
                != {prefix + n for n in (*files, MANIFEST)}):
            raise ValueError('GENERAL_WORK_SOURCE_DRIFT')
        meta = json.loads(archive.read(prefix + MANIFEST))
        task, = meta['tasks']
        if (meta.get('manifest_kind') != 'scoring' or meta['task_ids'] != [TASK]
                or task['task_id'] != TASK or task != _updated_task(task, before)
                or any(meta['dataset'].get(k) != v for k, v in identity(V6).items())):
            raise ValueError('GENERAL_WORK_SOURCE_DRIFT')
        for name, sha in files.items():
            if sha and hashlib.sha256(archive.read(prefix + name)).hexdigest() != sha:
                raise ValueError('GENERAL_WORK_SOURCE_DRIFT')
    revision = binding()
    meta.update(tasks=[_updated_task(task, after)], scoring_revision=revision)
    updated = _target_members()
    updated[MANIFEST] = bundle.BundleMember(MANIFEST, bundle._json_bytes(meta))
    temporary = package.with_suffix('.v7.tmp')
    with zipfile.ZipFile(temporary, 'x') as archive:
        # A published dataset ZIP and a source checkout enumerate differently.
        # The same judge package must have the same hash in both environments.
        for path, member in sorted(updated.items()):
            name = prefix + path + ('/' if member.kind == 'directory' else '')
            archive.writestr(bundle._zip_info(member, name), member.data)
    temporary.replace(package)
    return revision


def validate_definition(row, version):
    """Release names alone do not establish compatibility with the official input."""
    locked = revisions()[version].get(row['task_id'])
    definition = row['task_definition']
    if not locked or row['scene'] != 'general':
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
    if definition['status'] != 'complete':
        # The ordinary receipt verifier still has to approve the manual zero.
        if not (row.get('evaluation') or {}).get('candidate_failure'):
            raise ValueError('REPORT_FROZEN_TASK_MISSING')
        return
    if (definition['source_task_sha256'] != locked['digests']['task_sha256']
            or definition['materials'] != materials(locked)
            or hashlib.sha256(definition['prompt'].encode()).hexdigest() != locked['digests']['prompt_sha256']):
        raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')


def comparison_dataset(units):
    """Return the effective release without replacing any source's own identity."""
    source_ids = {(u['dataset'].get('id'), u['dataset'].get('release')) for u in units}
    advanced = any(r['lineage'].get('scoring_revision') for u in units for r in u['rows'])
    if len(source_ids) == 1 and not advanced:
        name, version = next(iter(source_ids))
        return {'id': name, 'release': version}
    if not source_ids <= {(LIBRARY, V6), (LIBRARY, V7)}:
        raise ValueError('REPORT_DATASET_VERSION_MISMATCH')
    for unit in units:
        version = unit['dataset']['release']
        if 'original' in unit['dataset'] and unit['dataset']['original'] != identity(version):
            raise ValueError('REPORT_GENERAL_WORK_LOCK_DRIFT')
        for row in unit['rows']:
            revision = row['lineage'].get('scoring_revision')
            if version == V6 and row['task_id'] == TASK:
                if not revision:
                    raise ValueError('REPORT_GENERAL_WORK_REGRADING_REQUIRED: ' + unit['id'])
                if (revision != binding() or row['score_status'] != 'valid'
                        or row['lineage'].get('execution_contract_materials') != materials(revisions()[V6][TASK])):
                    raise ValueError('REPORT_GENERAL_WORK_REVISION_INVALID')
            elif revision:
                raise ValueError('REPORT_GENERAL_WORK_REVISION_INVALID')
            validate_definition(row, V7)
    return {'id': LIBRARY, 'release': V7, 'compatibility': POLICY}
