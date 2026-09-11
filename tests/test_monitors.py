"""Tests for src.monitors and multi-display coordinate math.

Covers the Monitor dataclass, index/primary resolution, the new
``switch_screen``/``list_screens`` actions, and — critically — that
``map_from_ai_space`` adds the active monitor's virtual-desktop offset so
clicks on a non-primary display land in the right global place (a left-side
secondary sits at negative x).
"""

from src import monitors
from src.computer import ComputerControl


def _ctrl(mon):
    """Build a display-untouched ComputerControl pointing at ``mon``."""
    cc = ComputerControl.__new__(ComputerControl)
    cc.monitors_list = [mon] if mon is not None else []
    cc.active_monitor = mon
    cc.screen_width = mon.width if mon is not None else 0
    cc.screen_height = mon.height if mon is not None else 0
    cc.last_screenshot_image = None
    cc.last_screenshot_b64 = None
    cc.last_send_width = 1280
    cc.last_send_height = 800
    cc.last_click_position = None
    return cc


def _fake_secondary():
    # 1920x1080 sitting to the LEFT of a 2560x1440 primary (offset -1920,0).
    return monitors.Monitor(index=1, left=-1920, top=0, right=0, bottom=1080, primary=False)


# --- Monitor dataclass ---------------------------------------------------

def test_monitor_dimensions_and_bbox():
    m = _fake_secondary()
    assert m.width == 1920
    assert m.height == 1080
    assert m.bbox == (-1920, 0, 0, 1080)
    assert m.center == (-960, 540)


def test_monitor_label_marks_role():
    m = _fake_secondary()
    assert "secondary" in m.label()
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    assert "primary" in p.label()


# --- resolution helpers --------------------------------------------------

def test_resolve_monitor_indexes():
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    assert monitors.resolve_monitor([p, s], 0) is p
    assert monitors.resolve_monitor([p, s], 1) is s
    assert monitors.resolve_monitor([p, s], 5) is None
    assert monitors.resolve_monitor([p, s], None) is None
    assert monitors.resolve_monitor([p, s], "3") is None


def test_get_primary_prefers_primary_flag():
    p = monitors.Monitor(index=0, left=0, top=0, right=1920, bottom=1080, primary=True)
    s = _fake_secondary()
    # Order shouldn't matter: the primary flag wins.
    assert monitors.get_primary([s, p]) is p


# --- coordinate offset ---------------------------------------------------

def test_mapping_adds_secondary_offset():
    s = _fake_secondary()
    cc = _ctrl(s)
    cc.last_send_width, cc.last_send_height = 960, 540
    # (0,0) local top-left -> global top-left of the secondary (-1920, 0).
    assert cc.map_from_ai_space(0, 0) == (-1920, 0)
    # Image centre -> secondary centre.
    assert cc.map_from_ai_space(480, 270) == (-960, 540)
    # Image bottom-right corner -> global (0, 1080).
    assert cc.map_from_ai_space(960, 540) == (0, 1080)


def test_mapping_unchanged_for_primary():
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    cc = _ctrl(p)
    cc.last_send_width, cc.last_send_height = 1280, 720
    # Primary offset is (0,0): identical to the single-display mapping.
    assert cc.map_from_ai_space(640, 360) == (1280, 720)


def test_mapping_without_active_monitor_defaults_to_zero_offset():
    # A __new__-built control with no active_monitor must not crash.
    cc = ComputerControl.__new__(ComputerControl)
    cc.screen_width, cc.screen_height = 1920, 1080
    cc.last_send_width, cc.last_send_height = 1920, 1080
    assert cc.map_from_ai_space(640, 360) == (640, 360)


# --- switch_screen / list_screens ---------------------------------------

def test_switch_screen_valid(monkeypatch):
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    cc = _ctrl(p)
    cc.monitors_list = [p, s]
    cc.active_monitor = p
    cc.screen_width, cc.screen_height = 2560, 1440

    ok, msg, screens = cc.switch_screen(2)
    assert ok is True
    assert "screen 2" in msg
    assert cc.active_monitor is s
    assert (cc.screen_width, cc.screen_height) == (1920, 1080)
    assert len(screens) == 2


def test_switch_screen_invalid_reports_valid_range():
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    cc = _ctrl(p)
    ok, msg, screens = cc.switch_screen(9)
    assert ok is False
    assert "1" in msg  # lists the only valid index
    assert cc.active_monitor is p  # unchanged
    assert len(screens) == 1


def test_list_screens_reports_all(monkeypatch):
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    cc = _ctrl(p)
    cc.monitors_list = [p, s]
    cc.active_monitor = p
    # list_screens refreshes the display set from the OS; stub it to keep the
    # test deterministic on any machine.
    monkeypatch.setattr(monitors, "get_monitors", lambda: [p, s])

    entries, summary = cc.list_screens()
    assert len(entries) == 2
    assert entries[0]["role"] == "primary"
    assert entries[1]["role"] == "secondary"
    assert entries[0]["active"] is True
    assert entries[1]["active"] is False
    assert entries[1]["offset"] == [-1920, 0]
    assert "Screens:" in summary


# --- perform_action routing ----------------------------------------------

def test_perform_action_switch_screen(monkeypatch):
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    cc = _ctrl(p)
    cc.monitors_list = [p, s]
    monkeypatch.setattr(cc, "take_screenshot", lambda *a, **k: "shot-b64")

    result = cc.perform_action({"action": "switch_screen", "screen": 2})
    assert result["success"] is True
    assert "screen 2" in result["message"]
    assert result["screenshot"] == "shot-b64"
    assert cc.active_monitor is s


def test_perform_action_list_screens(monkeypatch):
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    cc = _ctrl(p)
    cc.monitors_list = [p, s]
    monkeypatch.setattr(cc, "take_screenshot", lambda *a, **k: "shot-b64")

    result = cc.perform_action({"action": "list_screens"})
    assert result["success"] is True
    assert len(result["screens"]) == 2
    assert "Screens:" in result["message"]


def test_perform_action_switch_invalid(monkeypatch):
    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    cc = _ctrl(p)
    cc.monitors_list = [p]
    monkeypatch.setattr(cc, "take_screenshot", lambda *a, **k: "shot-b64")

    result = cc.perform_action({"action": "switch_screen", "screen": 7})
    assert result["success"] is False
    assert "not found" in result["message"]


# --- take_screenshot retargets mapping -----------------------------------

def test_take_screenshot_switches_active_monitor(monkeypatch):
    import pyautogui

    p = monitors.Monitor(index=0, left=0, top=0, right=2560, bottom=1440, primary=True)
    s = _fake_secondary()
    cc = _ctrl(p)
    cc.monitors_list = [p, s]
    cc.active_monitor = p
    cc.screen_width, cc.screen_height = 2560, 1440

    # A sized RGB image stands in for the captured frame.
    from PIL import Image

    def fake_capture(mon):
        return Image.new("RGB", (mon.width, mon.height), (10, 20, 30))

    monkeypatch.setattr(monitors, "capture", fake_capture)
    monkeypatch.setattr(pyautogui, "screenshot", lambda: Image.new("RGB", (2560, 1440), (0, 0, 0)))

    # Capture the secondary via 1-based index.
    cc.take_screenshot(screen=2)
    assert cc.active_monitor is s
    assert (cc.screen_width, cc.screen_height) == (1920, 1080)
    # The sent image was downscaled to <=1280 wide; 1920x1080 -> 1280x720.
    assert (cc.last_send_width, cc.last_send_height) == (1280, 720)
