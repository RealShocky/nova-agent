from typing import Dict, Type, Optional
from .base import BaseProvider
from .anthropic_provider import AnthropicProvider
from .openai_provider import OpenAIProvider
import os

class ProviderManager:
    """Manages multiple AI providers while maintaining compatibility with existing code."""
    
    def __init__(self):
        """Initialize the provider manager."""
        self._providers: Dict[str, Type[BaseProvider]] = {
            "anthropic": AnthropicProvider,
            "openai": OpenAIProvider
        }
        self._active_providers: Dict[str, BaseProvider] = {}
        
    def get_provider(self, name: str, api_key: Optional[str] = None) -> BaseProvider:
        """Get or create a provider instance.
        
        Args:
            name: Name of the provider ("anthropic" or "openai")
            api_key: Optional API key. If not provided, will try to get from env.
            
        Returns:
            Provider instance
            
        Raises:
            ValueError: If provider name is invalid
        """
        # If provider is already initialized, return it
        if name in self._active_providers:
            return self._active_providers[name]
        
        # Get provider class
        provider_class = self._providers.get(name)
        if not provider_class:
            raise ValueError(f"Unknown provider: {name}")
        
        # Create new provider instance
        try:
            provider = provider_class(api_key)
            self._active_providers[name] = provider
            return provider
        except Exception as e:
            raise ValueError(f"Failed to initialize {name} provider: {str(e)}")
    
    def get_available_providers(self) -> Dict[str, Dict]:
        """Get list of all available providers and their models.
        
        Returns:
            Dict mapping provider names to their info
        """
        providers_info = {}
        for name, provider_class in self._providers.items():
            # Get API key from environment
            env_key = f"{name.upper()}_API_KEY"
            api_key = os.getenv(env_key)
            
            # Get default models even if API key is missing
            default_models = []
            if hasattr(provider_class, 'available_models'):
                if isinstance(provider_class.available_models, property):
                    # If it's a property, we need an instance
                    try:
                        temp_provider = provider_class(api_key)
                        default_models = temp_provider.available_models
                    except:
                        # If initialization fails, use empty list
                        default_models = []
                else:
                    # If it's a class attribute, use it directly
                    default_models = provider_class.available_models
            
            providers_info[name] = {
                "name": provider_class.name if hasattr(provider_class, 'name') else name.capitalize(),
                "models": default_models,
                "available": api_key is not None,
                "error": None if api_key else f"{env_key} not found in environment variables"
            }
            
        return providers_info
