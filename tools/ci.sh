#!/usr/bin/env bash
# Same entry point for local releases and GitHub Actions.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798502400}"
export FORCE_SOURCE_DATE=1
export TZ=UTC
if [[ -n "${PYTHONOPTIMIZE:-}" ]]; then
  echo "Verification needs Python assertions." >&2
  exit 1
fi
python tools/release.py "$@"
