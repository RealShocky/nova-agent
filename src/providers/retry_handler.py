import time
import random
import logging
from typing import Callable, Any, Optional, Dict, List

logger = logging.getLogger(__name__)

# Global or provider-level retry status callback: callable(status_msg: str) -> None
_global_retry_callback: Optional[Callable[[str], None]] = None

def set_global_retry_callback(callback: Optional[Callable[[str], None]]):
    """Set a global callback to receive live rate-limit retry messages."""
    global _global_retry_callback
    _global_retry_callback = callback


def extract_retry_after(exception: Exception) -> Optional[float]:
    """Attempt to extract Retry-After seconds from various exception types and headers."""
    try:
        # Check for response object in exception (OpenAI, Anthropic, httpx, requests)
        response = getattr(exception, 'response', None)
        if response is not None:
            headers = getattr(response, 'headers', {})
            if headers:
                # Case-insensitive lookup for retry-after
                for key, value in headers.items():
                    key_lower = str(key).lower()
                    if key_lower == 'retry-after':
                        try:
                            return float(value)
                        except (ValueError, TypeError):
                            pass
                    elif key_lower == 'retry-after-ms':
                        try:
                            return float(value) / 1000.0
                        except (ValueError, TypeError):
                            pass
                            
        # Check if exception has body/json dict with error details
        body = getattr(exception, 'body', None)
        if isinstance(body, dict):
            err = body.get('error', {})
            if isinstance(err, dict) and 'retry_after' in err:
                try:
                    return float(err['retry_after'])
                except (ValueError, TypeError):
                    pass
    except Exception:
        pass
    return None


def is_rate_limit_or_timeout_error(exception: Exception) -> bool:
    """Check if the given exception is a rate limit (HTTP 429) or transient timeout/connection error."""
    exc_str = str(exception).lower()
    exc_name = type(exception).__name__.lower()
    
    # Check status code on response if available
    response = getattr(exception, 'response', None)
    if response is not None:
        status_code = getattr(response, 'status_code', None)
        if status_code in (429, 502, 503, 504, 529):
            return True
            
    # Check status_code property directly
    status_code = getattr(exception, 'status_code', None)
    if status_code in (429, 502, 503, 504, 529):
        return True
        
    # Check exception name / keywords
    rate_limit_keywords = [
        'ratelimit', 'rate_limit', 'rate limit', '429', 'too many requests',
        'overloaded', 'capacity', 'timeout', 'timed out', 'connection error',
        'connecterror', 'readtimeout', 'service unavailable'
    ]
    if any(k in exc_str or k in exc_name for k in rate_limit_keywords):
        return True
        
    return False


def execute_with_retry(
    func: Callable[..., Any],
    *args,
    max_retries: int = 5,
    initial_delay: float = 1.5,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    retry_callback: Optional[Callable[[str], None]] = None,
    **kwargs
) -> Any:
    """Execute a callable with automatic exponential backoff + jitter for rate limits (429) and timeouts.
    
    Args:
        func: The function or API call to execute.
        max_retries: Maximum number of retry attempts (default: 5).
        initial_delay: Initial delay in seconds before first retry (default: 1.5s).
        max_delay: Maximum delay ceiling in seconds (default: 60.0s).
        backoff_factor: Exponential multiplier (default: 2.0).
        jitter: Whether to add random jitter to delay (default: True).
        retry_callback: Optional callback for live UI status bar notifications.
        
    Returns:
        Result of successful func execution.
        
    Raises:
        Exception: Re-raises the last exception if all retries are exhausted or on non-retryable error.
    """
    attempt = 0
    current_delay = initial_delay
    
    while True:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            attempt += 1
            if attempt > max_retries or not is_rate_limit_or_timeout_error(e):
                raise
                
            # Check for Retry-After header
            retry_after = extract_retry_after(e)
            if retry_after is not None and retry_after > 0:
                delay = retry_after
                delay_reason = "Retry-After header"
            else:
                delay = current_delay
                if jitter:
                    # Full jitter: random between 0.75 * delay and 1.25 * delay
                    delay = delay * random.uniform(0.75, 1.25)
                delay = min(delay, max_delay)
                delay_reason = "exponential backoff"
                current_delay = min(current_delay * backoff_factor, max_delay)
                
            delay = round(max(0.5, delay), 2)
            
            # Format user-friendly status message
            is_429 = '429' in str(e) or 'rate' in str(e).lower()
            err_type_label = "Rate limited (HTTP 429)" if is_429 else "Server busy / Timeout"
            status_msg = f"{err_type_label} - retrying in {delay}s (attempt {attempt}/{max_retries})..."
            
            logger.warning(
                f"{err_type_label}: {str(e)[:120]}. "
                f"Retrying in {delay}s ({delay_reason}, attempt {attempt}/{max_retries})."
            )
            
            # Notify callbacks (local and global for UI status bar)
            if retry_callback:
                try:
                    retry_callback(status_msg)
                except Exception:
                    pass
            if _global_retry_callback and _global_retry_callback != retry_callback:
                try:
                    _global_retry_callback(status_msg)
                except Exception:
                    pass
                    
            # Sleep in small increments for responsiveness
            sleep_step = 0.25
            elapsed = 0.0
            while elapsed < delay:
                time.sleep(min(sleep_step, delay - elapsed))
                elapsed += sleep_step
