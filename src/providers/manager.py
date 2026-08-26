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
            "openai": OpenAIProvider,
            "custom": OpenAIProvider
        }
        self._active_providers: Dict[str, BaseProvider] = {}
        
    def get_provider(self, name: str, api_key: Optional[str] = None, model: Optional[str] = None, base_url: Optional[str] = None) -> BaseProvider:
        """Get or create a provider instance.
        
        Args:
            name: Name of the provider ("anthropic", "openai", or "custom")
            api_key: Optional API key. If not provided, will try to get from env.
            model: Optional model identifier.
            base_url: Optional base URL endpoint.
            
        Returns:
            Provider instance
            
        Raises:
            ValueError: If provider name is invalid
        """
        # Clear cached active provider if parameters changed or to refresh
        if name in self._active_providers:
            del self._active_providers[name]
        
        # Get provider class
        provider_class = self._providers.get(name)
        if not provider_class:
            raise ValueError(f"Unknown provider: {name}")
        
        # Create new provider instance
        try:
            kwargs = {}
            if api_key:
                kwargs["api_key"] = api_key
            if model:
                kwargs["model"] = model
            if base_url:
                kwargs["base_url"] = base_url
                
            provider = provider_class(**kwargs)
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
            if name == "custom":
                api_key = api_key or os.getenv("CUSTOM_API_KEY") or os.getenv("OPENAI_API_KEY")
            
            # Get default models even if API key is missing
            default_models = []
            if hasattr(provider_class, 'available_models'):
                if isinstance(provider_class.available_models, property):
                    try:
                        temp_provider = provider_class(api_key="placeholder")
                        default_models = temp_provider.available_models
                    except:
                        default_models = []
                else:
                    default_models = provider_class.available_models
            
            display_name = "Custom Endpoint (OpenAI Compatible)" if name == "custom" else (
                provider_class.name if hasattr(provider_class, 'name') else name.capitalize()
            )
            
            providers_info[name] = {
                "name": display_name,
                "models": default_models,
                "available": (api_key is not None or name == "custom"),
                "error": None if (api_key or name == "custom") else f"{env_key} not found in environment variables"
            }
            
        return providers_info
