from typing import Dict, Any, Optional
import os
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)

class ProviderConfig:
    """Manages provider-specific configuration settings."""
    
    def __init__(self):
        """Initialize provider configuration."""
        self.config_dir = Path.home() / ".grunty"
        self.config_file = self.config_dir / "provider_config.json"
        self.config = self.load_config()
        
    def load_config(self) -> Dict[str, Any]:
        """Load provider configuration from file."""
        if not self.config_file.exists():
            return self.get_default_config()
            
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading provider config: {e}")
            return self.get_default_config()
            
    def save_config(self):
        """Save current configuration to file."""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving provider config: {e}")
            
    def get_default_config(self) -> Dict[str, Any]:
        """Get default provider configuration."""
        return {
            "anthropic": {
                "max_tokens": 4096,
                "temperature": 0.7,
                "top_p": 1.0,
                "model": "claude-sonnet-5",
                "base_url": ""
            },
            "openai": {
                "max_tokens": 4096,
                "temperature": 0.7,
                "top_p": 1.0,
                "model": "gpt-5.6-sol",
                "base_url": ""
            },
            "custom": {
                "max_tokens": 4096,
                "temperature": 0.7,
                "top_p": 1.0,
                "model": "deepseek-chat",
                "base_url": "http://localhost:11434/v1"
            }
        }
        
    def get_provider_config(self, provider: str) -> Dict[str, Any]:
        """Get configuration for specific provider."""
        return self.config.get(provider, self.get_default_config()[provider])
        
    def update_provider_config(self, provider: str, updates: Dict[str, Any]):
        """Update configuration for specific provider."""
        if provider not in self.config:
            self.config[provider] = self.get_default_config()[provider]
        self.config[provider].update(updates)
        self.save_config()
        
    def get_current_model(self, provider: str) -> Optional[str]:
        """Get currently selected model for provider."""
        return self.get_provider_config(provider).get("model")
