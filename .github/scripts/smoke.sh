#!/usr/bin/env bash
# Install a built wheel in a new environment and use it. Usage: smoke.sh path/to/reb_agents-*.whl
set -euo pipefail
WHEEL="$(realpath "$1")"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"   # away from the repository, so only the installed package can be imported

python3 -m venv base
base/bin/pip install -q "$WHEEL"
base/bin/reb --version
base/bin/reb --help >/dev/null
base/bin/reb profiles >/dev/null
base/bin/reb archetypes >/dev/null
base/bin/reb kernel >/dev/null

python3 -m venv full
full/bin/pip install -q "$WHEEL[mcp,excel,pdf]"
full/bin/python "$HERE/check_mcp.py" full/bin/reb
