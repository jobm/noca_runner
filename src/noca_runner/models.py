"""Model backend definitions and helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

LOCAL_MODELS = [
    {
        "id": "lfm3-vl-2b",
        "name": "LFM3-VL-2B (vision + text)",
        "provider": "local-lfm3vl",
        "port": 9384,
        "vision": True,
        "text": True,
        "service": "lfm3-server.service",
        "start_cmd": "systemctl --user start lfm3-server.service",
        "model_id": "lfm3-vl-2b",
        "notes": "Single model for both planning and vision. Slower on CPU.",
    },
    {
        "id": "qwen3.5-9b",
        "name": "Qwen 3.5 9B (text/planning)",
        "provider": "local-qwen9",
        "port": 9382,
        "vision": False,
        "text": True,
        "service": "qwen9-server.service",
        "start_cmd": "systemctl --user start qwen9-server.service",
        "model_id": "qwen3.5-9b",
        "notes": "Planning only. Needs a separate vision model.",
    },
    {
        "id": "lfm3-1.7b",
        "name": "LFM3-1.7B (text only)",
        "provider": "local-lfm3vl",
        "port": 9385,
        "vision": False,
        "text": True,
        "service": "lfm3-text.service",
        "start_cmd": "systemctl --user start lfm3-text.service",
        "model_id": "lfm3-1.7b",
        "notes": "Too slow/unreliable for NOCA planning. Text only.",
    },
    {
        "id": "deepseek-proxy",
        "name": "DeepSeek V4 Flash via local proxy (hosted API)",
        "provider": "local-deepseek",
        "port": 9386,
        "vision": True,
        "text": True,
        "service": "deepseek-proxy.service",
        "start_cmd": "systemctl --user start deepseek-proxy.service",
        "model_id": "deepseek-flash",
        "notes": "Fast. Requires DEEPSEEK_API_KEY. Thinking disabled by proxy.",
    },
]

HOSTED_PROVIDER_DEFAULTS = {
    "nvidia": ("nvidia", "https://integrate.api.nvidia.com"),
    "openai": ("openai", "https://api.openai.com/v1"),
    "anthropic": ("anthropic", "https://api.anthropic.com"),
    "deepseek": ("openai", "https://api.deepseek.com"),
    "groq": ("openai", "https://api.groq.com/openai/v1"),
    "openrouter": ("openai", "https://openrouter.ai/api/v1"),
    "together": ("openai", "https://api.together.xyz/v1"),
    "fireworks": ("openai", "https://api.fireworks.ai/inference/v1"),
}

VISION_CAPABLE_LOCAL_IDS = [m["id"] for m in LOCAL_MODELS if m["vision"]]


def local_by_id(mid: str):
    for m in LOCAL_MODELS:
        if m["id"] == mid:
            return m
    return None


def guess_hosted(name: str):
    key = name.strip().lower()
    if key in HOSTED_PROVIDER_DEFAULTS:
        return HOSTED_PROVIDER_DEFAULTS[key]
    return ("openai", "")
