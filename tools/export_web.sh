#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PROJECT_DIR="${REPO_ROOT}/godot"
LOCK_FILE="${PROJECT_DIR}/tools.lock.json"

CACHE_BASE="${GODOT_CACHE_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/godot}"
OUT_DIR="${REPO_ROOT}/builds/godot-web"

usage() {
  cat <<'EOF'
Usage: tools/export_web.sh [--cache-dir DIR] [--out-dir DIR]

Verifies walkthrough-scene.json, ensures pinned Godot 4.7.2-stable and
web_nothreads templates are installed, imports Godot resources headlessly,
and exports the single-threaded WebAssembly bundle to builds/godot-web/.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --cache-dir)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: --cache-dir requires a directory argument" >&2
        exit 2
      fi
      CACHE_BASE="$2"
      shift 2
      ;;
    --out-dir)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: --out-dir requires a directory argument" >&2
        exit 2
      fi
      OUT_DIR="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

CACHE_BASE="$(python3 -B -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "${CACHE_BASE}")"

python3 -B "${REPO_ROOT}/godot_export.py" --check

"${SCRIPT_DIR}/install_godot.sh" --check --cache-dir "${CACHE_BASE}"

mapfile -t LOCK_INFO < <(python3 -B - "${LOCK_FILE}" <<'PY'
import json, sys
lock = json.load(open(sys.argv[1], encoding="utf-8"))
print(lock["release_tag"])
print(lock["artifacts"]["linux_x86_64"]["binary_name"])
PY
)
RELEASE_TAG="${LOCK_INFO[0]}"
BIN_NAME="${LOCK_INFO[1]}"
GODOT_BIN="${GODOT_BIN:-${CACHE_BASE}/${RELEASE_TAG}/${BIN_NAME}}"

if [[ ! -x "${GODOT_BIN}" ]]; then
  echo "ERROR: Godot binary not executable at ${GODOT_BIN}" >&2
  exit 1
fi

rm -rf "${OUT_DIR}"
mkdir -p "${OUT_DIR}"
OUT_HTML="$(cd "${OUT_DIR}" && pwd)/index.html"

echo "Importing Godot project resources headlessly..."
"${GODOT_BIN}" --headless --path "${PROJECT_DIR}" --import

echo "Exporting Web preset (single-threaded GL Compatibility) to ${OUT_HTML}..."
"${GODOT_BIN}" --headless --path "${PROJECT_DIR}" --export-release "Web" "${OUT_HTML}"

for required in index.html index.js index.wasm index.pck; do
  if [[ ! -s "${OUT_DIR}/${required}" ]]; then
    echo "ERROR: Missing or empty exported Web artifact: ${OUT_DIR}/${required}" >&2
    exit 1
  fi
done

if find "${OUT_DIR}" -maxdepth 1 -name '*.worker.js' | grep -q .; then
  echo "ERROR: Unexpected .worker.js file in Web export (thread_support must remain false)" >&2
  exit 1
fi

echo "OK: Exported Godot ${RELEASE_TAG} WebAssembly bundle to ${OUT_DIR}"
ls -lh "${OUT_DIR}"
