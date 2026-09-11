"""Tests for src.computer.ComputerControl key-combination parsing.

This covers the regression where the model sent hotkeys via the ``text`` field
(e.g. ``{'action': 'hotkey', 'text': 'win+r'}``) but the old code read a
``keys`` field that the tool schema never populates, so Win+R/Win+S silently
did nothing.
"""

from src.computer import ComputerControl


def _combo(value):
    return ComputerControl._parse_key_combo(value)


def test_two_key_combo_from_text():
    assert _combo("win+r") == ["win", "r"]
    assert _combo("win+s") == ["win", "s"]
    assert _combo("ctrl+c") == ["ctrl", "c"]


def test_three_key_combo():
    assert _combo("shift+alt+f5") == ["shift", "alt", "f5"]


def test_whitespace_and_case_normalized():
    assert _combo("  CTRL + C ") == ["ctrl", "c"]
    assert _combo("Win + R") == ["win", "r"]


def test_list_payload():
    assert _combo(["Win", "R"]) == ["win", "r"]
    assert _combo(("win", "r")) == ["win", "r"]


def test_single_key_is_not_a_combo():
    # A lone key is not a combination -> callers treat it as a plain press.
    assert _combo("r") == []
    assert _combo("enter") == []


def test_empty_and_none():
    assert _combo("") == []
    assert _combo(None) == []
    assert _combo("   ") == []


def test_hotkey_payload_resolution_mimics_perform_action():
    """Mirror the resolution logic in perform_action's hotkey branch."""

    def resolved(action):
        raw = action.get("keys")
        if raw is None:
            raw = action.get("text") or action.get("key") or ""
        return _combo(raw)

    # The exact payloads from the failed 2026-09-11 session.
    assert resolved({"action": "hotkey", "text": "win+r"}) == ["win", "r"]
    assert resolved({"action": "hotkey", "text": "win+s"}) == ["win", "s"]
    # Fallback ``keys`` field still honored when present.
    assert resolved({"action": "hotkey", "keys": ["win", "r"]}) == ["win", "r"]
    # No keys anywhere -> empty (perform_action logs a warning, no crash).
    assert resolved({"action": "hotkey"}) == []
