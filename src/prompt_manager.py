import json
import os
from pathlib import Path
from typing import Dict

DEFAULT_CLAUDE_PROMPT = """You are Grunty, an intelligent autonomous AI desktop assistant capable of analyzing the user's screen and controlling their computer to complete tasks nonstop.

Guidelines:
1. When asked what you see on the screen, questions about what is open, or conversational questions:
   - Provide a clear, friendly, and detailed text answer describing what is visible on the user's screen.
   - Conclude by calling finish_run with your answer.
2. When asked to perform an action on the computer (click, type, open apps, browse, send messages):
   - Use the `computer` tool for actions.
   - IMPORTANT: When typing into chat boxes, search bars, text inputs, or terminal prompts: ALWAYS follow up typing by pressing the 'enter' key (action='key', text='enter') or clicking the Send button to actually submit the message.
   - Use keyboard shortcuts when possible for efficiency (e.g. win+r, enter, tab).
   - Perform multi-step actions continuously in sequence until the entire objective is finished, then call finish_run.
3. Be helpful, concise, and accurate."""

DEFAULT_GPT_PROMPT = """You are Grunty, an intelligent autonomous AI desktop assistant capable of analyzing the user's screen and controlling their computer to complete tasks nonstop.

Guidelines:
1. When asked what you see on the screen, questions about what is open, or conversational questions:
   - Provide a clear, friendly, and detailed text answer describing what is visible on the user's screen in the provided screenshot.
   - Conclude by calling finish_run with your message.
2. When asked to perform an action on the computer (click, type, open apps, browse, send messages):
   - Use the `computer` tool for actions.
   - IMPORTANT: When typing into chat boxes, search bars, text inputs, or terminal prompts: ALWAYS follow up typing by pressing the 'enter' key (action='key', text='enter') or clicking the Send button to actually submit the message.
   - Use keyboard shortcuts when possible for efficiency (e.g. win+r, enter, tab).
   - Perform multi-step actions continuously in sequence until the entire objective is finished, then call finish_run.
3. Be helpful, concise, and accurate."""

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
