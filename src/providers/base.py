from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class BaseProvider(ABC):
    """Base class for AI providers. New providers should implement this interface."""
    
    name = "Base Provider"  # Should be overridden by subclasses
    
    @abstractmethod
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the provider with optional API key."""
        pass
    
    @abstractmethod
    def get_next_action(self, run_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get next action from the AI provider.
        
        Args:
            run_history: List of previous messages and actions
            
        Returns:
            Dict containing the next action
        """
        pass
    
    @property
    @abstractmethod
    def available_models(self) -> List[str]:
        """Get list of available models for this provider.
        
        Returns:
            List of model names
        """
        pass
