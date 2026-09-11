import anthropic
import os
import json
import logging
from typing import Any

from .base import BaseProvider
from .retry_handler import execute_with_retry
from ..prompt_manager import PromptManager

class AnthropicProvider(BaseProvider):
    """Anthropic Claude provider implementation."""

    name = "Anthropic Claude"

    def __init__(self, api_key: str | None = None, model: str | None = None, base_url: str | None = None):
        """Initialize Anthropic provider.

        Args:
            api_key: Optional API key. If not provided, will try to get from env.
            model: Optional model identifier.
            base_url: Optional custom base URL (endpoint).
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-3-7-sonnet-20250219")
        self.base_url = base_url or os.getenv("ANTHROPIC_BASE_URL") or None

        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        try:
            client_kwargs = {"api_key": self.api_key}
            if self.base_url:
                client_kwargs["base_url"] = self.base_url
            self.client = anthropic.Anthropic(**client_kwargs)
            self.prompt_manager = PromptManager()
        except Exception as e:
            raise ValueError(f"Failed to initialize Anthropic client: {e}") from None

    def get_next_action(self, run_history: list[dict[str, Any]]) -> dict[str, Any]:
        """Get next action using Claude."""
        try:
            # Convert messages to the format Claude expects
            messages = []
            for msg in run_history:
                if isinstance(msg, dict):
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if isinstance(content, dict):
                        screenshot_b64 = content.get("screenshot") or content.get("after_screenshot") or content.get("before_screenshot")
                        text_desc = content.get("text") or content.get("message") or ""
                        if screenshot_b64:
                            parts = []
                            if text_desc:
                                parts.append({"type": "text", "text": str(text_desc)})
                            parts.append({
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": screenshot_b64
                                }
                            })
                            messages.append({"role": role, "content": parts})
                        else:
                            messages.append({
                                "role": role,
                                "content": json.dumps(content)
                            })
                    else:
                        # Handle regular text messages
                        messages.append({
                            "role": role,
                            "content": str(content)
                        })
                else:
                    raise ValueError(f"Unexpected message type: {type(msg)}")

            response = execute_with_retry(
                self.client.messages.create,
                model=self.model,
                max_tokens=2048,
                tools=[
                    {
                        "type": "function",
                        "function": {
                            "name": "computer",
                            "description": "Control computer actions",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                        "action": {
                                            "type": "string",
                                            "enum": ["mouse_move", "left_click", "right_click", "middle_click",
                                                   "double_click", "left_click_drag", "scroll", "wait", "screenshot",
                                                   "cursor_position", "type", "key", "hotkey",
                                                   "switch_screen", "list_screens"]
                                        },
                                        "coordinate": {
                                            "type": "array",
                                            "items": {"type": "number"},
                                            "minItems": 2,
                                            "maxItems": 2
                                        },
                                        "text": {"type": "string"},
                                        "screen": {
                                            "type": "integer",
                                            "description": "Display index (1 = primary, 2 = next, ...) to operate on. Omit to use the active display. Call 'list_screens' first if unsure how many displays are connected."
                                        }
                                },
                                "required": ["action"]
                            }
                        }
                    },
                    {
                        "type": "function",
                        "function": {
                            "name": "clipboard",
                            "description": "Read from or write to the OS clipboard using pyperclip.",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "action": {
                                        "type": "string",
                                        "enum": ["clipboard_read", "clipboard_write"],
                                        "description": "Action to perform on clipboard"
                                    },
                                    "text": {
                                        "type": "string",
                                        "description": "Text to copy to clipboard"
                                    }
                                },
                                "required": ["action"]
                            }
                        }
                    },
                    {
                        "type": "function",
                        "function": {
                            "name": "finish_run",
                            "description": "Call this function when you have completed the user's task.",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "message": {"type": "string"},
                                    "success": {"type": "boolean"}
                                }
                            }
                        }
                    }
                ],
                messages=messages,
                system=self.prompt_manager.get_current_prompt(),
                max_retries=5,
                initial_delay=1.5,
                max_delay=60.0
            )

            # Extract and return the response
            if not response.content:
                return {"role": "assistant", "content": "No response from Claude"}

            # Get text content if present
            text_content = response.content[0].text if response.content else ""

            # Handle tool calls
            if hasattr(response, 'tool_calls') and response.tool_calls:
                tool_call = response.tool_calls[0]
                if tool_call.function.name == "finish_run":
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "finish_run",
                            "message": tool_call.function.parameters.get("message") or text_content
                        }
                    }
                elif tool_call.function.name == "clipboard":
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "tool_calls",
                            "tool_calls": [{
                                "type": "clipboard",
                                "parameters": tool_call.function.parameters
                            }]
                        }
                    }
                elif tool_call.function.name == "computer":
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "tool_calls",
                            "tool_calls": [{
                                "type": "computer",
                                "parameters": tool_call.function.parameters
                            }]
                        }
                    }

            # If no tool call, treat as regular message
            return {
                "role": "assistant",
                "content": text_content or "No valid response from Claude"
            }

        except Exception as e:
            logging.error(f"Error from Claude: {str(e)}")
            return {
                "role": "assistant",
                "content": f"Error getting response from Claude: {str(e)}"
            }

    @property
    def available_models(self) -> list[str]:
        """Get list of available models."""
        return [
            "claude-sonnet-5",
            "claude-opus-5",
            "claude-fable-5",
            "claude-haiku-4-5-20251001",
            "claude-3-7-sonnet-20250219",
            "claude-3-5-sonnet-20241022"
        ]
