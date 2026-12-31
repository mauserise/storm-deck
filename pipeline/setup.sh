#!/usr/bin/env bash
# Blender 5.3.1 as a Python module. Safe to run again; under a minute.
# Claude Code's machine: makes ~/storm with uv, then run `. ~/storm/bin/activate`.   GitHub's machine: installs into the Python 3.13 it already has.
set -euo pipefail
PKGS="bpy==5.3.1 numpy==2.6.0 pillow==13.0.0 openexr==3.5.5"          # bpy 5.3.1 exists only for Python 3.13
LIBS="libgl1 libegl1 libsm6 libice6 libxfixes3 libxi6 libxrender1 libxkbcommon0"
if [ "${GITHUB_ACTIONS:-}" = true ]; then
  PY=python; python -m pip install -q --disable-pip-version-check $PKGS
else
  uv venv -q --allow-existing --python 3.13 ~/storm; PY=~/storm/bin/python; uv pip install -q --python $PY $PKGS
fi
if ! $PY -c "import bpy" 2>/dev/null; then              # a bare Linux lacks the X11 libraries Blender links to
  SUDO=$(command -v sudo || true); $SUDO apt-get update -qq || true; $SUDO apt-get install -y -qq $LIBS > /dev/null
fi
$PY -c "import bpy, os; print('Blender', bpy.app.version_string, 'ready on', os.cpu_count(), 'cores')"
