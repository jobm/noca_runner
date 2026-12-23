"""Configuration handling for noca-runner."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

NOCA_DIR = Path.home() / ".noca"
RUNNER_DIR = Path.home() / ".noca-runner"
CONFIG_PATH = RUNNER_DIR / "config.yaml"
ROUTER_ENV = NOCA_DIR / "router.env"
ROUTER_YAML = NOCA_DIR / "router.yaml"

DEFAULT_SANDBOX = "docs-native"


def ensure_dirs() -> None:
    RUNNER_DIR.mkdir(parents=True, exist_ok=True)
    NOCA_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    ensure_dirs()
    if not CONFIG_PATH.exists():
        return {"sandbox": DEFAULT_SANDBOX, "mode": None}
    with CONFIG_PATH.open() as f:
        data = yaml.safe_load(f) or {}
    data.setdefault("sandbox", DEFAULT_SANDBOX)
    return data


def save_config(data: dict[str, Any]) -> None:
    ensure_dirs()
    with CONFIG_PATH.open("w") as f:
        yaml.safe_dump(data, f, sort_keys=False)


def router_env_lines() -> list[str]:
    if not ROUTER_ENV.exists():
        return []
    return [ln for ln in ROUTER_ENV.read_text().splitlines() if ln.strip()]


def set_env_var(name: str, value: str) -> None:
    """Set or update an env var in router.env."""
    ensure_dirs()
    lines = router_env_lines()
    out = []
    found = False
    for ln in lines:
        if ln.startswith(name + "="):
            out.append(f"{name}={value}")
            found = True
        else:
            out.append(ln)
    if not found:
        out.append(f"{name}={value}")
    ROUTER_ENV.write_text("\n".join(out) + "\n")


def remove_env_var(name: str) -> None:
    lines = [ln for ln in router_env_lines() if not ln.startswith(name + "=")]
    ROUTER_ENV.write_text("\n".join(lines) + "\n") if lines else ROUTER_ENV.write_text("")


def save_api_key(provider: str, key: str) -> Path:
    ensure_dirs()
    p = NOCA_DIR / f"{provider}_api_key"
    p.write_text(key.strip() + "\n")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return p
