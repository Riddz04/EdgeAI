#!/usr/bin/env bash
# EdgeGuard one-time setup script (macOS / Linux)
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
python -m pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Setup complete. Run EdgeGuard with:"
echo "  source .venv/bin/activate"
echo "  python app.py"
