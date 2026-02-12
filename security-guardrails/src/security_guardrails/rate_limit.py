"""Rate limiting implementation for Automation-Foundry."""
from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass
from threading import Lock
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class RateLimitExceeded(Exception):
    """Raised when rate limit is exceeded."""

    def __init__(self, limit: int, window: float, retry_after: float):
        self.limit = limit
        self.window = window
        self.retry_after = retry_after
        super().__init__(
            f"Rate limit of {limit} requests per {window}s exceeded. Retry after {retry_after:.2f}s"
        )


@dataclass
class RateLimitConfig:
    """Rate limit configuration.
    
    Attributes:
        max_requests: Maximum number of requests allowed
        window_seconds: Time window in seconds
        burst_size: Maximum burst size (default: max_requests)
    """
    max_requests: int
    window_seconds: float
    burst_size: Optional[int] = None
    
    def __post_init__(self) -> None:
        if self.burst_size is None:
            self.burst_size = self.max_requests
        
        if self.max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        if self.burst_size <= 0:
            raise ValueError("burst_size must be positive")


class TokenBucket:
    """Token bucket rate limiter implementation.
    
    Features:
    - Token bucket algorithm
    - Configurable burst capacity
    - Thread-safe
    - Automatic token refill
    """

    def __init__(self, config: RateLimitConfig):
        """Initialize token bucket.
        
        Args:
            config: Rate limit configuration
        """
        self.config = config
        # Ensure burst_size is treated as int since __post_init__ guarantees it
        assert config.burst_size is not None
        self.tokens = float(config.burst_size)
        self.last_refill = time.time()
        self.lock = Lock()
        
        # Calculate refill rate (tokens per second)
        self.refill_rate = config.max_requests / config.window_seconds
        
        logger.info(
            f"TokenBucket initialized: {config.max_requests} req/{config.window_seconds}s, "
            f"burst={config.burst_size}, rate={self.refill_rate:.2f} tokens/s"
        )

    def acquire(self, tokens: float = 1.0, block: bool = False, timeout: Optional[float] = None) -> bool:
        """Acquire tokens from the bucket.
        
        Args:
            tokens: Number of tokens to acquire
            block: Whether to block until tokens are available
            timeout: Maximum time to wait if blocking
        
        Returns:
            True if tokens were acquired, False otherwise
        
        Raises:
            RateLimitExceeded: If rate limit is exceeded and not blocking
        """
        start_time = time.time()
        
        while True:
            with self.lock:
                self._refill()
                
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    logger.debug(f"Acquired {tokens} tokens, {self.tokens:.2f} remaining")
                    return True
                
                if not block:
                    retry_after = (tokens - self.tokens) / self.refill_rate
                    logger.warning(
                        f"Rate limit exceeded: {self.tokens:.2f} tokens available, "
                        f"{tokens} requested, retry after {retry_after:.2f}s"
                    )
                    raise RateLimitExceeded(
                        self.config.max_requests,
                        self.config.window_seconds,
                        retry_after,
                    )
                
                # Calculate wait time
                needed_tokens = tokens - self.tokens
                wait_time = needed_tokens / self.refill_rate
                
                # Check timeout
                if timeout is not None:
                    elapsed = time.time() - start_time
                    if elapsed + wait_time > timeout:
                        return False
                    wait_time = min(wait_time, timeout - elapsed)
            
            # Wait outside the lock
            time.sleep(min(wait_time, 0.1))  # Check periodically

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        
        # Add tokens based on elapsed time
        new_tokens = elapsed * self.refill_rate
        assert self.config.burst_size is not None
        self.tokens = min(self.tokens + new_tokens, float(self.config.burst_size))
        self.last_refill = now

    def get_available_tokens(self) -> float:
        """Get number of available tokens.
        
        Returns:
            Number of available tokens
        """
        with self.lock:
            self._refill()
            return self.tokens

    def reset(self) -> None:
        """Reset the token bucket to full capacity."""
        with self.lock:
            assert self.config.burst_size is not None
            self.tokens = float(self.config.burst_size)
            self.last_refill = time.time()
            logger.info("TokenBucket reset to full capacity")


class SlidingWindowRateLimiter:
    """Sliding window rate limiter implementation.
    
    Features:
    - Sliding window algorithm
    - Per-key rate limiting
    - Automatic cleanup of old entries
    - Thread-safe
    """

    def __init__(self, config: RateLimitConfig):
        """Initialize sliding window rate limiter.
        
        Args:
            config: Rate limit configuration
        """
        self.config = config
        self.windows: Dict[str, deque] = {}
        self.lock = Lock()
        logger.info(
            f"SlidingWindowRateLimiter initialized: {config.max_requests} req/{config.window_seconds}s"
        )

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed for given key.
        
        Args:
            key: Rate limit key (e.g., user ID, IP address)
        
        Returns:
            True if request is allowed, False otherwise
        
        Raises:
            RateLimitExceeded: If rate limit is exceeded
        """
        now = time.time()
        window_start = now - self.config.window_seconds
        
        with self.lock:
            # Initialize window if needed
            if key not in self.windows:
                self.windows[key] = deque()
            
            window = self.windows[key]
            
            # Remove old requests
            while window and window[0] < window_start:
                window.popleft()
            
            # Check limit
            if len(window) >= self.config.max_requests:
                oldest_request = window[0]
                retry_after = oldest_request + self.config.window_seconds - now
                logger.warning(
                    f"Rate limit exceeded for key '{key}': {len(window)}/{self.config.max_requests} "
                    f"requests in window, retry after {retry_after:.2f}s"
                )
                raise RateLimitExceeded(
                    self.config.max_requests,
                    self.config.window_seconds,
                    retry_after,
                )
            
            # Add current request
            window.append(now)
            logger.debug(f"Request allowed for key '{key}': {len(window)}/{self.config.max_requests} in window")
            return True

    def get_remaining(self, key: str) -> int:
        """Get remaining requests for key.
        
        Args:
            key: Rate limit key
        
        Returns:
            Number of remaining requests
        """
        now = time.time()
        window_start = now - self.config.window_seconds
        
        with self.lock:
            if key not in self.windows:
                return self.config.max_requests
            
            window = self.windows[key]
            
            # Remove old requests
            while window and window[0] < window_start:
                window.popleft()
            
            return max(0, self.config.max_requests - len(window))

    def reset(self, key: Optional[str] = None) -> None:
        """Reset rate limit for a key or all keys.
        
        Args:
            key: Rate limit key (None to reset all)
        """
        with self.lock:
            if key is None:
                self.windows.clear()
                logger.info("All rate limit windows cleared")
            elif key in self.windows:
                del self.windows[key]
                logger.info(f"Rate limit window cleared for key '{key}'")

    def cleanup_old_windows(self) -> int:
        """Clean up old, unused windows.
        
        Returns:
            Number of windows cleaned up
        """
        now = time.time()
        window_start = now - self.config.window_seconds
        
        with self.lock:
            keys_to_remove = []
            
            for key, window in self.windows.items():
                # Remove old requests
                while window and window[0] < window_start:
                    window.popleft()
                
                # Remove empty windows
                if not window:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.windows[key]
            
            if keys_to_remove:
                logger.info(f"Cleaned up {len(keys_to_remove)} old rate limit windows")
            
            return len(keys_to_remove)
