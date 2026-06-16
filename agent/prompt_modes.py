"""Prompt-mode helpers for task-agent and persona-first sessions."""

from __future__ import annotations

import os
from typing import Any, Mapping


TASK_MODE = "task"
PRESENCE_MODE = "presence"

_MODE_ALIASES = {
    "": TASK_MODE,
    "agent": TASK_MODE,
    "task": TASK_MODE,
    "tasks": TASK_MODE,
    "work": TASK_MODE,
    "presence": PRESENCE_MODE,
    "persona": PRESENCE_MODE,
    "soul": PRESENCE_MODE,
}


def normalize_prompt_mode(value: Any, default: str = TASK_MODE) -> str:
    """Normalize prompt-mode aliases to ``task`` or ``presence``."""
    raw = str(value or "").strip().lower()
    if not raw:
        raw = str(default or TASK_MODE).strip().lower()
    return _MODE_ALIASES.get(raw, TASK_MODE)


def is_presence_mode(value: Any) -> bool:
    return normalize_prompt_mode(value) == PRESENCE_MODE


def _section(config: Mapping[str, Any] | None, key: str) -> dict[str, Any]:
    if not isinstance(config, Mapping):
        return {}
    value = config.get(key)
    return value if isinstance(value, dict) else {}


def coerce_str_list(value: Any, default: list[str] | None = None) -> list[str]:
    """Coerce comma-separated strings or sequences into a clean string list."""
    if value is None:
        return list(default or [])
    if isinstance(value, str):
        items = value.split(",")
    elif isinstance(value, (list, tuple, set)):
        items = value
    else:
        return list(default or [])
    return [str(item).strip() for item in items if str(item).strip()]


def coerce_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        raw = value.strip().lower()
        if raw in {"1", "true", "yes", "y", "on", "enabled"}:
            return True
        if raw in {"0", "false", "no", "n", "off", "disabled"}:
            return False
    return default


def resolve_prompt_mode(
    explicit: Any = None,
    *,
    config: Mapping[str, Any] | None = None,
    platform: str | None = None,
) -> str:
    """Resolve the prompt mode from explicit args, env, then persona config."""
    if explicit is not None:
        return normalize_prompt_mode(explicit)

    env_mode = os.environ.get("HERMES_PROMPT_MODE")
    if env_mode:
        return normalize_prompt_mode(env_mode)

    persona = _section(config, "persona")
    if not coerce_bool(persona.get("enabled"), False):
        return TASK_MODE

    platform_key = str(platform or "").strip().lower()
    gateway_defaults = persona.get("gateway_default_mode")
    if platform_key and isinstance(gateway_defaults, Mapping):
        platform_mode = gateway_defaults.get(platform_key)
        if platform_mode is not None:
            return normalize_prompt_mode(platform_mode)

    return normalize_prompt_mode(persona.get("default_mode"), default=TASK_MODE)


def persona_config(config: Mapping[str, Any] | None) -> dict[str, Any]:
    return dict(_section(config, "persona"))
