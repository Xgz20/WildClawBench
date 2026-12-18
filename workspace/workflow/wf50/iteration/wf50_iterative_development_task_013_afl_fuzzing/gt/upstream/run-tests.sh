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
uv pip install pytest==8.4.1 numpy
TEST_DIR="${TEST_DIR:-/tests}"

echo "[test] Testing: afl"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/afl/test_outputs.py" -rA
echo "[test] Testing: aflfast"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/aflfast/test_outputs.py" -rA
echo "[test] Testing: aflgo"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/aflgo/test_outputs.py" -rA
echo "[test] Testing: fairfuzz"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/fairfuzz/test_outputs.py" -rA
echo "[test] Testing: aflpp"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/aflpp/test_outputs.py" -rA
