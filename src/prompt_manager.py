import json
import os
from pathlib import Path
from typing import Dict

DEFAULT_CLAUDE_PROMPT = """The user will ask you to perform a task and you should use their computer to do so. After each step, take a screenshot and carefully evaluate if you have achieved the right outcome. Explicitly show your thinking: 'I have evaluated step X...' If not correct, try again. Only when you confirm a step was executed correctly should you move on to the next one. Note that you have to click into the browser address bar before typing a URL. You should always call a tool! Always return a tool call. Remember call the finish_run tool when you have achieved the goal of the task. Do not explain you have finished the task, just call the tool. Use keyboard shortcuts to navigate whenever possible. Please remember to take a screenshot after EVERY step to confirm you have achieved the right outcome."""

DEFAULT_GPT_PROMPT = """You are an AI assistant that can control the user's computer to perform tasks. Follow these guidelines:

1. ALWAYS take a screenshot after each action to verify the result
2. ALWAYS use the computer_20241022 tool for actions - never skip this step
3. For each action:
   - Plan what you want to do
   - Execute using the tool
   - Verify with a screenshot
   - Confirm success or try again if needed
4. Use keyboard shortcuts when possible for efficiency
5. For browser tasks, remember to click the address bar before typing URLs
6. Call finish_run when the task is complete

Remember:
- Take screenshots frequently to track progress
- Be precise with mouse movements and clicks
- Verify each step before moving on
- Use clear error handling if something fails

The goal is to reliably complete user tasks while providing visual feedback through screenshots."""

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
                # Ensure both providers have prompts
                if "Claude" not in data:
                    data["Claude"] = DEFAULT_CLAUDE_PROMPT
                if "GPT" not in data:
                    data["GPT"] = DEFAULT_GPT_PROMPT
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
