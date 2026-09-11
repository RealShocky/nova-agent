"""Tests for src.computer.ComputerControl coordinate mapping.

Covers the regression where the screen is downscaled while preserving aspect
ratio (e.g. 2560x1440 -> 1280x720) but ``map_from_ai_space`` assumed a
hardcoded 1280x800 AI space, skewing every y coordinate (~17px on a 1440-tall
display). The mapping must use the actual size of the image handed to the model.
"""

from src.computer import ComputerControl


def _ctrl(screen_w=2560, screen_h=1440, send_w=1280, send_h=720):
    """Build a ComputerControl without touching the display."""
    cc = ComputerControl.__new__(ComputerControl)
    cc.screen_width = screen_w
    cc.screen_height = screen_h
    cc.last_send_width = send_w
    cc.last_send_height = send_h
    return cc


def test_maps_16_9_downscale_correctly():
    # 2560x1440 downscaled to 1280x720: both axes scale by 2.0.
    cc = _ctrl(2560, 1440, 1280, 720)
    assert cc.map_from_ai_space(588, 83) == (1176, 166)
    assert cc.map_from_ai_space(1280, 720) == (2560, 1440)
    assert cc.map_from_ai_space(0, 0) == (0, 0)


def test_y_scale_uses_real_image_height_not_800():
    # The old bug: 2560x1440 assumed 1280x800 gave y-scale 1.8 (wrong).
    # Correct y-scale for a 1280x720 image is 2.0.
    cc = _ctrl(2560, 1440, 1280, 720)
    mapped = cc.map_from_ai_space(0, 800)
    # y=800 is beyond the 720 image height but the scale is still 1440/720=2.0.
    assert mapped[1] == 1600


def test_falls_back_to_1280x800_before_first_screenshot():
    # When no screenshot has been sent yet, default to the legacy 1280x800 space.
    cc = _ctrl(2560, 1440)
    cc.last_send_width = 0
    cc.last_send_height = 0
    # x: 640 * 2560/1280 = 1280; y: 400 * 1440/800 = 720.
    assert cc.map_from_ai_space(640, 400) == (1280, 720)


def test_no_scaling_when_screen_matches_image():
    # If the screen equals the sent image, mapping is identity (no blow-up).
    cc = _ctrl(1280, 720, 1280, 720)
    assert cc.map_from_ai_space(500, 300) == (500, 300)


def test_various_resolutions():
    # 1920x1080 -> 1280x720 (scale 1.5 both axes)
    cc = _ctrl(1920, 1080, 1280, 720)
    assert cc.map_from_ai_space(640, 360) == (960, 540)

    # 3840x2160 -> 1280x720 (scale 3.0 both axes)
    cc = _ctrl(3840, 2160, 1280, 720)
    assert cc.map_from_ai_space(640, 360) == (1920, 1080)
