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

echo "[test] Testing: mininet"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/mininet/test_outputs.py" -rA

echo "[test] Testing: mininet_wifi"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/mininet_wifi/test_outputs.py" -rA

echo "[test] Testing: containernet"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/containernet/test_outputs.py" -rA

echo "[test] Testing: p4_switch"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/p4_switch/test_p4_outputs.py" -rA

echo "[test] Testing: sdn_controller"
WORKSPACE=/workspace uv run pytest "${TEST_DIR}/sdn_controller/test_sdn_outputs.py" -rA
