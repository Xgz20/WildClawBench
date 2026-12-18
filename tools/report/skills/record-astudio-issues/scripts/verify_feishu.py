#!/usr/bin/env python3
"""Check a returned Docx block list and downloaded ZIP against an offline issue plan."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def check(valid, reason):
    if not valid:
        raise ValueError(reason)


def verify(directory, blocks, receipts, downloaded):
    plan = json.loads((directory / "plan.json").read_text(encoding="utf-8"))
    if not isinstance(blocks, list):
        data = blocks.get("data", blocks)
        check(not data.get("has_more"), "fetch all block pages before verification")
        blocks = data["items"]
    case_title = None
    expected = []
    for step in plan["steps"]:
        path = step["path"]
        if step["kind"] == "markdown":
            first = (directory / path).read_text(encoding="utf-8").splitlines()[0]
            if first.startswith("### "):
                case_title = first[4:].strip()
            continue
        check(bool(receipts.get(path)), f"missing upload receipt: {path}")
        token = receipts[path]
        if step["kind"] == "image":
            check(case_title, "unbound screenshot")
            expected.append((case_title, token, step["caption"]))
        else:
            check(
                downloaded.name == path
                and hashlib.sha256(downloaded.read_bytes()).hexdigest()
                == step["sha256"],
                "downloaded ZIP differs from evidence packet",
            )
            with zipfile.ZipFile(downloaded) as archive:
                check(archive.testzip() is None, "invalid ZIP entry")
            found = [
                b
                for b in blocks
                if b.get("file", {}).get("token") == token and b["file"]["name"] == path
            ]
            check(len(found) == 1, "evidence ZIP not present exactly once")
    ids = {t for _, t, _ in expected}
    check(len(ids) == len(expected), "a screenshot receipt was reused")
    by_id = {b["block_id"]: b for b in blocks}
    (root,) = [b for b in blocks if b["block_type"] == 1]
    actual = []
    case_title = None
    for child in root["children"]:
        check(child in by_id, "missing document child")
        b = by_id[child]
        if b["block_type"] in (3, 4, 5):
            case_title = None
            if b["block_type"] == 5:
                case_title = "".join(
                    e.get("text_run", {}).get("content", "")
                    for e in b["heading3"]["elements"]
                ).strip()
        if b["block_type"] == 27 and b["image"]["token"] in ids:
            img = b["image"]
            actual.append(
                (case_title, img["token"], img.get("caption", {}).get("content"))
            )
    check(len(expected) == len(actual), "missing or duplicate inline image")
    for i, (want, got) in enumerate(zip(expected, actual), 1):
        check(want == got, f"wrong heading, order or caption for image {i}: {want[0]}")
    return len(actual)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--blocks", type=Path, required=True)
    p.add_argument("--receipts", type=Path, required=True)
    p.add_argument("--downloaded", type=Path, required=True)
    args = p.parse_args()
    n = verify(
        args.directory,
        json.loads(args.blocks.read_text(encoding="utf-8")),
        json.loads(args.receipts.read_text(encoding="utf-8")),
        args.downloaded,
    )
    print(f"Verified {n} inline screenshots and evidence ZIP")
