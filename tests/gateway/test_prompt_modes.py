from types import SimpleNamespace

from gateway.config import Platform
from gateway.run import GatewayRunner
from gateway.session import SessionSource


def _runner_with_mode_entry(prompt_mode=None):
    runner = GatewayRunner.__new__(GatewayRunner)
    runner.session_store = SimpleNamespace(
        _entries={
            "session-key": SimpleNamespace(prompt_mode=prompt_mode)
            if prompt_mode is not None
            else None
        }
    )
    if prompt_mode is None:
        runner.session_store._entries = {}
    return runner


def _source(platform=Platform.TELEGRAM):
    return SessionSource(
        platform=platform,
        chat_id="chat-1",
        chat_type="dm",
        user_id="user-1",
    )


def test_gateway_prompt_mode_uses_default_persona_when_raw_config_has_no_persona(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    runner = _runner_with_mode_entry()

    assert (
        runner._resolve_gateway_prompt_mode(
            user_config={},
            source=_source(),
            session_key="session-key",
        )
        == "presence"
    )


def test_gateway_prompt_mode_honors_disabled_persona(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    runner = _runner_with_mode_entry()

    assert (
        runner._resolve_gateway_prompt_mode(
            user_config={"persona": {"enabled": False, "default_mode": "presence"}},
            source=_source(),
            session_key="session-key",
        )
        == "task"
    )


def test_gateway_prompt_mode_honors_session_override(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    runner = _runner_with_mode_entry("task")

    assert (
        runner._resolve_gateway_prompt_mode(
            user_config={},
            source=_source(),
            session_key="session-key",
        )
        == "task"
    )


def test_gateway_prompt_mode_honors_platform_default(monkeypatch):
    monkeypatch.delenv("HERMES_PROMPT_MODE", raising=False)
    runner = _runner_with_mode_entry()

    assert (
        runner._resolve_gateway_prompt_mode(
            user_config={
                "persona": {
                    "enabled": True,
                    "default_mode": "presence",
                    "gateway_default_mode": {"telegram": "task"},
                }
            },
            source=_source(Platform.TELEGRAM),
            session_key="session-key",
        )
        == "task"
    )
