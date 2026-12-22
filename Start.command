#!/bin/sh
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! python3 -c 'import sys;assert sys.version_info>=(3,9)' 2>/dev/null; then
 if command -v brew >/dev/null; then brew install python
 elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y python3 python3-tk
 elif command -v dnf >/dev/null; then sudo dnf install -y python3 python3-tkinter
 else echo "Install Python 3.9+ and Homebrew on macOS, then retry"; exit 1; fi
fi
if [ "$#" -eq 1 ] && [ -d "$1" ]; then set -- --project "$1"; fi
exec python3 -X utf8 setup_local.py "$@"
