#!/usr/bin/env bash
set -euo pipefail

APP_NAME="WebP Converter"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${ROOT_DIR}/.build-venv"
DIST_DIR="${ROOT_DIR}/dist"
BUILD_DIR="${ROOT_DIR}/build"
SPEC_FILE="${ROOT_DIR}/${APP_NAME}.spec"
ENTRYPOINT="${ROOT_DIR}/src/app.py"
APP_PATH="${DIST_DIR}/${APP_NAME}.app"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: macOS app builds require macOS." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required." >&2
  exit 1
fi

cd "${ROOT_DIR}"

if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
fi

# shellcheck source=/dev/null
source "${VENV_DIR}/bin/activate"

python -m pip install --upgrade pip
python -m pip install -r "${ROOT_DIR}/requirements.txt" -r "${ROOT_DIR}/requirements-build.txt"

rm -rf "${APP_PATH}" "${BUILD_DIR}" "${SPEC_FILE}"

pyinstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name "${APP_NAME}" \
  --distpath "${DIST_DIR}" \
  --workpath "${BUILD_DIR}" \
  --specpath "${ROOT_DIR}" \
  "${ENTRYPOINT}"

if [[ ! -d "${APP_PATH}" ]]; then
  echo "Error: expected app not found at ${APP_PATH}." >&2
  exit 1
fi

if command -v codesign >/dev/null 2>&1; then
  codesign --force --deep --sign - "${APP_PATH}"
  codesign --verify --deep --strict "${APP_PATH}"
else
  echo "Warning: codesign not found; skipping ad-hoc signing." >&2
fi

echo "Built: ${APP_PATH}"
