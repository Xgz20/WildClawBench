ARG EVAL_BASE_IMAGE=wildclawbench-e2e-scorer:v0.4-amd64
FROM ${EVAL_BASE_IMAGE}
ARG DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn/debian
ARG DEBIAN_SECURITY_MIRROR=https://mirrors.tuna.tsinghua.edu.cn/debian-security
RUN if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
      sed -i "s|http://deb.debian.org/debian-security|${DEBIAN_SECURITY_MIRROR}|g; s|http://deb.debian.org/debian|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources; \
    fi \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/* \
 && cp /opt/validate-scorer-runtime.py /opt/validate-scorer-runtime-base.py \
 && rm -rf /opt/runtime-score-skill \
 && ln -sf /usr/bin/ffmpeg /opt/scoring-runtime/bin/ffmpeg \
 && ln -sf /usr/bin/ffprobe /opt/scoring-runtime/bin/ffprobe
COPY runtime-skill /opt/runtime-score-skill
COPY validate_runtime.py /opt/validate-scorer-runtime.py
COPY build-manifest.json /opt/scorer-build-manifest.json
RUN /opt/scoring-runtime/bin/python /opt/runtime-score-skill/scripts/score_general_e2e.py probe-runtime --runtime-python /opt/scoring-runtime/bin/python \
 && /opt/scoring-runtime/bin/python /opt/validate-scorer-runtime.py --office --output /opt/scorer-preflight.json
LABEL org.astron.eval.role="headless-scorer" \
      org.astron.eval.scorer.version="v0.5" \
      org.astron.eval.native-video="ffmpeg-h264-mpeg4"
WORKDIR /job
ENTRYPOINT []
