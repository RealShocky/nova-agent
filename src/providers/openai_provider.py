from openai import OpenAI
import os
from typing import List, Dict, Any, Optional
import json
import logging

from .base import BaseProvider
from ..prompt_manager import PromptManager

class OpenAIProvider(BaseProvider):
    """OpenAI provider implementation."""
    
    name = "OpenAI GPT"
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize OpenAI provider.
        
        Args:
            api_key: Optional API key. If not provided, will try to get from env.
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        try:
            self.client = OpenAI(api_key=self.api_key)
            self.prompt_manager = PromptManager()
        except Exception as e:
            raise ValueError(f"Failed to initialize OpenAI client: {str(e)}")
    
    def get_next_action(self, run_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get next action using OpenAI."""
        try:
            # Convert messages to OpenAI format
            messages = []
            
            # Only keep last 10 messages to prevent token overflow
            recent_history = run_history[-10:] if len(run_history) > 10 else run_history
            
            for msg in recent_history:
                if isinstance(msg, dict):
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    
                    # Handle tool responses
                    if isinstance(content, dict) and "type" in content:
                        # For screenshots, just indicate success/failure
                        if "screenshot" in content:
                            content = "Screenshot taken successfully"
                        else:
                            # Convert other tool responses to text, but keep it brief
                            content = f"Action completed: {content.get('type', 'unknown')}"
                    
                    messages.append({"role": role, "content": content})
            
            # Add system message
            messages.insert(0, {
                "role": "system",
                "content": self.prompt_manager.get_current_prompt("GPT")
            })
            
            # Define available tools
            tools = [{
                "type": "function",
                "function": {
                    "name": "computer_20241022",
                    "description": "Control computer actions",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "display_width_px": {"type": "integer", "default": 1280},
                            "display_height_px": {"type": "integer", "default": 800},
                            "display_number": {"type": "integer", "default": 1}
                        }
                    }
                }
            }]
            
            response = self.client.chat.completions.create(
                model="gpt-4-1106-preview",
                messages=messages,
                tools=tools,
                tool_choice={"type": "function", "function": {"name": "computer_20241022"}}
            )
            
            # Extract the response
            if not response.choices:
                return {"role": "assistant", "content": "No response from GPT"}
            
            choice = response.choices[0]
            
            # Handle tool calls
            if choice.message.tool_calls:
                tool_call = choice.message.tool_calls[0]
                if tool_call.function.name == "computer_20241022":
                    return {
                        "role": "assistant",
                        "content": {
                            "type": "tool_calls",
                            "tool_calls": [{
                                "type": "computer_20241022",
                                "parameters": json.loads(tool_call.function.arguments)
                            }]
                        }
                    }
            
            # Return regular message
            return {
                "role": "assistant",
                "content": choice.message.content
            }
            
        except Exception as e:
            logging.error(f"Error from OpenAI: {str(e)}")
            return {
                "role": "assistant", 
                "content": f"Error getting response from OpenAI: {str(e)}"
            }
    
    @property
    def available_models(self) -> List[str]:
        """Get list of available models."""
        return ["gpt-4-1106-preview"]
