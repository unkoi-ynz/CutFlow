#!/bin/sh
cd "$(dirname "$0")" || exit 1
python3 install.py
echo "Press Enter to close."
read -r answer
