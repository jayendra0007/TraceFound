"""
Authentication Blueprint Module
Handles all authentication-related routes: login, register, logout, OTP verification
"""

from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import logging
from typing import Tuple, Optional, Dict, Any
from datetime import datetime, timezone, timedelta

from backend.types_and_constants import ErrorMessages, SuccessMessages, UserRole
from backend.validation_utils import EmailValidator, PasswordValidator, InputSanitizer
from backend.email_utils import EmailSender, EmailTemplates
from backend.helper_utils import TimeUtilities, SecurityUtilities
from backend.decorators import require_login, handle_errors, validate_request_data

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)
limiter = Limiter(key_func=get_remote_address)


class AuthenticationService:
    """Service for handling authentication operations"""
    
    def __init__(self, db):
        """
        Initialize authentication service.
        
        Args:
            db: Database instance
        """
        self.db = db
    
    def authenticate_user(
        self,
        email: str,
        password: str,
        ip_address: str
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email address
            password: User password
            ip_address: Client IP address for logging
            
        Returns:
            Tuple of (success, error_message, user_data)
        """
        # Validate email format
        is_valid, error = EmailValidator.validate(email)
        if not is_valid:
            logger.warning(f"[AUTH] Invalid email format: {email}")
            return False, ErrorMessages.INVALID_EMAIL, None
        
        # Check if password provided
        if not password:
            logger.warning(f"[AUTH] No password provided for: {email}")
            return False, ErrorMessages.PASSWORD_REQUIRED, None
        
        # Get user from database
        try:
            user = self.db.get_user_by_email(email)
        except Exception as e:
            logger.error(f"[AUTH] Database error fetching user {email}: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
        
        if not user:
            logger.warning(f"[AUTH] User not found: {email}")
            return False, ErrorMessages.INVALID_CREDENTIALS, None
        
        # Check if account is blocked
        if user.get("is_blocked") or user.get("status") == "blocked":
            logger.warning(f"[AUTH] Blocked account attempted login: {email}")
            return False, "Your account is blocked.", None
        
        # Check password
        if not user.get("password_hash") or not check_password_hash(user["password_hash"], password):
            logger.warning(f"[AUTH] Invalid password for: {email}")
            
            # Log failed attempt
            try:
                self.db.log_activity(
                    user_id=user.get("id"),
                    action="failed_login_attempt",
                    details=f"Failed login from {ip_address}",
                    ip_address=ip_address
                )
            except Exception as e:
                logger.error(f"[AUTH] Error logging failed attempt: {str(e)}")
            
            return False, ErrorMessages.INVALID_CREDENTIALS, None
        
        logger.info(f"[AUTH] User authenticated: {email}")
        return True, None, user
    
    def create_user(
        self,
        email: str,
        password: str,
        username: str,
        full_name: str,
        role: str = "user"
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Create new user account.
        
        Args:
            email: User email address
            password: User password
            username: Username
            full_name: User's full name
            role: User role (user, admin)
            
        Returns:
            Tuple of (success, error_message, user_data)
        """
        # Validate email
        is_valid, error = EmailValidator.validate(email)
        if not is_valid:
            return False, error, None
        
        # Check email not already registered
        try:
            existing = self.db.get_user_by_email(email)
            if existing:
                logger.warning(f"[AUTH] Email already registered: {email}")
                return False, ErrorMessages.EMAIL_EXISTS, None
        except Exception as e:
            logger.error(f"[AUTH] Error checking existing email: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
        
        # Validate password
        is_valid, error = PasswordValidator.validate(password)
        if not is_valid:
            return False, error, None
        
        # Sanitize inputs
        username = InputSanitizer.sanitize_text(username, max_length=50).strip()
        full_name = InputSanitizer.sanitize_text(full_name, max_length=100).strip()
        
        if not username or not full_name:
            return False, ErrorMessages.INVALID_INPUT, None
        
        # Hash password and create user
        try:
            password_hash = generate_password_hash(password, method='pbkdf2:sha256')
            user = self.db.create_user(
                email=email.lower(),
                password_hash=password_hash,
                username=username,
                full_name=full_name,
                role=role
            )
            
            logger.info(f"[AUTH] User created: {email}")
            return True, None, user
        except Exception as e:
            logger.error(f"[AUTH] Error creating user: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None


@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
@handle_errors
def user_login() -> Any:
    """
    Handle user login with email and password.
    
    - GET: Display login form
    - POST: Authenticate user and send OTP
    
    Returns:
        Rendered template or redirect
    """
    # Check if already logged in
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    
    # Check if OTP verification pending
    if session.get("otp_pending_user_id"):
        return redirect(url_for("verify_otp"))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        
        logger.info(f"[LOGIN_ATTEMPT] Email: {email}")
        
        # Validate inputs
        if not email or not password:
            return render_template(
                'user_login.html',
                error='Email and password are required'
            )
        
        # Import database helper
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        auth_service = AuthenticationService(db)
        
        # Authenticate user
        success, error, user = auth_service.authenticate_user(
            email=email,
            password=password,
            ip_address=request.remote_addr
        )
        
        if not success:
            return render_template('user_login.html', error=error)
        
        # Generate and send OTP
        otp_code = SecurityUtilities.generate_otp()
        user_id = user['id']
        user_name = user.get('full_name', user.get('username', 'User'))
        user_role = user.get('role', 'user')
        
        # Send OTP email
        success, email_error = EmailSender.send(
            to_email=email,
            subject='Your TraceFound Verification Code',
            html_body=EmailTemplates.otp_email(user_name, otp_code)
        )
        
        if not success:
            logger.warning(f"[LOGIN_OTP_SEND_FAILED] User: {email}, Error: {email_error}")
            return render_template(
                'user_login.html',
                error=f"Failed to send verification code: {email_error}"
            )
        
        # Store OTP in session
        session.clear()
        session['otp_pending_user_id'] = user_id
        session['otp_pending_email'] = email
        session['otp_pending_name'] = user_name
        session['otp_pending_role'] = user_role
        session['otp_code'] = otp_code  # For testing only
        
        logger.info(f"[LOGIN_OTP_SENT] User: {email}")
        return redirect(url_for('auth.verify_otp'))
    
    return render_template('user_login.html')


@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
@handle_errors
def verify_otp() -> Any:
    """
    Verify OTP code for login.
    
    - GET: Display OTP verification form
    - POST: Verify OTP and complete login
    
    Returns:
        Rendered template or redirect
    """
    if 'otp_pending_user_id' not in session:
        return redirect(url_for('auth.user_login'))
    
    user_id = session.get('otp_pending_user_id')
    user_email = session.get('otp_pending_email')
    user_name = session.get('otp_pending_name')
    user_role = session.get('otp_pending_role')
    
    if request.method == 'POST':
        otp_code = request.form.get('otp', '').strip()
        
        # Validate OTP
        if not otp_code or len(otp_code) != 6:
            return render_template(
                'verify_otp.html',
                error='Please enter a valid 6-digit code',
                email=user_email
            )
        
        # For testing/development: check session OTP
        session_otp = session.get('otp_code')
        if otp_code != session_otp:
            logger.warning(f"[OTP_VERIFY_FAILED] Invalid OTP for user: {user_id}")
            return render_template(
                'verify_otp.html',
                error='Invalid verification code',
                email=user_email
            )
        
        # OTP verified - clear pending session and set authenticated session
        session.pop('otp_pending_user_id', None)
        session.pop('otp_pending_email', None)
        session.pop('otp_pending_name', None)
        session.pop('otp_pending_role', None)
        session.pop('otp_code', None)
        
        session['user_id'] = str(user_id)
        session['user_name'] = user_name
        session['user_role'] = user_role
        session['user_email'] = user_email
        
        #Log successful login
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        
        try:
            db.update_user(user_id, last_seen=TimeUtilities.utc_now())
            db.log_activity(
                user_id=user_id,
                action='login_success',
                details=f'Successful login from {request.remote_addr}',
                ip_address=request.remote_addr
            )
        except Exception as e:
            logger.error(f"[OTP_VERIFY] Error updating user: {str(e)}")
        
        # Send welcome email
        success, error = EmailSender.send(
            to_email=user_email,
            subject='Welcome back to TraceFound',
            html_body=EmailTemplates.welcome_email(user_name, user_email)
        )
        
        if success:
            logger.info(f"[LOGIN_WELCOME_EMAIL_SENT] User: {user_email}")
        else:
            logger.warning(f"[LOGIN_WELCOME_EMAIL_FAILED] User: {user_email}")
        
        # Redirect based on user role
        if user_role == 'admin':
            return redirect(url_for('admin.dashboard'))
        else:
            return redirect(url_for('items.dashboard'))
    
    return render_template('verify_otp.html', email=user_email)


@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per minute")  
@handle_errors
def register() -> Any:
    """
    Handle user registration.
    
    - GET: Display registration form
    - POST: Create new user account
    
    Returns:
        Rendered template or redirect
    """
    if session.get('user_id'):
        return redirect(url_for('items.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        username = request.form.get('username', '').strip()
        full_name = request.form.get('full_name', '').strip()
        
        logger.info(f"[REGISTRATION_ATTEMPT] Email: {email}")
        
        # Validate inputs
        if not all([email, password, username, full_name]):
            return render_template(
                'user_register.html',
                error='All fields are required'
            )
        
        # Create user
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        auth_service = AuthenticationService(db)
        
        success, error, user = auth_service.create_user(
            email=email,
            password=password,
            username=username,
            full_name=full_name
        )
        
        if not success:
            return render_template('user_register.html', error=error)
        
        # Send welcome email
        success, email_error = EmailSender.send(
            to_email=email,
            subject='Welcome to TraceFound!',
            html_body=EmailTemplates.welcome_email(full_name, email)
        )
        
        if not success:
            logger.warning(f"[REGISTRATION_EMAIL_FAILED] User: {email}, Error: {email_error}")
        
        logger.info(f"[REGISTRATION_SUCCESS] User: {email}")
        
        # Redirect to login with success message
        return render_template(
            'user_login.html',
            success='Registration successful! Please login.'
        )
    
    return render_template('user_register.html')


@auth_bp.route('/logout', methods=['GET', 'POST'])
@require_login
@handle_errors
def logout() -> Any:
    """
    Handle user logout.
    
    Clears session and redirects to home page.
    
    Returns:
        Redirect to home page
    """
    user_id = session.get('user_id')
    user_email = session.get('user_email')
    
    logger.info(f"[LOGOUT] User: {user_email} (ID: {user_id})")
    
    # Log logout activity
    if user_id:
        try:
            from backend.sqlite_wrapper import SQLiteWrapper
            db = SQLiteWrapper()
            db.log_activity(
                user_id=int(user_id),
                action='logout',
                details='User logged out',
                ip_address=request.remote_addr
            )
        except Exception as e:
            logger.error(f"[LOGOUT] Error logging activity: {str(e)}")
    
    # Clear session
    session.clear()
    
    return redirect(url_for('index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
@limiter.limit("3 per minute")
@handle_errors
def forgot_password() -> Any:
    """
    Handle password reset request.
    
    - GET: Display forgot password form
    - POST: Send password reset email
    
    Returns:
        Rendered template
    """
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        
        logger.info(f"[FORGOT_PASSWORD_ATTEMPT] Email: {email}")
        
        # Validate email
        is_valid, error = EmailValidator.validate(email)
        if not is_valid:
            return render_template(
                'forgot_password.html',
                error=ErrorMessages.INVALID_EMAIL
            )
        
        # Check if user exists
        from backend.sqlite_wrapper import SQLiteWrapper
        db = SQLiteWrapper()
        
        try:
            user = db.get_user_by_email(email)
        except Exception as e:
            logger.error(f"[FORGOT_PASSWORD] Database error: {str(e)}")
            return render_template(
                'forgot_password.html',
                error=ErrorMessages.DATABASE_ERROR
            )
        
        if not user:
            # Don't reveal if email exists for security
            return render_template(
                'forgot_password.html',
                success='If an account exists, password reset instructions will be sent.'
            )
        
        # Generate reset token
        reset_token = SecurityUtilities.generate_session_token()
        
        # Store reset token in database with 30-minute expiration
        try:
            expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
            db.create_password_reset_token(
                user_id=user['id'],
                email=email,
                token=reset_token,
                expires_at=expires_at
            )
            logger.info(f"[PASSWORD_RESET_TOKEN_STORED] User: {email}")
        except Exception as e:
            logger.error(f"[PASSWORD_RESET_TOKEN_ERROR] Failed to store token for {email}: {str(e)}")
            return render_template(
                'forgot_password.html',
                error='Failed to process password reset request. Please try again.'
            )
        
        # Send reset email
        success, email_error = EmailSender.send(
            to_email=email,
            subject='Reset Your TraceFound Password',
            html_body=EmailTemplates.password_reset_email(
                user.get('full_name', 'User'),
                f"http://localhost:5000/auth/reset-password?token={reset_token}"
            )
        )
        
        if success:
            logger.info(f"[PASSWORD_RESET_EMAIL_SENT] Email: {email}")
        else:
            logger.warning(f"[PASSWORD_RESET_EMAIL_FAILED] Email: {email}, Error: {email_error}")
        
        return render_template(
            'forgot_password.html',
            success='Password reset instructions have been sent to your email.'
        )
    
    return render_template('forgot_password.html')


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
@handle_errors
def reset_password() -> Any:
    """
    Handle password reset using token from email.
    
    - GET: Display password reset form (validates token)
    - POST: Set new password and mark token as used
    
    Returns:
        Rendered template or redirect
    """
    # Get token from query parameter
    token = request.args.get('token', '').strip()
    
    if not token:
        return render_template(
            'password_reset_success.html',
            error='Invalid or missing reset link.'
        ), 400
    
    # Import database helper
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    
    # Retrieve and validate token
    try:
        token_record = db.get_password_reset_token(token)
    except Exception as e:
        logger.error(f"[PASSWORD_RESET_VALIDATE_ERROR] Error validating token: {str(e)}")
        return render_template(
            'password_reset_success.html',
            error='Failed to validate reset link.'
        ), 500
    
    if not token_record:
        logger.warning(f"[PASSWORD_RESET_INVALID_TOKEN] Invalid or expired token used")
        return render_template(
            'password_reset_success.html',
            error='Password reset link has expired or is invalid. Please request a new one.'
        ), 400
    
    user_id = token_record['user_id']
    user_email = token_record['email']
    
    if request.method == 'POST':
        new_password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        # Validate inputs
        if not new_password or not confirm_password:
            return render_template(
                'password_reset_success.html',
                error='Password and confirmation are required',
                token=token
            )
        
        if new_password != confirm_password:
            return render_template(
                'password_reset_success.html',
                error='Passwords do not match',
                token=token
            )
        
        # Validate password strength
        is_valid, error = PasswordValidator.validate(new_password)
        if not is_valid:
            return render_template(
                'password_reset_success.html',
                error=error,
                token=token
            )
        
        # Hash new password and update user
        try:
            password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
            now = datetime.now(timezone.utc).isoformat()
            
            db.execute("""
                UPDATE users 
                SET password_hash = ?, last_password_change = ?, updated_at = ?
                WHERE id = ?
            """, (password_hash, now, now, user_id))
            
            # Mark token as used
            db.mark_password_reset_token_used(token)
            
            # Log success
            db.log_activity(
                actor=user_email,
                action='password_reset',
                entity_type='user',
                details=f'Password reset completed from {request.remote_addr}'
            )
            
            logger.info(f"[PASSWORD_RESET_SUCCESS] User: {user_email}")
            
            # Send confirmation email
            try:
                # Fetch user full_name
                user = db.get_user_by_id(user_id)
                user_full_name = user.get('full_name', 'User') if user else 'User'
                
                success, send_error = EmailSender.send(
                    to_email=user_email,
                    subject='Your TraceFound Password Has Been Reset',
                    html_body=EmailTemplates.password_reset_success_email(user_full_name)
                )
                if success:
                    logger.info(f"[PASSWORD_RESET_CONFIRMATION_EMAIL_SENT] {user_email}")
                else:
                    logger.warning(f"[PASSWORD_RESET_CONFIRMATION_EMAIL_FAILED] {user_email}: {send_error}")
            except Exception as e:
                logger.warning(f"[PASSWORD_RESET_CONFIRMATION_EMAIL_FAILED] {user_email}: {str(e)}")
            
            return render_template(
                'password_reset_success.html',
                success='Password has been successfully reset. You can now login with your new password.'
            )
        
        except Exception as e:
            logger.error(f"[PASSWORD_RESET_UPDATE_ERROR] Failed to update password for {user_email}: {str(e)}")
            return render_template(
                'password_reset_success.html',
                error='Failed to update password. Please try again.',
                token=token
            ), 500
    
    # GET request - show reset form
    return render_template(
        'password_reset_success.html',
        token=token,
        show_form=True
    )
