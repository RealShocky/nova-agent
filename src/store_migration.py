import os
from typing import Optional, Union, Type
import logging
from dotenv import load_dotenv

from .store import Store
from .store_v2 import StoreV2

logger = logging.getLogger(__name__)

class StoreMigration:
    """Helper class to manage migration between Store versions."""
    
    @staticmethod
    def get_store() -> Union[Store, StoreV2]:
        """Get appropriate store instance based on configuration.
        
        Returns:
            Store or StoreV2 instance. Falls back to original Store if there are issues.
        """
        load_dotenv()
        use_v2 = os.getenv("USE_STORE_V2", "").lower() == "true"
        
        if not use_v2:
            logger.info("Using original Store implementation")
            return Store()
            
        try:
            logger.info("Attempting to use StoreV2")
            return StoreV2()
        except Exception as e:
            logger.error(f"Failed to initialize StoreV2: {e}")
            logger.info("Falling back to original Store")
            return Store()
            
    @staticmethod
    def enable_v2():
        """Enable StoreV2 for future runs."""
        try:
            with open(".env", "a") as f:
                f.write("\nUSE_STORE_V2=true\n")
            logger.info("Enabled StoreV2 for future runs")
            return True
        except Exception as e:
            logger.error(f"Failed to enable StoreV2: {e}")
            return False
            
    @staticmethod
    def disable_v2():
        """Disable StoreV2 and revert to original Store."""
        try:
            with open(".env", "a") as f:
                f.write("\nUSE_STORE_V2=false\n")
            logger.info("Disabled StoreV2, will use original Store")
            return True
        except Exception as e:
            logger.error(f"Failed to disable StoreV2: {e}")
            return False
