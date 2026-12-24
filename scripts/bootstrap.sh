#!/usr/bin/env bash
# Bootstrap NOCA and noca-runner on a fresh Linux/macOS machine.
# Usage:  bash scripts/bootstrap.sh
set -euo pipefail

NOCA_TAG="${NOCA_TAG:-v0.0.2}"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Checking required tools"
for cmd in curl tar sha256sum docker; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Missing required tool: $cmd" >&2
        exit 1
    fi
done

if ! command -v cosign >/dev/null 2>&1; then
    echo "Warning: cosign not found. Install it before creating sandboxes." >&2
fi
if ! command -v lsof >/dev/null 2>&1; then
    echo "Warning: lsof not found. Install it for router checks." >&2
fi

echo "==> Installing NOCA CLI ($NOCA_TAG) if missing"
if ! command -v noca >/dev/null 2>&1; then
    curl -fsSL "https://github.com/NVIDIA/NOCA/releases/download/$NOCA_TAG/install.sh" \
        | NOCA_INSTALL_VERSION="$NOCA_TAG" sh
fi
export PATH="$HOME/.local/bin:$PATH"

echo "==> noca version"
noca version

echo "==> Credentials backend check"
noca credentials doctor || echo "Credentials doctor reported issues; fix before registration."

echo "==> Starting OpenShell gateway"
noca gateway start

echo "==> Creating sandbox 'docs-native' if it does not exist"
noca sandbox create --name docs-native 2>/dev/null || echo "Sandbox may already exist; continuing."

echo "==> Installing noca-runner"
pip install -e "$PROJECT_DIR" --break-system-packages

echo "==> Running interactive backend setup"
noca-run setup

echo "==> Done. Try: noca-run run \"Take a screenshot of the desktop and describe what you see.\""