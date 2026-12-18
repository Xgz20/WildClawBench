"""WorkBuddy-specific evidence checks for sealed desktop backups."""
from .backend import GUEST_WORKSPACE
from .backup_recovery import recover_execution_backup
from .common import E2EError, file_sha256, read_json
from .workbuddy_trace import normalize_workbuddy


def _native_paths(source, item):
    observation = read_json(source / "metadata/failure-quiesced-native-observation.json")
    if observation.get("session_id") != item.get("session_id"):
        raise E2EError("WORKBUDDY_BACKUP_SESSION_MISMATCH")
    baseline = read_json(source / "metadata/native-before.json")
    expected = {path.replace("\\", "/").rsplit("/", 1)[-1]: entry
                for path, entry in observation["files"].items() if baseline.get(path) != entry}
    paths = sorted((source / "native/failure-quiesced").glob("*.jsonl"))
    if set(expected) != {path.name for path in paths} or any(
            file_sha256(path) != expected[path.name]["Sha256"] or path.stat().st_size != expected[path.name]["Length"]
            for path in paths):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_INVENTORY_DRIFT")
    before = source / "native/before-cleanup"
    if {p.name for p in before.glob("*.jsonl")} != set(expected) or any(
            not path.read_bytes().startswith((before / path.name).read_bytes()) for path in paths):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_CHANGED_DURING_CLEANUP")
    primary = [path for path in paths if not path.name.startswith("agent-")]
    if len(primary) != 1:
        raise E2EError("WORKBUDDY_BACKUP_PRIMARY_AMBIGUOUS")
    return primary[0], [path for path in paths if path.name.startswith("agent-")]


def _replay(source, item, unit, report, identity, prompt):
    primary, children = _native_paths(source, item)
    binding = normalize_workbuddy(primary, identity=identity, prompt=prompt,
        guest_cwd=GUEST_WORKSPACE, requested_model=unit["model"], requested_max_mode=unit.get("max_mode", False),
        requested_effort=None if unit.get("custom_model") else unit.get("reasoning_effort"),
        report=report, product_report=read_json(source / "metadata/workbuddy-product-report.json"),
        diagnostics=read_json(source / "metadata/workbuddy-diagnostics.json"), child_paths=children)
    return primary, children, binding


def recover_workbuddy_backup(root, execution_key, expected_attempt_id, expected_backup_sha256):
    return recover_execution_backup(root, execution_key, expected_attempt_id, expected_backup_sha256,
                                    expected_harness="workbuddy")
