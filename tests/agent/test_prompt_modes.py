from agent.prompt_modes import normalize_prompt_mode, resolve_prompt_mode
from hermes_cli.config import DEFAULT_CONFIG


def test_normalize_prompt_mode_aliases():
    assert normalize_prompt_mode("soul") == "presence"
    assert normalize_prompt_mode("persona") == "presence"
    assert normalize_prompt_mode("agent") == "task"
    assert normalize_prompt_mode("unknown") == "task"


def test_resolve_prompt_mode_uses_gateway_platform_default(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    config = {
        "persona": {
            "enabled": True,
            "default_mode": "task",
            "gateway_default_mode": {
                "telegram": "presence",
            },
        }
    }

    assert resolve_prompt_mode(config=config, platform="telegram") == "presence"
    assert resolve_prompt_mode(config=config, platform="discord") == "task"


def test_default_config_uses_presence_mode(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)

    assert resolve_prompt_mode(config=DEFAULT_CONFIG, platform="cli") == "presence"
    assert DEFAULT_CONFIG["persona"]["toolsets"] == ["delegation", "memory"]


def test_resolve_prompt_mode_disabled_persona_keeps_task(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    config = {"persona": {"enabled": False, "default_mode": "presence"}}

    assert resolve_prompt_mode(config=config, platform="telegram") == "task"
