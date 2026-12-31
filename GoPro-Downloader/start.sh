#!/bin/bash

# GoPro Downloader - Startup Script
# ==========================================
# - Backend: Python standard library only (nothing to install)
# - UI: React + Tailwind (Vite), built once into ./web. Node is needed ONLY to build it.
# - Runs on this computer only (127.0.0.1:8100) and opens it in your browser
# - Ctrl+C stops it and releases the port
#
# Usage:  ./start.sh            start (builds the UI first if it has not been built yet)
#         ./start.sh --build    force a rebuild of the UI, then start

VENV_PATH="/Users/paragjain/my-built-applications/.venv"
PORT=8100
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND="$PROJECT_ROOT/frontend"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[✓]${NC} $1"; }
warn()    { echo -e "${YELLOW}[!]${NC} $1"; }
fail()    { echo -e "${RED}[✗]${NC} $1"; exit 1; }

if [ -x "$VENV_PATH/bin/python" ]; then PY="$VENV_PATH/bin/python"; else PY="python3"; fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null || fail "Python 3.9 or newer is required."

# Secrets must be readable by you only
chmod 600 "$PROJECT_ROOT/.env" "$PROJECT_ROOT/.gdrive_token.json" "$PROJECT_ROOT/client_secret.json" 2>/dev/null

# ---- build the UI when needed
if [ "$1" = "--build" ] || [ ! -f "$PROJECT_ROOT/web/index.html" ]; then
  command -v npm >/dev/null 2>&1 || fail "Node.js/npm is needed once to build the UI (brew install node), then run ./start.sh again."
  info "Building the UI (first run, or --build)..."
  if [ ! -d "$FRONTEND/node_modules" ]; then
    # Exact versions from package-lock.json; install scripts are disabled by frontend/.npmrc
    (cd "$FRONTEND" && npm ci) || fail "npm ci failed."
  fi
  (cd "$FRONTEND" && npm run build) || fail "UI build failed."
  success "UI built."
fi

if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  warn "Port $PORT is already in use - GoPro Downloader may already be running."
  echo "    Open http://127.0.0.1:$PORT   (to restart it, stop the old one first with Ctrl+C in its terminal)"
  exit 1
fi

# Open the browser shortly after the server is up
( sleep 1; open "http://127.0.0.1:$PORT" ) >/dev/null 2>&1 &

GOPRO_APP_PORT="$PORT" exec "$PY" -I "$PROJECT_ROOT/server.py"
