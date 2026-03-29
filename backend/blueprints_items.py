"""
Items Management Blueprint Module
Handles lost and found items: creation, editing, viewing, browsing
"""

from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify, send_file
from werkzeug.utils import secure_filename
import logging
from typing import Tuple, Optional, Dict, Any, List
from datetime import datetime

from backend.types_and_constants import ItemStatus, ErrorMessages, SuccessMessages, AppConfig
from backend.validation_utils import InputSanitizer, FileValidator
from backend.helper_utils import (
    TimeUtilities, FileUtilities, FormatUtilities, 
    DataValidationUtilities, CsvUtilities
)
from backend.decorators import require_login, handle_errors, validate_request_data
from backend.email_utils import EmailSender, EmailTemplates

logger = logging.getLogger(__name__)
items_bp = Blueprint('items', __name__)


class ItemsService:
    """Service for handling items operations"""
    
    def __init__(self, db):
        """
        Initialize items service.
        
        Args:
            db: Database instance
        """
        self.db = db
    
    def create_item(
        self,
        user_id: int,
        item_type: str,
        title: str,
        description: str,
        category: str,
        location: str,
        date: str,
        image_path: Optional[str] = None
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Create a new lost or found item.
        
        Args:
            user_id: User ID creating the item
            item_type: 'lost' or 'found'
            title: Item title
            description: Item description
            category: Item category
            location: Location item was lost/found
            date: Date item was lost/found
            image_path: Optional path to item image
            
        Returns:
            Tuple of (success, error_message, item_data)
        """
        # Validate item type
        if item_type not in ['lost', 'found']:
            return False, "Invalid item type", None
        
        # Sanitize inputs
        title = InputSanitizer.sanitize_text(title, max_length=200).strip()
        description = InputSanitizer.sanitize_text(description, max_length=2000).strip()
        category = InputSanitizer.sanitize_text(category, max_length=50).strip()
        location = InputSanitizer.sanitize_text(location, max_length=500).strip()
        
        # Validate required fields
        if not all([title, description, category, location, date]):
            return False, "All fields are required", None
        
        try:
            if item_type == 'lost':
                item = self.db.create_lost_item(
                    user_id=user_id,
                    title=title,
                    description=description,
                    category=category,
                    location=location,
                    date_lost=date,
                    image_path=image_path or ''
                )
                logger.info(f"[ITEMS] Lost item created: {item.get('id')} by user: {user_id}")
            else:
                item = self.db.create_found_item(
                    user_id=user_id,
                    title=title,
                    description=description,
                    category=category,
                    location_found=location,
                    date_found=date,
                    image_path=image_path or ''
                )
                logger.info(f"[ITEMS] Found item created: {item.get('id')} by user: {user_id}")
            
            return True, None, item
        except Exception as e:
            logger.error(f"[ITEMS] Error creating item: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
    
    def update_item(
        self,
        item_id: int,
        item_type: str,
        user_id: int,
        **kwargs: Any
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Update an existing item.
        
        Args:
            item_id: Item ID
            item_type: 'lost' or 'found'
            user_id: User ID (for ownership check)
            **kwargs: Fields to update
            
        Returns:
            Tuple of (success, error_message, item_data)
        """
        try:
            # Get current item
            if item_type == 'lost':
                item = self.db.get_lost_item(item_id)
            else:
                item = self.db.get_found_item(item_id)
            
            if not item:
                return False, ErrorMessages.ITEM_NOT_FOUND, None
            
            # Check ownership
            if item.get('user_id') != user_id:
                return False, ErrorMessages.ITEM_NOT_OWNED, None
            
            # Sanitize update fields
            sanitized_updates = {}
            for key, value in kwargs.items():
                if isinstance(value, str):
                    sanitized_updates[key] = InputSanitizer.sanitize_text(value)
                else:
                    sanitized_updates[key] = value
            
            # Update item
            if item_type == 'lost':
                self.db.update_lost_item(item_id, **sanitized_updates)
            else:
                self.db.update_found_item(item_id, **sanitized_updates)
            
            logger.info(f"[ITEMS] Item updated: {item_id} by user: {user_id}")
            return True, None, sanitized_updates
        except Exception as e:
            logger.error(f"[ITEMS] Error updating item: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
    
    def get_user_items(
        self,
        user_id: int,
        item_type: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all items for a user.
        
        Args:
            user_id: User ID
            item_type: Optional 'lost' or 'found' filter
            status: Optional status filter
            
        Returns:
            List of items
        """
        try:
            items = []
            
            if item_type in [None, 'lost']:
                lost_items = self.db.get_lost_items({'user_id': user_id})
                items.extend(lost_items or [])
            
            if item_type in [None, 'found']:
                found_items = self.db.get_found_items({'user_id': user_id})
                items.extend(found_items or [])
            
            # Filter by status if provided
            if status:
                items = [item for item in items if item.get('status') == status]
            
            return items
        except Exception as e:
            logger.error(f"[ITEMS] Error getting user items: {str(e)}")
            return []
    
    def search_items(
        self,
        category: Optional[str] = None,
        location: Optional[str] = None,
        item_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Dict[str, Any]], int, int]:
        """
        Search for items with filters.
        
        Args:
            category: Item category filter
            location: Location filter
            item_type: 'lost' or 'found'
            page: Page number
            page_size: Items per page
            
        Returns:
            Tuple of (items, total_count, total_pages)
        """
        try:
            filters = {}
            
            if category:
                filters['category'] = category.lower()
            
            if item_type == 'lost':
                all_items = self.db.get_lost_items(filters) or []
            elif item_type == 'found':
                all_items = self.db.get_found_items(filters) or []
            else:
                all_items = (self.db.get_lost_items(filters) or []) + (self.db.get_found_items(filters) or [])
            
            # Filter by location if provided
            if location:
                location_lower = location.lower()
                all_items = [
                    item for item in all_items
                    if location_lower in item.get('location', '').lower() or
                    location_lower in item.get('location_found', '').lower()
                ]
            
            # Paginate results
            total_count = len(all_items)
            total_pages = (total_count + page_size - 1) // page_size
            
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            paginated_items = all_items[start_idx:end_idx]
            
            return paginated_items, total_count, total_pages
        except Exception as e:
            logger.error(f"[ITEMS] Error searching items: {str(e)}")
            return [], 0, 0


@items_bp.route('/dashboard')
@require_login
@handle_errors
def dashboard() -> str:
    """
    Display user dashboard with summary and recent items.
    
    Returns:
        Rendered dashboard template
    """
    user_id = int(session.get('user_id'))
    user_name = session.get('user_name', 'User')
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ItemsService(db)
    
    # Get user's items
    user_items = service.get_user_items(user_id)
    
    # Get statistics
    lost_count = len([i for i in user_items if 'lost' in i.get('title', '').lower()])
    found_count = len([i for i in user_items if 'found' in i.get('title', '').lower()])
    
    return render_template(
        'user_dashboard.html',
        user_name=user_name,
        total_items=len(user_items),
        lost_count=lost_count,
        found_count=found_count,
        recent_items=user_items[-5:]
    )


@items_bp.route('/report-lost', methods=['GET', 'POST'])
@require_login
@handle_errors
def report_lost() -> Any:
    """
    Handle lost item report creation.
    
    - GET: Display report form
    - POST: Create lost item report
    
    Returns:
        Rendered template or redirect
    """
    user_id = int(session.get('user_id'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        date_lost = request.form.get('date_lost', '').strip()
        
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            is_valid, error = FileValidator.get_file_status(file.filename, len(file.read()))
            if not is_valid:
                return render_template('report_lost.html', error=error)
            
            # Save file
            file.seek(0)
            safe_filename = FileUtilities.generate_safe_filename(file.filename)
            upload_dir = FileUtilities.ensure_upload_directory_exists()
            image_path = str(upload_dir / safe_filename)
            file.save(image_path)
        
        # Create item
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        service = ItemsService(db)
        
        success, error, item = service.create_item(
            user_id=user_id,
            item_type='lost',
            title=title,
            description=description,
            category=category,
            location=location,
            date=date_lost,
            image_path=image_path
        )
        
        if not success:
            return render_template('report_lost.html', error=error)
        
        logger.info(f"[REPORT_LOST] Item reported: {item.get('id')} by user: {user_id}")
        return redirect(url_for('items.dashboard'))
    
    return render_template('report_lost.html')


@items_bp.route('/report-found', methods=['GET', 'POST'])
@require_login
@handle_errors
def report_found() -> Any:
    """
    Handle found item report creation.
    
    - GET: Display report form  
    - POST: Create found item report
    
    Returns:
        Rendered template or redirect
    """
    user_id = int(session.get('user_id'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        date_found = request.form.get('date_found', '').strip()
        
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            is_valid, error = FileValidator.get_file_status(file.filename, len(file.read()))
            if not is_valid:
                return render_template('report_found.html', error=error)
            
            # Save file
            file.seek(0)
            safe_filename = FileUtilities.generate_safe_filename(file.filename)
            upload_dir = FileUtilities.ensure_upload_directory_exists()
            image_path = str(upload_dir / safe_filename)
            file.save(image_path)
        
        # Create item
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        service = ItemsService(db)
        
        success, error, item = service.create_item(
            user_id=user_id,
            item_type='found',
            title=title,
            description=description,
            category=category,
            location=location,
            date=date_found,
            image_path=image_path
        )
        
        if not success:
            return render_template('report_found.html', error=error)
        
        logger.info(f"[REPORT_FOUND] Item reported: {item.get('id')} by user: {user_id}")
        return redirect(url_for('items.dashboard'))
    
    return render_template('report_found.html')


@items_bp.route('/browse')
@handle_errors
def browse() -> str:
    """
    Browse lost and found items with filters and search.
    
    Returns:
        Rendered browse template
    """
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category')
    location = request.args.get('location')
    item_type = request.args.get('type')  # 'lost' or 'found'
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ItemsService(db)
    
    # Search for items
    items, total_count, total_pages = service.search_items(
        category=category,
        location=location,
        item_type=item_type,
        page=page,
        page_size=20
    )
    
    return render_template(
        'browse_items.html',
        items=items,
        current_page=page,
        total_pages=total_pages,
        total_count=total_count,
        category=category,
        location=location,
        item_type=item_type
    )


@items_bp.route('/item/<item_type>/<int:item_id>')
@handle_errors
def view_item(item_type: str, item_id: int) -> str:
    """
    View item details.
    
    Args:
        item_type: 'lost' or 'found'
        item_id: Item ID
        
    Returns:
        Rendered item detail template
    """
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    
    if item_type == 'lost':
        item = db.get_lost_item(item_id)
    else:
        item = db.get_found_item(item_id)
    
    if not item:
        return render_template('404.html'), 404
    
    return render_template(
        'view_item.html',
        item=item,
        item_type=item_type
    )


@items_bp.route('/item/<item_type>/<int:item_id>/edit', methods=['GET', 'POST'])
@require_login
@handle_errors
def edit_item(item_type: str, item_id: int) -> Any:
    """
    Edit item details.
    
    Args:
        item_type: 'lost' or 'found'
        item_id: Item ID
        
    Returns:
        Rendered template or redirect
    """
    user_id = int(session.get('user_id'))
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ItemsService(db)
    
    # Get item
    if item_type == 'lost':
        item = db.get_lost_item(item_id)
    else:
        item = db.get_found_item(item_id)
    
    if not item:
        return render_template('404.html'), 404
    
    # Check ownership
    if item.get('user_id') != user_id:
        return render_template('403.html'), 403
    
    if request.method == 'POST':
        updates = {
            'title': request.form.get('title', '').strip(),
            'description': request.form.get('description', '').strip(),
            'category': request.form.get('category', '').strip(),
            'location': request.form.get('location', '').strip(),
        }
        
        success, error, _ = service.update_item(
            item_id=item_id,
            item_type=item_type,
            user_id=user_id,
            **updates
        )
        
        if not success:
            return render_template('edit_item.html', item=item, item_type=item_type, error=error)
        
        return redirect(url_for('items.view_item', item_type=item_type, item_id=item_id))
    
    return render_template('edit_item.html', item=item, item_type=item_type)
