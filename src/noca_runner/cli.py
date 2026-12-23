"""CLI entry point for noca-runner."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from . import __version__
from .config import (
    CONFIG_PATH,
    RUNNER_DIR,
    ensure_dirs,
    load_config,
    save_api_key,
    save_config,
    set_env_var,
)
from .models import LOCAL_MODELS, VISION_CAPABLE_LOCAL_IDS, guess_hosted, local_by_id
from .runner import (
    add_or_update_provider,
    configure_routes,
    ensure_router,
    format_result,
    noca,
    run_task,
    router_running,
    start_router,
)

app = typer.Typer(help="Configure models and run NOCA tasks end to end.")
console = Console()


def _pick_local_model(prompt_text: str, vision_only: bool = False) -> str:
    table = Table(title="Local model options")
    table.add_column("#", style="cyan")
    table.add_column("id")
    table.add_column("name")
    table.add_column("vision")
    table.add_column("notes")
    opts = [m for m in LOCAL_MODELS if (not vision_only or m["vision"])]
    for i, m in enumerate(opts, 1):
        table.add_row(str(i), m["id"], m["name"], "yes" if m["vision"] else "no", m["notes"])
    console.print(table)
    while True:
        choice = Prompt.ask(prompt_text, default="1")
        if choice.isdigit() and 1 <= int(choice) <= len(opts):
            return opts[int(choice) - 1]["id"]
        # allow id
        if choice in {m["id"] for m in opts}:
            return choice
        console.print("[red]Invalid choice[/red]")


@app.command()
def version() -> None:
    """Print version."""
    console.print(__version__)


@app.command()
def status() -> None:
    """Show current configuration and service status."""
    cfg = load_config()
    console.print(Panel(str(cfg), title="Config"))
    try:
        r = noca("router", "status", check=False)
        console.print(r.stdout)
    except Exception as e:
        console.print(f"[red]{e}[/red]")
    console.print(f"Router running: {router_running()}")


@app.command()
def models() -> None:
    """List local model options and how to start them."""
    table = Table(title="Local model options")
    table.add_column("id", style="cyan")
    table.add_column("name")
    table.add_column("port")
    table.add_column("vision")
    table.add_column("text")
    table.add_column("start command")
    for m in LOCAL_MODELS:
        table.add_row(m["id"], m["name"], str(m["port"]),
                      "yes" if m["vision"] else "no",
                      "yes" if m["text"] else "no", m["start_cmd"])
    console.print(table)
    console.print("\nTip: start a model with its command, then run `noca-run setup`.")


@app.command()
def setup() -> None:
    """Interactive wizard to configure the model backend."""
    ensure_dirs()
    cfg = load_config()
    console.print(Panel("NOCA runner setup", title="setup"))

    backend = Prompt.ask("Use local or hosted models?", choices=["local", "hosted"],
                        default=cfg.get("mode") or "hosted")

    if backend == "local":
        cfg["mode"] = "local"
        same = Confirm.ask("Use one model for both planning and vision?", default=True)
        cfg.setdefault("local", {})
        if same:
            mid = _pick_local_model("Choose a model (must support vision for screenshots)", vision_only=True)
            m = local_by_id(mid)
            cfg["local"] = {
                "same": True,
                "planning_provider": m["provider"],
                "planning_model": m["model_id"],
                "vision_provider": m["provider"],
                "vision_model": m["model_id"],
            }
            console.print(f"[green]Selected {m['name']} for both routes.[/green]")
            console.print(f"Make sure it is running: {m['start_cmd']}")
        else:
            pid = _pick_local_model("Choose planning model", vision_only=False)
            vid = _pick_local_model("Choose vision model", vision_only=True)
            pm = local_by_id(pid)
            vm = local_by_id(vid)
            cfg["local"] = {
                "same": False,
                "planning_provider": pm["provider"],
                "planning_model": pm["model_id"],
                "vision_provider": vm["provider"],
                "vision_model": vm["model_id"],
            }
        loc = cfg["local"]
        configure_routes(loc["planning_provider"], loc["planning_model"],
                         loc["vision_provider"], loc["vision_model"])
        save_config(cfg)
        console.print("[green]Routes updated.[/green]")
        return

    # hosted
    cfg["mode"] = "hosted"
    cfg.setdefault("hosted", {})
    provider_name = Prompt.ask("Provider name (e.g. deepseek, openai, nvidia, groq, openrouter)",
                              default=cfg.get("hosted", {}).get("provider_name", "deepseek"))
    gtype, gurl = guess_hosted(provider_name)
    ptype = Prompt.ask("Provider type", choices=["nvidia", "openai", "anthropic", "local"],
                       default=gtype if gtype in ("nvidia", "openai", "anthropic", "local") else "openai")
    base_url = Prompt.ask("Base URL", default=cfg.get("hosted", {}).get("base_url") or gurl or "")
    if not base_url:
        base_url = Prompt.ask("Base URL (required)")
    api_key = Prompt.ask("API key", password=True)
    env_name = provider_name.strip().upper().replace("-", "_").replace(" ", "_") + "_API_KEY"
    # reuse existing env name if configured
    env_name = cfg.get("hosted", {}).get("api_key_env", env_name)
    env_name = Prompt.ask("API key env var name", default=env_name)

    same = Confirm.ask("Use one model for both planning and vision?", default=True)
    if same:
        model = Prompt.ask("Model name (used for both planning and vision)",
                           default=cfg.get("hosted", {}).get("model", ""))
        planning_model = vision_model = model
    else:
        planning_model = Prompt.ask("Planning model name",
                                    default=cfg.get("hosted", {}).get("planning_model", ""))
        vision_model = Prompt.ask("Vision model name",
                                  default=cfg.get("hosted", {}).get("vision_model", ""))

    # save key
    save_api_key(provider_name, api_key)
    set_env_var(env_name, api_key)

    # create/update provider
    add_provider = True
    try:
        add_or_update_provider(provider_name, ptype, base_url, env_name)
    except Exception as e:
        console.print(f"[yellow]provider update warning: {e}[/yellow]")

    ensure_router()

    configure_routes(provider_name, planning_model, provider_name, vision_model)

    cfg["hosted"] = {
        "provider_name": provider_name,
        "provider_type": ptype,
        "base_url": base_url,
        "api_key_env": env_name,
        "same": same,
        "model": planning_model if same else None,
        "planning_model": planning_model,
        "vision_model": vision_model,
    }
    save_config(cfg)
    console.print("[green]Hosted backend configured.[/green]")


@app.command()
def run(
    instruction: str = typer.Argument(..., help="Task instruction for NOCA"),
    task_id: Optional[str] = typer.Option(None, "--task-id", help="Stable task id"),
    sandbox: Optional[str] = typer.Option(None, "--sandbox", help="Sandbox name"),
    timeout: int = typer.Option(600, "--timeout", help="Max seconds to wait"),
    output: Optional[str] = typer.Option(None, "--output", help="Save result JSON to file"),
) -> None:
    """Run a NOCA task end to end and print the result."""
    ensure_router()
    console.print(f"[bold]Running:[/bold] {instruction}")
    last = {"s": None}

    def on_status(s: str) -> None:
        if s != last["s"]:
            console.print(f"  state: {s}")
            last["s"] = s

    try:
        res = run_task(instruction, task_id=task_id, sandbox=sandbox,
                       timeout=timeout, on_status=on_status)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    console.print()
    console.print(format_result(res))
    if output:
        import json
        Path(output).write_text(json.dumps(res, indent=2))
        console.print(f"\nSaved result to {output}")


@app.command("start-model")
def start_model(name: str = typer.Argument(..., help="Local model id or service name")) -> None:
    """Start a local model service by id."""
    m = local_by_id(name)
    if m:
        subprocess.run(m["start_cmd"], shell=True)
        console.print(f"Started {m['id']}")
        return
    # try systemctl service name
    subprocess.run(["systemctl", "--user", "start", name], check=False)
    console.print(f"Attempted to start {name}")


if __name__ == "__main__":
    app()
