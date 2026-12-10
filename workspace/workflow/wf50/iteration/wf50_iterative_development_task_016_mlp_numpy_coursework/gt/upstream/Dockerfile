FROM python:3.11-slim

WORKDIR /workspace

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    ca-certificates \
    git \
    patch \
    tmux \
 && rm -rf /var/lib/apt/lists/* \
 && git --version \
 && patch --version >/dev/null \
 && tmux -V

COPY base/ /workspace/
COPY requirements/ /workspace/requirements/

RUN pip install --no-cache-dir numpy pytest tqdm \
 && pip install --no-cache-dir -e .
