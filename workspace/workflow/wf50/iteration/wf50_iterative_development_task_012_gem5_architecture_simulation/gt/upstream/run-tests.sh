#!/bin/bash
set -e
apt-get update && apt-get install -y curl
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    exit 1
fi

uv venv .loopsbench-testing
source .loopsbench-testing/bin/activate
uv pip install pytest==8.4.1
TEST_DIR="${TEST_DIR:-/tests}"

echo "[test] Testing: gem5"
uv run pytest "${TEST_DIR}/gem5/test_outputs.py" -rA

echo "[test] Testing: gem5_v20"
uv run pytest "${TEST_DIR}/gem5_v20/test_outputs.py" -rA

echo "[test] Testing: gem5_aladdin"
uv run pytest "${TEST_DIR}/gem5_aladdin/test_outputs.py" -rA

echo "[test] Testing: gem5_salam"
uv run pytest "${TEST_DIR}/gem5_salam/test_outputs.py" -rA
