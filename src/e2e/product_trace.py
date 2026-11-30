"""Replay Windows QwenWork/DoubaoWork evidence using the frozen report adapter."""
import json
from pathlib import Path
import re
import subprocess

from .common import E2EError


def normalize_product(path: Path, **context):
    module = Path(__file__).resolve().parents[2] / "tools/report/e2e-shared/general-resource-supplements/agentcube-product-binding.mjs"
    script = """import{readFileSync}from'node:fs';import{pathToFileURL}from'node:url';const m=await import(pathToFileURL(process.argv[1]).href);console.log(JSON.stringify(m.analyzeProduct(readFileSync(process.argv[2]),JSON.parse(readFileSync(0,'utf8')))));"""
    result = subprocess.run(["node", "--input-type=module", "-e", script, str(module), str(path)],
                            input=json.dumps({**context, "raw_name": path.name}), capture_output=True,
                            text=True, timeout=60)
    if result.returncode:
        match = re.search(r"PRODUCT_[A-Z0-9_]+", result.stderr)
        raise E2EError(match[0] if match else "PRODUCT_NATIVE_PARSE_FAILED")
    return json.loads(result.stdout)
