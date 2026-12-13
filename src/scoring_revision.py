"""Build a one-task judge package only for an explicitly selected frozen release."""
import hashlib
import json
from pathlib import Path
import zipfile

from .case_catalog import dataset_entry, releases, same_execution_inputs

REPO = Path(__file__).resolve().parents[1]
POLICY = 'wildclawbench.scoring-release/v1'
MANIFEST = '.general-e2e/scoring-package-manifest.json'


def binding(dataset, task_id, target):
    """Resolve both locks from one catalog. Never accept caller-provided paths or contracts."""
    entry = dataset_entry(REPO, target['library'])
    if entry['scene'] != 'general':
        raise ValueError('SCORING_RELEASE_UNSUPPORTED')
    locks = releases(REPO, entry, include_archived_documents=True)

    def lookup(identity):
        lock = next((v['manifest'] for v in locks if v['id'] == identity['id']), None)
        if not lock or lock['dataset_id'] != identity['id'] or lock['dataset_digest'] != identity['digest']:
            raise ValueError('SCORING_RELEASE_SOURCE_DRIFT')
        row = next((t for t in lock['tasks'] if t['task_id'] == task_id), None)
        if not row:
            raise ValueError('SCORING_RELEASE_TASK_MISSING: ' + task_id)
        return lock, row

    _, before = lookup(dataset)
    selected = {'id': target['release'], 'digest': target['digest']}
    lock, after = lookup(selected)
    if selected == dataset or not any(v['id'] == selected['id'] for v in releases(REPO, entry)):
        raise ValueError('SCORING_RELEASE_NOT_AVAILABLE')
    if not same_execution_inputs(before, after):
        raise ValueError('SCORING_RELEASE_EXECUTION_CHANGED: ' + task_id)
    revision = {'schema': POLICY, 'task_id': task_id, 'execution_dataset': dataset,
                'scoring_dataset': selected, 'execution_digests': before['digests'],
                'scoring_digests': after['digests']}
    return revision, before, after, lock


def _private_files(row):
    root = f"score/tasks/{row['task_id']}/private-scoring"
    return {root + '/task.md': row['digests']['task_sha256'],
            root + '/contract.json': row['digests']['scoring_contract_sha256'],
            **{root + '/gt/' + e['path']: e.get('sha256')
               for e in row['materials']['private_scoring']['entries']}}


def _updated_task(task, row):
    root = f"score/tasks/{row['task_id']}/private-scoring"
    return {**task, 'grading_type': row['grading_type'], 'grading_weights': row['grading_weights'],
            'task': {'path': root + '/task.md', 'sha256': row['digests']['task_sha256']},
            'contract': {'path': root + '/contract.json', 'sha256': row['digests']['scoring_contract_sha256']},
            'private_scoring': {'path': root + '/gt', 'tree_sha256': row['digests']['private_scoring_sha256'],
                                'entries': row['materials']['private_scoring']['entries']}}


def _target_members(expected_lock, row):
    task_id = row['task_id']
    from .e2e.dataset_assets import frozen_dataset
    lock, members = frozen_dataset(REPO, expected_lock["dataset_id"], task_id=task_id)
    if lock != expected_lock:
        raise ValueError('SCORING_RELEASE_LOCK_DRIFT')
    files = _private_files(row)
    result = {}
    for member in members:
        path = 'score/' + member.path.rstrip('/')
        if member.path == f'tasks/{task_id}/task.md':
            path = f'score/tasks/{task_id}/private-scoring/task.md'
        if path not in files:
            continue
        expected = files[path]
        if (path in result or member.kind != ('file' if expected else 'directory')
                or (expected and hashlib.sha256(member.data).hexdigest() != expected)):
            raise ValueError('SCORING_RELEASE_TARGET_DRIFT')
        result[path] = member
    if result.keys() != files.keys():
        raise ValueError('SCORING_RELEASE_TARGET_INCOMPLETE')
    return result


def upgrade_private_package(package, dataset, task_id, target=None):
    """Replace only a new, unpublished one-task ZIP in the scoring staging directory."""
    if target is None:
        return None
    from eval_general_e2e.datasets import bundle

    revision, before, after, lock = binding(dataset, task_id, target)
    if package.is_symlink():
        raise ValueError('SCORING_RELEASE_SOURCE_DRIFT')
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        prefix = names[0].split('/')[0] + '/'
        files = _private_files(before)
        if (len(names) != len(files) + 1 or {n.rstrip('/') for n in names}
                != {prefix + n for n in (*files, MANIFEST)}):
            raise ValueError('SCORING_RELEASE_SOURCE_DRIFT')
        meta = json.loads(archive.read(prefix + MANIFEST))
        task, = meta['tasks']
        if (meta.get('manifest_kind') != 'scoring' or meta['task_ids'] != [task_id]
                or task['task_id'] != task_id or task != _updated_task(task, before)
                or any(meta['dataset'].get(k) != v for k, v in dataset.items())):
            raise ValueError('SCORING_RELEASE_SOURCE_DRIFT')
        for name, sha in files.items():
            if sha and hashlib.sha256(archive.read(prefix + name)).hexdigest() != sha:
                raise ValueError('SCORING_RELEASE_SOURCE_DRIFT')
    meta.update(tasks=[_updated_task(task, after)], scoring_revision=revision)
    updated = _target_members(lock, after)
    updated[MANIFEST] = bundle.BundleMember(MANIFEST, bundle._json_bytes(meta))
    temporary = package.with_suffix('.scoring.tmp')
    with zipfile.ZipFile(temporary, 'x') as archive:
        # A published dataset ZIP and a source checkout enumerate differently.
        # The same judge package must have the same hash in both environments.
        for path, member in sorted(updated.items()):
            name = prefix + path + ('/' if member.kind == 'directory' else '')
            archive.writestr(bundle._zip_info(member, name), member.data)
    temporary.replace(package)
    return revision


def path_digest(entries):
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
            raise ValueError('REPORT_SCORING_REVISION_INVALID')
    return h.hexdigest()
