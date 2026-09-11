"""Tests for src.prompt_manager.PromptManager (config isolated via fake_home)."""

from src.prompt_manager import DEFAULT_CLAUDE_PROMPT, PromptManager


def test_default_prompts_created_on_first_run(fake_home):
    pm = PromptManager()
    assert pm.get_current_prompt("Claude") == DEFAULT_CLAUDE_PROMPT
    assert pm.get_current_prompt("GPT")
    assert (fake_home / ".grunty" / "prompts.json").exists()


def test_get_current_prompt_falls_back_to_claude_default(fake_home):
    pm = PromptManager()
    assert pm.get_current_prompt("Claude") == DEFAULT_CLAUDE_PROMPT
    # Unknown provider key falls back to the Claude default.
    assert pm.get_current_prompt("Nope") == DEFAULT_CLAUDE_PROMPT


def test_save_and_reload_prompt(fake_home):
    pm = PromptManager()
    # Include the "Multi-Screen" marker so load_prompts' legacy-upgrade
    # logic keeps this custom prompt instead of resetting it to the default.
    custom = "Be terse. Multi-Screen: prefer screen 2 when asked."
    assert pm.save_prompt(custom, provider="Claude") is True

    pm2 = PromptManager()
    assert pm2.get_current_prompt("Claude") == custom


def test_reset_to_default(fake_home):
    pm = PromptManager()
    pm.save_prompt("custom text", provider="Claude")
    assert pm.reset_to_default() is True
    assert pm.get_current_prompt("Claude") == DEFAULT_CLAUDE_PROMPT


def test_legacy_prompt_upgraded_on_load(fake_home):
    import json

    config_dir = fake_home / ".grunty"
    config_dir.mkdir(parents=True, exist_ok=True)
    legacy = {"Claude": "You are Grunty (old).", "GPT": "You are Grunty (old)."}
    (config_dir / "prompts.json").write_text(
        json.dumps(legacy), encoding="utf-8"
    )

    pm = PromptManager()
    # Legacy prompts missing the "Multi-Screen" marker are replaced.
    assert pm.get_current_prompt("Claude") == DEFAULT_CLAUDE_PROMPT
    assert "Multi-Screen" in pm.get_current_prompt("Claude")
    assert "AUTONOMOUS ACTION" in pm.get_current_prompt("Claude")
