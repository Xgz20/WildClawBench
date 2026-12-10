FROM ubuntu:24.04
RUN apt-get update && apt-get install -y \
    python3 python3-pip python3-venv python3-numpy \
    patch python3-pytest curl git tmux \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY base/ /workspace/
COPY requirements/ /workspace/requirements/
