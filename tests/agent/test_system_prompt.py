"""Tests for agent/system_prompt.py — context-file cwd wiring."""

from types import SimpleNamespace
from unittest.mock import patch

from agent.system_prompt import build_system_prompt, build_system_prompt_parts


def _make_agent(**overrides):
    base = dict(
        load_soul_identity=False,
        skip_context_files=False,
        valid_tool_names=[],
        _task_completion_guidance=False,
        _tool_use_enforcement=False,
        _environment_probe=False,
        _kanban_worker_guidance="",
        _memory_store=None,
        _memory_manager=None,
        model="",
        provider="",
        platform="",
        pass_session_id=False,
        session_id="",
        prompt_mode="task",
        persona_soul_path="",
        _user_name="",
        _chat_name="",
        _chat_type="",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _captured_context_cwd(agent):
    """The cwd build_system_prompt_parts hands to build_context_files_prompt."""
    captured = {}

    def fake_context_files(cwd=None, skip_soul=False):
        captured["cwd"] = cwd
        return ""

    with (
        patch("run_agent.load_soul_md", return_value=""),
        patch("run_agent.build_nous_subscription_prompt", return_value=""),
        patch("run_agent.build_environment_hints", return_value=""),
        patch("run_agent.build_context_files_prompt", side_effect=fake_context_files),
    ):
        build_system_prompt_parts(agent)
    return captured["cwd"]


class TestContextFileCwd:
    def test_none_when_terminal_cwd_unset(self, monkeypatch):
        # Unset → None, so discovery falls back to the launch dir inside
        # build_context_files_prompt (the local-CLI #19242 contract).
        monkeypatch.delenv("TERMINAL_CWD", raising=False)
        assert _captured_context_cwd(_make_agent()) is None

    def test_configured_dir_when_terminal_cwd_set(self, monkeypatch, tmp_path):
        monkeypatch.setenv("TERMINAL_CWD", str(tmp_path))
        assert _captured_context_cwd(_make_agent()) == tmp_path


class _PresenceMemory:
    def format_for_system_prompt(self, target):
        if target == "memory":
            return "MEMORY SNAPSHOT"
        if target == "user":
            return "USER SNAPSHOT"
        return None


class TestPresencePrompt:
    def test_presence_prompt_uses_soul_and_excludes_task_context(self, monkeypatch):
        monkeypatch.setenv("TERMINAL_CWD", "/tmp/project")
        agent = _make_agent(
            prompt_mode="presence",
            valid_tool_names={"skills_list", "memory", "terminal"},
            _memory_store=_PresenceMemory(),
            _memory_enabled=True,
            _user_profile_enabled=True,
            platform="telegram",
            _user_name="Ruan",
            _chat_name="DM",
            _chat_type="dm",
        )

        with (
            patch("run_agent.load_soul_md", return_value="SOUL PERSONA") as load_soul,
            patch("run_agent.build_context_files_prompt", return_value="PROJECT RULES") as context_files,
            patch("run_agent.build_skills_system_prompt", return_value="SKILLS INDEX") as skills_prompt,
            patch("run_agent.build_nous_subscription_prompt", return_value="NOUS BLOCK"),
            patch("run_agent.build_environment_hints", return_value="ENV HINT"),
        ):
            prompt = build_system_prompt(agent)

        load_soul.assert_called_once_with(None)
        context_files.assert_not_called()
        skills_prompt.assert_not_called()
        assert "SOUL PERSONA" in prompt
        assert "Presence mode is active" in prompt
        assert "relationship continuity rather than task tracking" in prompt
        assert "MEMORY SNAPSHOT" in prompt
        assert "USER SNAPSHOT" in prompt
        assert "Platform: telegram" in prompt
        assert "User display name: Ruan" in prompt
        assert "PROJECT RULES" not in prompt
        assert "SKILLS INDEX" not in prompt
        assert "ENV HINT" not in prompt
        assert "NOUS BLOCK" not in prompt

    def test_presence_prompt_passes_soul_path_override(self):
        agent = _make_agent(
            prompt_mode="presence",
            persona_soul_path="/tmp/custom/SOUL.md",
            _memory_store=None,
        )

        with patch("run_agent.load_soul_md", return_value="CUSTOM SOUL") as load_soul:
            prompt = build_system_prompt(agent)

        load_soul.assert_called_once_with("/tmp/custom/SOUL.md")
        assert "CUSTOM SOUL" in prompt

    def test_presence_prompt_explains_delegation_when_available(self):
        agent = _make_agent(
            prompt_mode="presence",
            valid_tool_names={"delegate_task", "memory"},
            _memory_store=None,
        )

        with patch("run_agent.load_soul_md", return_value="SOUL PERSONA"):
            prompt = build_system_prompt(agent)

        assert "use `delegate_task`" in prompt
        assert "task-mode subagent" in prompt
        assert "delegate with the `skills` toolset" in prompt
        assert "Save to `memory` when the fact is about the relationship" in prompt
        assert "ask them to switch to task mode" not in prompt
