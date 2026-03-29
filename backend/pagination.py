"""
Advanced Pagination Utilities
Includes cursor-based pagination, prefetching, and optimization
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import hashlib
import base64

logger = logging.getLogger(__name__)


class PaginationConfig:
    """Pagination configuration constants"""
    
    # Default items per page
    DEFAULT_PAGE_SIZE = 20
    
    # Maximum items per page (to prevent abuse)
    MAX_PAGE_SIZE = 100
    
    # Minimum items per page
    MIN_PAGE_SIZE = 1
    
    # Cache TTL for pagination data (seconds)
    CACHE_TTL = 300  # 5 minutes
    
    # Enable cursor-based pagination
    USE_CURSOR_PAGINATION = True
    
    # Enable prefetching
    ENABLE_PREFETCHING = True


class CursorPaginator:
    """Cursor-based pagination for efficient large dataset access"""
    
    @staticmethod
    def encode_cursor(value: Any) -> str:
        """Encode value as pagination cursor"""
        try:
            # Convert to string if needed
            cursor_str = str(value)
            # Encode as base64
            cursor_bytes = cursor_str.encode('utf-8')
            encoded = base64.b64encode(cursor_bytes).decode('utf-8')
            return encoded
        except Exception as e:
            logger.error(f"Cursor encoding failed: {e}")
            return None
    
    @staticmethod
    def decode_cursor(cursor: str) -> Optional[str]:
        """Decode pagination cursor"""
        try:
            # Decode from base64
            decoded_bytes = base64.b64decode(cursor.encode('utf-8'))
            decoded = decoded_bytes.decode('utf-8')
            return decoded
        except Exception as e:
            logger.error(f"Cursor decoding failed: {e}")
            return None
    
    @staticmethod
    def paginate_with_cursor(
        items: List[Dict],
        cursor: Optional[str] = None,
        page_size: int = PaginationConfig.DEFAULT_PAGE_SIZE,
        direction: str = 'next'  # 'next' or 'prev'
    ) -> Dict[str, Any]:
        """Paginate items using cursor-based approach"""
        
        # Validate page size
        page_size = max(PaginationConfig.MIN_PAGE_SIZE, 
                       min(page_size, PaginationConfig.MAX_PAGE_SIZE))
        
        if not items:
            return {
                'items': [],
                'cursor': None,
                'next_cursor': None,
                'prev_cursor': None,
                'has_next': False,
                'has_prev': False,
                'count': 0
            }
        
        # Decode cursor if provided
        start_index = 0
        if cursor:
            decoded = CursorPaginator.decode_cursor(cursor)
            if decoded and decoded.isdigit():
                start_index = int(decoded)
        
        # Get page items
        if direction == 'prev' and start_index > 0:
            start_index = max(0, start_index - page_size)
        
        end_index = start_index + page_size
        page_items = items[start_index:end_index]
        
        # Generate cursors
        next_cursor = None
        prev_cursor = None
        has_next = end_index < len(items)
        has_prev = start_index > 0
        
        if has_next:
            next_cursor = CursorPaginator.encode_cursor(end_index)
        
        if has_prev:
            prev_cursor = CursorPaginator.encode_cursor(max(0, start_index - page_size))
        
        return {
            'items': page_items,
            'cursor': cursor,
            'next_cursor': next_cursor,
            'prev_cursor': prev_cursor,
            'has_next': has_next,
            'has_prev': has_prev,
            'count': len(page_items),
            'total': len(items),
            'position': start_index + 1
        }


class OffsetPaginator:
    """Offset-based pagination (traditional pagination)"""
    
    @staticmethod
    def paginate(
        items: List[Dict],
        page: int = 1,
        page_size: int = PaginationConfig.DEFAULT_PAGE_SIZE
    ) -> Dict[str, Any]:
        """Paginate items using offset-based approach"""
        
        # Validate inputs
        page = max(1, page)
        page_size = max(PaginationConfig.MIN_PAGE_SIZE,
                       min(page_size, PaginationConfig.MAX_PAGE_SIZE))
        
        if not items:
            return {
                'items': [],
                'page': page,
                'page_size': page_size,
                'total': 0,
                'total_pages': 0,
                'has_next': False,
                'has_prev': False
            }
        
        # Calculate pagination
        total = len(items)
        total_pages = (total + page_size - 1) // page_size
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        
        # Get page items
        page_items = items[start_index:end_index]
        
        return {
            'items': page_items,
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1,
            'next_page': page + 1 if page < total_pages else None,
            'prev_page': page - 1 if page > 1 else None
        }


class SeekPagination:
    """Seek-based pagination (for streaming/incremental loading)"""
    
    @staticmethod
    def paginate_seek(
        items: List[Dict],
        seek_value: Optional[Any] = None,
        page_size: int = PaginationConfig.DEFAULT_PAGE_SIZE,
        seek_key: str = 'id'
    ) -> Dict[str, Any]:
        """Paginate using seek-based approach for efficient streaming"""
        
        page_size = max(PaginationConfig.MIN_PAGE_SIZE,
                       min(page_size, PaginationConfig.MAX_PAGE_SIZE))
        
        if not items:
            return {
                'items': [],
                'last_seek': None,
                'has_next': False,
                'count': 0
            }
        
        # Find starting position
        start_index = 0
        if seek_value is not None:
            for i, item in enumerate(items):
                if item.get(seek_key) == seek_value:
                    start_index = i + 1  # Start after seek value
                    break
        
        # Get page items
        end_index = start_index + page_size
        page_items = items[start_index:end_index]
        
        # Generate seek value for next page
        last_seek = None
        if page_items:
            last_seek = page_items[-1].get(seek_key)
        
        has_next = end_index < len(items)
        
        return {
            'items': page_items,
            'last_seek': last_seek,
            'has_next': has_next,
            'count': len(page_items)
        }


class PaginationPrefetcher:
    """Prefetch pagination data to improve performance"""
    
    def __init__(self, cache_manager=None):
        """Initialize prefetcher with optional cache manager"""
        self.cache_manager = cache_manager
        self.prefetch_queue = []
    
    def prefetch_pages(
        self,
        items: List[Dict],
        current_page: int,
        page_size: int,
        prefetch_depth: int = 2
    ) -> Dict[str, List[Dict]]:
        """Prefetch multiple pages around current page"""
        
        prefetched = {}
        
        try:
            # Prefetch next pages
            for i in range(1, prefetch_depth + 1):
                next_page = current_page + i
                result = OffsetPaginator.paginate(items, next_page, page_size)
                if result['items']:
                    prefetched[f'page_{next_page}'] = result['items']
            
            # Prefetch previous pages
            for i in range(1, prefetch_depth + 1):
                prev_page = current_page - i
                if prev_page > 0:
                    result = OffsetPaginator.paginate(items, prev_page, page_size)
                    if result['items']:
                        prefetched[f'page_{prev_page}'] = result['items']
            
            # Cache prefetched data if cache manager available
            if self.cache_manager and prefetched:
                cache_key = f"paginated_prefetch_{current_page}"
                self.cache_manager.set(cache_key, prefetched, 
                                      ttl=PaginationConfig.CACHE_TTL)
                logger.debug(f"Prefetched {len(prefetched)} pages for page {current_page}")
            
            return prefetched
        
        except Exception as e:
            logger.error(f"Prefetching failed: {e}")
            return {}
    
    def get_prefetched_page(self, page: int) -> Optional[List[Dict]]:
        """Retrieve prefetched page from cache"""
        if not self.cache_manager:
            return None
        
        try:
            cache_key = f"paginated_page_{page}"
            return self.cache_manager.get(cache_key)
        except Exception as e:
            logger.debug(f"Prefetch retrieval failed: {e}")
            return None


class PaginationResponse:
    """Standard pagination response formatter"""
    
    @staticmethod
    def format_response(
        items: List[Dict],
        pagination_info: Dict,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Format pagination response with metadata"""
        
        response = {
            'data': items,
            'pagination': pagination_info
        }
        
        if metadata:
            response['meta'] = metadata
        
        return response


class SmartPaginator:
    """Smart paginator that chooses best pagination strategy"""
    
    @staticmethod
    def paginate(
        items: List[Dict],
        strategy: str = 'auto',
        **kwargs
    ) -> Dict[str, Any]:
        """Intelligently paginate items based on dataset size and strategy"""
        
        total_items = len(items)
        
        # Auto-select strategy based on dataset size
        if strategy == 'auto':
            if total_items > 10000:
                strategy = 'cursor'  # Use cursor for large datasets
            elif total_items > 1000:
                strategy = 'seek'  # Use seek for medium datasets
            else:
                strategy = 'offset'  # Use offset for small datasets
        
        # Execute appropriate pagination strategy
        if strategy == 'cursor':
            result = CursorPaginator.paginate_with_cursor(
                items,
                cursor=kwargs.get('cursor'),
                page_size=kwargs.get('page_size', PaginationConfig.DEFAULT_PAGE_SIZE),
                direction=kwargs.get('direction', 'next')
            )
        elif strategy == 'seek':
            result = SeekPagination.paginate_seek(
                items,
                seek_value=kwargs.get('seek_value'),
                page_size=kwargs.get('page_size', PaginationConfig.DEFAULT_PAGE_SIZE),
                seek_key=kwargs.get('seek_key', 'id')
            )
        else:  # offset
            result = OffsetPaginator.paginate(
                items,
                page=kwargs.get('page', 1),
                page_size=kwargs.get('page_size', PaginationConfig.DEFAULT_PAGE_SIZE)
            )
        
        result['strategy'] = strategy
        return result


class PaginationStats:
    """Track pagination statistics"""
    
    def __init__(self):
        self.total_requests = 0
        self.total_items_served = 0
        self.strategy_usage = {
            'offset': 0,
            'cursor': 0,
            'seek': 0
        }
        self.avg_page_size = 0
    
    def record_pagination(self, strategy: str, items_count: int, page_size: int):
        """Record pagination statistics"""
        self.total_requests += 1
        self.total_items_served += items_count
        self.strategy_usage[strategy] = self.strategy_usage.get(strategy, 0) + 1
        self.avg_page_size = self.total_items_served / self.total_requests
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pagination statistics"""
        return {
            'total_requests': self.total_requests,
            'total_items_served': self.total_items_served,
            'avg_items_per_request': round(self.avg_page_size, 2),
            'strategy_usage': self.strategy_usage,
            'preferred_strategy': max(
                self.strategy_usage,
                key=self.strategy_usage.get
            ) if self.strategy_usage else None
        }


# Global pagination stats instance
pagination_stats = PaginationStats()


def paginate_items(
    items: List[Dict],
    page: Optional[int] = None,
    page_size: Optional[int] = None,
    cursor: Optional[str] = None,
    strategy: str = 'auto'
) -> Dict[str, Any]:
    """
    Convenience function for pagination
    
    Args:
        items: List of items to paginate
        page: Page number (for offset pagination)
        page_size: Number of items per page
        cursor: Pagination cursor (for cursor pagination)
        strategy: Pagination strategy ('offset', 'cursor', 'seek', or 'auto')
    
    Returns:
        Paginated response with metadata
    """
    
    page_size = page_size or PaginationConfig.DEFAULT_PAGE_SIZE
    
    # Use smart paginator
    result = SmartPaginator.paginate(
        items,
        strategy=strategy,
        page=page or 1,
        page_size=page_size,
        cursor=cursor
    )
    
    # Record statistics
    pagination_stats.record_pagination(
        result.get('strategy', 'offset'),
        result.get('count', len(result.get('items', []))),
        page_size
    )
    
    return result
