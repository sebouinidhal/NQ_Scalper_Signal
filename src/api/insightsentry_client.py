"""
InsightSentry API Client
Client complet avec rate limiting, caching, retry logic
"""

import requests
import time
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class InsightSentryClient:
    """
    Smart wrapper pour InsightSentry API
    
    Features:
    - Rate limiting automatique (80 req/min)
    - Smart caching
    - Retry logic
    - Error handling
    - Request statistics
    """
    
    def __init__(
        self,
        api_key: str,
        base_url: str,
        rate_limiter,
        cache_manager,
        max_retries: int = 3
    ):
        """
        Args:
            api_key: InsightSentry API key
            base_url: Base API URL
            rate_limiter: RateLimiter instance
            cache_manager: CacheManager instance
            max_retries: Max retry attempts on failure
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.rate_limiter = rate_limiter
        self.cache = cache_manager
        self.max_retries = max_retries
        
        # Setup session with headers
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        })
        
        # Statistics
        self.stats = {
            'requests_made': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'errors': 0,
            'retries': 0
        }
        
        logger.info(f"InsightSentry client initialized: {base_url}")
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        use_cache: bool = True,
        cache_ttl: int = 1440
    ) -> Dict:
        """
        Internal method to make HTTP request with all bells and whistles
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            params: Query parameters
            use_cache: Whether to use cache
            cache_ttl: Cache TTL in minutes
            
        Returns:
            API response as dict
            
        Raises:
            requests.RequestException: On API errors
        """
        params = params or {}
        
        # Check cache first (if enabled)
        if use_cache and method == 'GET':
            cached = self.cache.get(endpoint, params)
            if cached:
                self.stats['cache_hits'] += 1
                return cached
            self.stats['cache_misses'] += 1
        
        # Rate limiting
        wait_time = self.rate_limiter.wait_if_needed()
        if wait_time > 0:
            logger.debug(f"Waited {wait_time:.1f}s for rate limit")
        
        # Make request with retry logic
        url = f"{self.base_url}{endpoint}"
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    timeout=30
                )
                
                # Check for HTTP errors
                response.raise_for_status()
                
                # Success!
                self.stats['requests_made'] += 1
                data = response.json()
                
                # Cache successful GET requests
                if use_cache and method == 'GET':
                    self.cache.set(endpoint, params, data, cache_ttl)
                
                logger.debug(f"✓ Request successful: {endpoint}")
                return data
                
            except requests.exceptions.RequestException as e:
                last_exception = e
                self.stats['errors'] += 1
                
                if attempt < self.max_retries - 1:
                    self.stats['retries'] += 1
                    backoff = 2 ** attempt  # Exponential backoff
                    logger.warning(
                        f"Request failed (attempt {attempt + 1}/{self.max_retries}). "
                        f"Retrying in {backoff}s... Error: {e}"
                    )
                    time.sleep(backoff)
                else:
                    logger.error(
                        f"Request failed after {self.max_retries} attempts: {e}"
                    )
        
        # All retries exhausted
        raise last_exception
    
    # ========================================================================
    # PUBLIC API METHODS
    # ========================================================================
    
    def get_series(
        self,
        symbol: str,
        bar_type: str = 'minute',
        bar_interval: int = 1,
        datapoints: int = 1000,
        extended: bool = True,
        realtime: bool = False,
        **kwargs
    ) -> Dict:
        """
        Get recent time series data (up to 25k bars)
        
        Args:
            symbol: Symbol code (e.g., 'CME_MINI:NQ1!')
            bar_type: 'tick', 'second', 'minute', 'hour', 'day', 'week', 'month'
            bar_interval: Bar interval (e.g., 1, 5, 15, 30)
            datapoints: Number of bars to retrieve (1-25000)
            extended: Include extended hours
            realtime: Use long_poll for real-time data
            **kwargs: Additional parameters (dadj, badj, currency, etc.)
            
        Returns:
            dict with 'series' key containing OHLCV bars
        """
        endpoint = f"/v3/symbols/{symbol}/series"
        params = {
            'bar_type': bar_type,
            'bar_interval': bar_interval,
            'dp': datapoints,
            'extended': extended,
            'long_poll': realtime,
            **kwargs
        }
        
        # Cache strategy
        use_cache = not realtime
        if bar_type == 'day':
            cache_ttl = 1440  # 24h for daily
        elif bar_type in ['minute', 'hour']:
            cache_ttl = 60    # 1h for intraday
        else:
            cache_ttl = 30    # 30min for tick/second
        
        return self._make_request(
            'GET', endpoint, params,
            use_cache=use_cache,
            cache_ttl=cache_ttl
        )
    
    def get_history(
        self,
        symbol: str,
        bar_type: str,
        start_ym: str,
        bar_interval: int = 1,
        **kwargs
    ) -> Dict:
        """
        Get historical archive data (20+ years)
        
        Args:
            symbol: Symbol code
            bar_type: 'second', 'minute', 'hour'
            start_ym: Start period 'YYYY-MM' or 'YYYY-MM-DD'
            bar_interval: Bar interval
            **kwargs: Additional parameters
            
        Returns:
            dict with 'series' key containing OHLCV bars
        """
        endpoint = f"/v3/symbols/{symbol}/history"
        params = {
            'bar_type': bar_type,
            'bar_interval': bar_interval,
            'start_ym': start_ym,
            **kwargs
        }
        
        # Archive data cache 24h
        return self._make_request(
            'GET', endpoint, params,
            use_cache=True,
            cache_ttl=1440
        )
    
    def get_symbol_info(self, symbol: str) -> Dict:
        """
        Get symbol information and metadata
        
        Args:
            symbol: Symbol code
            
        Returns:
            dict with symbol details
        """
        endpoint = f"/v3/symbols/{symbol}/info"
        
        # Symbol info rarely changes, cache 24h
        return self._make_request(
            'GET', endpoint, {},
            use_cache=True,
            cache_ttl=1440
        )
    
    def get_quotes(self, symbols: List[str]) -> Dict:
        """
        Get real-time quotes for multiple symbols
        
        Args:
            symbols: List of symbol codes (max 10)
            
        Returns:
            dict with 'data' key containing quote data
        """
        if len(symbols) > 10:
            logger.warning(f"Max 10 symbols allowed, truncating from {len(symbols)}")
            symbols = symbols[:10]
        
        endpoint = "/v3/symbols/quotes"
        params = {'codes': ','.join(symbols)}
        
        # Never cache real-time quotes
        return self._make_request(
            'GET', endpoint, params,
            use_cache=False
        )
    
    def search_symbols(
        self,
        query: Optional[str] = None,
        type: Optional[str] = None,
        country: Optional[str] = None,
        page: int = 1
    ) -> Dict:
        """
        Search for symbols
        
        Args:
            query: Search query (optional)
            type: Instrument type filter
            country: Country filter (2-letter ISO)
            page: Page number
            
        Returns:
            dict with 'symbols' array
        """
        endpoint = "/v3/symbols/search"
        params = {}
        if query:
            params['query'] = query
        if type:
            params['type'] = type
        if country:
            params['country'] = country
        params['page'] = page
        
        # Cache search results 1h
        return self._make_request(
            'GET', endpoint, params,
            use_cache=True,
            cache_ttl=60
        )
    
    def get_calendar_events(
        self,
        week_range: int = 1,
        countries: Optional[List[str]] = None
    ) -> Dict:
        """
        Get economic events calendar
        
        Args:
            week_range: Weeks to fetch (1 = this week + next week)
            countries: Country filters (e.g., ['US', 'CA'])
            
        Returns:
            dict with economic events
        """
        endpoint = "/v3/calendar/events"
        params = {'w': week_range}
        if countries:
            params['c'] = ','.join(countries)
        
        # Cache calendar 6h (events don't change frequently)
        return self._make_request(
            'GET', endpoint, params,
            use_cache=True,
            cache_ttl=360
        )
    
    # ========================================================================
    # UTILITIES
    # ========================================================================
    
    def get_stats(self) -> Dict:
        """Get client statistics"""
        rate_stats = self.rate_limiter.get_stats()
        cache_stats = self.cache.get_stats()
        
        return {
            'requests': self.stats,
            'rate_limiter': rate_stats,
            'cache': cache_stats
        }
    
    def clear_cache(self):
        """Clear all cached responses"""
        self.cache.clear_all()
        logger.info("Cache cleared")
    
    def close(self):
        """Close session and cleanup"""
        self.session.close()
        self.cache.close()
        logger.info("Client closed")
