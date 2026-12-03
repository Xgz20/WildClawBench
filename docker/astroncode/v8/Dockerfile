# ACode CLI evaluation image. The base supplies the WildClawBench toolchain.
FROM wildclawbench-codex-ubuntu:v0.0

ARG ASTRON_CODE_VERSION=1.0.7-rc.25
ARG NODEJS_VERSION=22.23.2-1nodesource1
ARG NPM_REGISTRY=https://depend.iflytek.com/artifactory/api/npm/npm-repo/

ENV PATH="/root/.local/bin:${PATH}" \
    WCB_ASTRONCODE_LEGACY_SEARCH_AGENT=0

RUN rm -f /etc/apt/sources.list.d/google-chrome.list \
      /etc/apt/sources.list.d/google-chrome.sources \
    && sed -i 's#https://deb.nodesource.com/node_20.x#https://deb.nodesource.com/node_22.x#' \
      /etc/apt/sources.list.d/nodesource.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends "nodejs=${NODEJS_VERSION}" \
    && rm -rf /var/lib/apt/lists/* \
    && node -e 'if (Number(process.versions.node.split(".")[0]) < 22) process.exit(1)'

# The production RC package still publishes the astron-code command.
RUN npm uninstall -g @iflytek/astron-code @iflytek/astron-code-prod \
    && npm install -g "@iflytek/astron-code-prod@${ASTRON_CODE_VERSION}" \
      --registry="${NPM_REGISTRY}" \
    && cli_version="$(astron-code --version)" \
    && printf '%s\n' "$cli_version" \
    && test "${cli_version##* }" = "${ASTRON_CODE_VERSION}" \
    && rm -rf /root/.acode \
    && install -d -o root -g root -m 700 /root/.acode

# Preserve the PPT rubric rendering toolchain from v7.
RUN sed -i \
      -e 's#http://archive.ubuntu.com/ubuntu/#https://mirrors.tuna.tsinghua.edu.cn/ubuntu/#g' \
      -e 's#http://security.ubuntu.com/ubuntu#https://mirrors.tuna.tsinghua.edu.cn/ubuntu#g' \
      /etc/apt/sources.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends libreoffice-impress \
    && rm -rf /var/lib/apt/lists/* \
    && soffice --version \
    && python3 -c 'import fitz; print(fitz.__version__)'
