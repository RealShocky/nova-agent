import anthropic
import os
from dotenv import load_dotenv
import logging
from .prompt_manager import PromptManager

class Message:
    """Compatibility class to maintain existing message structure"""
    def __init__(self, role, content):
        self.role = role
        self.content = content

    def __str__(self):
        return f"Message(role={self.role}, content={self.content})"

    def __repr__(self):
        return self.__str__()

    def __eq__(self, other):
        if not isinstance(other, Message):
            return False
        return self.role == other.role and self.content == other.content

class AnthropicClient:
    def __init__(self):
        load_dotenv()  # Load environment variables from .env file
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        
        try:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.prompt_manager = PromptManager()
        except Exception as e:
            raise ValueError(f"Failed to initialize Anthropic client: {str(e)}")
        
    def get_next_action(self, run_history):
        try:
            # Convert messages to Anthropic format
            messages = []
            for msg in run_history:
                if isinstance(msg, dict):
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    
                    # If it's a tool result, format it nicely
                    if isinstance(content, list) and content and isinstance(content[0], dict):
                        tool_result = content[0]
                        if tool_result.get("type") == "tool_result":
                            # Just include the text description, skip the image
                            tool_content = tool_result.get("content", [])
                            text_items = [item["text"] for item in tool_content if item.get("type") == "text"]
                            content = " ".join(text_items)
                    
                    messages.append({"role": role, "content": content})
                else:
                    # Handle message objects
                    messages.append({
                        "role": msg.role if hasattr(msg, 'role') else "user",
                        "content": msg.content if hasattr(msg, 'content') else str(msg)
                    })
            
            # Create message with tools
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                system=self.prompt_manager.get_current_prompt(),
                messages=messages,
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
                }]
            )

            # Convert response to compatible format
            if not response.content:
                return Message("assistant", [{"type": "text", "text": "No response from Claude"}])

            # Extract content
            content = []
            
            # Add text if present
            text = response.content[0].text if response.content else ""
            if text:
                content.append({"type": "text", "text": text})

            # Add tool call if present
            if response.tool_calls:
                tool_call = response.tool_calls[0]
                if tool_call.function.name == "computer":
                    content.append({
                        "type": "tool_use",
                        "id": tool_call.id,
                        "name": "computer",
                        "input": tool_call.function.parameters
                    })
                else:
                    # Create finish_run if no valid tool call
                    content.append({
                        "type": "tool_use",
                        "id": "finish_run",
                        "name": "finish_run",
                        "input": {
                            "success": False,
                            "error": f"Claude needs more information: {text}"
                        }
                    })

            return Message("assistant", content)
            
        except anthropic.APIError as e:
            raise Exception(f"API Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Unexpected error: {str(e)}")
