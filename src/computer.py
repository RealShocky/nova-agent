import pyautogui
from PIL import Image
import io
import base64
import time

class ComputerControl:
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        pyautogui.PAUSE = 0.5  # Add a small delay between actions for stability
        self.last_click_position = None
        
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
        action_type = action['type']
        
        # Take a screenshot before the action
        before_screenshot = self.take_screenshot()
        
        try:
            if action_type == 'mouse_move':
                x, y = self.map_from_ai_space(action['x'], action['y'])
                pyautogui.moveTo(x, y)
                time.sleep(0.2)  # Wait for move to complete
                
            elif action_type == 'left_click':
                pyautogui.click()
                time.sleep(0.2)  # Wait for click to register
                self.last_click_position = pyautogui.position()
                
            elif action_type == 'right_click':
                pyautogui.rightClick()
                time.sleep(0.2)
                
            elif action_type == 'middle_click':
                pyautogui.middleClick()
                time.sleep(0.2)
                
            elif action_type == 'double_click':
                pyautogui.doubleClick()
                time.sleep(0.2)
                self.last_click_position = pyautogui.position()
                
            elif action_type == 'left_click_drag':
                start_x, start_y = pyautogui.position()
                end_x, end_y = self.map_from_ai_space(action['x'], action['y'])
                pyautogui.dragTo(end_x, end_y, button='left', duration=0.5)
                time.sleep(0.2)
                
            elif action_type == 'type':
                # If we have a last click position, ensure we're still there
                if self.last_click_position:
                    pyautogui.moveTo(self.last_click_position)
                pyautogui.typewrite(action['text'])
                time.sleep(0.2)
                
            elif action_type == 'key':
                pyautogui.press(action['key'])
                time.sleep(0.2)
                
            elif action_type == 'hotkey':
                pyautogui.hotkey(*action['keys'])
                time.sleep(0.2)
                
            # Take a screenshot after the action
            after_screenshot = self.take_screenshot()
            
            return {
                'success': True,
                'before_screenshot': before_screenshot,
                'after_screenshot': after_screenshot
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'before_screenshot': before_screenshot
            }
    
    def take_screenshot(self):
        """Take a screenshot and return as base64 string."""
        screenshot = pyautogui.screenshot()
        buffered = io.BytesIO()
        screenshot.save(buffered, format="PNG")
        screenshot_b64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        return screenshot_b64
    
    def map_from_ai_space(self, x, y):
        """Map coordinates from AI space (1280x800) to actual screen space."""
        scale_x = self.screen_width / 1280
        scale_y = self.screen_height / 800
        return int(x * scale_x), int(y * scale_y)
        
    def map_to_ai_space(self, x, y):
        ai_width, ai_height = 1280, 800
        return (x * ai_width / self.screen_width, y * ai_height / self.screen_height)
        
    def resize_for_ai(self, screenshot):
        return screenshot.resize((1280, 800), Image.LANCZOS)

    def cleanup(self):
        """Clean up any resources or running processes"""
        # Add cleanup code here if needed
        pass
