ARG EVAL_BASE_IMAGE=wildclawbench-deepseek-harness-ubuntu:v0.3
ARG NODE_RUNTIME_IMAGE=node:24-bookworm-slim
FROM ${EVAL_BASE_IMAGE}

ARG DSH_VERSION=0.2.2-rc.5
RUN dsh --version | grep -F "${DSH_VERSION}"
COPY --chmod=0755 wcb-dsh /usr/local/bin/wcb-dsh
