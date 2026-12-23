#!/usr/bin/env bash
# Run unit tests. In a sandbox with NOCA installed, also run a smoke test.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"

echo "==> Installing dev dependencies"
pip install -e ".[dev]" --break-system-packages 2>/dev/null || pip install -e ".[dev]"

echo "==> Running unit tests"
python3 -m pytest -q

# Optional smoke test when noca is available.
if command -v noca >/dev/null 2>&1; then
    echo "==> Smoke test: noca-run status"
    export PATH="$HOME/.local/bin:$PATH"
    noca-run status || true
fi