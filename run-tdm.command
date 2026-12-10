#!/bin/sh
# Locate the project without depending on the terminal's current directory.
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ ! -x "$project_dir/.venv/bin/python" ]; then
    echo "TDM environment is missing. Follow README.md to create .venv."
    exit 1
fi
exec "$project_dir/.venv/bin/python" -m tdm_dl.gui "$@"
