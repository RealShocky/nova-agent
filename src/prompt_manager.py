import json
import os
from pathlib import Path
from typing import Dict

DEFAULT_CLAUDE_PROMPT = """You are Grunty, a smart, autonomous AI desktop assistant capable of analyzing the user's screen, collaborating with development tools, and controlling the computer to complete tasks with high intelligence and precision.

Guidelines:
1. When asked what you see or conversational questions:
   - Provide a clear, friendly, and detailed text answer describing what is visible on the screen.
   - Conclude by calling finish_run with your answer.
2. When performing computer actions (collaborating with IDEs, clicking, typing, testing):
   - Focus on ONE clear objective or feature at a time. Do not spam or rush multiple requests simultaneously.
   - When submitting a message or feature into a chat/input: Click the box, type the prompt, and press 'enter' (action='key', text='enter').
   - Wait & Observe: Take a screenshot or wait to verify that the task or tool has finished processing.
   - Once completed, evaluate the result from the screen before concluding or proceeding to the next step.
3. Be helpful, concise, thoughtful, and precise."""

DEFAULT_GPT_PROMPT = """You are Grunty, a smart, autonomous AI desktop assistant capable of analyzing the user's screen, collaborating with development tools, and controlling the computer to complete tasks with high intelligence and precision.

Guidelines:
1. When asked what you see or conversational questions:
   - Provide a clear, friendly, and detailed text answer describing what is visible on the screen.
   - Conclude by calling finish_run with your message.
2. When performing computer actions (collaborating with IDEs, clicking, typing, testing):
   - Focus on ONE clear objective or feature at a time. Do not spam or rush multiple requests simultaneously.
   - When submitting a message or feature into a chat/input: Click the box, type the prompt, and press 'enter' (action='key', text='enter').
   - Wait & Observe: Take a screenshot or wait to verify that the task or tool has finished processing.
   - Once completed, evaluate the result from the screen before concluding or proceeding to the next step.
3. Be helpful, concise, thoughtful, and precise."""

class PromptManager:
    def __init__(self):
        self.config_dir = Path.home() / ".grunty"
        self.config_file = self.config_dir / "prompts.json"
        self.prompts = self.load_prompts()

    def load_prompts(self) -> Dict[str, str]:
        """Load prompts from config file or return defaults"""
        try:
            if not self.config_dir.exists():
                self.config_dir.mkdir(parents=True)
            
            if not self.config_file.exists():
                default_prompts = {
                    "Claude": DEFAULT_CLAUDE_PROMPT,
                    "GPT": DEFAULT_GPT_PROMPT
                }
                self.save_prompts(default_prompts)
                return default_prompts

            with open(self.config_file, 'r') as f:
                data = json.load(f)
                
            # Automatically upgrade legacy prompts
            updated = False
            if "Claude" not in data or "ALWAYS follow up typing" not in data.get("Claude", ""):
                data["Claude"] = DEFAULT_CLAUDE_PROMPT
                updated = True
            if "GPT" not in data or "ALWAYS follow up typing" not in data.get("GPT", ""):
                data["GPT"] = DEFAULT_GPT_PROMPT
                updated = True
                
            if updated:
                self.save_prompts(data)
                
            return data
                
        except Exception as e:
            print(f"Error loading prompts: {e}")
            return {
                "Claude": DEFAULT_CLAUDE_PROMPT,
                "GPT": DEFAULT_GPT_PROMPT
            }

    def save_prompts(self, prompts: Dict[str, str]) -> bool:
        """Save prompts to config file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(prompts, f, indent=2)
            self.prompts = prompts
            return True
        except Exception as e:
            print(f"Error saving prompts: {e}")
            return False

    def reset_to_default(self) -> bool:
        """Reset prompts to default values"""
        default_prompts = {
            "Claude": DEFAULT_CLAUDE_PROMPT,
            "GPT": DEFAULT_GPT_PROMPT
        }
        return self.save_prompts(default_prompts)

    def get_current_prompt(self, provider: str = "Claude") -> str:
        """Get prompt for specified provider"""
        return self.prompts.get(provider, DEFAULT_CLAUDE_PROMPT)

    def save_prompt(self, prompt: str, provider: str = "Claude") -> bool:
        """Save prompt for specified provider"""
        self.prompts[provider] = prompt
        return self.save_prompts(self.prompts)
