"""Load the packaged, shared exact-source repairs without importing a checkout."""
from functools import lru_cache
import importlib.util
from pathlib import Path
import hashlib


@lru_cache(maxsize=None)
def _module(name="source_repairs"):
    filename = name + ".py"
    path=Path(__file__).parent.parent/'vendor/e2e-shared/wildclawbench_grading_core'/filename
    if not path.is_file():
        if (Path(__file__).parent.parent/'bundled-components.json').exists():
            raise ValueError('SHARED_RULE_SOURCE_REPAIRS_UNAVAILABLE')
        # The repository CLI also runs in isolated subprocesses without
        # PYTHONPATH. Resolve its sibling source explicitly; a standalone
        # package (bundled-components.json present) must never use a checkout.
        path=Path(__file__).resolve().parents[6]/'src/wildclawbench_grading_core'/filename
        if not path.is_file():
            raise ValueError('SHARED_RULE_SOURCE_REPAIRS_UNAVAILABLE')
    spec=importlib.util.spec_from_file_location('_general_e2e_shared_' + name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def effective_source(manifest, original, effective, prior):
    frozen = manifest.get('runtime', {}).get('shared_rule_source_repair')
    if frozen is None:
        return effective, prior
    expected = marker({'task_id': manifest.get('identity', {}).get('task_id'),
                       'automated_checks': original}, profile=frozen.get('profile'))
    if expected is None or frozen != expected:
        raise ValueError('SHARED_RULE_SOURCE_REPAIR_PROFILE_MISMATCH')
    return _module().effective_source(manifest.get('identity',{}).get('task_id'),original,effective,prior,
                                     profile=frozen['profile'])


def marker(contract, *, profile=None):
    source_sha = hashlib.sha256(contract.get('automated_checks', '').encode()).hexdigest()
    row = _module().profile_entry(source_sha,profile)
    if row is None or row['task_id'] != contract.get('task_id'):
        return None
    return {'profile': row['profile'], 'source_sha256': source_sha,
            'current_source_sha256': row['current_source_sha256']}


def pdf_integrity_binding(contract):
    module = _module("pdf_integrity")
    locked = module.marker(contract.get("automated_checks"))
    return {module.RUNTIME_KEY: locked} if locked else {}


def table_binding(contract):
    return _module("cli_rule_repairs").table_binding(contract)


def apply_table_reading(manifest, original, effective, prior):
    frozen = manifest.get("runtime", {}).get("office_table_reading")
    if frozen is None:
        return effective, prior
    task_id = manifest["identity"]["task_id"]
    contract = {"task_id": task_id, "automated_checks": original}
    module = _module("cli_rule_repairs")
    if not isinstance(frozen, dict) or frozen != module.table_binding(
        contract, profile=frozen.get("profile")
    ).get("office_table_reading"):
        raise ValueError("OFFICE_TABLE_READING_PROFILE_MISMATCH")
    repaired, receipt = module.effective_source(task_id, original, effective, prior, profile=frozen["profile"])
    receipt["contract_sha256"] = manifest["digests"]["contract_sha256"]
    return repaired, receipt


def apply_pdf_integrity(manifest, original, effective, prior):
    frozen = manifest.get("runtime", {}).get("pdf_content_integrity")
    if frozen is None:
        return effective, prior
    return _module("pdf_integrity").effective_source(original, effective, prior, frozen=frozen,
        task_id=manifest.get("identity", {}).get("task_id"),
        contract_sha256=manifest.get("digests", {}).get("contract_sha256"))
