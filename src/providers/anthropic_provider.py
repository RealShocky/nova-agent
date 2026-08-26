import anthropic
import os
import json
import logging
from typing import List, Dict, Any, Optional

from .base import BaseProvider
from ..prompt_manager import PromptManager

class AnthropicProvider(BaseProvider):
    """Anthropic Claude provider implementation."""
    
    name = "Anthropic Claude"
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Anthropic provider.
        
        Args:
            api_key: Optional API key. If not provided, will try to get from env.
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        
        try:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.prompt_manager = PromptManager()
        except Exception as e:
            raise ValueError(f"Failed to initialize Anthropic client: {str(e)}")
    
    def get_next_action(self, run_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get next action using Claude."""
        try:
            # Convert messages to the format Claude expects
            messages = []
            for msg in run_history:
                if isinstance(msg, dict):
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if isinstance(content, dict):
                        # Handle tool call responses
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
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                tools=[{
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
                                           "double_click", "screenshot", "cursor_position", "type", "key"]
                                },
                                "coordinate": {
                                    "type": "array",
                                    "items": {"type": "number"},
                                    "minItems": 2,
                                    "maxItems": 2
                                },
                                "text": {"type": "string"}
                            },
                            "required": ["action"]
                        }
                    }
                }],
                messages=messages,
                system=self.prompt_manager.get_current_prompt()
            )
            
            # Extract and return the response
            if not response.content:
                return {"role": "assistant", "content": "No response from Claude"}
                
            # Get text content if present
            text_content = response.content[0].text if response.content else ""
            
            # Handle tool calls
            if response.tool_calls:
                tool_call = response.tool_calls[0]
                if tool_call.function.name == "computer":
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
    def available_models(self) -> List[str]:
        """Get list of available models."""
        return ["claude-3-5-sonnet-20241022"]  # Use exact model name
