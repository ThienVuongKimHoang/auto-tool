#!/bin/bash
# Double-click file này để mở Auto Tool
cd "$(dirname "$0")"
python3 -m pip install --quiet pynput 2>/dev/null
python3 auto_tool.py
