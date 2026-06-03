#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "GPU Monitor doctor"
echo

printf "Project: "
pwd -P

printf "Python: "
if command -v python3 >/dev/null 2>&1; then
  python3 --version
else
  echo "missing"
fi

printf "nvidia-smi: "
if command -v nvidia-smi >/dev/null 2>&1; then
  command -v nvidia-smi
  nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader,nounits | sed 's/^/  /'
else
  echo "missing"
fi

printf "systemd user: "
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
  echo "available"
else
  echo "unavailable"
fi

printf ".env: "
if [ -f .env ]; then
  echo "present"
else
  echo "missing"
fi

echo
echo "Running tests..."
python3 -m unittest discover -s tests
