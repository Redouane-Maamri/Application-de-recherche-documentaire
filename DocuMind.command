#!/bin/bash
# DocuMind AI - double-click to start on macOS.
# First run: installs the Python packages and downloads the AI models (internet needed).
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"

for candidate in python3.11 python3.12 python3.13 python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    "$candidate" launcher.py "$@"
    status=$?
    [ $status -ne 0 ] && read -r -p "Press Enter to close this window."
    exit $status
  fi
done

echo "Python 3.11 or newer is required. Install it from https://www.python.org/downloads/"
echo "then double-click DocuMind.command again."
open "https://www.python.org/downloads/"
read -r -p "Press Enter to close this window."
exit 1
