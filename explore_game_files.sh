#!/bin/sh
# Scarface File Explorer for macOS and Linux:  sh explore_game_files.sh
# It needs Python 3 and nothing else, installs nothing and only reads your game.
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Get it from https://www.python.org/downloads/ or your package manager."
  exit 1
fi
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
  echo "This needs Python 3.9 or newer. Get it from https://www.python.org/downloads/ or your package manager."
  exit 1
fi
export PYTHONDONTWRITEBYTECODE=1
echo "Starting at http://127.0.0.1:${SCARFACE_PORT:-8086} (Ctrl+C stops it)."
exec python3 portal/decomp_portal_server.py --explorer
