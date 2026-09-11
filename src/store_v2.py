import logging
import os
from typing import Any
from dotenv import load_dotenv

from .computer import ComputerControl
from .providers import ProviderManager, set_global_retry_callback
from .session_manager import SessionManager

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StoreV2:
    """Enhanced store with multi-provider and session memory support."""

    def __init__(self):
        """Initialize store with provider support and session manager."""
        self.instructions = ""
        self.fully_auto = True
        self.running = False
        self.error = None
        self.last_tool_use_id = None

        # Initialize session manager
        self.session_manager = SessionManager()
        self.current_session = self.session_manager.load_session(self.session_manager.active_session_id)
        if not self.current_session:
            self.current_session = self.session_manager.create_session("New Chat")
        self.run_history: list[dict[str, Any]] = self.current_session.get("run_history", [])

        # Initialize provider manager
        self.provider_manager = ProviderManager()

        # Load environment variables
        load_dotenv()

        # Get default provider from environment or fallback to anthropic
        load_dotenv(override=True)
        self.current_provider_name = os.getenv("DEFAULT_PROVIDER", "anthropic")
        api_key = os.getenv(f"{self.current_provider_name.upper()}_API_KEY")
        model = os.getenv(f"{self.current_provider_name.upper()}_MODEL")
        base_url = os.getenv(f"{self.current_provider_name.upper()}_BASE_URL")

        try:
            # Initialize default provider
            self.current_provider = self.provider_manager.get_provider(
                self.current_provider_name,
                api_key=api_key,
                model=model,
                base_url=base_url
            )
            logger.info(f"Initialized {self.current_provider.name} provider (model: {getattr(self.current_provider, 'model', 'default')})")
        except ValueError as e:
            self.error = str(e)
            logger.error(f"Provider initialization error: {self.error}")

        self.computer_control = ComputerControl()

    def new_session(self, title: str = "New Chat") -> dict[str, Any]:
        """Create and switch to a fresh chat session."""
        self.current_session = self.session_manager.create_session(title)
        self.run_history = []
        self.instructions = ""
        return self.current_session

    def switch_session(self, session_id: str) -> dict[str, Any] | None:
        """Switch to an existing chat session."""
        session = self.session_manager.load_session(session_id)
        if session:
            self.session_manager.set_active_session(session_id)
            self.current_session = session
            self.run_history = session.get("run_history", [])
            self.instructions = ""
            return session
        return None

    def set_instructions(self, instructions: str, attached_image: str | None = None):
        """Set instructions and optional attached image for the agent."""
        self.instructions = instructions
        self.attached_image = attached_image
        logger.info(f"Instructions set: {instructions} (Image attached: {bool(attached_image)})")

    def run_agent(self, update_callback):
        """Run the agent with the current provider, updating session memory."""
        if self.error:
            update_callback(f"Error: {self.error}")
            logger.error(f"Agent run failed due to initialization error: {self.error}")
            return

        self.running = True
        self.error = None

        # Update session title if default
        if self.current_session.get("title") == "New Chat" and self.instructions:
            clean_title = self.instructions.strip()[:35] + ("..." if len(self.instructions.strip()) > 35 else "")
            self.current_session["title"] = clean_title

        # Log user message to session
        if "messages" not in self.current_session:
            self.current_session["messages"] = []

        user_log_entry = {
            "sender": "User",
            "text": self.instructions
        }
        if getattr(self, 'attached_image', None):
            user_log_entry["attached_image"] = self.attached_image
        self.current_session["messages"].append(user_log_entry)

        # Take initial screenshot so vision model sees the current screen immediately
        try:
            initial_screenshot = self.computer_control.take_screenshot()
            user_turn_content = {
                "text": self.instructions,
                "screenshot": initial_screenshot
            }
            if getattr(self, 'attached_image', None):
                user_turn_content["attached_image"] = self.attached_image

            user_turn = {
                "role": "user",
                "content": user_turn_content
            }
        except Exception:
            user_turn = {"role": "user", "content": self.instructions}

        self.run_history.append(user_turn)

        logger.info(f"Starting agent run with {self.current_provider.name}")
        set_global_retry_callback(update_callback)
        turns = 0
        max_turns = 25
        consecutive_text_turns = 0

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
                    consecutive_text_turns += 1
                    # If model responded with text only twice in a row, consider turn complete
                    if consecutive_text_turns >= 2:
                        self.running = False
                        continue

                    # Otherwise, prompt the model to proceed with computer actions or finish
                    screenshot_b64 = self.computer_control.take_screenshot()
                    self.run_history.append({
                        "role": "user",
                        "content": {
                            "text": "Proceed immediately to execute the next action using the computer tool or call finish_run if completed.",
                            "screenshot": screenshot_b64
                        }
                    })
                    continue

                # Reset consecutive text counter when a tool call occurs
                consecutive_text_turns = 0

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

                    if action_sub in ('switch_screen', 'switch_display', 'list_screens', 'list_displays'):
                        result = self.computer_control.perform_action(params)
                        msg = result.get('message', '')
                        active = getattr(self.computer_control, 'active_monitor', None)
                        active_idx = (active.index + 1) if active is not None else 1
                        screenshot_b64 = result.get('after_screenshot') or result.get('screenshot')
                        prefix = f"Active display: screen {active_idx}. " if msg else ""
                        self.run_history.append({
                            "role": "user",
                            "content": {
                                "text": prefix + msg,
                                "screenshot": screenshot_b64
                            }
                        })
                        continue

                    if action_sub == 'screenshot':
                        # Take fresh screenshot (optionally of a specific display)
                        screenshot_b64 = self.computer_control.take_screenshot(screen=params.get('screen'))
                        active = getattr(self.computer_control, 'active_monitor', None)
                        active_idx = (active.index + 1) if active is not None else 1
                        self.run_history.append({
                            "role": "user",
                            "content": {
                                "text": f"Screenshot captured from screen {active_idx}.",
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

        # Auto-save session state to disk
        try:
            self.current_session["run_history"] = self.run_history
            self.session_manager.save_session(self.current_session["id"], self.current_session)
        except Exception as se:
            logger.warning(f"Error auto-saving session: {se}")

    def extract_action(self, message: dict[str, Any]) -> dict[str, Any]:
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

    def display_assistant_message(self, message: dict[str, Any], update_callback):
        """Display assistant message in chat and save to session."""
        content = message.get('content', '')

        if isinstance(content, str) and content.strip():
            # Only show non-empty text messages
            self.current_session.setdefault("messages", []).append({
                "sender": "Assistant",
                "text": content.strip()
            })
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
                    self.current_session.setdefault("messages", []).append({
                        "sender": "Assistant",
                        "text": msg.strip()
                    })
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

    def switch_provider(self, provider_name: str, api_key: str | None = None, model: str | None = None, base_url: str | None = None) -> bool:
        """Switch to a different provider at runtime.

        Args:
            provider_name: Name of the provider to switch to
            api_key: Optional API key
            model: Optional model identifier
            base_url: Optional custom base URL

        Returns:
            bool: True if switch was successful, False otherwise
        """
        try:
            if not api_key:
                load_dotenv(override=True)
                api_key = os.getenv(f"{provider_name.upper()}_API_KEY")

            # Try to initialize the new provider
            new_provider = self.provider_manager.get_provider(provider_name, api_key=api_key, model=model, base_url=base_url)

            # If successful, update the current provider
            self.current_provider = new_provider
            self.current_provider_name = provider_name
            self.error = None

            # Update environment file
            if os.path.exists('.env'):
                with open('.env') as f:
                    lines = f.readlines()
            else:
                lines = []

            # Update or add DEFAULT_PROVIDER line (unquoted, consistent with set_key)
            provider_line = f"DEFAULT_PROVIDER={provider_name}\n"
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
