"""
Validation and Sanitization Utilities
Handles all input validation, email validation, password validation, and input sanitization
"""

import re
import logging
from typing import Tuple, Optional
from backend.types_and_constants import (
    AppConfig,
    ErrorMessages,
    FieldConstraints,
    ValidationResult
)

logger = logging.getLogger(__name__)


class EmailValidator:
    """Email validation utilities"""
    
    # RFC 5322 compliant email regex (simplified)
    EMAIL_PATTERN = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )
    
    @staticmethod
    def is_valid(email: str) -> bool:
        """
        Check if email format is valid.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if email format is valid, False otherwise
        """
        if not email or not isinstance(email, str):
            return False
        
        email = email.strip().lower()
        
        # Check length
        if len(email) > FieldConstraints.USER_EMAIL_MAX_LENGTH:
            return False
        
        # Check format
        return bool(EmailValidator.EMAIL_PATTERN.match(email))
    
    @staticmethod
    def validate(email: str) -> ValidationResult:
        """
        Validate email with detailed error message.
        
        Args:
            email: Email address to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not email:
            return False, ErrorMessages.EMAIL_REQUIRED
        
        if not EmailValidator.is_valid(email):
            return False, ErrorMessages.INVALID_EMAIL
        
        return True, None


class PasswordValidator:
    """Password validation utilities"""
    
    @staticmethod
    def is_valid(password: str) -> bool:
        """
        Check if password meets security requirements.
        
        Requirements:
        - Minimum length: 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character
        
        Args:
            password: Password to validate
            
        Returns:
            True if password meets requirements, False otherwise
        """
        if not password or not isinstance(password, str):
            return False
        
        # Length check
        if len(password) < AppConfig.MIN_PASSWORD_LENGTH:
            return False
        
        if len(password) > AppConfig.MAX_PASSWORD_LENGTH:
            return False
        
        # Character requirements
        has_upper = bool(re.search(r'[A-Z]', password))
        has_lower = bool(re.search(r'[a-z]', password))
        has_digit = bool(re.search(r'[0-9]', password))
        has_special = bool(re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', password))
        
        return has_upper and has_lower and has_digit and has_special
    
    @staticmethod
    def validate(password: str) -> ValidationResult:
        """
        Validate password with detailed error message.
        
        Args:
            password: Password to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not password:
            return False, ErrorMessages.PASSWORD_REQUIRED
        
        if not PasswordValidator.is_valid(password):
            return False, ErrorMessages.INVALID_PASSWORD
        
        return True, None


class InputSanitizer:
    """Input sanitization utilities"""
    
    # HTML tags to remove
    HTML_TAG_PATTERN = re.compile(r'<[^>]+>')
    
    # Script patterns to remove
    SCRIPT_PATTERN = re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL)
    
    @staticmethod
    def sanitize_text(text: str, max_length: int = AppConfig.MAX_INPUT_LENGTH) -> str:
        """
        Sanitize text input by removing HTML and trimming length.
        
        Args:
            text: Text to sanitize
            max_length: Maximum allowed length
            
        Returns:
            Sanitized text
        """
        if not isinstance(text, str):
            return ""
        
        # Remove script tags
        text = InputSanitizer.SCRIPT_PATTERN.sub('', text)
        
        # Remove HTML tags
        text = InputSanitizer.HTML_TAG_PATTERN.sub('', text)
        
        # Trim whitespace
        text = text.strip()
        
        # Limit length
        if len(text) > max_length:
            text = text[:max_length]
        
        return text
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for safe file storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        if not filename or not isinstance(filename, str):
            return "file"
        
        # Remove path separators
        filename = filename.replace('\\', '').replace('/', '')
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"|?*\x00-\x1f]', '', filename)
        
        # Remove leading/trailing spaces and dots
        filename = filename.strip('. ')
        
        # Limit length
        max_length = 200
        if len(filename) > max_length:
            name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
            allowed_name_length = max_length - len(ext) - 1
            filename = name[:allowed_name_length]
            if ext:
                filename += '.' + ext
        
        return filename or "file"
    
    @staticmethod
    def sanitize_html(html_content: str) -> str:
        """
        Sanitize HTML content for safe display.
        
        Args:
            html_content: HTML content to sanitize
            
        Returns:
            Sanitized HTML
        """
        if not isinstance(html_content, str):
            return ""
        
        import html as html_module
        return html_module.escape(html_content)


class UsernameValidator:
    """Username validation utilities"""
    
    # Username pattern: alphanumeric, underscore, hyphen
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')
    
    @staticmethod
    def is_valid(username: str) -> bool:
        """
        Check if username is valid.
        
        Requirements:
        - Length: 3-50 characters
        - Characters: alphanumeric, underscore, hyphen
        
        Args:
            username: Username to validate
            
        Returns:
            True if username is valid, False otherwise
        """
        if not username or not isinstance(username, str):
            return False
        
        username = username.strip()
        
        # Length check
        if len(username) < AppConfig.MIN_USERNAME_LENGTH:
            return False
        
        if len(username) > AppConfig.MAX_USERNAME_LENGTH:
            return False
        
        # Character check
        if not UsernameValidator.USERNAME_PATTERN.match(username):
            return False
        
        return True


class FileValidator:
    """File upload validation utilities"""
    
    @staticmethod
    def is_valid_extension(filename: str) -> bool:
        """
        Check if file extension is allowed.
        
        Args:
            filename: Filename to check
            
        Returns:
            True if extension is allowed, False otherwise
        """
        if not filename or not isinstance(filename, str):
            return False
        
        # Extract extension
        if '.' not in filename:
            return False
        
        extension = filename.rsplit('.', 1)[1].lower()
        
        return extension in AppConfig.ALLOWED_EXTENSIONS
    
    @staticmethod
    def is_valid_size(file_size: int) -> bool:
        """
        Check if file size is within limits.
        
        Args:
            file_size: File size in bytes
            
        Returns:
            True if file size is valid, False otherwise
        """
        if not isinstance(file_size, int) or file_size <= 0:
            return False
        
        return file_size <= AppConfig.MAX_FILE_SIZE
    
    @staticmethod
    def get_file_status(filename: str, file_size: int) -> ValidationResult:
        """
        Get comprehensive file validation result.
        
        Args:
            filename: Filename to validate
            file_size: File size in bytes
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not filename:
            return False, ErrorMessages.FILE_REQUIRED
        
        if not FileValidator.is_valid_extension(filename):
            return False, ErrorMessages.INVALID_FILE_TYPE
        
        if not FileValidator.is_valid_size(file_size):
            return False, ErrorMessages.FILE_TOO_LARGE
        
        return True, None
