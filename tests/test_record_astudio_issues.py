"""Behavioral tests for the offline handoff package and the Feishu readback."""

import base64
import copy
import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / "tools/report/skills/record-astudio-issues/scripts"
)


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load_script("build_packet").build
verify = load_script("verify_feishu").verify


@pytest.fixture()
def sample(tmp_path):
    raw = tmp_path / "in"
    raw.mkdir()
    records = []
    for i in ("1", "2"):
        key = "task-" + i
        folder = raw / key
        folder.mkdir()
        binding = {
            "task_id": key,
            "unit_id": "A",
            "attempt_id": "try-" + i,
            "version": "v1",
        }
        (folder / "source.json").write_text(
            json.dumps(dict(binding, round_id="r", changes=[], kernel_origin="stock"))
        )
        (folder / "question.md").write_text("task " + i)
        (folder / "response.md").write_text("answer " + i)
        (folder / "events.jsonl").write_text(json.dumps({"line": int(i)}))
        (folder / "screen.png").write_bytes(
            base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRfcAAAAASUVORK5CYII="
            )
        )
        records.append(
            dict(
                binding,
                key=key,
                classification="待核验",
                issue_type="执行中断",
                outcome="首跑未完成，重跑后完成。",
                group="观察",
                title=key,
                question="核对记录",
                observed="已恢复",
                impact="等待",
                evidence="L1",
                boundary="仅有沙箱样本",
                next="核查请求",
                locator="thread-" + i,
                prompt=["question.md"],
                outputs=["response.md"],
                logs=["events.jsonl"],
                screens=[
                    {
                        "path": "screen.png",
                        "caption": "完成画面 " + i,
                        "source": "执行终屏",
                    }
                ],
            )
        )
    unit = {
        "round_id": "r",
        "kernel": "stock",
        "environment": "sandbox",
        "changes": [],
        "proof": "bound runtime",
        "name": "测试单元",
    }
    m = {
        "round_id": "r",
        "title": "sample",
        "units": {"A": unit},
        "intro": "intro",
        "closing": "end",
        "records": records,
    }
    return m, raw, tmp_path / "out"


def run(sample):
    data, root, out = sample
    path = root / "manifest.json"
    path.write_text(json.dumps(data))
    return build(path, out)


@pytest.mark.parametrize(
    "problem",
    [
        "round",
        "kernel",
        "override",
        "login",
        "attempt",
        "duplicate",
        "shot",
        "secret",
        "symlink",
        "output",
        "log",
        "no-boundary",
        "no-outcome",
        "no-symptom",
        "quality",
        "slow",
        "score",
        "grading-source",
        "no-kernel-origin",
        "kernel-mismatch",
        "stock-acode",
        "unit-alias",
    ],
)
def test_bad_evidence_is_not_packaged(sample, problem):
    m, raw, out = sample
    rec = m["records"][0]
    unit = m["units"]["A"]
    if problem == "round":
        unit["round_id"] = "old"
    if problem == "kernel":
        unit["kernel"] = "modified"
    if problem == "override":
        p = raw / "task-1/source.json"
        p.write_text(
            json.dumps(
                {**json.loads(p.read_text()), "changes": ["upload_files", "acode"]}
            )
        )
    if problem == "login":
        unit["changes"] = ["astudio_login"]
    if problem == "attempt":
        rec["attempt_id"] = "wrong"
    if problem == "duplicate":
        m["records"].append(copy.deepcopy(rec))
    if problem == "shot":
        rec.update(screens=[], screens_gap="no image")
    if problem == "secret":
        (raw / "task-1/response.md").write_text(
            "Authorization: Bearer dummy-secret-test-value"
        )
    if problem == "symlink":
        rec["outputs"] = ["other.md"]
        (raw / "task-1/other.md").symlink_to(raw / "task-2/response.md")
    if problem == "output":
        rec["outputs"] = []
    if problem == "log":
        rec["logs"] = ["../task-2/events.jsonl"]
    if problem == "no-boundary":
        rec.pop("boundary")
    if problem == "no-outcome":
        rec.pop("outcome")
    if problem == "no-symptom":
        rec.pop("issue_type")
    if problem == "quality":
        rec["issue_type"] = "回答不完整"
    if problem == "slow":
        rec["issue_type"] = "目录加载慢"
    if problem == "score":
        rec["score"] = 0.5
    if problem in {"grading-source", "no-kernel-origin", "kernel-mismatch"}:
        path = raw / "task-1/source.json"
        data = json.loads(path.read_text())
        if problem == "grading-source":
            data["judgments"] = [{}]
        elif problem == "no-kernel-origin":
            data.pop("kernel_origin")
        else:
            data["kernel_origin"] = "replaced"
        path.write_text(json.dumps(data))
    if problem == "stock-acode":
        unit["changes"] = ["acode"]
    if problem == "unit-alias":
        rec["unit_ref"] = "B"
        m["units"]["B"] = dict(unit, unit_id="another")
    with pytest.raises(ValueError):
        run(sample)
    assert not out.exists()


def test_reconnect_can_be_recorded_even_when_same_turn_completes(sample):
    data, _, out = sample
    row = data["records"][0]
    row.update(
        issue_type="模型重连",
        observed="Reconnecting... 1/5",
        outcome="同一轮出现 task_complete",
        impact="出现一次警告后继续执行",
    )
    assert run(sample) == (2, 2)
    preview = (out / "preview.md").read_text()
    assert "模型重连" in preview and row["outcome"] in preview


@pytest.mark.parametrize("same_unit", [False, True])
@pytest.mark.parametrize("login", [False, True])
def test_keep_replaced_kernel_and_bind_each_attempt(sample, same_unit, login):
    m, raw, out = sample
    setup = ["upload_files", "acode"]
    if login:
        setup.append("astudio_login")
    uid = "A" if same_unit else "B"
    unit = dict(
        m["units"]["A"],
        name="组合环境",
        kernel="replaced",
        changes=setup,
        unit_id=uid,
    )
    if login:
        unit["account_control"] = "对照同路径成功样本"
    m["units"]["B"] = unit
    row = m["records"][1]
    row.update(unit_id=uid, unit_ref="B", issue_type="界面报错", related=True)
    source = raw / "task-2/source.json"
    data = json.loads(source.read_text())
    data.update(unit_id=uid, changes=setup, kernel_origin="replaced")
    if same_unit:
        row.update(task_id="task-1", version="v2")
        data.update(task_id="task-1", version="v2")
    source.write_text(json.dumps(data))
    assert run(sample) == (2, 2)
    preview = (out / "preview.md").read_text()
    assert "原装内核" in preview and "替换内核 · 界面报错" in preview
    with zipfile.ZipFile(out / "AStudio-evidence.zip") as archive:
        assert json.loads(archive.read("task-2/source.json")) == data
        assert row["outcome"] in archive.read("task-2/CASE.md").decode()


def test_honest_gaps_and_hashes(sample):
    m, raw, out = sample
    (raw / "task-1/screen.png").unlink()
    m["records"][0].update(
        screens=[], screens_gap="capture failed", outputs=[], outputs_gap="before send"
    )
    assert run(sample) == (2, 1)
    assert "capture failed" in (out / "preview.md").read_text()
    with zipfile.ZipFile(out / "AStudio-evidence.zip") as archive:
        assert "task-1/response.md" not in archive.namelist()
        assert archive.read("task-2/response.md") == b"answer 2"
        assert hashlib.sha256(b"answer 2").hexdigest().encode() in archive.read(
            "SHA256.csv"
        )
    with pytest.raises(ValueError):
        run(sample)


def test_verify_binds_images_to_headings_and_checks_download(sample):
    assert run(sample) == (2, 2)
    _, _, out = sample
    path = out / "AStudio-evidence.zip"
    receipts = {path.name: "zip"}
    items = [
        {
            "block_type": 1,
            "block_id": "root",
            "children": ["h1", "i1", "h2", "i2", "view"],
        }
    ]
    for i in ("1", "2"):
        receipts["task-" + i + "/screen.png"] = i
        items.append(
            {
                "block_type": 5,
                "block_id": "h" + i,
                "heading3": {"elements": [{"text_run": {"content": "task-" + i}}]},
            }
        )
        items.append(
            {
                "block_type": 27,
                "block_id": "i" + i,
                "image": {
                    "token": i,
                    "caption": {"content": "执行终屏 · 完成画面 " + i},
                },
            }
        )
    items.append({"block_id": "view", "block_type": 33, "children": ["file"]})
    items.append(
        {
            "block_id": "file",
            "block_type": 23,
            "file": {"token": "zip", "name": path.name},
        }
    )
    assert verify(out, items, receipts, path) == 2
    for order in (
        ["h1", "i2", "h2", "i1"],
        ["h1", "i1", "i2", "h2"],
        ["h1", "h2", "i2"],
    ):
        wrong = copy.deepcopy(items)
        wrong[0]["children"] = order + ["view"]
        with pytest.raises(ValueError):
            verify(out, wrong, receipts, path)
    path.write_bytes(b"partial")
    with pytest.raises(ValueError):
        verify(out, items, receipts, path)
