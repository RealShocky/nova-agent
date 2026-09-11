"""Tests for src.providers.retry_handler."""

import time

import pytest

from src.providers.retry_handler import (
    extract_retry_after,
    execute_with_retry,
    is_rate_limit_or_timeout_error,
    set_global_retry_callback,
)


class FakeResponse:
    def __init__(self, headers, status_code=429):
        self.headers = headers
        self.status_code = status_code


class RateLimitError(Exception):
    def __init__(self, message, response=None):
        super().__init__(message)
        self.response = response


def test_is_rate_limit_by_status_code():
    err = RateLimitError("Too many requests", response=FakeResponse({}, 429))
    assert is_rate_limit_or_timeout_error(err) is True


@pytest.mark.parametrize("code", [502, 503, 504, 529])
def test_is_transient_server_error(code):
    err = RateLimitError("bad gateway", response=FakeResponse({}, code))
    assert is_rate_limit_or_timeout_error(err) is True


def test_is_rate_limit_by_keyword():
    assert is_rate_limit_or_timeout_error(Exception("Rate limit exceeded"))
    assert is_rate_limit_or_timeout_error(Exception("Read timed out"))
    assert is_rate_limit_or_timeout_error(Exception("connection error"))


def test_not_rate_limit_error():
    assert is_rate_limit_or_timeout_error(Exception("Invalid API key")) is False


def test_extract_retry_after_seconds():
    err = RateLimitError("429", response=FakeResponse({"Retry-After": "3.5"}))
    assert extract_retry_after(err) == 3.5


def test_extract_retry_after_ms():
    err = RateLimitError("429", response=FakeResponse({"Retry-After-ms": "1500"}))
    assert extract_retry_after(err) == 1.5


def test_extract_retry_after_none():
    assert extract_retry_after(Exception("boom")) is None


def test_execute_with_retry_succeeds_first_try():
    calls = []

    def fn():
        calls.append(1)
        return "ok"

    assert execute_with_retry(fn) == "ok"
    assert len(calls) == 1


def test_execute_with_retry_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _s: None)
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise RateLimitError("429")
        return "done"

    messages = []
    assert execute_with_retry(flaky, retry_callback=messages.append) == "done"
    assert attempts["n"] == 3
    assert any("retrying in" in m for m in messages)


def test_execute_with_retry_gives_up(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _s: None)

    def always_limited():
        raise RateLimitError("429")

    with pytest.raises(RateLimitError):
        execute_with_retry(always_limited, max_retries=3)


def test_execute_with_retry_no_retry_on_non_rate_limit(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _s: None)
    attempts = {"n": 0}

    def bad_key():
        attempts["n"] += 1
        raise Exception("Invalid API key")

    with pytest.raises(Exception, match="Invalid API key"):
        execute_with_retry(bad_key, max_retries=5)
    assert attempts["n"] == 1


def test_global_retry_callback_invoked(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _s: None)
    seen = []
    set_global_retry_callback(seen.append)
    try:
        def flaky():
            raise RateLimitError("429")

        with pytest.raises(RateLimitError):
            execute_with_retry(flaky, max_retries=1)
        assert len(seen) == 1
    finally:
        set_global_retry_callback(None)
