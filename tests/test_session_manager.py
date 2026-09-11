"""Tests for src.session_manager.SessionManager (config isolated via fake_home)."""

import datetime

import src.session_manager as session_manager_mod
from src.session_manager import SessionManager


def _deterministic_clock(monkeypatch):
    """Patch session_manager.datetime.now to return strictly increasing values.

    Each call returns a timestamp 1s after the previous one, so "newest first"
    sort order is deterministic. On Windows the real ``datetime.now()`` can
    return identical values for calls made within the same clock tick, which
    otherwise makes "newest first" order flaky.
    """
    counter = {"i": 0}
    base = datetime.datetime(2026, 1, 1)

    def _now(*_a, **_k):
        counter["i"] += 1
        return base + datetime.timedelta(seconds=counter["i"])

    fake = type("FakeDateTime", (datetime.datetime,), {"now": staticmethod(_now)})
    monkeypatch.setattr(session_manager_mod, "datetime", fake)


def test_create_and_load_session(fake_home):
    sm = SessionManager(workspace_path=str(fake_home / "proj"))
    sess = sm.create_session("Test Chat")
    assert sess["title"] == "Test Chat"
    assert sess["messages"] == []

    loaded = sm.load_session(sess["id"])
    assert loaded is not None
    assert loaded["id"] == sess["id"]
    assert loaded["title"] == "Test Chat"


def test_list_sessions_sorted_and_active(fake_home, monkeypatch):
    _deterministic_clock(monkeypatch)
    sm = SessionManager(workspace_path=str(fake_home / "proj"))
    a = sm.create_session("A")
    b = sm.create_session("B")

    sessions = sm.list_sessions()
    # Only count sessions we explicitly created (the manager auto-creates an
    # initial "New Chat" session, which we ignore here).
    mine = {s["id"]: s for s in sessions if s["id"] in (a["id"], b["id"])}
    assert set(mine) == {a["id"], b["id"]}
    # Newest updated first -> B is active and most recently updated.
    assert sessions[0]["id"] == sm.active_session_id == b["id"]
    assert sessions[0]["is_active"] is True


def test_set_active_session(fake_home):
    sm = SessionManager(workspace_path=str(fake_home / "proj"))
    a = sm.create_session("A")
    sm.create_session("B")
    sm.set_active_session(a["id"])
    assert sm.active_session_id == a["id"]

    # A fresh manager for the same workspace resumes the active session.
    sm2 = SessionManager(workspace_path=str(fake_home / "proj"))
    assert sm2.active_session_id == a["id"]


def test_delete_session_repoints_active(fake_home, monkeypatch):
    _deterministic_clock(monkeypatch)
    sm = SessionManager(workspace_path=str(fake_home / "proj"))
    a = sm.create_session("A")
    b = sm.create_session("B")

    assert sm.delete_session(b["id"]) is True
    assert sm.load_session(b["id"]) is None
    # Active session was B; after deletion it should repoint to a remaining one.
    assert sm.active_session_id in (a["id"],)


def test_sessions_scoped_by_workspace(fake_home):
    sm_a = SessionManager(workspace_path=str(fake_home / "ws-a"))
    sm_b = SessionManager(workspace_path=str(fake_home / "ws-b"))
    only_in_a = sm_a.create_session("Only in A")

    # ws-a sees the session we created (plus its auto-created initial session).
    assert any(s["id"] == only_in_a["id"] for s in sm_a.list_sessions())
    # ws-b starts fresh; it should not see ws-a's session.
    assert all(s["id"] != only_in_a["id"] for s in sm_b.list_sessions())
