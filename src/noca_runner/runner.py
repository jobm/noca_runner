"""Run NOCA commands and poll tasks."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Callable, Optional

from .config import load_config


def run_cmd(args: list[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=check, capture_output=capture, text=True)


def noca(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return run_cmd(["noca", *args], check=check)


def router_running() -> bool:
    try:
        r = noca("router", "status", check=False)
        return r.returncode == 0 and "running" in (r.stdout or "").lower()
    except Exception:
        return False


def _load_router_env() -> None:
    """Load ~/.noca/router.env into os.environ so the router process gets keys."""
    p = Path.home() / ".noca" / "router.env"
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def start_router() -> None:
    _load_router_env()
    subprocess.run(["systemctl", "--user", "reset-failed", "noca-router.service"],
                   capture_output=True, text=True)
    # try systemd first
    if not router_running():
        subprocess.run(["systemctl", "--user", "start", "noca-router.service"],
                       capture_output=True, text=True)
    else:
        subprocess.run(["systemctl", "--user", "restart", "noca-router.service"],
                       capture_output=True, text=True)
    time.sleep(2)
    if not router_running():
        # fallback: no systemd service; start directly with env loaded
        subprocess.run(["pkill", "-f", "_router-serve"], capture_output=True, text=True)
        time.sleep(1)
        subprocess.Popen(["noca", "router", "start"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         env=os.environ)
        time.sleep(2)


def ensure_router() -> None:
    if not router_running():
        start_router()
    # wait up to 10s
    for _ in range(10):
        if router_running():
            return
        time.sleep(1)
    raise RuntimeError("NOCA router is not running. Start it with: noca router start")


def add_or_update_provider(name: str, ptype: str, base_url: str,
                           api_key_env: str) -> None:
    r = noca("router", "provider", "update", name,
             "--type", ptype, "--base-url", base_url,
             "--api-key-env", api_key_env, check=False)
    if r.returncode != 0:
        noca("router", "provider", "create",
             "--name", name, "--type", ptype, "--base-url", base_url,
             "--api-key-env", api_key_env, check=False)


def configure_routes(planning_provider: str, planning_model: str,
                     vision_provider: str, vision_model: str) -> None:
    """Update both NOCA routes to the given providers/models."""
    ensure_router()
    for alias, provider, model in (("noca/planning", planning_provider, planning_model),
                                 ("noca/general", vision_provider, vision_model)):
        r = noca("router", "route", "update", alias,
                 "--provider", provider, "--model", model,
                 "--capability", "chat", "--timeout", "600", check=False)
        if r.returncode != 0:
            noca("router", "route", "add",
                 "--alias", alias, "--provider", provider, "--model", model,
                 "--capability", "chat", "--timeout", "600", check=False)
    # restart to apply routes/env
    restart_router()



def restart_router() -> None:
    """Restart the router, using systemd if available, else direct."""
    _load_router_env()
    subprocess.run(["systemctl", "--user", "reset-failed", "noca-router.service"],
                   capture_output=True, text=True)
    subprocess.run(["systemctl", "--user", "restart", "noca-router.service"],
                   capture_output=True, text=True)
    time.sleep(2)
    if not router_running():
        subprocess.run(["pkill", "-f", "_router-serve"], capture_output=True, text=True)
        time.sleep(1)
        subprocess.Popen(["noca", "router", "start"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         env=os.environ)
        time.sleep(2)


def run_task(instruction: str, task_id: Optional[str] = None,
             sandbox: Optional[str] = None, timeout: int = 600,
             on_status: Optional[Callable[[str], None]] = None) -> dict:
    cfg = load_config()
    sandbox = sandbox or cfg.get("sandbox", "docs-native")
    if not task_id:
        task_id = f"noca-run-{int(time.time())}"
    ensure_router()
    cp = noca("task", "start", sandbox, "--task-id", task_id,
              "--query", instruction, "--approve-tools", check=False)
    if cp.returncode != 0:
        raise RuntimeError(f"Failed to start task: {cp.stderr or cp.stdout}")
    terminal = {"completed", "stopped", "failed", "error", "cancelled"}
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = noca("task", "status", sandbox, "--task-id", task_id, check=False)
            data = json.loads(r.stdout)
        except Exception:
            data = {}
        state = data.get("state", "unknown")
        if on_status:
            on_status(state)
        if state in terminal:
            # fetch result
            rr = noca("task", "result", sandbox, "--task-id", task_id, check=False)
            try:
                res = json.loads(rr.stdout)
            except Exception:
                res = {"raw": rr.stdout}
            res["_task_id"] = task_id
            res["_sandbox"] = sandbox
            return res
        time.sleep(3)
    raise TimeoutError(f"Task {task_id} did not finish within {timeout}s")


def format_result(res: dict) -> str:
    lines = []
    final = res.get("final", {}) or {}
    lines.append(f"Task: {res.get('_task_id')}")
    lines.append(f"State: {res.get('state')}  Status: {res.get('status')}")
    lines.append("")
    if final.get("conclusion"):
        lines.append("Conclusion:")
        lines.append(final["conclusion"])
        lines.append("")
    reqs = final.get("requirements") or []
    if reqs:
        lines.append("Requirements:")
        for r in reqs:
            lines.append(f"  - [{r.get('status')}] {r.get('requirement')}")
            if r.get("reason"):
                lines.append(f"      {r.get('reason')}")
    return "\n".join(lines)
