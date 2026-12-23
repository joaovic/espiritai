#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

PORT="${1:-8080}"
URL="http://127.0.0.1:${PORT}"

if [ ! -f "build/espiritai.db" ]; then
  echo "Compilando base EspiritAI (build/espiritai.db)..."
  python3 ferramentas/compilar.py
fi

echo ""
echo "  Iniciando EspiritAI em ${URL}"
echo "  Pressione Ctrl+C para parar."
echo ""

if command -v xdg-open >/dev/null 2>&1 && [ "${NO_OPEN:-0}" != "1" ]; then
  (sleep 1 && xdg-open "${URL}" >/dev/null 2>&1 || true) &
fi

exec python3 web/servidor.py --port "${PORT}"
