#!/bin/bash

# This script runs the test suite to verify whether the task was completed.
# You can modify this script, but ensure it produces output parseable by
# the configured parser (PytestParser by default).

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile."
    exit 1
fi

python3 -m venv .loopsbench-testing
source .loopsbench-testing/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install pytest==8.4.1 numpy tqdm

# Install the mlp package
python3 -m pip install -e .

# Run pytest on per-PR test directories (see unit_dag.json)
TD="${TEST_DIR:-tests}"
python3 -m pytest \
  "$TD/errors" \
  "$TD/layers_batch_conv" \
  "$TD/layers_core" \
  "$TD/learning_rules" \
  "$TD/models" \
  "$TD/selu" \
  "$TD/optimisers" \
  -rA
