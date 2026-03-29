"""
Authentication and Security Decorators
Provides decorators for authentication, authorization, and rate limiting
"""

import logging
from functools import wraps
from typing import Callable, Optional
from flask import session, redirect, url_for, jsonify, request
from backend.types_and_constants import ErrorMessages, UserRole

logger = logging.getLogger(__name__)


def require_login(f: Callable) -> Callable:
    """
    Decorator to require user login for a route.
    
    Redirects to login page if user is not authenticated.
    
    Usage:
        @app.route('/dashboard')
        @require_login
        def dashboard():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            logger.warning(f"Unauthorized access attempt to {request.path}")
            
            if request.headers.get('Accept') == 'application/json':
                return jsonify({'error': ErrorMessages.NOT_AUTHENTICATED}), 401
            
            return redirect(url_for('login', next=request.url))
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_admin(f: Callable) -> Callable:
    """
    Decorator to require admin role for a route.
    
    Redirects or returns 403 if user is not admin.
    
    Usage:
        @app.route('/admin/dashboard')
        @require_admin
        def admin_dashboard():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            logger.warning(f"Unauthorized access attempt to {request.path}")
            
            if request.headers.get('Accept') == 'application/json':
                return jsonify({'error': ErrorMessages.NOT_AUTHENTICATED}), 401
            
            return redirect(url_for('login', next=request.url))
        
        user = session.get('user', {})
        if user.get('role') != UserRole.ADMIN:
            logger.warning(f"Admin access attempt by non-admin user {user.get('id')}")
            
            if request.headers.get('Accept') == 'application/json':
                return jsonify({'error': ErrorMessages.INSUFFICIENT_PERMISSIONS}), 403
            
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_json(f: Callable) -> Callable:
    """
    Decorator to require Content-Type: application/json.
    
    Returns 400 if request is not JSON.
    
    Usage:
        @app.route('/api/items', methods=['POST'])
        @require_json
        def create_item():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            return jsonify({'error': 'Content-Type must be application/json'}), 400
        
        return f(*args, **kwargs)
    
    return decorated_function


def handle_errors(f: Callable) -> Callable:
    """
    Decorator to handle exceptions and return JSON error responses.
    
    Usage:
        @app.route('/api/items')
        @handle_errors
        def get_items():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            logger.error(f"ValueError in {f.__name__}: {str(e)}")
            return jsonify({'error': str(e)}), 400
        except KeyError as e:
            logger.error(f"KeyError in {f.__name__}: {str(e)}")
            return jsonify({'error': f'Missing required field: {str(e)}'}), 400
        except PermissionError as e:
            logger.error(f"PermissionError in {f.__name__}: {str(e)}")
            return jsonify({'error': ErrorMessages.INSUFFICIENT_PERMISSIONS}), 403
        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {str(e)}", exc_info=True)
            return jsonify({'error': ErrorMessages.SERVER_ERROR}), 500
    
    return decorated_function


class RoleRequired:
    """
    Decorator class for role-based access control.
    
    Usage:
        @RoleRequired(UserRole.ADMIN)
        def admin_only():
            ...
        
        @RoleRequired([UserRole.ADMIN, UserRole.MODERATOR])
        def admin_or_moderator():
            ...
    """
    
    def __init__(self, roles):
        """
        Initialize role requirement.
        
        Args:
            roles: Single role string or list of role strings
        """
        self.roles = roles if isinstance(roles, list) else [roles]
    
    def __call__(self, f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                logger.warning(f"Unauthorized access attempt to {request.path}")
                return jsonify({'error': ErrorMessages.NOT_AUTHENTICATED}), 401
            
            user = session.get('user', {})
            user_role = user.get('role')
            
            if user_role not in self.roles:
                logger.warning(f"Insufficient permissions for user {user.get('id')}: required {self.roles}")
                return jsonify({'error': ErrorMessages.INSUFFICIENT_PERMISSIONS}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function


class OwnershipRequired:
    """
    Decorator to check if user owns a resource.
    
    Usage:
        @OwnershipRequired('item_id', 'items', 'user_id')
        def edit_item(item_id):
            ...
    """
    
    def __init__(self, param_name: str, table_name: str, owner_field: str = 'user_id'):
        """
        Initialize ownership check.
        
        Args:
            param_name: Route parameter name (e.g., 'item_id')
            table_name: Database table name
            owner_field: Field name that contains owner ID
        """
        self.param_name = param_name
        self.table_name = table_name
        self.owner_field = owner_field
    
    def __call__(self, f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                logger.warning(f"Unauthorized access attempt to {request.path}")
                return jsonify({'error': ErrorMessages.NOT_AUTHENTICATED}), 401
            
            current_user_id = session.get('user', {}).get('id')
            resource_id = kwargs.get(self.param_name)
            
            if not resource_id:
                return jsonify({'error': 'Resource ID not provided'}), 400
            
            # Get database and check ownership
            from backend.sqlite_wrapper import SQLiteWrapper
            db = SQLiteWrapper()
            
            try:
                # Query resource
                query = f"SELECT {self.owner_field} FROM {self.table_name} WHERE id = ?"
                result = db.execute_query(query, (resource_id,), fetch_one=True)
                
                if not result:
                    return jsonify({'error': 'Resource not found'}), 404
                
                if result[0] != current_user_id:
                    logger.warning(f"Unauthorized resource access by user {current_user_id}")
                    return jsonify({'error': ErrorMessages.INSUFFICIENT_PERMISSIONS}), 403
                
                return f(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error checking ownership: {str(e)}")
                return jsonify({'error': ErrorMessages.SERVER_ERROR}), 500
        
        return decorated_function


def log_action(action_type: str, details_kwargs: Optional[list] = None):
    """
    Decorator to log user actions.
    
    Usage:
        @log_action('item_created', ['title', 'category'])
        def create_item():
            ...
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                result = f(*args, **kwargs)
                
                # Log the action
                if 'user' in session:
                    user_id = session['user'].get('id')
                    from backend.sqlite_wrapper import SQLiteWrapper
                    db = SQLiteWrapper()
                    
                    # Extract details if provided
                    details = None
                    if details_kwargs and isinstance(result, dict):
                        details = {key: result.get(key) for key in details_kwargs}
                    
                    db.log_activity(
                        user_id=user_id,
                        action=action_type,
                        details=str(details) if details else '',
                        ip_address=request.remote_addr
                    )
                
                return result
            except Exception as e:
                logger.error(f"Error in action logging: {str(e)}")
                return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator


def validate_request_data(*required_fields):
    """
    Decorator to validate required fields in POST/PUT requests.
    
    Usage:
        @app.route('/api/items', methods=['POST'])
        @validate_request_data('title', 'description', 'category')
        def create_item():
            ...
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 400
            
            data = request.get_json()
            
            if not isinstance(data, dict):
                return jsonify({'error': 'Invalid request data'}), 400
            
            missing_fields = [field for field in required_fields if field not in data or data[field] is None]
            
            if missing_fields:
                return jsonify({'error': f"Missing required fields: {', '.join(missing_fields)}"}), 400
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator
