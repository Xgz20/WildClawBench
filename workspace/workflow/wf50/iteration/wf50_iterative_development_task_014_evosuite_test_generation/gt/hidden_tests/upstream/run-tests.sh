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

echo "[test] Testing: evosuite"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/evosuite/" -rA

echo "[test] Testing: mosa"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/mosa/" -rA

echo "[test] Testing: whole_suite_archive"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/whole_suite_archive/" -rA

echo "[test] Testing: dynamosa"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/dynamosa/" -rA

echo "[test] Testing: adynamosa"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/adynamosa/" -rA

echo "[test] Testing: modular_evosuite"
WORK_DIR=/workspace uv run pytest "${TEST_DIR}/modular_evosuite/" -rA
