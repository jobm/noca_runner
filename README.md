<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo.png">
    <img src="assets/logo.png" alt="noca-runner logo" width="140" height="140">
  </picture>
</p>

<h1 align="center">noca-runner</h1>

<p align="center">
  <strong>CLI wrapper for NVIDIA Open Computer Agent (NOCA)</strong><br>
  Manage local <code>llama.cpp</code>/proxy endpoints or hosted APIs, and run tasks end to end with status polling and structured result output.
</p>

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/status-active-success.svg" alt="Status"></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="#license"><img src="https://img.shields.io/badge/license-MIT-059669" alt="License"></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#cli-reference">CLI Reference</a> •
  <a href="#local-models">Local Models</a> •
  <a href="#troubleshooting">Troubleshooting</a>
</p>

---

## Overview

`noca-runner` provides two core workflows through the `noca-run` command:

- **Backend configuration:** Maps NOCA's `noca/planning` and `noca/general` router aliases to local or hosted providers, persists credentials, and restarts the router service.
- **Task execution:** Starts a NOCA task from a natural-language prompt, polls until a terminal state (`completed`, `stopped`, `failed`, or `error`), and prints the conclusion along with per-requirement status (`satisfied` or `failed`).

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [CLI Reference](#cli-reference)
- [Local Models](#local-models)
- [Hosted Providers](#hosted-providers)
- [Task Execution](#task-execution)
- [Configuration & State Files](#configuration--state-files)
- [Environment Variables](#environment-variables)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)
- [License](#license)

## Requirements

- Python 3.10+
- `noca` CLI available on `PATH`
- For local backends: user-level `systemd` services / `llama.cpp` endpoints (see [Local Models](#local-models))

## Install NOCA first (prerequisite)

You can do everything by hand, or use the bootstrap script:

```bash
cd ~/Documents/programming/ai/noca-runner
bash scripts/bootstrap.sh
```

The script checks tools, installs the NOCA CLI, starts the gateway, creates the
`docs-native` sandbox, installs `noca-runner`, and runs `noca-run setup`.


`noca-run` does not install NOCA. You must install NOCA yourself before using
this tool.

### Platform requirements

- Linux amd64 or arm64, macOS Apple Silicon, or Windows through WSL2.
- A running systemd user manager (`systemctl --user` works).
- Docker CLI plus a running Linux container engine.
- Cosign (for image verification). NOCA looks for it at `/usr/bin/cosign`,
  `/usr/local/bin/cosign`, or `/opt/homebrew/bin/cosign`.
- `lsof`, `curl`, `tar`, `sha256sum`.
- Multipass (only if you create VM targets).
- A credentials backend on Linux: an unlocked Secret Service login collection,
  or the systemd backend with working `systemd-creds --user` encryption.
  Check it with `noca credentials doctor`.

### Install the NOCA CLI

Pick a release tag and keep it the same for every step. This guide uses
`v0.0.2` (required on Linux operators for sandbox linking).

```bash
NOCA_TAG=v0.0.2
curl -fsSL "https://github.com/NVIDIA/NOCA/releases/download/$NOCA_TAG/install.sh" \
  | NOCA_INSTALL_VERSION="$NOCA_TAG" sh
export PATH="$HOME/.local/bin:$PATH"
noca version
```

Add the PATH export to your shell config so future terminals find `noca`.

### Start the gateway and create a sandbox

```bash
noca gateway start
noca sandbox create --name docs-native
```

Then add a model provider and the two routes. `noca-run setup` does this for
you after NOCA is running. For details, see the NOCA quickstart:
https://docs.nvidia.com/noca/latest/docs/quickstart

## Install
ation

```bash
git clone https://github.com/jobm/noca_runner.git noca-runner
cd noca-runner
pip install -e .
```

Verify the installation:

```bash
noca-run version
noca-run --help
```

## Quick Start

```bash
# 1. Configure local or hosted routing interactively
noca-run setup

# 2. Start the local backend (if using a local model or proxy)
noca-run start-model deepseek-proxy

# 3. Execute a task
noca-run run "Take a screenshot of the desktop and describe what you see. Do not make any changes."

# 4. Inspect saved config and router health
noca-run status
```

## Architecture

NOCA routes inference requests through two logical aliases:

- `noca/planning` — Task planning and reasoning.
- `noca/general` — General execution and vision/grounding.

During `noca-run setup`, both aliases are pointed at your chosen local or hosted backend. When executing `noca-run run`, the wrapper calls `noca task start`, polls `noca task status` every 3 seconds until a terminal state is reached, and fetches `noca task result`.

## CLI Reference

| Command | Description |
| :--- | :--- |
| `noca-run version` | Print the installed `noca-runner` version. |
| `noca-run status` | Display saved config, router status, and process liveness. |
| `noca-run models` | List local model presets, ports, capabilities, and start commands. |
| `noca-run setup` | Interactive wizard to configure local or hosted routing and restart the router. |
| `noca-run run <prompt>` | Run a NOCA task to completion and print results. |
| `noca-run start-model <id\|unit>` | Start a local model preset ID or `systemd --user` unit. |

### `noca-run run` Options

```bash
noca-run run "<instruction>" [--task-id <id>] [--sandbox <name>] [--timeout <seconds>] [--output <file>]
```

- `--task-id <id>` — Explicit task identifier (auto-generated if omitted).
- `--sandbox <name>` — Target sandbox override (defaults to configured sandbox, typically `docs-native`).
- `--timeout <seconds>` — Maximum poll wait time before timing out (default: `600`).
- `--output <file>` — Write full task result JSON to disk.

### `noca-run setup` Prompts

- **Mode:** `local` or `hosted`
- **Local mode:** Single-model toggle for planning + vision, and model selection from presets.
- **Hosted mode:** Provider name, provider type (`nvidia`, `openai`, `anthropic`, `local`), base URL, API key (hidden prompt), API key env var name, single/split model selection, and model ID(s).

## Local Models

Local presets target `llama.cpp` servers or local proxies managed via `systemd --user`:

| ID | Description | Port | Vision | Text | Unit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `lfm3-vl-2b` | LFM3-VL-2B | `9384` | Yes | Yes | `lfm3-server.service` |
| `qwen3.5-9b` | Qwen 3.5 9B (planning) | `9382` | No | Yes | `qwen9-server.service` |
| `lfm3-1.7b` | LFM3-1.7B (text only) | `9385` | No | Yes | `lfm3-text.service` |
| `deepseek-proxy` | DeepSeek V4 Flash local proxy | `9386` | Yes | Yes | `deepseek-proxy.service` |

Operational notes:

- `lfm3-vl-2b` is the only local preset supporting both planning and vision out of the box.
- `qwen3.5-9b` requires pairing with a vision-capable backend for `noca/general`.
- `lfm3-1.7b` is generally unsuitable for NOCA planning; prefer it only for text-only checks.
- `deepseek-proxy` forwards to DeepSeek with thinking disabled and expects `DEEPSEEK_API_KEY` in `~/.noca/router.env`.

Health check:

```bash
curl -s http://127.0.0.1:9384/v1/models
```

## Hosted Providers

Supported provider types: `nvidia`, `openai` (OpenAI-compatible endpoints), `anthropic`, and `local`.

| Provider | Type | Default Base URL |
| :--- | :--- | :--- |
| `nvidia` | `nvidia` | `https://integrate.api.nvidia.com` |
| `openai` | `openai` | `https://api.openai.com/v1` |
| `anthropic` | `anthropic` | `https://api.anthropic.com` |
| `deepseek` | `openai` | `https://api.deepseek.com` |
| `groq` | `openai` | `https://api.groq.com/openai/v1` |
| `openrouter` | `openai` | `https://openrouter.ai/api/v1` |
| `together` | `openai` | `https://api.together.xyz/v1` |
| `fireworks` | `openai` | `https://api.fireworks.ai/inference/v1` |

Unknown provider names default to `type: openai` and prompt for a base URL.

Setup side effects for hosted backends:

1. Writes the key to `~/.noca/<provider>_api_key` (`0600`).
2. Upserts `<PROVIDER>_API_KEY=<key>` in `~/.noca/router.env`.
3. Creates or updates the provider entry in NOCA's router.
4. Restarts the router so environment changes take effect.
5. Points `noca/planning` and `noca/general` at the selected provider/model(s).
6. Persists the selection to `~/.noca-runner/config.yaml`.

## Task Execution

```bash
# Basic run
noca-run run "Take a screenshot of the desktop and describe what you see. Do not make any changes."

# Stable ID and custom timeout
noca-run run "Open Firefox and go to example.com" --task-id open-firefox --timeout 300

# Save raw JSON result
noca-run run "Describe the desktop" --output result.json

# Target a non-default sandbox
noca-run run "Describe the desktop" --sandbox my-sandbox
```

## Configuration & State Files

| Path | Purpose |
| :--- | :--- |
| `~/.noca-runner/config.yaml` | Saved `noca-runner` backend and sandbox config. |
| `~/.noca/router.yaml` | NOCA provider and route definitions. |
| `~/.noca/router.env` | Environment variables loaded by the router `systemd` unit. |
| `~/.noca/<provider>_api_key` | Stored API key (`0600`). |
| `~/.noca/sandboxes.yaml` | NOCA sandbox registry (managed by `noca`). |

Local config example (`~/.noca-runner/config.yaml`):

```yaml
sandbox: docs-native
mode: local
local:
  same: true
  planning_provider: local-deepseek
  planning_model: deepseek-flash
  vision_provider: local-deepseek
  vision_model: deepseek-flash
```

Hosted config example:

```yaml
sandbox: docs-native
mode: hosted
hosted:
  provider_name: deepseek
  provider_type: openai
  base_url: https://api.deepseek.com
  api_key_env: DEEPSEEK_API_KEY
  same: true
  model: deepseek-chat
  planning_model: deepseek-chat
  vision_model: deepseek-chat
```

## Environment Variables

- `DEEPSEEK_API_KEY` — Used by `deepseek-proxy` and hosted `deepseek` routing.
- `NVIDIA_API_KEY` — Used by NVIDIA-backed providers (such as `docs-nvidia`).

Add entries as `KEY=value` (one per line) to `~/.noca/router.env`, then reload:

```bash
systemctl --user restart noca-router.service
```

## Examples

### Switch to a Local Backend

```bash
noca-run setup
# local -> single model -> deepseek-proxy
noca-run run "Take a screenshot of the desktop and describe what you see. Do not make any changes."
```

### Switch to a Hosted Backend

```bash
noca-run setup
# hosted -> openai -> https://api.openai.com/v1 -> OPENAI_API_KEY -> gpt-4o
noca-run run "Take a screenshot of the desktop and describe what you see."
```

### Split Planning and Vision Models

```bash
noca-run setup
# hosted -> split models -> planning: gpt-4o, vision: gpt-4o-mini
```

### Inspect Saved JSON Output

```bash
noca-run run "List the files in /home" --output files.json
python3 -m json.tool files.json | head -n 40
```

## Troubleshooting

### Router Down or Port 8090 Conflict

```bash
noca router status
systemctl --user status noca-router.service
systemctl --user restart noca-router.service

# If port 8090 is stuck on a leftover process:
pgrep -af _router-serve
pkill -f _router-serve
systemctl --user reset-failed noca-router.service
systemctl --user start noca-router.service
```

### Local Model Unreachable

```bash
systemctl --user status lfm3-server.service
curl -s http://127.0.0.1:9384/v1/models
noca-run start-model lfm3-vl-2b
```

### `model_http_502` on Task Run

Usually indicates an unreachable upstream model or missing API key in `~/.noca/router.env`:

```bash
noca router status
cat ~/.noca/router.env
curl -s -X POST http://127.0.0.1:8090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"noca/planning","messages":[{"role":"user","content":"Reply OK"}]}'
```

### Stuck Task

```bash
noca task status docs-native --task-id <task-id>
noca task logs docs-native --task-id <task-id> --limit 30
noca task stop docs-native --task-id <task-id>
```

### Routes Not Updated After Hosted Setup

```bash
noca router route update noca/planning --provider <name> --model <model> --capability chat --timeout 600
noca router route update noca/general --provider <name> --model <model> --capability chat --timeout 600
systemctl --user restart noca-router.service
```

### Systemd Restart Rate Limit

Wait 30 seconds, then clear the failed state:

```bash
systemctl --user reset-failed noca-router.service
systemctl --user start noca-router.service
```

## Project Structure

```text
noca-runner/
├── README.md
├── pyproject.toml
├── scripts/
│   └── run.sh
└── src/
    └── noca_runner/
        ├── __init__.py
        ├── cli.py
        ├── config.py
        ├── models.py
        └── runner.py
```

- `src/noca_runner/cli.py` — Typer CLI entrypoint.
- `src/noca_runner/config.py` — Config persistence and `router.env` helpers.
- `src/noca_runner/models.py` — Local presets and hosted provider defaults.
- `src/noca_runner/runner.py` — NOCA CLI wrappers and task polling.

## License
                               Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.
      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.
      ...
   Copyright 2026 Job Matheka

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
  