#!/bin/zsh
set -e
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  echo "First run ./setup_mac.sh"
  exit 1
fi
exec .venv/bin/python launch.py
