"""Profile-local editable task prompt sections.

Hermes' task-agent behavior is intentionally prompt-heavy.  This module makes
the durable task guidance visible and editable per HERMES_HOME profile while
keeping the default behavior byte-for-byte close to the in-code defaults when
the user has not customized anything.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Mapping

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

TASK_PROMPTS_DIR = Path("prompts") / "task"

_README = """# Editable task prompts

These files are the task-agent prompt sections for this Hermes profile.

Hermes creates a file only when it is missing. Edit any `.md` file here to
rewrite how the full task-capable agent presents and follows that guidance.
An empty file disables that section. Dynamic context such as memories, current
skills, environment facts, and project AGENTS.md files is still generated at
runtime.

Template files may contain placeholders such as `{{available_skills}}` or
`{{active_profile}}`; Hermes replaces those placeholders when assembling the
system prompt.
"""


def get_task_prompts_dir() -> Path:
    """Return the profile-local editable task prompt directory."""
    return get_hermes_home() / TASK_PROMPTS_DIR


def _normalise_default(text: str) -> str:
    text = "" if text is None else str(text)
    return text.rstrip() + "\n"


def _write_missing(path: Path, default_text: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as f:
            f.write(_normalise_default(default_text))
    except FileExistsError:
        return
    except OSError as exc:
        logger.debug("Could not seed editable task prompt %s: %s", path, exc)


def ensure_editable_task_prompt_defaults(defaults: Mapping[str, str]) -> None:
    """Create missing editable task prompt files for this profile.

    Existing files are never overwritten; user edits are authoritative.
    """
    root = get_task_prompts_dir()
    _write_missing(root / "README.md", _README)
    for rel_path, default_text in defaults.items():
        _write_missing(root / rel_path, default_text)


def read_editable_task_prompt(rel_path: str, default_text: str) -> str:
    """Read one editable task prompt, seeding it from *default_text* first."""
    root = get_task_prompts_dir()
    path = root / rel_path
    _write_missing(path, default_text)
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        logger.debug("Could not read editable task prompt %s: %s", path, exc)
        return str(default_text or "").strip()


def editable_task_prompt_cache_signature(rel_path: str, default_text: str) -> tuple:
    """Return a cache signature for an editable prompt file.

    The default is seeded before statting so callers can include this in cache
    keys and automatically invalidate when users edit a prompt template.
    """
    root = get_task_prompts_dir()
    path = root / rel_path
    _write_missing(path, default_text)
    try:
        st = path.stat()
        return (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(path), None, None)


def render_editable_task_prompt_template(
    rel_path: str,
    default_template: str,
    values: Mapping[str, str],
) -> str:
    """Read an editable prompt template and replace simple placeholders."""
    rendered = read_editable_task_prompt(rel_path, default_template)
    for key, value in values.items():
        rendered = rendered.replace("{{" + key + "}}", str(value))
    return rendered.strip()


__all__ = [
    "TASK_PROMPTS_DIR",
    "editable_task_prompt_cache_signature",
    "ensure_editable_task_prompt_defaults",
    "get_task_prompts_dir",
    "read_editable_task_prompt",
    "render_editable_task_prompt_template",
]
