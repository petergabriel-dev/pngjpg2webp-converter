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
MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-11.0}"
export MACOSX_DEPLOYMENT_TARGET

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: macOS app builds require macOS." >&2
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "${PYTHON_BIN}" ]]; then
  if [[ -x "/opt/homebrew/bin/python3.13" ]]; then
    PYTHON_BIN="/opt/homebrew/bin/python3.13"
  elif [[ -x "/opt/homebrew/bin/python3" ]]; then
    PYTHON_BIN="/opt/homebrew/bin/python3"
  elif [[ -x "/usr/bin/python3" ]]; then
    PYTHON_BIN="/usr/bin/python3"
  elif command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3)"
  else
    echo "Error: python3 is required." >&2
    exit 1
  fi
fi

if [[ -d "/opt/homebrew/opt/expat/lib" ]]; then
  export DYLD_LIBRARY_PATH="/opt/homebrew/opt/expat/lib${DYLD_LIBRARY_PATH:+:${DYLD_LIBRARY_PATH}}"
fi

cd "${ROOT_DIR}"

if [[ -d "${VENV_DIR}" && ! -x "${VENV_DIR}/bin/python" ]]; then
  rm -rf "${VENV_DIR}"
fi

if [[ -d "${VENV_DIR}" ]] && ! "${VENV_DIR}/bin/python" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 10) else 1)' >/dev/null 2>&1; then
  rm -rf "${VENV_DIR}"
fi

if [[ ! -d "${VENV_DIR}" ]]; then
  "${PYTHON_BIN}" -m venv "${VENV_DIR}"
fi

if ! "${VENV_DIR}/bin/python" -m pip --version >/dev/null 2>&1; then
  rm -rf "${VENV_DIR}"
  "${PYTHON_BIN}" -m venv "${VENV_DIR}"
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
  --paths "${ROOT_DIR}/src" \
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
