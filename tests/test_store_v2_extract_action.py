"""Tests for src.store_v2.StoreV2.extract_action (pure logic, no provider call)."""

from src.store_v2 import StoreV2


def _extract(message):
    """Call extract_action without constructing a full StoreV2 (avoids API keys)."""
    store = StoreV2.__new__(StoreV2)
    return store.extract_action(message)


def test_string_content_returns_message():
    result = _extract({"role": "assistant", "content": "hello world"})
    assert result["type"] == "message"
    assert result["message"] == "hello world"


def test_tool_call_computer():
    content = {
        "type": "tool_calls",
        "tool_calls": [
            {"type": "computer", "parameters": {"action": "left_click", "coordinate": [100, 200]}}
        ],
    }
    result = _extract({"role": "assistant", "content": content})
    assert result["type"] == "computer"
    assert result["parameters"]["action"] == "left_click"
    assert result["parameters"]["coordinate"] == [100, 200]


def test_tool_call_clipboard_strips_suffix():
    content = {
        "type": "tool_calls",
        "tool_calls": [
            {"type": "clipboard_20241022", "parameters": {"action": "clipboard_read"}}
        ],
    }
    result = _extract({"role": "assistant", "content": content})
    assert result["type"] == "clipboard"
    assert result["parameters"]["action"] == "clipboard_read"


def test_finish_run():
    result = _extract({"role": "assistant", "content": {"type": "finish_run", "message": "done!"}})
    assert result["type"] == "finish_run"
    assert result["message"] == "done!"


def test_unknown_content_type_returns_error():
    result = _extract({"role": "assistant", "content": {}})
    assert result["type"] == "error"


def test_empty_tool_calls_returns_error():
    content = {"type": "tool_calls", "tool_calls": []}
    result = _extract({"role": "assistant", "content": content})
    assert result["type"] == "error"
