from openai import OpenAI
import os
from typing import Any
import json
import logging
from dotenv import load_dotenv

from .base import BaseProvider
from .retry_handler import execute_with_retry
from ..prompt_manager import PromptManager

class OpenAIProvider(BaseProvider):
    """OpenAI and OpenAI-compatible provider implementation."""

    name = "OpenAI GPT"

    def __init__(self, api_key: str | None = None, model: str | None = None, base_url: str | None = None):
        """Initialize OpenAI provider.

        Args:
            api_key: Optional API key. If not provided, will try to get from env.
            model: Optional model name.
            base_url: Optional custom base URL (e.g. for local LLMs, Ollama, OpenRouter, etc.).
        """
        load_dotenv(override=True)
        self.base_url = base_url or os.getenv("CUSTOM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or None
        if self.base_url:
            self.base_url = self.base_url.strip().rstrip("/")
            if self.base_url.endswith("/chat/completions"):
                self.base_url = self.base_url[:-len("/chat/completions")]
            elif self.base_url.endswith("/completions"):
                self.base_url = self.base_url[:-len("/completions")]
            self.base_url = self.base_url.rstrip("/")

        self.api_key = api_key
        if not self.api_key:
            if self.base_url and ("openrouter.ai" in self.base_url or os.getenv("CUSTOM_BASE_URL")):
                self.api_key = os.getenv("CUSTOM_API_KEY") or os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
            else:
                self.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("CUSTOM_API_KEY")

        self.model = model or os.getenv("CUSTOM_MODEL") or os.getenv("OPENAI_MODEL", "gpt-4o")

        # If custom base_url is set (e.g. Ollama, LMStudio), API key is optional; fallback to placeholder if empty
        if not self.api_key:
            if self.base_url and "openrouter.ai" not in self.base_url:
                self.api_key = "custom-key"
            else:
                raise ValueError("API key not found in environment variables")

        try:
            default_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": "https://github.com/grunty/computer-agent",
                "X-Title": "Grunty Desktop Assistant"
            }
            client_kwargs = {
                "api_key": self.api_key,
                "timeout": 120.0,
                "default_headers": default_headers
            }
            if self.base_url:
                client_kwargs["base_url"] = self.base_url
            self.client = OpenAI(**client_kwargs)
            self.prompt_manager = PromptManager()
        except Exception as e:
            raise ValueError(f"Failed to initialize OpenAI client: {e}") from None

    def get_next_action(self, run_history: list[dict[str, Any]]) -> dict[str, Any]:
        """Get next action using OpenAI or OpenAI-compatible endpoint."""
        try:
            # Convert messages to OpenAI format
            messages = []

            # Only keep last 10 messages to prevent token overflow
            recent_history = run_history[-10:] if len(run_history) > 10 else run_history

            for msg in recent_history:
                if isinstance(msg, dict):
                    role = msg.get("role", "user")
                    content = msg.get("content", "")

                    # Handle multimodal vision content (prompt with screenshot, attached images, or tool results)
                    if isinstance(content, dict):
                        screenshot_b64 = content.get("screenshot") or content.get("after_screenshot") or content.get("before_screenshot")
                        attached_b64 = content.get("attached_image")
                        text_desc = content.get("text") or content.get("message") or ""

                        if screenshot_b64 or attached_b64:
                            parts = []
                            if text_desc:
                                parts.append({"type": "text", "text": str(text_desc)})
                            if attached_b64:
                                att_mime = "image/jpeg" if str(attached_b64).startswith("/9j/") else "image/png"
                                parts.append({
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{att_mime};base64,{attached_b64}"
                                    }
                                })
                            if screenshot_b64:
                                scr_mime = "image/jpeg" if str(screenshot_b64).startswith("/9j/") else "image/png"
                                parts.append({
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{scr_mime};base64,{screenshot_b64}"
                                    }
                                })
                            messages.append({"role": role, "content": parts})
                            continue
                        else:
                            content = f"Action result: {json.dumps(content)}"

                    messages.append({"role": role, "content": str(content)})

            # Add system message
            messages.insert(0, {
                "role": "system",
                "content": self.prompt_manager.get_current_prompt("GPT")
            })

            # Define available tools
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "computer",
                        "description": "Control computer actions like mouse movements, clicks, typing, shortcuts, and screenshots.",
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
                                    "description": "Display index (1 = primary, 2 = next, ...) to operate on. For 'screenshot'/'switch_screen'/'list_screens' and coordinate actions, selects which monitor. Omit to use the currently active display. Call 'list_screens' first if unsure how many displays are connected."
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
                                    "description": "Action to perform on clipboard: 'clipboard_read' to get current clipboard text, 'clipboard_write' to copy text to clipboard."
                                },
                                "text": {
                                    "type": "string",
                                    "description": "The text to copy to the clipboard (required when action is 'clipboard_write')."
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
                        "description": "Call this function when you have completed the user's task or to provide your final answer/description to the user.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "message": {
                                    "type": "string",
                                    "description": "Your detailed answer or description of what you see on the screen or what you completed."
                                },
                                "success": {"type": "boolean"}
                            }
                        }
                    }
                }
            ]

            logging.info(f"Sending request to {self.model} ({len(messages)} messages, tools enabled)...")
            response = execute_with_retry(
                self.client.chat.completions.create,
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                timeout=120.0,
                max_retries=5,
                initial_delay=1.5,
                max_delay=60.0
            )

            # Extract the response
            if not response.choices:
                return {"role": "assistant", "content": "No response from model"}

            choice = response.choices[0]

            # Handle native tool calls
            if choice.message.tool_calls:
                tool_call = choice.message.tool_calls[0]
                func_name = tool_call.function.name
                try:
                    args = json.loads(tool_call.function.arguments) if isinstance(tool_call.function.arguments, str) else tool_call.function.arguments
                except Exception:
                    args = {}

                if func_name == "finish_run":
                    message_text = args.get("message") or choice.message.content or ""
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "finish_run",
                            "message": message_text
                        }
                    }
                elif func_name == "clipboard":
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "tool_calls",
                            "tool_calls": [{
                                "type": "clipboard",
                                "parameters": args
                            }]
                        }
                    }
                else:
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "tool_calls",
                            "tool_calls": [{
                                "type": "computer",
                                "parameters": args
                            }]
                        }
                    }

            # Fallback: check if tool call is embedded in message text
            if choice.message.content:
                text_content = choice.message.content.strip()
                parsed_tool = self._parse_embedded_tool_call(text_content)
                if parsed_tool:
                    return parsed_tool

            # Return regular message
            return {
                "role": "assistant",
                "content": choice.message.content or "Task in progress..."
            }

        except Exception as e:
            logging.error(f"Error from provider ({self.model}): {str(e)}")
            return {
                "role": "assistant",
                "content": f"Error getting response from {self.model}: {str(e)}"
            }

    def _parse_embedded_tool_call(self, text: str) -> dict[str, Any] | None:
        """Fallback parser to detect tool calls formatted as JSON in plain text."""
        import re
        try:
            json_matches = re.findall(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
            if not json_matches:
                json_matches = re.findall(r'(\{\s*"action"\s*:\s*".*?"\s*.*?\})', text, re.DOTALL)

            for match in json_matches:
                data = json.loads(match)
                if isinstance(data, dict):
                    action_name = data.get("action")
                    if action_name == "finish_run":
                        return {
                            "role": "assistant",
                            "content": {
                                "type": "finish_run",
                                "message": data.get("message", "")
                            }
                        }
                    elif action_name in ["clipboard_read", "clipboard_write"]:
                        return {
                            "role": "assistant",
                            "content": {
                                "type": "tool_calls",
                                "tool_calls": [{"type": "clipboard", "parameters": data}]
                            }
                        }
                    elif action_name:
                        return {
                            "role": "assistant",
                            "content": {
                                "type": "tool_calls",
                                "tool_calls": [{"type": "computer", "parameters": data}]
                            }
                        }
        except Exception:
            pass
        return None

    @property
    def available_models(self) -> list[str]:
        """Get list of available models."""
        return [
            "gpt-5.6-sol",
            "gpt-5.6-terra",
            "gpt-5.6-luna",
            "o4-mini",
            "o3",
            "o3-pro",
            "o3-mini",
            "gpt-5",
            "gpt-4o",
            "gpt-4o-mini"
        ]
