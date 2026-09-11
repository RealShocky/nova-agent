"""Multi-monitor discovery and per-monitor capture.

Exposes the set of displays attached to the machine so the agent can see and
operate on a specific screen, not just the primary. Uses Win32
``EnumDisplayMonitors``/``GetMonitorInfoW`` on Windows and falls back to the
primary screen (sized via ``pyautogui``) everywhere else.

Coordinates here are *virtual-desktop* (global) coordinates: the primary
monitor's top-left is (0, 0) and other monitors have offsets (e.g. a left-side
secondary is at negative x). ``pyautogui`` click/move calls use this same
global space, so a click on a non-primary display needs that display's offset
added to its local coordinates.
"""

import ctypes
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

_MONITORINFOF_PRIMARY = 0x00000001


@dataclass
class Monitor:
    """One physical display, in virtual-desktop coordinates."""

    index: int
    left: int
    top: int
    right: int
    bottom: int
    primary: bool

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    @property
    def bbox(self) -> tuple:
        """Bounding box for PIL ImageGrab.grab(bbox=...)."""
        return (self.left, self.top, self.right, self.bottom)

    @property
    def center(self) -> tuple:
        return (self.left + self.width // 2, self.top + self.height // 2)

    def label(self) -> str:
        role = "primary" if self.primary else "secondary"
        return f"screen {self.index + 1} ({role}, {self.width}x{self.height} at {self.left},{self.top})"


def _win32_monitors() -> list[Monitor]:
    """Enumerate displays on Windows via Win32 APIs."""
    from ctypes import wintypes

    user32 = ctypes.windll.user32

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint32),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", ctypes.c_uint32),
        ]

    raw: list = []

    def _callback(hmon, hdc, lpparam, data):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcMonitor
            raw.append((r.left, r.top, r.right, r.bottom, bool(info.dwFlags & _MONITORINFOF_PRIMARY)))
        return True

    _cb_t = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
    )
    user32.EnumDisplayMonitors(None, None, _cb_t(_callback), 0)

    # Primary first, then left-to-right, then top-to-bottom for stable indexes.
    raw.sort(key=lambda r: (not r[4], r[0], r[1]))
    return [
        Monitor(index=i, left=left, top=top, right=right, bottom=bottom, primary=prim)
        for i, (left, top, right, bottom, prim) in enumerate(raw)
    ]


def get_monitors() -> list[Monitor]:
    """Return all attached displays. Always returns at least one (the primary)."""
    if hasattr(ctypes, "windll"):
        try:
            mons = _win32_monitors()
            if mons:
                return mons
        except Exception as e:  # pragma: no cover - environment specific
            logger.warning(f"Win32 monitor enumeration failed, falling back: {e}")

    import pyautogui

    w, h = pyautogui.size()
    return [Monitor(index=0, left=0, top=0, right=w, bottom=h, primary=True)]


def get_primary(monitors: list[Monitor]) -> Monitor:
    for m in monitors:
        if m.primary:
            return m
    return monitors[0]


def resolve_monitor(monitors: list[Monitor], index) -> Monitor | None:
    """Resolve a user/model-supplied screen index to a Monitor, or None."""
    try:
        i = int(index)
    except (TypeError, ValueError):
        return None
    if 0 <= i < len(monitors):
        return monitors[i]
    return None


def capture(monitor: Monitor):
    """Capture just the given display as a PIL image (virtual-desktop space)."""
    from PIL import ImageGrab

    try:
        return ImageGrab.grab(bbox=monitor.bbox, all_screens=True)
    except Exception as e:  # pragma: no cover - older Pillow / no all_screens
        logger.warning(f"Per-monitor capture failed ({e}); falling back to primary screenshot")
        import pyautogui

        return pyautogui.screenshot()
