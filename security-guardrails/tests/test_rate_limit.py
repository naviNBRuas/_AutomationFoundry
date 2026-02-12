import time
import pytest
from security_guardrails.rate_limit import (
    RateLimitConfig,
    TokenBucket,
    SlidingWindowRateLimiter,
    RateLimitExceeded,
)

class TestTokenBucket:
    def test_initialization(self) -> None:
        config = RateLimitConfig(max_requests=10, window_seconds=1.0)
        bucket = TokenBucket(config)
        assert bucket.tokens == 10.0

    def test_acquire_success(self) -> None:
        config = RateLimitConfig(max_requests=10, window_seconds=1.0)
        bucket = TokenBucket(config)
        assert bucket.acquire()
        assert bucket.tokens < 10.0

    def test_rate_limit_exceeded(self) -> None:
        config = RateLimitConfig(max_requests=1, window_seconds=1.0)
        bucket = TokenBucket(config)
        assert bucket.acquire()
        with pytest.raises(RateLimitExceeded):
            bucket.acquire()

    def test_refill(self) -> None:
        config = RateLimitConfig(max_requests=10, window_seconds=0.1)
        bucket = TokenBucket(config)
        bucket.tokens = 0.0
        time.sleep(0.15)
        bucket._refill()  # Manually trigger refill or call acquire
        assert bucket.tokens >= 9.0  # Should be nearly full

class TestSlidingWindow:
    def test_allow_single_key(self) -> None:
        config = RateLimitConfig(max_requests=2, window_seconds=1.0)
        limiter = SlidingWindowRateLimiter(config)
        key = "user1"
        
        assert limiter.is_allowed(key)
        assert limiter.is_allowed(key)
        
        with pytest.raises(RateLimitExceeded):
            limiter.is_allowed(key)

    def test_independent_keys(self) -> None:
        config = RateLimitConfig(max_requests=1, window_seconds=1.0)
        limiter = SlidingWindowRateLimiter(config)
        
        assert limiter.is_allowed("user1")
        assert limiter.is_allowed("user2")
        
        with pytest.raises(RateLimitExceeded):
            limiter.is_allowed("user1")

    def test_window_cleanup(self) -> None:
        config = RateLimitConfig(max_requests=1, window_seconds=0.1)
        limiter = SlidingWindowRateLimiter(config)
        key = "user1"
        
        limiter.is_allowed(key)
        time.sleep(0.2)
        # Should be allowed again after window passes
        assert limiter.is_allowed(key)
