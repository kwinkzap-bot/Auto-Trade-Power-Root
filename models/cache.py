"""
Redis caching system for NiftyAutoTrader.

Provides high-performance caching for market data, signal history,
and frequently accessed data with TTL (Time To Live) support.
"""

import redis
import json
import pickle
import logging
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List
import hashlib

class CacheManager:
    """
    Redis-based cache manager for high-performance data caching.

    Provides caching for market data, signal history, and system metrics
    with automatic TTL and memory management.
    """

    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0,
                 password: str = None, decode_responses: bool = True):
        """
        Initialize Redis cache manager.

        Args:
            host: Redis server host
            port: Redis server port
            db: Redis database number
            password: Redis password (if required)
            decode_responses: Whether to decode responses as strings
        """
        self.host = host
        self.port = port
        self.db = db
        self.password = password
        self.decode_responses = decode_responses

        # Connect to Redis
        self.redis_client = redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=decode_responses,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
            max_connections=20
        )

        # Test connection
        try:
            self.redis_client.ping()
            self.logger = logging.getLogger(__name__)
            self.logger.info("Redis cache connected successfully")
        except redis.ConnectionError as e:
            self.logger = logging.getLogger(__name__)
            self.logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None

    def _generate_key(self, prefix: str, *args) -> str:
        """
        Generate a consistent cache key.

        Args:
            prefix: Key prefix for categorization
            *args: Key components

        Returns:
            Generated cache key
        """
        key_components = [str(arg) for arg in args]
        key_string = f"{prefix}:{':'.join(key_components)}"
        return hashlib.md5(key_string.encode()).hexdigest()

    def set(self, key: str, value: Any, ttl_seconds: int = None) -> bool:
        """
        Set a cache value.

        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl_seconds: Time to live in seconds

        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            serialized_value = json.dumps(value, default=str)
            if ttl_seconds:
                return self.redis_client.setex(key, ttl_seconds, serialized_value)
            else:
                return self.redis_client.set(key, serialized_value)
        except Exception as e:
            self.logger.error(f"Error setting cache key {key}: {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        """
        Get a cached value.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        if not self.redis_client:
            return None

        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            self.logger.error(f"Error getting cache key {key}: {e}")
            return None

    def delete(self, key: str) -> bool:
        """
        Delete a cache key.

        Args:
            key: Cache key to delete

        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            return bool(self.redis_client.delete(key))
        except Exception as e:
            self.logger.error(f"Error deleting cache key {key}: {e}")
            return False

    def exists(self, key: str) -> bool:
        """
        Check if a cache key exists.

        Args:
            key: Cache key

        Returns:
            True if key exists, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            return bool(self.redis_client.exists(key))
        except Exception as e:
            self.logger.error(f"Error checking cache key {key}: {e}")
            return False

    def expire(self, key: str, ttl_seconds: int) -> bool:
        """
        Set TTL for an existing cache key.

        Args:
            key: Cache key
            ttl_seconds: Time to live in seconds

        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            return bool(self.redis_client.expire(key, ttl_seconds))
        except Exception as e:
            self.logger.error(f"Error setting TTL for cache key {key}: {e}")
            return False

    # Market Data Caching Methods

    def cache_market_data(self, symbol: str, timeframe: str, data: List[Dict],
                         ttl_seconds: int = 3600) -> bool:
        """
        Cache market data for a symbol and timeframe.

        Args:
            symbol: Trading symbol
            timeframe: Data timeframe (1m, 5m, 15m, etc.)
            data: Market data list
            ttl_seconds: Cache TTL in seconds (default 1 hour)

        Returns:
            True if successful, False otherwise
        """
        key = self._generate_key('market_data', symbol, timeframe)
        return self.set(key, data, ttl_seconds)

    def get_cached_market_data(self, symbol: str, timeframe: str) -> Optional[List[Dict]]:
        """
        Get cached market data.

        Args:
            symbol: Trading symbol
            timeframe: Data timeframe

        Returns:
            Cached market data or None if not found
        """
        key = self._generate_key('market_data', symbol, timeframe)
        return self.get(key)

    # Signal History Caching Methods

    def cache_signal_history(self, symbol: str, signals: List[Dict],
                           ttl_seconds: int = 7200) -> bool:
        """
        Cache signal history for a symbol.

        Args:
            symbol: Trading symbol
            signals: Signal history list
            ttl_seconds: Cache TTL in seconds (default 2 hours)

        Returns:
            True if successful, False otherwise
        """
        key = self._generate_key('signal_history', symbol)
        return self.set(key, signals, ttl_seconds)

    def get_cached_signal_history(self, symbol: str) -> Optional[List[Dict]]:
        """
        Get cached signal history.

        Args:
            symbol: Trading symbol

        Returns:
            Cached signal history or None if not found
        """
        key = self._generate_key('signal_history', symbol)
        return self.get(key)

    # Trade History Caching Methods

    def cache_trade_history(self, symbol: str, trades: List[Dict],
                          ttl_seconds: int = 86400) -> bool:
        """
        Cache trade history for a symbol.

        Args:
            symbol: Trading symbol
            trades: Trade history list
            ttl_seconds: Cache TTL in seconds (default 24 hours)

        Returns:
            True if successful, False otherwise
        """
        key = self._generate_key('trade_history', symbol)
        return self.set(key, trades, ttl_seconds)

    def get_cached_trade_history(self, symbol: str) -> Optional[List[Dict]]:
        """
        Get cached trade history.

        Args:
            symbol: Trading symbol

        Returns:
            Cached trade history or None if not found
        """
        key = self._generate_key('trade_history', symbol)
        return self.get(key)

    # System Metrics Caching Methods

    def cache_system_metrics(self, metrics: Dict, ttl_seconds: int = 300) -> bool:
        """
        Cache system performance metrics.

        Args:
            metrics: System metrics dictionary
            ttl_seconds: Cache TTL in seconds (default 5 minutes)

        Returns:
            True if successful, False otherwise
        """
        key = self._generate_key('system_metrics', 'current')
        return self.set(key, metrics, ttl_seconds)

    def get_cached_system_metrics(self) -> Optional[Dict]:
        """
        Get cached system metrics.

        Returns:
            Cached system metrics or None if not found
        """
        key = self._generate_key('system_metrics', 'current')
        return self.get(key)

    # Configuration Caching Methods

    def cache_config(self, config_key: str, config_value: Any,
                    ttl_seconds: int = 3600) -> bool:
        """
        Cache configuration data.

        Args:
            config_key: Configuration key
            config_value: Configuration value
            ttl_seconds: Cache TTL in seconds (default 1 hour)

        Returns:
            True if successful, False otherwise
        """
        key = self._generate_key('config', config_key)
        return self.set(key, config_value, ttl_seconds)

    def get_cached_config(self, config_key: str) -> Optional[Any]:
        """
        Get cached configuration.

        Args:
            config_key: Configuration key

        Returns:
            Cached configuration or None if not found
        """
        key = self._generate_key('config', config_key)
        return self.get(key)

    # Cache Management Methods

    def clear_symbol_cache(self, symbol: str) -> bool:
        """
        Clear all cache entries for a specific symbol.

        Args:
            symbol: Trading symbol

        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            pattern = self._generate_key('market_data', symbol, '*')
            keys = self.redis_client.keys(f"*{symbol}*")
            if keys:
                return bool(self.redis_client.delete(*keys))
            return True
        except Exception as e:
            self.logger.error(f"Error clearing cache for symbol {symbol}: {e}")
            return False

    def clear_all_cache(self) -> bool:
        """
        Clear all cache entries.

        Returns:
            True if successful, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            return bool(self.redis_client.flushdb())
        except Exception as e:
            self.logger.error(f"Error clearing all cache: {e}")
            return False

    def get_cache_stats(self) -> Dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        if not self.redis_client:
            return {'status': 'disconnected', 'keys': 0, 'memory': 0}

        try:
            info = self.redis_client.info()
            return {
                'status': 'connected',
                'keys': info.get('db0', {}).get('keys', 0),
                'memory_used': info.get('used_memory_human', '0B'),
                'uptime_days': info.get('uptime_in_days', 0),
                'connected_clients': info.get('connected_clients', 0)
            }
        except Exception as e:
            self.logger.error(f"Error getting cache stats: {e}")
            return {'status': 'error', 'error': str(e)}

    def health_check(self) -> Dict:
        """
        Perform cache health check.

        Returns:
            Health check results
        """
        if not self.redis_client:
            return {'status': 'DOWN', 'error': 'Redis not connected'}

        try:
            # Test basic operations
            test_key = 'health_check_test'
            test_value = {'test': 'value', 'dateTime': datetime.utcnow().isoformat()}

            self.set(test_key, test_value, 10)
            retrieved = self.get(test_key)
            self.delete(test_key)

            if retrieved == test_value:
                stats = self.get_cache_stats()
                return {
                    'status': 'UP',
                    'response_time_ms': 0,  # Would need timing implementation
                    'stats': stats
                }
            else:
                return {'status': 'DEGRADED', 'error': 'Cache read/write mismatch'}

        except Exception as e:
            return {'status': 'DOWN', 'error': str(e)}

    def close(self):
        """Close Redis connection."""
        if self.redis_client:
            self.redis_client.close()

# Global cache instance
cache_manager = None

def get_cache_manager(host: str = 'localhost', port: int = 6379,
                     db: int = 0, password: str = None) -> CacheManager:
    """
    Get or create global cache manager instance.

    Args:
        host: Redis host
        port: Redis port
        db: Redis database
        password: Redis password

    Returns:
        CacheManager instance
    """
    global cache_manager
    if cache_manager is None:
        cache_manager = CacheManager(host, port, db, password)
    return cache_manager
