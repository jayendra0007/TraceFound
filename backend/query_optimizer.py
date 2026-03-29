"""
Database Query Optimization Module
Provides query optimization, caching, and performance improvements
without modifying existing data structures or features
"""

import time
import logging
from functools import wraps
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import hashlib
import json

logger = logging.getLogger(__name__)


class QueryOptimizer:
    """Query optimization with execution tracking and recommendations"""
    
    def __init__(self):
        self.query_metrics = {}
        self.slow_query_threshold = 0.1  # 100ms
        
    def track_query(self, query: str, execution_time: float, rows_affected: int):
        """Track query performance"""
        query_hash = hashlib.md5(query.encode()).hexdigest()[:8]
        
        if query_hash not in self.query_metrics:
            self.query_metrics[query_hash] = {
                'query': query[:100],
                'count': 0,
                'total_time': 0,
                'max_time': 0,
                'min_time': float('inf'),
                'slow_count': 0
            }
        
        metrics = self.query_metrics[query_hash]
        metrics['count'] += 1
        metrics['total_time'] += execution_time
        metrics['max_time'] = max(metrics['max_time'], execution_time)
        metrics['min_time'] = min(metrics['min_time'], execution_time)
        
        if execution_time > self.slow_query_threshold:
            metrics['slow_count'] += 1
    
    def get_slow_queries(self, threshold: Optional[float] = None) -> List[Dict]:
        """Get list of slow queries"""
        threshold = threshold or self.slow_query_threshold
        slow = []
        
        for hash_val, metrics in self.query_metrics.items():
            avg_time = metrics['total_time'] / metrics['count']
            if avg_time > threshold or metrics['max_time'] > threshold * 2:
                slow.append({
                    'query': metrics['query'],
                    'avg_time_ms': avg_time * 1000,
                    'max_time_ms': metrics['max_time'] * 1000,
                    'exec_count': metrics['count'],
                    'slow_count': metrics['slow_count'],
                    'total_time_ms': metrics['total_time'] * 1000
                })
        
        return sorted(slow, key=lambda x: x['total_time_ms'], reverse=True)
    
    def get_recommendations(self) -> List[str]:
        """Get optimization recommendations"""
        recommendations = []
        slow_queries = self.get_slow_queries()
        
        for query in slow_queries[:5]:
            recommendations.append(
                f"Query '{query['query'][:50]}...' ran {query['exec_count']} times, "
                f"avg {query['avg_time_ms']:.1f}ms. Consider adding indexes or batching."
            )
        
        return recommendations


class BatchOperationOptimizer:
    """Optimize batch operations"""
    
    @staticmethod
    def batch_create_users(db, users_data: List[Dict[str, str]]) -> Tuple[int, int]:
        """Batch create multiple users efficiently"""
        created = 0
        failed = 0
        
        try:
            cursor = db._connection.cursor()
            cursor.execute("BEGIN TRANSACTION")
            
            for user in users_data:
                try:
                    cursor.execute("""
                        INSERT INTO users (name, email, password_hash, role, created_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        user.get('name', ''),
                        user['email'],
                        user['password_hash'],
                        user.get('role', 'user'),
                        datetime.now(timezone.utc).isoformat()
                    ))
                    created += 1
                except Exception as e:
                    failed += 1
                    logger.warning(f"Failed to create user {user.get('email')}: {e}")
            
            db._connection.commit()
        except Exception as e:
            db._connection.rollback()
            logger.error(f"Batch user creation failed: {e}")
        
        return created, failed
    
    @staticmethod
    def batch_create_items(db, items_data: List[Dict], item_type: str = 'lost') -> Tuple[int, int]:
        """Batch create multiple items efficiently"""
        created = 0
        failed = 0
        table = f"{item_type}_items"
        
        try:
            cursor = db._connection.cursor()
            cursor.execute("BEGIN TRANSACTION")
            
            for item in items_data:
                try:
                    if item_type == 'lost':
                        cursor.execute(f"""
                            INSERT INTO {table} 
                            (user_id, title, description, category, location, date_lost, image_path, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item['user_id'],
                            item['title'],
                            item['description'],
                            item['category'],
                            item['location'],
                            item['date_lost'],
                            item.get('image_path', ''),
                            datetime.now(timezone.utc).isoformat()
                        ))
                    else:  # found
                        cursor.execute(f"""
                            INSERT INTO {table}
                            (user_id, title, description, category, location_found, date_found, image_path, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item['user_id'],
                            item['title'],
                            item['description'],
                            item['category'],
                            item['location_found'],
                            item['date_found'],
                            item.get('image_path', ''),
                            datetime.now(timezone.utc).isoformat()
                        ))
                    created += 1
                except Exception as e:
                    failed += 1
                    logger.warning(f"Failed to create {item_type} item: {e}")
            
            db._connection.commit()
        except Exception as e:
            db._connection.rollback()
            logger.error(f"Batch {item_type} item creation failed: {e}")
        
        return created, failed
    
    @staticmethod
    def batch_update_items(db, updates: List[Tuple[int, str, str, str]]) -> Tuple[int, int]:
        """Batch update multiple items efficiently
        updates: [(item_id, item_type, field, value), ...]
        """
        updated = 0
        failed = 0
        
        try:
            cursor = db._connection.cursor()
            cursor.execute("BEGIN TRANSACTION")
            
            for item_id, item_type, field, value in updates:
                try:
                    table = f"{item_type}_items"
                    cursor.execute(
                        f"UPDATE {table} SET {field} = ? WHERE id = ?",
                        (value, item_id)
                    )
                    updated += 1
                except Exception as e:
                    failed += 1
                    logger.warning(f"Failed to update {item_type} item {item_id}: {e}")
            
            db._connection.commit()
        except Exception as e:
            db._connection.rollback()
            logger.error(f"Batch update failed: {e}")
        
        return updated, failed


class QueryIndexRecommendations:
    """Recommendations for database indexes"""
    
    RECOMMENDED_INDEXES = [
        # Users table
        ("users", ["email"], "Fast email lookups"),
        ("users", ["role"], "Filter by role"),
        ("users", ["status"], "Filter by status"),
        
        # Lost items
        ("lost_items", ["user_id"], "User's lost items"),
        ("lost_items", ["category"], "Filter by category"),
        ("lost_items", ["status"], "Filter by status"),
        ("lost_items", ["created_at"], "Sort by date"),
        
        # Found items  
        ("found_items", ["user_id"], "User's found items"),
        ("found_items", ["category"], "Filter by category"),
        ("found_items", ["status"], "Filter by status"),
        ("found_items", ["created_at"], "Sort by date"),
        
        # Claims
        ("claim_requests", ["user_id"], "User's claims"),
        ("claim_requests", ["found_item_id"], "Claims for item"),
        ("claim_requests", ["claim_code"], "Lookup by code"),
        
        # Messages
        ("direct_messages", ["sender_id", "recipient_id"], "Conversation lookup"),
        ("direct_messages", ["recipient_id", "is_read"], "Unread messages"),
        
        # Discussions
        ("item_discussions", ["item_id", "item_type"], "Item discussions"),
        ("discussion_replies", ["discussion_id"], "Discussion replies"),
        
        # Activity logs
        ("activity_logs", ["user_id", "timestamp"], "User activity"),
    ]
    
    @staticmethod
    def get_create_index_statements() -> List[str]:
        """Get SQL to create recommended indexes"""
        statements = []
        
        for table, columns, description in QueryIndexRecommendations.RECOMMENDED_INDEXES:
            col_list = ", ".join(columns)
            index_name = f"idx_{table}_{'_'.join(columns)}"
            statement = f"""
            CREATE INDEX IF NOT EXISTS {index_name}
            ON {table} ({col_list});
            -- {description}
            """
            statements.append(statement)
        
        return statements
    
    @staticmethod
    def create_all_indexes(db):
        """Create all recommended indexes"""
        cursor = db._connection.cursor()
        
        for table, columns, description in QueryIndexRecommendations.RECOMMENDED_INDEXES:
            col_list = ", ".join(columns)
            index_name = f"idx_{table}_{'_'.join(columns)}"
            
            try:
                cursor.execute(f"""
                    CREATE INDEX IF NOT EXISTS {index_name}
                    ON {table} ({col_list})
                """)
                logger.info(f"✅ Created index {index_name} - {description}")
            except Exception as e:
                logger.warning(f"Index {index_name} creation failed: {e}")
        
        db._connection.commit()


def timed_query(func):
    """Decorator to track query execution time"""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        start_time = time.time()
        result = func(self, *args, **kwargs)
        elapsed = time.time() - start_time
        
        # Log slow queries
        if elapsed > 0.1:  # 100ms threshold
            logger.warning(f"Slow query detected in {func.__name__}: {elapsed*1000:.1f}ms")
        
        return result
    
    return wrapper


class QueryCache:
    """Simple query result caching"""
    
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl_seconds = ttl_seconds
    
    def get_cache_key(self, query: str, params: Tuple = ()) -> str:
        """Generate cache key from query and parameters"""
        cache_data = f"{query}#{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(cache_data.encode()).hexdigest()
    
    def get(self, query: str, params: Tuple = ()) -> Optional[Any]:
        """Get cached result if valid"""
        key = self.get_cache_key(query, params)
        
        if key in self.cache:
            result, expire_time = self.cache[key]
            if datetime.now() < expire_time:
                return result
            else:
                del self.cache[key]
        
        return None
    
    def set(self, query: str, params: Tuple, result: Any):
        """Cache query result"""
        key = self.get_cache_key(query, params)
        expire_time = datetime.now() + timedelta(seconds=self.ttl_seconds)
        self.cache[key] = (result, expire_time)
    
    def clear(self):
        """Clear all cached results"""
        self.cache.clear()
    
    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        return {
            'cached_queries': len(self.cache),
            'ttl_seconds': self.ttl_seconds
        }
