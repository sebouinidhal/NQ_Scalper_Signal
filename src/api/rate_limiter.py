"""
Rate Limiter pour InsightSentry API
Limite: 80 requests/minute
"""

import time
from collections import deque
from threading import Lock
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Thread-safe rate limiter for API requests
    
    Enforces maximum requests per time window with automatic throttling
    """
    
    def __init__(self, max_requests=80, window_seconds=60, buffer=0.9):
        """
        Args:
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds
            buffer: Safety buffer (0.9 = use 90% of limit)
        """
        self.max_requests = int(max_requests * buffer)
        self.window = window_seconds
        self.requests = deque()
        self.lock = Lock()
        
        logger.info(
            f"RateLimiter initialized: {self.max_requests} req/{window_seconds}s "
            f"(buffer={buffer:.0%})"
        )
    
    def wait_if_needed(self):
        """
        Block execution if rate limit would be exceeded
        
        Returns:
            float: Wait time in seconds (0 if no wait needed)
        """
        with self.lock:
            now = time.time()
            
            # Remove requests outside the window
            while self.requests and self.requests[0] < now - self.window:
                self.requests.popleft()
            
            # Check if we're at the limit
            if len(self.requests) >= self.max_requests:
                # Calculate required wait time
                oldest_request = self.requests[0]
                wait_time = self.window - (now - oldest_request) + 0.1
                
                logger.warning(
                    f"Rate limit reached ({len(self.requests)}/{self.max_requests}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                
                time.sleep(wait_time)
                
                # Clean up old requests after waiting
                now = time.time()
                while self.requests and self.requests[0] < now - self.window:
                    self.requests.popleft()
                
                wait_time_returned = wait_time
            else:
                wait_time_returned = 0
            
            # Record this request
            self.requests.append(time.time())
            
            return wait_time_returned
    
    def get_stats(self):
        """
        Get current rate limiter statistics
        
        Returns:
            dict: Statistics including current usage
        """
        with self.lock:
            now = time.time()
            
            # Clean old requests
            while self.requests and self.requests[0] < now - self.window:
                self.requests.popleft()
            
            current_requests = len(self.requests)
            usage_percent = (current_requests / self.max_requests) * 100
            
            return {
                'current_requests': current_requests,
                'max_requests': self.max_requests,
                'window_seconds': self.window,
                'usage_percent': usage_percent,
                'requests_available': self.max_requests - current_requests
            }
    
    def reset(self):
        """Reset the rate limiter (clear all tracked requests)"""
        with self.lock:
            self.requests.clear()
            logger.info("Rate limiter reset")


class RateLimitExceededError(Exception):
    """Raised when rate limit is exceeded and cannot wait"""
    pass
