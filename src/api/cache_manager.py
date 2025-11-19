"""
Cache Manager pour responses API InsightSentry
Réduit drastiquement le nombre de requests nécessaires
"""

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Smart caching system for API responses
    
    Uses SQLite to persist cache across sessions
    """
    
    def __init__(self, db_path: str, enabled: bool = True):
        """
        Args:
            db_path: Path to SQLite database
            enabled: Enable/disable caching globally
        """
        self.db_path = db_path
        self.enabled = enabled
        self.conn = None
        
        if self.enabled:
            self._init_database()
            logger.info(f"CacheManager initialized with database: {db_path}")
        else:
            logger.info("CacheManager disabled")
    
    def _init_database(self):
        """Initialize cache table in database"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS api_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                endpoint TEXT NOT NULL,
                params_hash TEXT NOT NULL,
                response_json TEXT NOT NULL,
                fetched_at TIMESTAMP NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                hits INTEGER DEFAULT 0,
                UNIQUE(endpoint, params_hash)
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_cache_lookup 
            ON api_cache(endpoint, params_hash, expires_at)
        """)
        self.conn.commit()
    
    def _hash_params(self, params: Dict[str, Any]) -> str:
        """
        Generate hash for parameters dictionary
        
        Args:
            params: Request parameters
            
        Returns:
            MD5 hash string
        """
        params_str = json.dumps(params, sort_keys=True)
        return hashlib.md5(params_str.encode()).hexdigest()
    
    def get(self, endpoint: str, params: Dict[str, Any]) -> Optional[Dict]:
        """
        Get cached response if available and not expired
        
        Args:
            endpoint: API endpoint
            params: Request parameters
            
        Returns:
            Cached response or None
        """
        if not self.enabled:
            return None
        
        params_hash = self._hash_params(params)
        
        cursor = self.conn.execute("""
            SELECT response_json, hits FROM api_cache
            WHERE endpoint = ? 
            AND params_hash = ?
            AND expires_at > ?
        """, (endpoint, params_hash, datetime.now()))
        
        result = cursor.fetchone()
        
        if result:
            response_json, hits = result
            
            # Increment hit counter
            self.conn.execute("""
                UPDATE api_cache 
                SET hits = hits + 1
                WHERE endpoint = ? AND params_hash = ?
            """, (endpoint, params_hash))
            self.conn.commit()
            
            logger.debug(
                f"✓ Cache HIT: {endpoint} (hits: {hits + 1})"
            )
            
            return json.loads(response_json)
        
        logger.debug(f"✗ Cache MISS: {endpoint}")
        return None
    
    def set(
        self,
        endpoint: str,
        params: Dict[str, Any],
        response: Dict,
        ttl_minutes: int = 1440
    ):
        """
        Store response in cache
        
        Args:
            endpoint: API endpoint
            params: Request parameters
            response: API response to cache
            ttl_minutes: Time to live in minutes
        """
        if not self.enabled:
            return
        
        params_hash = self._hash_params(params)
        expires_at = datetime.now() + timedelta(minutes=ttl_minutes)
        
        self.conn.execute("""
            INSERT OR REPLACE INTO api_cache
            (endpoint, params_hash, response_json, fetched_at, expires_at, hits)
            VALUES (?, ?, ?, ?, ?, 0)
        """, (
            endpoint,
            params_hash,
            json.dumps(response),
            datetime.now(),
            expires_at
        ))
        self.conn.commit()
        
        logger.debug(
            f"✓ Cached: {endpoint} (TTL: {ttl_minutes}min)"
        )
    
    def clear_expired(self):
        """Remove all expired cache entries"""
        if not self.enabled:
            return
        
        cursor = self.conn.execute("""
            DELETE FROM api_cache WHERE expires_at < ?
        """, (datetime.now(),))
        
        deleted_count = cursor.rowcount
        self.conn.commit()
        
        if deleted_count > 0:
            logger.info(f"Cleared {deleted_count} expired cache entries")
    
    def clear_all(self):
        """Clear all cache (use with caution!)"""
        if not self.enabled:
            return
        
        self.conn.execute("DELETE FROM api_cache")
        self.conn.commit()
        logger.warning("All cache cleared")
    
    def get_stats(self) -> Dict:
        """
        Get cache statistics
        
        Returns:
            dict: Cache stats including hits, size, etc.
        """
        if not self.enabled:
            return {'enabled': False}
        
        cursor = self.conn.execute("""
            SELECT 
                COUNT(*) as total_entries,
                SUM(hits) as total_hits,
                COUNT(CASE WHEN expires_at > ? THEN 1 END) as active_entries
            FROM api_cache
        """, (datetime.now(),))
        
        total, hits, active = cursor.fetchone()
        
        return {
            'enabled': True,
            'total_entries': total or 0,
            'active_entries': active or 0,
            'expired_entries': (total or 0) - (active or 0),
            'total_hits': hits or 0,
            'hit_rate': (hits / total * 100) if total else 0
        }
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Cache database connection closed")
