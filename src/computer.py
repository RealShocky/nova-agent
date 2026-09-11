import pyautogui
from PIL import Image, ImageChops, ImageStat
import io
import base64
import time
import logging

from . import monitors

logger = logging.getLogger(__name__)

class ComputerControl:
    def __init__(self):
        pyautogui.PAUSE = 0.5  # Add a small delay between actions for stability
        self.last_click_position = None
        self.last_screenshot_image = None
        self.last_screenshot_b64 = None
        # Size of the image actually handed to the model. Used as the "AI space"
        # for coordinate mapping so clicks land where the model intends.
        self.last_send_width = 1280
        self.last_send_height = 800
        # Multi-display support: which screen the model is currently looking at.
        # ``screen_width``/``screen_height`` keep the legacy primary-only meaning;
        # ``active_monitor`` is the source of truth for capture + coordinate math.
        self.monitors_list = monitors.get_monitors()
        self.active_monitor = monitors.get_primary(self.monitors_list)
        self.screen_width = self.active_monitor.width
        self.screen_height = self.active_monitor.height

    def _screen_for(self, index):
        """Resolve a 1-based screen index (int or str, or None) to a Monitor.

        Returns the active monitor when index is missing/unparseable so callers
        never crash on a malformed model payload.
        """
        if index is None or index == "":
            return self.active_monitor
        try:
            zero_based = int(index) - 1
        except (TypeError, ValueError):
            return self.active_monitor
        m = monitors.resolve_monitor(self.monitors_list, zero_based)
        return m or self.active_monitor

    def take_screenshot(self, check_diff=False, screen=None):
        """Capture the active display (or a specific one), optionally diff vs last frame.

        ``screen`` is a 1-based display index. Omitted/None captures the active
        display. Switching which display is captured also updates the active
        monitor so subsequent clicks map onto it.
        """
        mon = self._screen_for(screen)
        if mon is not self.active_monitor:
            self.active_monitor = mon
            self.screen_width = mon.width
            self.screen_height = mon.height

        if mon.primary:
            screenshot = pyautogui.screenshot()
        else:
            try:
                screenshot = monitors.capture(mon)
            except Exception as e:
                logger.warning(f"Per-monitor capture failed ({e}); falling back to crop")
                from PIL import ImageGrab
                screenshot = ImageGrab.grab(all_screens=True).crop(mon.bbox)

        has_changed = True
        change_percentage = 100.0

        if self.last_screenshot_image is not None and check_diff:
            try:
                # Fast downsampled difference calculation
                thumb1 = self.last_screenshot_image.resize((320, 200)).convert('RGB')
                thumb2 = screenshot.resize((320, 200)).convert('RGB')
                diff = ImageChops.difference(thumb1, thumb2)
                stat = ImageStat.Stat(diff)
                rms = sum(stat.mean) / len(stat.mean)
                change_percentage = round((rms / 255.0) * 100.0, 2)
                # If difference is negligible (< 0.3%), screen is unchanged
                if change_percentage < 0.3 and self.last_screenshot_b64:
                    return self.last_screenshot_b64, False, change_percentage
            except Exception:
                pass

        # Optimize image size for AI vision and fast transmission
        img_to_send = screenshot
        max_dim = 1280
        if img_to_send.width > max_dim or img_to_send.height > max_dim:
            img_to_send = img_to_send.copy()
            img_to_send.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        buffered = io.BytesIO()
        img_to_send.convert("RGB").save(buffered, format="JPEG", quality=85, optimize=True)
        screenshot_b64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        self.last_screenshot_image = screenshot
        self.last_screenshot_b64 = screenshot_b64
        # Record the image size the model actually sees so coordinates it
        # reports can be scaled back to the real screen accurately.
        self.last_send_width = img_to_send.width
        self.last_send_height = img_to_send.height

        if check_diff:
            return screenshot_b64, has_changed, change_percentage
        return screenshot_b64

    def switch_screen(self, index):
        """Switch the active display the agent operates on. 1-based index.

        Returns a (success, message, monitors_list) tuple. ``screen_width``/
        ``screen_height`` are updated so coordinate mapping targets the new
        display.
        """
        mon = monitors.resolve_monitor(self.monitors_list, (index - 1))
        if mon is None:
            valid = ", ".join(str(i + 1) for i in range(len(self.monitors_list)))
            return False, f"Screen {index} not found. Valid screens: {valid}.", \
                [m.label() for m in self.monitors_list]
        self.active_monitor = mon
        self.screen_width = mon.width
        self.screen_height = mon.height
        return True, f"Now operating on screen {index} ({mon.label()}). " \
            f"Coordinates for clicks on this screen are relative to its top-left. " \
            f"A fresh screenshot of screen {index} will be attached next.", \
            [m.label() for m in self.monitors_list]

    def list_screens(self):
        """List all connected displays with their index, role, size and offset."""
        self.monitors_list = monitors.get_monitors()
        if self.active_monitor not in self.monitors_list:
            self.active_monitor = monitors.get_primary(self.monitors_list)
        out = []
        for m in self.monitors_list:
            out.append({
                "index": m.index + 1,
                "role": "primary" if m.primary else "secondary",
                "width": m.width,
                "height": m.height,
                "offset": [m.left, m.top],
                "active": m is self.active_monitor,
            })
        summary = "Screens: " + "; ".join(
            f"{i+1} ({d['role']}, {d['width']}x{d['height']}, {'active' if d['active'] else 'idle'})"
            for i, d in enumerate(out)
        )
        return out, summary

    def perform_action(self, action):
        action_type = action.get('action') or action.get('type')

        # --- Display-management actions (no physical input) -------------------
        if action_type in ('switch_screen', 'switch_display'):
            raw = action.get('screen') or action.get('index') or 1
            try:
                ok, msg, screens = self.switch_screen(int(raw))
            except (TypeError, ValueError):
                ok, msg, screens = False, f"Invalid screen index: {raw}", \
                    [m.label() for m in self.monitors_list]
            after = self.take_screenshot()
            return {
                'success': ok,
                'message': msg,
                'screens': screens,
                'screenshot': after,
                'after_screenshot': after,
                'screen_changed': True,
                'diff_pct': 100.0,
            }

        if action_type in ('list_screens', 'list_displays'):
            entries, summary = self.list_screens()
            after = self.take_screenshot()
            return {
                'success': True,
                'message': summary,
                'screens': entries,
                'screenshot': after,
                'after_screenshot': after,
                'screen_changed': False,
                'diff_pct': 0.0,
            }

        # Take a screenshot before the action (on the display named by `screen`,
        # which also retargets coordinate mapping to that display).
        screen_index = action.get('screen')
        before_screenshot = self.take_screenshot(screen=screen_index)

        try:
            # Parse coordinate if passed as array [x, y]
            coord = action.get('coordinate')
            if isinstance(coord, (list, tuple)) and len(coord) >= 2:
                x, y = coord[0], coord[1]
            else:
                x = action.get('x')
                y = action.get('y')

            # If coordinates are in the model's image space (the size of the
            # screenshot we sent it), scale them up to the real screen resolution.
            send_w = self.last_send_width or 1280
            send_h = self.last_send_height or 800
            if x is not None and y is not None and x <= send_w and y <= send_h \
                    and (self.screen_width > send_w or self.screen_height > send_h):
                x, y = self.map_from_ai_space(x, y)

            if action_type == 'mouse_move':
                if x is not None and y is not None:
                    pyautogui.moveTo(x, y)
                time.sleep(0.2)

            elif action_type == 'left_click':
                if x is not None and y is not None:
                    pyautogui.click(x, y)
                else:
                    pyautogui.click()
                time.sleep(0.2)
                self.last_click_position = pyautogui.position()

            elif action_type == 'right_click':
                if x is not None and y is not None:
                    pyautogui.rightClick(x, y)
                else:
                    pyautogui.rightClick()
                time.sleep(0.2)

            elif action_type == 'middle_click':
                if x is not None and y is not None:
                    pyautogui.middleClick(x, y)
                else:
                    pyautogui.middleClick()
                time.sleep(0.2)

            elif action_type == 'double_click':
                if x is not None and y is not None:
                    pyautogui.doubleClick(x, y)
                else:
                    pyautogui.doubleClick()
                time.sleep(0.2)
                self.last_click_position = pyautogui.position()

            elif action_type == 'left_click_drag':
                if x is not None and y is not None:
                    pyautogui.dragTo(x, y, button='left', duration=0.5)
                time.sleep(0.2)

            elif action_type in ['scroll', 'mouse_scroll']:
                clicks = action.get('clicks') or action.get('amount') or action.get('text') or -3
                try:
                    clicks = int(clicks)
                except Exception:
                    clicks = -3 if 'down' in str(clicks).lower() else 3
                pyautogui.scroll(clicks)
                time.sleep(0.2)

            elif action_type in ['wait', 'sleep', 'pause']:
                seconds = action.get('seconds') or action.get('duration') or 1
                try:
                    time.sleep(float(seconds))
                except Exception:
                    time.sleep(1)

            elif action_type == 'type':
                text = action.get('text', '')
                if self.last_click_position:
                    pyautogui.moveTo(self.last_click_position)
                pyautogui.typewrite(text)
                time.sleep(0.2)

            elif action_type in ['key', 'press']:
                key_text = str(action.get('key') or action.get('text', '')).strip().lower()
                combo = self._parse_key_combo(key_text)
                if not key_text:
                    logger.warning(f"key action had no usable key: {action}")
                elif combo:
                    pyautogui.hotkey(*combo)
                else:
                    pyautogui.press(key_text)
                time.sleep(0.2)

            elif action_type in ['hotkey', 'key_combo', 'keycombination']:
                # The tool schema exposes keys via `text`/`key` (e.g. "win+r"), not a
                # `keys` field, so prefer those. Fall back to `keys` (list or str) for
                # any payload that does use it.
                raw_keys = action.get('keys')
                if raw_keys is None:
                    raw_keys = action.get('text') or action.get('key') or ''
                key_list = self._parse_key_combo(raw_keys)
                if key_list:
                    pyautogui.hotkey(*key_list)
                else:
                    logger.warning(f"hotkey action had no usable keys: {action}")
                time.sleep(0.2)

            elif action_type == 'screenshot':
                # Just take a fresh screenshot
                pass

            # Check if screen actually changed after the action with diffing
            after_screenshot, screen_changed, diff_pct = self.take_screenshot(check_diff=True)

            return {
                'success': True,
                'before_screenshot': before_screenshot,
                'after_screenshot': after_screenshot,
                'screenshot': after_screenshot,
                'screen_changed': screen_changed,
                'diff_pct': diff_pct
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'before_screenshot': before_screenshot
            }

    @staticmethod
    def _parse_key_combo(value):
        """Parse a key-combination into a list of pyautogui key names.

        Accepts "win+r", ["win", "r"], "ctrl + c", "shift+alt+f5", etc.
        Returns an empty list when value is a single key (no combo) or empty,
        so callers can distinguish combo (hotkey) from single (press).
        """
        if value is None:
            return []
        if isinstance(value, (list, tuple)):
            parts = [str(k).strip().lower() for k in value]
        else:
            parts = [p.strip().lower() for p in str(value).split('+')]
        parts = [p for p in parts if p]
        return parts if len(parts) > 1 else []

    def map_from_ai_space(self, x, y):
        """Map coordinates from the model's image space to global screen space.

        Uses the size of the last image we actually sent to the model rather than
        a hardcoded 1280x800, because the screenshot is downscaled while
        preserving aspect ratio (e.g. 2560x1440 -> 1280x720). Assuming 800 tall
        would skew every y coordinate.

        Coordinates are reported relative to the *active monitor's* top-left, so
        that monitor's virtual-desktop offset (left/top) is added. For the primary
        display the offset is (0, 0), so behaviour is unchanged there.
        """
        send_w = self.last_send_width or 1280
        send_h = self.last_send_height or 800
        scale_x = self.screen_width / send_w
        scale_y = self.screen_height / send_h
        mon = getattr(self, 'active_monitor', None)
        offset_x = mon.left if mon is not None else 0
        offset_y = mon.top if mon is not None else 0
        return int(x * scale_x) + offset_x, int(y * scale_y) + offset_y

    def cleanup(self):
        """Clean up any resources or running processes"""
        pass
