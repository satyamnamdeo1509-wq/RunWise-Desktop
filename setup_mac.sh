#!/bin/zsh
set -e
cd "${0:A:h}"
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Run this setup on your Mac."
  exit 1
fi

PYTHON=""
for name in python3.11 python3.12 python3.13 python3; do
  if command -v "$name" >/dev/null 2>&1; then
    if "$name" -c 'import tkinter; import sys; assert sys.version_info >= (3,10)' >/dev/null 2>&1; then
      PYTHON="$name"
      break
    fi
  fi
done

if [[ -z "$PYTHON" ]]; then
  echo "ERROR: Python 3.10+ with Tkinter was not found."
  echo "For Homebrew Python 3.11 on Apple Silicon, run:"
  echo "  brew install python@3.11 python-tk@3.11"
  echo "Alternatively install Python from python.org, which usually includes Tcl/Tk."
  echo "Then run ./setup_mac.sh again."
  exit 1
fi

echo "Using $("$PYTHON" --version) at $(command -v "$PYTHON")"
if [[ -d .venv ]]; then
  if ! .venv/bin/python -c 'import tkinter' >/dev/null 2>&1; then
    echo "Existing .venv lacks Tkinter. Rename it first, then rerun setup."
    exit 1
  fi
else
  "$PYTHON" -m venv .venv
fi

.venv/bin/python -m unittest discover -s tests -v
cat <<'TXT'

✅ RunWise Desktop setup complete.

To preview the app (one Terminal session):
  ./run_desktop.sh

To build a clickable macOS .app you can open without Terminal:
  ./build_mac_app.sh
TXT
