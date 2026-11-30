#!/usr/bin/env bash
set -euo pipefail
CONTEXT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${CONTEXT_DIR}/build-inputs.env"
[[ "${PLATFORM}" == linux/amd64 ]] || { echo 'v0.5 requires linux/amd64' >&2; exit 2; }
DOCKER=(docker --context "${DOCKER_CONTEXT}")
actual="$("${DOCKER[@]}" image inspect --format '{{.Os}}/{{.Architecture}}' "${EVAL_BASE_IMAGE}")"
[[ "${actual}" == "${PLATFORM}" ]] || { echo 'SCORER_SOURCE_PLATFORM_MISMATCH' >&2; exit 1; }
"${DOCKER[@]}" image inspect --format '{{json .Id}} {{json .Architecture}} {{json .RepoTags}}' "${EVAL_BASE_IMAGE}" > "${CONTEXT_DIR}/source-images.txt"
if "${DOCKER[@]}" image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "${EVAL_BASE_IMAGE}" | grep -Eq '(^|_)(API_KEY|TOKEN|PASSWORD|SECRET)=.+$'; then
  echo 'SCORER_BASE_HAS_CREDENTIAL_ENVIRONMENT' >&2; exit 1
fi
"${DOCKER[@]}" build --platform "${PLATFORM}" --progress=plain \
  --build-arg "EVAL_BASE_IMAGE=${EVAL_BASE_IMAGE}" --build-arg "DEBIAN_MIRROR=${DEBIAN_MIRROR}" \
  --build-arg "DEBIAN_SECURITY_MIRROR=${DEBIAN_SECURITY_MIRROR}" \
  --file "${CONTEXT_DIR}/Dockerfile" --tag "${IMAGE_TAG}" "${CONTEXT_DIR}"
actual="$("${DOCKER[@]}" image inspect --format '{{.Os}}/{{.Architecture}}' "${IMAGE_TAG}")"
[[ "${actual}" == "${PLATFORM}" ]] || { echo 'SCORER_PLATFORM_MISMATCH' >&2; exit 1; }
"${DOCKER[@]}" run --platform "${PLATFORM}" --rm --network none \
  --entrypoint /opt/scoring-runtime/bin/python "${IMAGE_TAG}" /opt/validate-scorer-runtime.py \
  --codex-version "${CODEX_VERSION}" --dsh-version "${DSH_VERSION}" \
  --claude-code-version "${CLAUDE_CODE_VERSION}" --platform "${PLATFORM}" --office \
  > "${CONTEXT_DIR}/runtime-validation.json.tmp"
mv "${CONTEXT_DIR}/runtime-validation.json.tmp" "${CONTEXT_DIR}/runtime-validation.json"
"${DOCKER[@]}" image inspect --format '{{json .Id}} {{json .Architecture}} {{json .Config.Labels}}' \
  "${IMAGE_TAG}" > "${CONTEXT_DIR}/image-receipt.txt"
echo "OK: ${IMAGE_TAG} (offline CLI/Office/browser/video validation passed)"
