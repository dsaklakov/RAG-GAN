#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v python >/dev/null 2>&1; then
  echo "Python was not found. Install Python 3.10+ and ensure python is on PATH." >&2
  exit 1
fi
if ! python -c "import pydantic" >/dev/null 2>&1; then
  echo "Installing minimal demo dependency: pydantic"
  python -m pip install "pydantic>=2.7.0"
fi
python -m backend.seed_examples
PORT_VALUE="${PORT:-8000}"
echo
echo "Awareness RAG demo will be available at http://localhost:${PORT_VALUE}"
echo "Press Ctrl+C to stop the server."
echo
exec python -m backend.app.local_server
