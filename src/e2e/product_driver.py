"""Native QwenWork and DoubaoWork execution on an existing Windows template."""
import hashlib
import json
from pathlib import PureWindowsPath
import shlex

from .common import E2EError, atomic_json
from .product_trace import normalize_product


class ProductSandboxMixin:
    def salvage(self):
        # A failure before native-before was saved must not turn the synced
        # browser history into this attempt's diagnostic export.
        self._failure_inventory_scope = True
        try:
            return super().salvage()
        finally:
            self._failure_inventory_scope = False

    def _inventory_native(self, sid):
        if self.product != "doubaowork":
            selected = getattr(self, "_native_session_id", None)
            if getattr(self, "_failure_inventory_scope", False) and not selected:
                return {}
            rows = super()._inventory_native(sid)
            return {path: info for path, info in rows.items()
                    if not selected or PureWindowsPath(path).stem == selected}
        from .backend import powershell, _decode_output
        selected = getattr(self, "_native_session_id", None)
        row = self.store.get(self.key) if getattr(self, "store", None) else {}
        if (row.get("dispatch_armed_at") or getattr(self, "_failure_inventory_scope", False)) and not selected:
            try:
                data = json.loads(self.client.windows_download(sid, r"C:\ProgramData\WGUI\staging\native-navigation.json").decode("utf-8-sig"))
                if isinstance(data, dict) and {"code", "data"} <= data.keys(): data = data["data"]
                if (isinstance(data, dict) and data.get("source") == "native-uia-document-url/v1"
                        and data.get("prompt_sha256") == hashlib.sha256(self._prompt_input()[0]).hexdigest()
                        and data.get("uri") == "chrome://doubaowork-chat/chat/" + str(data.get("conversation_id"))):
                    selected = self._native_session_id = data["conversation_id"]
            except (FileNotFoundError, ValueError):
                pass
            if not selected:
                # Failed submissions without a bound UI identity must never
                # export other users' synchronized conversation caches.
                return {}
        import re
        if selected and not re.fullmatch(r"[0-9A-Za-z_-]{1,128}", selected):
            raise E2EError("PRODUCT_NATIVE_SESSION_INVALID")
        script = r"""$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$rows=@();
$root='C:\Users\Docker\AppData\Local\DoubaoWork\User Data';$selected='__SESSION__';
foreach($profile in @(Get-ChildItem -LiteralPath $root -Directory|Where-Object {$_.Name -match '^(Default|Profile [0-9]+)$'})){
 $sessions=Join-Path $profile.FullName '.doubaowork\agent_mode\workspace\.sessions';if($selected){$sessions=Join-Path $sessions $selected};
 if(Test-Path -LiteralPath $sessions){$rows+=@(Get-ChildItem -LiteralPath $sessions -Recurse -Filter 'trajectory.jsonl' -File|Select-Object FullName,Length,@{Name='Sha256';Expression={(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()}})}
};$out=ConvertTo-Json -InputObject $rows -Compress;[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($out)))
""".replace("__SESSION__", selected or "")
        rows = _decode_output(self.client.windows_execute(sid, powershell(script), timeout=120))
        if not isinstance(rows, list) or len(rows) > 10_000:
            raise E2EError("NATIVE_INVENTORY_INVALID")
        return {item["FullName"]: item for item in rows}

    def _prepare_runtime(self, sid):
        from .backend import powershell, _decode_output
        script = """import hashlib, importlib.util, json, pathlib, typing
from controller.contracts.models import ProductUIConfig, RunRequestV2
product = PRODUCT
spec = importlib.util.find_spec('guest.products.' + product + '.ui_driver')
root = pathlib.Path(spec.origin).parent if spec and spec.origin else None
print(json.dumps({'products': list(typing.get_args(RunRequestV2.model_fields['product'].annotation)),
 'ui_fields': list(ProductUIConfig.model_fields),
 'driver_sha256': hashlib.sha256((root/'ui_driver.py').read_bytes()).hexdigest() if root else None}))
""".replace("PRODUCT", repr(self.product))
        value = json.loads(self.client.checked(sid, "/opt/wgui-venv/bin/python -c " + shlex.quote(script), timeout=30))
        atomic_json(self.staging / "metadata/controller-capabilities.json", value)
        if self.product not in value.get("products", []) or not {"model", "permission", "mode"} <= {"model", *value.get("ui_fields", [])}:
            raise E2EError("DEPLOYED_CONTROLLER_PRODUCT_UNSUPPORTED: " + self.product)
        display_name = "千问办公" if self.product == "qwenwork" else "豆包工作"
        script = r"""$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';
$rows=@(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue|Where-Object {$_.DisplayName -eq '__NAME__'}|Select-Object DisplayName,DisplayVersion);
$out=ConvertTo-Json -InputObject $rows -Compress;[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($out)))
""".replace("__NAME__", display_name)
        installed = _decode_output(self.client.windows_execute(sid, powershell(script), timeout=30))
        atomic_json(self.staging / "metadata/installed-client.json", {"product": self.product,
            "version": installed[0].get("DisplayVersion") if len(installed) == 1 else None,
            "source": "Windows installed application registry", "observations": installed})
        if self.product == "doubaowork":
            from .doubao_device import verify
            verify(self, sid)
            from .doubao_runtime import prepare
            prepare(self, sid)

    def _read_diagnostics(self, sid):
        value = json.loads(self.client.windows_download(sid, r"C:\ProgramData\WGUI\staging\diagnostics.json").decode("utf-8-sig"))
        if isinstance(value, dict) and {"code", "msg", "data"} <= value.keys():
            if value["code"] != 0:
                raise E2EError("PRODUCT_DIAGNOSTICS_DOWNLOAD_REJECTED")
            value = value["data"]
        return value

    def _usage_rows(self, sid, session_id):
        from .backend import powershell, _decode_output
        if self.product != "qwenwork":
            return []
        # The primary conversation is selected first. Never scrape other users'
        # session directories or trust a controller token total without its log.
        script = r"""$ErrorActionPreference='Stop';$rows=@();$sid=__SESSION__;
$roots=@(Get-ChildItem -LiteralPath 'C:\Users\Docker\.qwenworkcn\logs\sessions' -Directory -ErrorAction SilentlyContinue|ForEach-Object {Join-Path $_.FullName $sid}|Where-Object {Test-Path -LiteralPath $_});
if($roots.Count -eq 1){$files=@(Get-ChildItem -LiteralPath (Join-Path $roots[0] 'segments') -Filter '*.jsonl' -File);foreach($f in $files){if($f.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'USAGE_LINK_FORBIDDEN'};foreach($line in [IO.File]::ReadAllLines($f.FullName)){if($line.Trim()){$rows+=($line|ConvertFrom-Json)}}}};
$out=ConvertTo-Json -InputObject $rows -Depth 70 -Compress;[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($out)))
""".replace("__SESSION__", "'" + session_id.replace("'", "''") + "'")
        try:
            rows = _decode_output(self.client.windows_execute(sid, powershell(script), timeout=60))
            return rows if isinstance(rows, list) else []
        except Exception as error:
            atomic_json(self.staging / "metadata/usage-collection-warning.json", {"error": str(error)})
            return []

    def _bound_native(self, sid, before, report, identity, prompt, stage):
        from .backend import GUEST_WORKSPACE, _check_native_binding
        product = json.loads(self.client.download(sid, f"/logs/agent/native-trajectory/{self.product}-trajectory/report.json"))
        if product.get("completion_source") == self.product + "_native_trace":
            self._native_session_id = product.get("session_id")
        after = self._inventory_native(sid)
        atomic_json(self.staging / "metadata" / ("native-" + stage + ".json"), after)
        changed = [path for path in after if before.get(path) != after[path]]
        if self.product == "doubaowork":
            selected_session = product.get("session_id")
            if not isinstance(selected_session, str) or not selected_session:
                raise E2EError("PRODUCT_NATIVE_SESSION_MISSING")
            # Other browser profiles and historical sessions are not inputs to
            # this turn. The controller binds its fresh session before sending.
            unrelated = [path for path in changed if PureWindowsPath(path).parents[3].name != selected_session]
            changed = [path for path in changed if path not in unrelated]
            atomic_json(self.staging / "metadata" / (stage + "-native-scope.json"),
                        {"session_id": selected_session, "excluded_paths": unrelated, "selected_paths": changed})
        diagnostics = self._read_diagnostics(sid)
        usage_rows = self._usage_rows(sid, product.get("session_id", ""))
        atomic_json(self.staging / "metadata" / (self.product + "-product-report.json"), product)
        atomic_json(self.staging / "metadata" / (self.product + "-diagnostics.json"), diagnostics)
        atomic_json(self.staging / "metadata" / (self.product + "-usage-segments.json"), usage_rows)
        directory = self.staging / "native" / stage
        directory.mkdir(parents=True, exist_ok=True)
        bound, failures = [], []
        for path in changed:
            windows_path = PureWindowsPath(path)
            if not windows_path.is_relative_to(PureWindowsPath(self.native_root)):
                raise E2EError("NATIVE_PATH_OUTSIDE_ROOT")
            # trajectory.jsonl is repeated in Doubao subagents. A digest prefix
            # prevents overwrites even when a failed attempt has multiple logs.
            name = hashlib.sha256(path.encode()).hexdigest()[:12] + "-" + windows_path.name
            data = self.client.windows_download(sid, path)
            if len(data) != after[path]["Length"] or hashlib.sha256(data).hexdigest() != after[path]["Sha256"]:
                raise E2EError("NATIVE_TRANSFER_MISMATCH")
            local = directory / name
            local.write_bytes(data)
            session_id = windows_path.stem if self.product == "qwenwork" else windows_path.parents[3].name
            ownership = {"source_path": path, "session_id": session_id, "fresh": path not in before,
                         "changed_count": len(changed), "raw_sha256": hashlib.sha256(data).hexdigest()}
            try:
                binding = normalize_product(local, product=self.product, identity=identity, prompt=prompt,
                    guest_cwd=GUEST_WORKSPACE, requested_model=self.unit["model"], requested_effort=self.unit.get("reasoning_effort"), report=report,
                    product_report=product, diagnostics=diagnostics, ownership=ownership, usage_rows=usage_rows)
                bound.append((local, binding))
            except E2EError as error:
                failures.append({"file": name, "error": str(error)})
        _check_native_binding(self.staging, stage, changed, bound, failures)
        return bound[0]


