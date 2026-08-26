import logging
import os
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from .computer import ComputerControl
from .providers import ProviderManager

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StoreV2:
    """Enhanced store with multi-provider support.
    This preserves all functionality of the original Store while adding provider flexibility."""
    
    def __init__(self):
        """Initialize store with provider support."""
        self.instructions = ""
        self.fully_auto = True
        self.running = False
        self.error = None
        self.run_history: List[Dict[str, Any]] = []
        self.last_tool_use_id = None
        
        # Initialize provider manager
        self.provider_manager = ProviderManager()
        
        # Load environment variables
        load_dotenv()
        
        # Get default provider from environment or fallback to anthropic
        self.current_provider_name = os.getenv("DEFAULT_PROVIDER", "anthropic")
        model = os.getenv(f"{self.current_provider_name.upper()}_MODEL")
        base_url = os.getenv(f"{self.current_provider_name.upper()}_BASE_URL")
        
        try:
            # Initialize default provider
            self.current_provider = self.provider_manager.get_provider(
                self.current_provider_name,
                model=model,
                base_url=base_url
            )
            logger.info(f"Initialized {self.current_provider.name} provider (model: {getattr(self.current_provider, 'model', 'default')})")
        except ValueError as e:
            self.error = str(e)
            logger.error(f"Provider initialization error: {self.error}")
            
        self.computer_control = ComputerControl()
        
    def set_instructions(self, instructions: str):
        """Set instructions for the agent."""
        self.instructions = instructions
        logger.info(f"Instructions set: {instructions}")
        
    def run_agent(self, update_callback):
        """Run the agent with the current provider."""
        if self.error:
            update_callback(f"Error: {self.error}")
            logger.error(f"Agent run failed due to initialization error: {self.error}")
            return

        self.running = True
        self.error = None
        
        # Take initial screenshot so vision model sees the current screen immediately
        try:
            initial_screenshot = self.computer_control.take_screenshot()
            self.run_history = [{
                "role": "user",
                "content": {
                    "text": self.instructions,
                    "screenshot": initial_screenshot
                }
            }]
        except Exception:
            self.run_history = [{"role": "user", "content": self.instructions}]
            
        logger.info(f"Starting agent run with {self.current_provider.name}")
        turns = 0
        max_turns = 25
        
        while self.running and turns < max_turns:
            turns += 1
            try:
                message = self.current_provider.get_next_action(self.run_history)
                self.run_history.append(message)
                logger.debug(f"Received message from {self.current_provider.name}: {message}")
                
                # Display assistant's message in the chat
                self.display_assistant_message(message, update_callback)
                
                action = self.extract_action(message)
                logger.info(f"Extracted action: {action}")
                
                if action['type'] == 'error':
                    self.error = action['message']
                    update_callback(f"Error: {self.error}")
                    self.running = False
                    continue
                    
                if action['type'] == 'finish_run':
                    logger.info("Agent finished run")
                    self.running = False
                    continue
                    
                if action['type'] == 'message':
                    # For text responses, complete turn and wait for next user prompt
                    self.running = False
                    continue
                    
                if action['type'] == 'clipboard':
                    params = action.get('parameters', {})
                    action_sub = params.get('action', 'clipboard_read')
                    try:
                        import pyperclip
                        if action_sub == 'clipboard_read':
                            clip_text = pyperclip.paste()
                            feedback_msg = f"Clipboard read successfully: '{clip_text}'"
                        elif action_sub == 'clipboard_write':
                            text_to_copy = params.get('text', '')
                            pyperclip.copy(text_to_copy)
                            feedback_msg = f"Text copied to clipboard: '{text_to_copy}'"
                        else:
                            feedback_msg = f"Unknown clipboard action: {action_sub}"
                    except Exception as ce:
                        feedback_msg = f"Clipboard error: {str(ce)}"
                        
                    screenshot_b64 = self.computer_control.take_screenshot()
                    self.run_history.append({
                        "role": "user",
                        "content": {
                            "text": feedback_msg,
                            "screenshot": screenshot_b64
                        }
                    })
                    
                if action['type'] == 'computer':
                    params = action.get('parameters', {})
                    action_sub = params.get('action')
                    
                    if action_sub == 'screenshot':
                        # Take fresh screenshot
                        screenshot_b64 = self.computer_control.take_screenshot()
                        self.run_history.append({
                            "role": "user",
                            "content": {
                                "text": "Screenshot captured from display.",
                                "screenshot": screenshot_b64
                            }
                        })
                    else:
                        # Perform physical computer action
                        result = self.computer_control.perform_action(params)
                        screenshot_b64 = result.get('after_screenshot') or result.get('screenshot')
                        screen_changed = result.get('screen_changed', True)
                        diff_pct = result.get('diff_pct', 100.0)
                        
                        if result.get('success', False):
                            if screen_changed:
                                feedback_msg = f"Action '{action_sub or 'performed'}' executed successfully (Screen changed: {diff_pct}%). Proceed with the next step or press enter/submit if typing."
                            else:
                                feedback_msg = f"Action '{action_sub or 'performed'}' executed (Screen state: unchanged). Check if additional key presses (like 'enter') or clicks are needed."
                        else:
                            feedback_msg = f"Action '{action_sub}' encountered an issue: {result.get('error', 'unknown error')}. Current screen provided below to retry or proceed."
                            
                        self.run_history.append({
                            "role": "user",
                            "content": {
                                "text": feedback_msg,
                                "screenshot": screenshot_b64
                            }
                        })
                    
            except Exception as e:
                self.error = str(e)
                update_callback(f"Error: {self.error}")
                logger.error(f"Error during agent run: {self.error}")
                self.running = False
                
    def extract_action(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract action from provider message."""
        try:
            content = message.get('content', '')
            
            # Handle string content (regular message)
            if isinstance(content, str):
                return {
                    'type': 'message',
                    'message': content
                }
                
            # Handle dictionary content (tool calls)
            if isinstance(content, dict):
                content_type = content.get('type')
                
                if content_type == 'tool_calls':
                    tool_calls = content.get('tool_calls', [])
                    if tool_calls:
                        tool_call = tool_calls[0]
                        return {
                            'type': tool_call.get('type', 'computer').replace('_20241022', ''),
                            'parameters': tool_call.get('parameters', {})
                        }
                        
                if content_type == 'finish_run':
                    return {
                        'type': 'finish_run',
                        'message': content.get('message', '')
                    }
                    
            return {
                'type': 'error',
                'message': 'Invalid message format'
            }
            
        except Exception as e:
            logger.error(f"Error extracting action: {str(e)}")
            return {
                'type': 'error',
                'message': f'Failed to extract action: {str(e)}'
            }
            
    def display_assistant_message(self, message: Dict[str, Any], update_callback):
        """Display assistant message in chat."""
        content = message.get('content', '')
        
        if isinstance(content, str) and content.strip():
            # Only show non-empty text messages
            update_callback(f"Assistant: {content.strip()}")
        elif isinstance(content, dict):
            if content.get('type') == 'tool_calls':
                tool_calls = content.get('tool_calls', [])
                if tool_calls:
                    tool_call = tool_calls[0]
                    update_callback(f"Using {tool_call.get('type', 'tool')}...")
            elif content.get('type') == 'finish_run':
                msg = content.get('message', '')
                if msg and msg.strip():
                    update_callback(f"Assistant: {msg.strip()}")
                else:
                    update_callback("✨ Agent run completed")
                
    def stop_run(self):
        """Stop the current agent run."""
        logger.info("Stopping agent run")
        self.running = False
        
    def cleanup(self):
        """Clean up resources."""
        self.computer_control.cleanup()
        
    def switch_provider(self, provider_name: str, model: Optional[str] = None, base_url: Optional[str] = None) -> bool:
        """Switch to a different provider at runtime.
        
        Args:
            provider_name: Name of the provider to switch to
            model: Optional model identifier
            base_url: Optional custom base URL
            
        Returns:
            bool: True if switch was successful, False otherwise
        """
        try:
            # Try to initialize the new provider
            new_provider = self.provider_manager.get_provider(provider_name, model=model, base_url=base_url)
            
            # If successful, update the current provider
            self.current_provider = new_provider
            self.current_provider_name = provider_name
            self.error = None
            
            # Update environment file
            if os.path.exists('.env'):
                with open('.env', 'r') as f:
                    lines = f.readlines()
            else:
                lines = []
            
            # Update or add DEFAULT_PROVIDER line
            provider_line = f'DEFAULT_PROVIDER=\'{provider_name}\'\n'
            provider_found = False
            
            for i, line in enumerate(lines):
                if line.startswith('DEFAULT_PROVIDER='):
                    lines[i] = provider_line
                    provider_found = True
                    break
            
            if not provider_found:
                lines.append(provider_line)
            
            with open('.env', 'w') as f:
                f.writelines(lines)
            
            logger.info(f"Switched to {provider_name} provider (model: {getattr(new_provider, 'model', 'default')})")
            return True
            
        except Exception as e:
            self.error = str(e)
            logger.error(f"Failed to switch provider: {self.error}")
            return False
