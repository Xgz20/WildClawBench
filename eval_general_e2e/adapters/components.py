"""Versioned shared-source bindings for General E2E repository adapters."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Dict, List, Tuple, Union


SOURCE_CATALOG_SCHEMA = "wildclawbench.e2e-shared-source-catalog/v1"
GENERAL_BINDING_SCHEMA = "wildclawbench.general-e2e-adapter-binding/v1"
ADAPTER_ID = re.compile(r"^[a-z][a-z0-9-]*$")
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


@dataclass(frozen=True)
class SharedComponentSpec:
    name: str
    version: str
    source_root: str
    vendor_root: str
    entrypoints: Tuple[str, ...]


EXPECTED_COMPONENTS: Tuple[SharedComponentSpec, ...] = (
    SharedComponentSpec(
        name="workspace-paths", version="1.0.0",
        source_root="src/wildclawbench_workspace",
        vendor_root="vendor/e2e-shared/workspace-paths",
        entrypoints=("__init__.py", "rules.py"),
    ),
    SharedComponentSpec(
        name="astronstudio-runtime", version="1.0.3",
        source_root="tools/report/e2e-shared/astronstudio-runtime",
        vendor_root="vendor/e2e-shared/astronstudio-runtime",
        entrypoints=("state.mjs", "guard.mjs", "diagnostics.mjs", "structured-ledger.mjs"),
    ),
    SharedComponentSpec(
        name="loomy", version="0.1.23",
        source_root="tools/report/e2e-shared/loomy",
        vendor_root="vendor/e2e-shared/loomy",
        entrypoints=("index.mjs", "ui.mjs", "execution.mjs", "batch.mjs", "collection.mjs", "metrics.mjs", "verification.mjs", "native-state.py", "macos-ax.swift"),
    ),
    SharedComponentSpec(
        name="astronstudio-start-rejection", version="1.0.9",
        source_root="tools/report/e2e-shared/astronstudio-start-rejection",
        vendor_root="vendor/e2e-shared/astronstudio-start-rejection", entrypoints=("index.mjs", "adapter-attestation.mjs"),
    ),
    SharedComponentSpec(
        name="independent-validity", version="1.0.1",
        source_root="tools/report/e2e-shared/independent-validity",
        vendor_root="vendor/e2e-shared/independent-validity",
        entrypoints=("independent_validity.py", "independent_validity_profiles.json", "independent_validity_profiles_70_v2.json"),
    ),
    SharedComponentSpec(
        name="sqlite-snapshot", version="1.0.0",
        source_root="tools/report/e2e-shared/sqlite-snapshot",
        vendor_root="vendor/e2e-shared/sqlite-snapshot", entrypoints=("index.mjs",),
    ),
    SharedComponentSpec(
        name="general-resource-supplements", version="1.3.28",
        source_root="tools/report/e2e-shared/general-resource-supplements",
        vendor_root="vendor/e2e-shared/general-resource-supplements",
        entrypoints=(
            "astronstudio-final-prefix-divergence.mjs", "astronstudio-runtime-interruption.mjs",
            "index.mjs", "archive_astronstudio_trace.mjs", "collect_astronstudio_resource_metrics.mjs",
            "astronstudio-rollout.mjs", "astronstudio-native-provider-log.mjs",
            "astronstudio-terminal-final-recapture.mjs", "astronstudio-terminal-projection.mjs",
            "agentcube-native-binding.mjs", "agentcube-native-resource.mjs",
            "agentcube-workbuddy-binding.mjs", "agentcube-product-binding.mjs",
        ),
    ),
    SharedComponentSpec(
        name="qwenwork-native-state", version="1.1.0",
        source_root="tools/report/e2e-shared/qwenwork-native-state",
        vendor_root="vendor/e2e-shared/qwenwork-native-state", entrypoints=("index.mjs", "engine-sqlite.mjs"),
    ),
    SharedComponentSpec(
        name="desktop-gui", version="1.0.1",
        source_root="tools/report/e2e-shared/desktop-gui",
        vendor_root="vendor/e2e-shared/desktop-gui", entrypoints=("macos.mjs", "formal-permission.mjs"),
    ),
    SharedComponentSpec(
        name="doubaowork",
        version="0.8.26",
        source_root="tools/report/e2e-shared/doubaowork",
        vendor_root="vendor/e2e-shared/doubaowork",
        entrypoints=("controller.mjs", "native-evidence.mjs", "runtime-dispatcher.mjs", "runtime-moa.mjs", "probe.mjs", "process-cleanup.mjs", "select-folder.swift", "tool-counts.mjs", "presentation-proof.mjs"),
    ),
    SharedComponentSpec(
        name="report-reference-data",
        version="1.1.0",
        source_root="tools/report/data",
        vendor_root="vendor/e2e-shared/report-reference-data",
        entrypoints=("entities.yaml", "checkpoint_capability_map7.yaml", "checkpoint_capability_map5.yaml"),
    ),
    SharedComponentSpec(
        name="workbuddy-jsonl-metrics",
        version="0.2.10",
        source_root="tools/report/e2e-shared/workbuddy-jsonl-metrics",
        vendor_root="vendor/e2e-shared/workbuddy-jsonl-metrics",
        entrypoints=("index.mjs", "timing.mjs", "children.mjs"),
    ),
    SharedComponentSpec(
        name="workbuddy-evidence",
        version="0.3.1",
        source_root="tools/report/e2e-shared/workbuddy-evidence",
        vendor_root="vendor/e2e-shared/workbuddy-evidence",
        entrypoints=("native-history.mjs", "runtime-api.mjs", "cleanup.mjs"),
    ),
    SharedComponentSpec(
        name="desktop-runtime",
        version="1.0.1",
        source_root="tools/report/e2e-shared/desktop-runtime",
        vendor_root="vendor/e2e-shared/desktop-runtime",
        entrypoints=("process.mjs",),
    ),
    SharedComponentSpec(
        name="task-process-cleanup",
        version="0.2.1",
        source_root="tools/report/e2e-shared/task-process-cleanup",
        vendor_root="vendor/e2e-shared/task-process-cleanup",
        entrypoints=("cleanup-evidence.mjs", "macos-task-processes.mjs"),
    ),
    SharedComponentSpec(
        name="desktop-app-discovery",
        version="1.3.0",
        source_root="tools/report/e2e-shared/desktop-app-discovery",
        vendor_root="vendor/e2e-shared/desktop-app-discovery",
        entrypoints=("index.mjs", "profiles.mjs", "cli.mjs"),
    ),
    SharedComponentSpec(
        name="desktop-debug",
        version="1.1.0",
        source_root="tools/report/e2e-shared/desktop-debug",
        vendor_root="vendor/e2e-shared/desktop-debug",
        entrypoints=("restart_macos_desktop_debug.sh",),
    ),
    SharedComponentSpec(
        name="resource-metrics",
        version="1.1.0",
        source_root="tools/report/e2e-shared/resource-metrics",
        vendor_root="vendor/e2e-shared/resource-metrics",
        entrypoints=("native-parsers.mjs", "trace-io.mjs", "flow-timing.mjs"),
    ),
    SharedComponentSpec(
        name="workspace-integrity",
        version="1.0.0",
        source_root="tools/report/e2e-shared/handoff",
        vendor_root="vendor/e2e-shared/handoff",
        entrypoints=("workspace-integrity.mjs",),
    ),
    SharedComponentSpec(
        name="dataset-bundle-verifier",
        version="1.0.1",
        source_root="eval_general_e2e/shared/dataset_bundle",
        vendor_root="vendor/e2e-shared/dataset-bundle",
        entrypoints=("verify.py",),
    ),
    SharedComponentSpec(
        name="grading-core",
        version="0.16.4",
        source_root="src/wildclawbench_grading_core",
        vendor_root="vendor/e2e-shared/wildclawbench_grading_core",
        entrypoints=("__init__.py", "source_repairs.py", "cli_rule_repairs.py", "pdf_integrity.py", "inventory_calls.py", "native_text.py", "office_runtime.py", "image_evidence.py", "html_runtime.py", "html_observer.mjs"),
    ),
    SharedComponentSpec(
        name="general-contracts",
        version="1.3.3",
        source_root="eval_general_e2e/contracts",
        vendor_root="vendor/e2e-shared/general-contracts",
        entrypoints=("validator.py", "execution_state.py", "schemas/general-execution-state-v1.schema.json",
                     "collection_validation.py", "schemas/trace-index-v2.schema.json", "utf8_redecode.py", "astronstudio_terminal_projection.py"),
    ),
    SharedComponentSpec(
        name="web-3d",
        version="1.0.0",
        source_root="src/wildclawbench_web3d",
        vendor_root="vendor/e2e-shared/web-3d",
        entrypoints=("__init__.py", "dimensions.json"),
    ),
)

ASTRONSTUDIO_COMPONENT_NAMES = frozenset(
    {
        "desktop-runtime",
        "desktop-app-discovery",
        "resource-metrics",
        "workspace-integrity",
    }
)


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def inspect_shared_component_layout(
    repo_root: Union[str, Path],
    *,
    adapter: str = "astronstudio",
) -> Dict[str, object]:
    """Validate canonical sources and one explicitly selected adapter binding.

    The default preserves the original AstronStudio report and strict binding.
    New adapters declare a non-empty subset of catalog components.
    """

    if not isinstance(adapter, str) or not ADAPTER_ID.fullmatch(adapter):
        raise ValueError("adapter must be a lowercase slug")
    root = Path(repo_root).expanduser().resolve()
    catalog_file = root / "tools/report/e2e-shared/components.json"
    binding_file = root / f"eval_general_e2e/adapters/{adapter}/components.json"
    errors: List[Dict[str, str]] = []
    rows: List[Dict[str, object]] = []

    try:
        catalog = _read_json(catalog_file)
    except (OSError, json.JSONDecodeError) as exc:
        catalog = None
        errors.append({"code": "SHARED_COMPONENT_CATALOG_INVALID", "detail": str(exc)})

    actual_components: Dict[str, object] = {}
    if not isinstance(catalog, dict) or catalog.get("schema_version") != SOURCE_CATALOG_SCHEMA:
        if catalog is not None:
            errors.append({
                "code": "SHARED_COMPONENT_CATALOG_INVALID",
                "detail": "source catalog schema mismatch",
            })
    elif not isinstance(catalog.get("components"), list):
        errors.append({
            "code": "SHARED_COMPONENT_CATALOG_INVALID",
            "detail": "components must be an array",
        })
    else:
        for item in catalog["components"]:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                errors.append({
                    "code": "SHARED_COMPONENT_CATALOG_INVALID",
                    "detail": "component entry must have a string name",
                })
                continue
            if item["name"] in actual_components:
                errors.append({
                    "code": "SHARED_COMPONENT_CATALOG_INVALID",
                    "detail": f"duplicate component: {item['name']}",
                })
            actual_components[item["name"]] = item

    for expected in EXPECTED_COMPONENTS:
        item = actual_components.get(expected.name)
        row_errors: List[str] = []
        if not isinstance(item, dict):
            row_errors.append("missing catalog entry")
        else:
            if item.get("version") != expected.version or not SEMVER.fullmatch(str(item.get("version", ""))):
                row_errors.append(f"version must be fixed at {expected.version}")
            if item.get("source_root") != expected.source_root:
                row_errors.append("source_root mismatch")
            if item.get("vendor_root") != expected.vendor_root:
                row_errors.append("vendor_root mismatch")
            if tuple(item.get("entrypoints", ())) != expected.entrypoints:
                row_errors.append("entrypoints mismatch")
        component_root = root / expected.source_root
        if not component_root.is_dir() or component_root.is_symlink():
            row_errors.append("source root missing or symbolic link")
        for entrypoint in expected.entrypoints:
            source = component_root / entrypoint
            if not source.is_file() or source.is_symlink():
                row_errors.append(f"entrypoint missing or symbolic link: {entrypoint}")
        if "skills/web-e2e" in expected.source_root:
            row_errors.append("canonical source cannot live under a Web Skill")
        for detail in row_errors:
            errors.append({
                "code": "SHARED_COMPONENT_INVALID",
                "component": expected.name,
                "detail": detail,
            })
        rows.append({
            "name": expected.name,
            "version": expected.version,
            "source_root": expected.source_root,
            "vendor_root": expected.vendor_root,
            "entrypoints": list(expected.entrypoints),
            "valid": not row_errors,
        })

    extra_names = sorted(set(actual_components) - {item.name for item in EXPECTED_COMPONENTS})
    if extra_names:
        errors.append({
            "code": "SHARED_COMPONENT_CATALOG_INVALID",
            "detail": f"unexpected components: {extra_names}",
        })

    try:
        if binding_file.is_symlink() or not binding_file.resolve().is_relative_to(root):
            raise ValueError("binding must be a regular file inside the repository")
        binding = _read_json(binding_file)
    except (OSError, ValueError) as exc:
        binding = None
        errors.append({"code": "GENERAL_ADAPTER_BINDING_INVALID", "detail": str(exc)})
    expected_versions = {
        item.name: item.version
        for item in EXPECTED_COMPONENTS
        if item.name in ASTRONSTUDIO_COMPONENT_NAMES
    }
    if not isinstance(binding, dict) or binding.get("schema_version") != GENERAL_BINDING_SCHEMA:
        if binding is not None:
            errors.append({
                "code": "GENERAL_ADAPTER_BINDING_INVALID",
                "detail": "binding schema mismatch",
            })
    else:
        if binding.get("adapter") != adapter:
            errors.append({
                "code": "GENERAL_ADAPTER_BINDING_INVALID",
                "detail": f"adapter must be {adapter}",
            })
        requested = binding.get("components")
        catalog_versions = {item.name: item.version for item in EXPECTED_COMPONENTS}
        valid_versions = isinstance(requested, dict) and bool(requested) and all(
            name in catalog_versions and version == catalog_versions[name]
            for name, version in requested.items()
        )
        if not valid_versions or (adapter == "astronstudio" and requested != expected_versions):
            errors.append({
                "code": "GENERAL_ADAPTER_BINDING_INVALID",
                "detail": "component versions do not match the source catalog",
            })
        entrypoint = binding.get("entrypoint")
        if entrypoint != f"eval_general_e2e/adapters/{adapter}/components.mjs":
            errors.append({
                "code": "GENERAL_ADAPTER_BINDING_INVALID",
                "detail": "entrypoint mismatch",
            })
        elif (not (root / entrypoint).is_file()
              or (root / entrypoint).is_symlink()
              or not (root / entrypoint).resolve().is_relative_to(root)):
            errors.append({
                "code": "GENERAL_ADAPTER_BINDING_INVALID",
                "detail": "entrypoint is missing",
            })

    return {
        "schema_version": "wildclawbench.general-e2e-shared-layout-check/v1",
        "status": "PASS" if not errors else "FAIL",
        "catalog": catalog_file.relative_to(root).as_posix(),
        "binding": binding_file.relative_to(root).as_posix(),
        "components": rows,
        "errors": errors,
    }
