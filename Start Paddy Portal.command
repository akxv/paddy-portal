#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
  echo "Python 3 is needed. A window will offer to install it; choose Install, then open this file again."
  xcode-select --install 2>/dev/null
  read -r -p "Press Return to close."
  exit 1
fi
python3 run.py
