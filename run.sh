#!/usr/bin/env bash

set -euo pipefail

PORT="${PORT:-3300}"
HOST="${HOST:-0.0.0.0}"

# Create and activate virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

# Activate the virtual environment
# shellcheck source=/dev/null
source .venv/bin/activate

# Install requirements
if [ -f "requirements.txt" ]; then
  echo "Installing requirements..."
  pip install --upgrade pip
  pip install -r requirements.txt
fi

# Run the application
exec uvicorn backend.app:app --host "$HOST" --port "$PORT" --reload