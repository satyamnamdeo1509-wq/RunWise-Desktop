#!/bin/zsh
set -e
cd "${0:A:h}"
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "A macOS .app must be built on macOS, not Linux/Windows."
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  echo "Please run ./setup_mac.sh first."
  exit 1
fi
if ! .venv/bin/python -c 'import tkinter' >/dev/null 2>&1; then
  echo "Tkinter is missing from this Python environment."
  exit 1
fi

.venv/bin/python -m pip install --upgrade 'pyinstaller>=6.11,<7'
.venv/bin/python -m unittest discover -s tests -q
.venv/bin/python -m PyInstaller --clean --noconfirm --windowed \
  --name RunWiseDesktop \
  --osx-bundle-identifier com.satyam.runwise.desktop \
  launch.py

if [[ ! -d dist/RunWiseDesktop.app ]]; then
  echo "Build did not create the expected macOS application bundle."
  exit 1
fi

echo ""
echo "✅ Standalone Mac app built at:"
echo "    $(pwd)/dist/RunWiseDesktop.app"
echo ""
echo "Opening the app..."
open dist/RunWiseDesktop.app
cat <<'TXT'

To install permanently, drag RunWiseDesktop.app from dist/
to your Mac's Applications folder using Finder.

Running data is stored outside the app bundle at:
~/Library/Application Support/RunWiseDesktop/
Rebuilding the app does not erase those databases.
TXT
