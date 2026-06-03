#!/usr/bin/env bash
set -euo pipefail

SERVICE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
SERVICE_FILE="$SERVICE_DIR/gpu-monitor.service"

systemctl --user disable --now gpu-monitor.service 2>/dev/null || true
rm -f "$SERVICE_FILE"
systemctl --user daemon-reload

echo "Removed $SERVICE_FILE"
