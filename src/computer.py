import pyautogui
from PIL import Image, ImageChops, ImageStat
import io
import base64
import time

class ComputerControl:
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        pyautogui.PAUSE = 0.5  # Add a small delay between actions for stability
        self.last_click_position = None
        self.last_screenshot_image = None
        self.last_screenshot_b64 = None
        
    def handle_action(self, action):
        """Handle a computer control action."""
        # Take screenshot before action
        screenshot = self.take_screenshot()
        
        # Return screenshot data
        return {
            "type": "computer_20241022",
            "display_width_px": 1280,
            "display_height_px": 800,
            "display_number": 1,
            "screenshot": screenshot
        }
        
    def perform_action(self, action):
        action_type = action.get('action') or action.get('type')
        
        # Take a screenshot before the action
        before_screenshot = self.take_screenshot()
        
        try:
            # Parse coordinate if passed as array [x, y]
            coord = action.get('coordinate')
            if isinstance(coord, (list, tuple)) and len(coord) >= 2:
                x, y = coord[0], coord[1]
            else:
                x = action.get('x')
                y = action.get('y')
                
            if x is not None and y is not None:
                # If coordinates are in 1280x800 range, map them to current screen resolution
                if x <= 1280 and y <= 800 and (self.screen_width > 1280 or self.screen_height > 800):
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
                key_text = action.get('key') or action.get('text', '')
                if '+' in str(key_text):
                    keys = [k.strip().lower() for k in str(key_text).split('+')]
                    pyautogui.hotkey(*keys)
                else:
                    pyautogui.press(str(key_text).lower())
                time.sleep(0.2)
                
            elif action_type == 'hotkey':
                keys = action.get('keys', [])
                if isinstance(keys, list):
                    pyautogui.hotkey(*[str(k).lower() for k in keys])
                elif isinstance(keys, str):
                    key_list = [k.strip().lower() for k in keys.split('+')]
                    pyautogui.hotkey(*key_list)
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
            
    def take_screenshot(self, check_diff=False):
        """Take a screenshot, optionally check if the screen changed since the last capture."""
        screenshot = pyautogui.screenshot()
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
        
        if check_diff:
            return screenshot_b64, has_changed, change_percentage
        return screenshot_b64
    
    def map_from_ai_space(self, x, y):
        """Map coordinates from AI space (1280x800) to actual screen space."""
        scale_x = self.screen_width / 1280
        scale_y = self.screen_height / 800
        return int(x * scale_x), int(y * scale_y)
        
    def map_to_ai_space(self, x, y):
        ai_width, ai_height = 1280, 800
        scale_x = ai_width / self.screen_width
        scale_y = ai_height / self.screen_height
        return int(x * scale_x), int(y * scale_y)
        
    def cleanup(self):
        """Clean up any resources or running processes"""
        pass
