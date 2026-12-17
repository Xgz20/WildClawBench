#!/usr/bin/env python3
"""Build a reviewed AStudio round into ordered Feishu sections and a per-case ZIP. Offline only."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path

PICTURES = {".png", ".jpg", ".jpeg"}
KERNELS = {"stock": "原装内核", "replaced": "替换内核", "unknown": "内核待核"}
FUNCTIONAL_ISSUES = {
    "执行中断",
    "模型重连",
    "界面报错",
    "启动或登录失败",
    "功能阻塞",
    "状态不一致",
    "交付链路故障",
    "其他功能故障",
}
GRADING_FIELDS = {
    "score",
    "total_score",
    "grading",
    "rubric",
    "score_analysis",
    "judgments",
    "rule_scores",
}
TEXT = {".txt", ".md", ".json", ".jsonl", ".csv", ".log", ".tsv"}
SECRET = re.compile(
    r"""(?i)-----BEGIN [\w ]*PRIVATE KEY-----|bearer\s+[a-z0-9._~+/-]{8,}|"""
    r"""(?:authorization|cookie|password|passwd|api[_-]?key|modelBearerToken|access_token|refresh_token|token)["']?\s*[:=]\s*["']?[^\s",}]{6,}|"""
    r"""/v1/novnc/|[?&](?:signature|x-amz-signature|token)="""
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def need(data, key):
    value = data.get(key)
    require(isinstance(value, str) and value.strip(), f"missing text: {key}")
    return value.strip()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_asset(root, name):
    path = Path(name)
    require(
        not path.is_absolute()
        and ".." not in path.parts
        and path.as_posix() == name
        and "\\" not in name
        and not re.search(r"[:\x00-\x1f]", name),
        f"unsafe path: {name}",
    )
    item = root / path
    require(
        item.resolve().is_relative_to(root)
        and item.is_file()
        and not any(
            (root / Path(*path.parts[:n])).is_symlink()
            for n in range(1, len(path.parts) + 1)
        ),
        f"missing or linked file: {name}",
    )
    raw = item.read_bytes()
    ext = path.suffix.lower()
    require(raw and ext in TEXT | PICTURES, f"empty or unsupported: {name}")
    if ext in PICTURES:
        signature = b"\x89PNG\r\n\x1a\n" if ext == ".png" else b"\xff\xd8\xff"
        require(raw.startswith(signature), f"bad image: {name}")
    else:
        text = raw.decode("utf-8-sig")
        require(
            "\x00" not in text and not SECRET.search(text),
            f"review sensitive content: {name}",
        )
        if ext == ".json":
            json.loads(text)
        elif ext == ".jsonl":
            for line in text.split("\n"):
                if line.strip():
                    json.loads(line)
    return raw


def build(manifest, output):
    root = manifest.resolve().parent
    m = json.loads(manifest.read_text(encoding="utf-8-sig"))
    require(not output.exists(), "output exists; use a new directory")
    require(
        not SECRET.search(json.dumps(m, ensure_ascii=False)),
        "review sensitive text in manifest",
    )
    title, scope = need(m, "title"), need(m, "round_id")
    require(m.get("records") and m.get("units"), "empty report")
    for uid, unit in m["units"].items():
        if "unit_id" in unit:
            need(unit, "unit_id")
        require(unit.get("round_id") == scope, f"{uid}: wrong round")
        require(unit.get("kernel") in KERNELS, f"{uid}: unknown kernel origin")
        changes = unit.get("changes")
        require(
            isinstance(changes, list)
            and all(isinstance(step, str) and step.strip() for step in changes),
            f"{uid}: expected a list of observed setup steps",
        )
        require(
            not (unit["kernel"] == "stock" and "acode" in changes),
            f"{uid}: ACode replacement contradicts stock kernel",
        )
        require(
            unit.get("environment") in ("desktop", "sandbox"),
            f"{uid}: unknown environment",
        )
        need(unit, "name")
        need(unit, "proof")
        if "astudio_login" in changes:
            need(unit, "account_control")
    steps, files, index, attempts = [], {}, [], set()

    def attach(path):
        if path not in files:
            files[path] = read_asset(root, path)
        return path

    def section(text):
        require(
            not re.search(r"!\[.*?\]\(|<img\b", text, re.IGNORECASE),
            "insert screenshots via image steps",
        )
        steps.append({"kind": "markdown", "text": text})

    section(need(m, "intro"))
    group = None
    for row in m["records"]:
        key = need(row, "key")
        require(
            re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", key)
            and key.casefold() not in {k.casefold() for k in index},
            f"invalid or repeated key: {key}",
        )
        unit_id = need(row, "unit_id")
        ref_key = need(row, "unit_ref") if "unit_ref" in row else unit_id
        unit = m["units"].get(ref_key)
        require(unit is not None, f"{key}: unit outside this round")
        require(
            unit.get("unit_id", ref_key) == unit_id, f"{key}: unit reference mismatch"
        )
        kind = need(row, "issue_type")
        require(kind in FUNCTIONAL_ISSUES, f"{key}: a functional symptom is required")
        require(
            GRADING_FIELDS.isdisjoint(row),
            f"{key}: keep scoring evidence in low-score-analysis",
        )
        binding = {
            k: need(row, k) for k in ("unit_id", "task_id", "attempt_id", "version")
        }
        metadata = json.loads(files[attach(f"{key}/source.json")].decode("utf-8-sig"))
        require(
            all(
                metadata.get(k) == value
                for k, value in {**binding, "round_id": scope}.items()
            ),
            f"{key}: source binding mismatch",
        )
        require(
            metadata.get("changes") == unit["changes"]
            and metadata.get("kernel_origin") == unit["kernel"],
            f"{key}: execution setup mismatch",
        )
        require(
            GRADING_FIELDS.isdisjoint(metadata),
            f"{key}: project source metadata without grading details",
        )
        ref = (unit_id, binding["attempt_id"])
        require(ref not in attempts, f"{key}: group signals for the same attempt")
        attempts.add(ref)
        require(
            row.get("classification") in ("已确认", "部分确认", "待核验"),
            f"{key}: missing classification",
        )
        index.append(key)
        if group != need(row, "group"):
            group = row["group"]
            section(
                "## "
                + group
                + ("\n\n" + row["group_note"] if row.get("group_note") else "")
            )
        context = f"{unit['name']} · {row['version']} · {KERNELS[unit['kernel']]}"
        lines = [
            f"### {need(row, 'title')}",
            f"**{context}** · {kind} · {row['classification']}",
        ]
        for label, k in [
            ("题目", "question"),
            ("现场", "observed"),
            ("结果", "outcome"),
            ("影响", "impact"),
            ("依据", "evidence"),
            ("边界", "boundary"),
            ("复验", "next"),
        ]:
            lines.append(f"- **{label}**　{need(row, k)}")
        tick = chr(96)
        lines.append(
            f"- **定位**　{tick}{row['task_id']}{tick} · {tick}{row['attempt_id']}{tick} · {need(row, 'locator')}"
        )
        for label, field in [("题面", "prompt"), ("产物", "outputs"), ("轨迹", "logs")]:
            paths = row.get(field, [])
            require(isinstance(paths, list), f"{key}: invalid {field}")
            if not paths:
                lines.append(f"- **{label}缺口**　{need(row, field + '_gap')}")
            for path in paths:
                require(
                    path.casefold() not in {"case.md", "source.json"},
                    f"{key}: reserved file",
                )
                require(
                    Path(path).suffix.lower() in TEXT,
                    f"{key}: use image step for screenshots",
                )
                attach(f"{key}/{path}")
        screens = row.get("screens", [])
        if not screens:
            lines.append("- **截图缺口**　" + need(row, "screens_gap"))
        available = {
            p.relative_to(root / key).as_posix()
            for p in (root / key).rglob("*")
            if p.is_file() and p.suffix.lower() in PICTURES
        }
        declared = [need(img, "path") for img in screens]
        require(
            set(declared) == available and len(available) == len(declared),
            f"{key}: unmatched screenshot",
        )
        lines.append(f"- **取证目录**　{tick}{key}/{tick}")
        detail = "\n\n".join(lines[:2]) + "\n\n" + "\n".join(lines[2:])
        files[f"{key}/CASE.md"] = (detail + "\n").encode("utf-8")
        if row.get("related") and screens:
            require(
                row.get("outputs") and row.get("logs") and row.get("prompt"),
                f"{key}: use a full record when evidence is missing",
            )
            section(
                f"### {row['title']}\n\n{context} · {kind} · {row['classification']}\n\n"
                f"{row['observed']} {row['outcome']} {row['impact']}\n\n"
                f"{row['evidence']} {row['boundary']} {row['locator']} · 附件 {tick}{key}/{tick}"
            )
        else:
            section(detail)
        for img in screens:
            source = need(img, "source")
            require(
                source in ("异常现场", "执行终屏", "原会话补拍", "独立复现"),
                f"{key}: missing image provenance",
            )
            path = attach(f"{key}/{img['path']}")
            steps.append(
                {
                    "kind": "image",
                    "path": path,
                    "caption": source + " · " + need(img, "caption"),
                    "sha256": digest(files[path]),
                }
            )
    for path in m.get("supplements", []):
        require(
            path.startswith("index/") and Path(path).suffix.lower() in TEXT,
            "invalid supplement",
        )
        attach(path)
    section(need(m, "closing"))
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["file", "bytes", "sha256"])
    for name, raw in sorted(files.items()):
        writer.writerow([name, len(raw), digest(raw)])
    files["SHA256.csv"] = buf.getvalue().encode("utf-8-sig")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dest = Path(tmp)
        bundle = dest / "AStudio-evidence.zip"
        with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, raw in sorted(files.items()):
                z.writestr(name, raw)
        with zipfile.ZipFile(bundle) as z:
            require(z.testzip() is None and set(z.namelist()) == set(files), "bad zip")
        preview = []
        for pos, step in enumerate(steps, 1):
            if step["kind"] == "image":
                p = dest / step["path"]
                p.parent.mkdir(exist_ok=True, parents=True)
                p.write_bytes(files[step["path"]])
                preview.append(f"![{step['caption']}]({step['path']})")
            else:
                body = step.pop("text")
                step["path"] = f"{pos:03}.md"
                (dest / step["path"]).write_text(body + "\n", encoding="utf-8")
                preview.append(body)
        steps.append(
            {"kind": "file", "path": bundle.name, "sha256": digest(bundle.read_bytes())}
        )
        (dest / "preview.md").write_text("\n\n".join(preview) + "\n", encoding="utf-8")
        (dest / "plan.json").write_text(
            json.dumps(
                {"title": title, "round_id": scope, "records": index, "steps": steps},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        dest.rename(output)
    return len(index), sum(s["kind"] == "image" for s in steps)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print("records, images:", *build(args.manifest, args.out))
