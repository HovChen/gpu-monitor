#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_DIR="$(pwd -P)"
PYTHON_BIN="${PYTHON:-$(command -v python3)}"
SERVICE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
SERVICE_FILE="$SERVICE_DIR/gpu-monitor.service"

if [ -z "$PYTHON_BIN" ]; then
  echo "python3 was not found. Install Python 3.10+ first." >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Python 3.10+ is required." >&2
  exit 1
fi

if ! command -v systemctl >/dev/null 2>&1; then
  echo "systemctl was not found. Run ./run.sh instead." >&2
  exit 1
fi

if ! systemctl --user show-environment >/dev/null 2>&1; then
  echo "User systemd is not available in this shell. Run ./run.sh, or enable a user session first." >&2
  exit 1
fi

if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "Warning: nvidia-smi was not found. The service can start, but GPU collection will fail." >&2
fi

if [ ! -f "$PROJECT_DIR/.env" ]; then
  cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
  echo "Created $PROJECT_DIR/.env from .env.example"
fi

mkdir -p "$SERVICE_DIR"
sed \
  -e "s#__PROJECT_DIR__#$PROJECT_DIR#g" \
  -e "s#__PYTHON_BIN__#$PYTHON_BIN#g" \
  "$PROJECT_DIR/systemd/gpu-monitor.service.template" > "$SERVICE_FILE"

systemctl --user daemon-reload
systemctl --user enable gpu-monitor.service
systemctl --user restart gpu-monitor.service

echo "Installed $SERVICE_FILE"
systemctl --user --no-pager --lines=20 status gpu-monitor.service
