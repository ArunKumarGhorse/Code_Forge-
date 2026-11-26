#!/usr/bin/env bash
# CodeForge Unix/Linux/macOS Launcher

cd "$(dirname "$0")"

if [ -d "Code_Forge--arun" ]; then
    cd "Code_Forge--arun"
fi

if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "[ERROR] Python 3 was not found! Please install Python 3.9+."
    exit 1
fi

exec "$PYTHON_CMD" start.py "$@"
