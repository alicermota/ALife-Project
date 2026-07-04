#!/bin/sh
set -e

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

if command -v python3.11 >/dev/null 2>&1 && python3.11 --version >/dev/null 2>&1; then
    PYTHON=python3.11
elif command -v pyenv >/dev/null 2>&1 && pyenv versions --bare | grep -qx "3.11.10"; then
    export PYENV_VERSION=3.11.10
    PYTHON=python
else
    echo "Python 3.11 was not found. Install it before building."
    exit 1
fi

echo "Installing macOS build requirements with Python 3.11..."
"$PYTHON" -m pip install pygame pyinstaller

echo
echo "Building the ALife macOS application..."
"$PYTHON" "$SCRIPT_DIR/build_exe.py"

echo
echo "Build complete. Test executables/macos/ALife.app before sharing it."
