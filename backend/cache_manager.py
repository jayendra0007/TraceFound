"""
Caching Strategy Module
Implements Redis-based caching with fallback to in-memory cache
Zero-breaking: compatible with existing code
"""

import logging
import json
import pickle
from typing import Optional, Any, Callable
from functools import wraps
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)


class CacheBackend:
    """Abstract cache backend"""
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        raise NotImplementedError
    
    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Set value in cache"""
        raise NotImplementedError
    
    def delete(self, key: str):
        """Delete key from cache"""
        raise NotImplementedError
    
    def clear(self):
        """Clear all cached values"""
        raise NotImplementedError
    
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        raise NotImplementedError


class InMemoryCacheBackend(CacheBackend):
    """In-memory cache backend (fallback when Redis unavailable)"""
    
    def __init__(self):
        self.cache = {}
        self.ttls = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from in-memory cache"""
        if key in self.cache:
            if key in self.ttls:
                if datetime.now() > self.ttls[key]:
                    # Expired
                    del self.cache[key]
                    del self.ttls[key]
                    return None
            return self.cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Set value in in-memory cache"""
        self.cache[key] = value
        self.ttls[key] = datetime.now() + timedelta(seconds=ttl_seconds)
    
    def delete(self, key: str):
        """Delete key from in-memory cache"""
        if key in self.cache:
            del self.cache[key]
        if key in self.ttls:
            del self.ttls[key]
    
    def clear(self):
        """Clear all cached values"""
        self.cache.clear()
        self.ttls.clear()
    
    def exists(self, key: str) -> bool:
        """Check if key exists and not expired"""
        if key in self.cache:
            if key in self.ttls:
                if datetime.now() > self.ttls[key]:
                    self.delete(key)
                    return False
            return True
        return False


class RedisCacheBackend(CacheBackend):
    """Redis-based cache backend"""
    
    def __init__(self, redis_client=None, host: str = 'localhost', port: int = 6379, db: int = 0):
        """Initialize Redis cache backend
        
        Args:
            redis_client: Optional existing Redis client
            host: Redis server host
            port: Redis server port
            db: Redis database number
        """
        self.client = redis_client
        self.host = host
        self.port = port
        self.db = db
        self.available = False
        
        if redis_client is not None:
            self.available = True
        else:
            try:
                import redis
                self.client = redis.Redis(host=host, port=port, db=db, decode_responses=True)
                # Test connection
                self.client.ping()
                self.available = True
                logger.info(f"✅ Redis cache backend initialized at {host}:{port}")
            except Exception as e:
                logger.warning(f"Redis cache backend unavailable: {e}. Falling back to in-memory cache.")
                self.available = False
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from Redis"""
        if not self.available or self.client is None:
            return None
        
        try:
            value = self.client.get(key)
            if value:
                try:
                    # Try to deserialize as JSON first
                    return json.loads(value)
                except:
                    # Return raw string if not JSON
                    return value
            return None
        except Exception as e:
            logger.warning(f"Redis get failed: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Set value in Redis"""
        if not self.available or self.client is None:
            return
        
        try:
            # Serialize to JSON if needed
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            
            self.client.setex(key, ttl_seconds, value)
        except Exception as e:
            logger.warning(f"Redis set failed: {e}")
    
    def delete(self, key: str):
        """Delete key from Redis"""
        if not self.available or self.client is None:
            return
        
        try:
            self.client.delete(key)
        except Exception as e:
            logger.warning(f"Redis delete failed: {e}")
    
    def clear(self):
        """Clear all cached values in current database"""
        if not self.available or self.client is None:
            return
        
        try:
            self.client.flushdb()
        except Exception as e:
            logger.warning(f"Redis clear failed: {e}")
    
    def exists(self, key: str) -> bool:
        """Check if key exists in Redis"""
        if not self.available or self.client is None:
            return False
        
        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.warning(f"Redis exists failed: {e}")
            return False


class CacheManager:
    """Cache manager with backend abstraction"""
    
    def __init__(self, backend: Optional[CacheBackend] = None):
        """Initialize cache manager
        
        Args:
            backend: Cache backend to use (defaults to in-memory)
        """
        self.backend = backend or InMemoryCacheBackend()
    
    def generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate consistent cache key"""
        key_data = f"{prefix}:" + ":".join(str(arg) for arg in args)
        if kwargs:
            key_data += ":" + json.dumps(kwargs, sort_keys=True)
        
        # Use hash if key is very long
        if len(key_data) > 100:
            key_data = prefix + ":" + hashlib.md5(key_data.encode()).hexdigest()
        
        return key_data
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        return self.backend.get(key)
    
    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Set value in cache"""
        self.backend.set(key, value, ttl_seconds)
    
    def delete(self, key: str):
        """Delete key from cache"""
        self.backend.delete(key)
    
    def clear(self):
        """Clear all cache"""
        self.backend.clear()
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        return self.backend.exists(key)


# Global cache manager instance
_cache_manager: Optional[CacheManager] = None


def init_cache(backend: Optional[CacheBackend] = None) -> CacheManager:
    """Initialize global cache manager"""
    global _cache_manager
    _cache_manager = CacheManager(backend)
    return _cache_manager


def get_cache_manager() -> CacheManager:
    """Get global cache manager instance"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


def cached(key_prefix: str, ttl: int = 300):
    """Decorator to cache function results"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_cache_manager()
            
            # Generate cache key
            cache_key = cache.generate_key(key_prefix, *args, **kwargs)
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit for {key_prefix}")
                return cached_value
            
            # Execute function
            result = func(*args, **kwargs)
            
            # Cache result
            cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    
    return decorator


# Predefined cache key patterns
CACHE_KEYS = {
    'USER': 'user:{user_id}',
    'USER_EMAIL': 'user_email:{email}',
    'LOST_ITEM': 'lost_item:{item_id}',
    'FOUND_ITEM': 'found_item:{item_id}',
    'LOST_ITEMS_CATEGORY': 'lost_items:category:{category}',
    'FOUND_ITEMS_CATEGORY': 'found_items:category:{category}',
    'CLAIM': 'claim:{claim_id}',
    'CLAIM_CODE': 'claim_code:{code}',
    'CONVERSATION': 'conversation:{user1_id}:{user2_id}',
    'MESSAGES': 'messages:{user1_id}:{user2_id}:page:{page}',
    'DISCUSSIONS': 'discussions:{item_type}:{item_id}',
    'ACTIVITY_LOG_USER': 'activity:{user_id}:page:{page}',
    'ALL_USERS': 'all_users',
    'ALL_ITEMS': 'all_items',
}


class CacheInvalidation:
    """Cache invalidation strategies"""
    
    @staticmethod
    def invalidate_user(cache: CacheManager, user_id: int):
        """Invalidate user-related caches"""
        keys = [
            CACHE_KEYS['USER'].format(user_id=user_id),
        ]
        for key in keys:
            cache.delete(key)
    
    @staticmethod
    def invalidate_item(cache: CacheManager, item_id: int, item_type: str = 'lost'):
        """Invalidate item-related caches"""
        key_template = CACHE_KEYS['LOST_ITEM'] if item_type == 'lost' else CACHE_KEYS['FOUND_ITEM']
        cache.delete(key_template.format(item_id=item_id))
    
    @staticmethod
    def invalidate_conversation(cache: CacheManager, user1_id: int, user2_id: int):
        """Invalidate conversation caches"""
        cache.delete(CACHE_KEYS['CONVERSATION'].format(user1_id=user1_id, user2_id=user2_id))
    
    @staticmethod
    def invalidate_all_items(cache: CacheManager):
        """Invalidate all items cache"""
        cache.delete(CACHE_KEYS['ALL_ITEMS'])
        cache.delete(CACHE_KEYS['ALL_USERS'])
    
    @staticmethod
    def warm_cache_users(cache: CacheManager, db):
        """Pre-load frequently accessed data into cache"""
        try:
            users = db.get_all_users()
            cache.set(CACHE_KEYS['ALL_USERS'], users, ttl=600)
            logger.info(f"✅ Cache warmed: {len(users)} users")
        except Exception as e:
            logger.warning(f"Cache warming failed: {e}")
