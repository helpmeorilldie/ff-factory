#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && . ./.env && set +a
python3 -c "import fastapi" 2>/dev/null || pip install -r requirements.txt
mkdir -p templates
exec uvicorn server:app --host 127.0.0.1 --port 8770
