#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
export PYTHONPATH="$PWD/backend"
python -m sigtp.seed
uvicorn sigtp.api:app --reload --host 127.0.0.1 --port 8000
