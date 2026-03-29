"""
Helper Utilities
Common helper functions for formatting, security, code generation, and utilities
"""

import os
import secrets
import logging
from pathlib import Path
from typing import Optional, List, Tuple
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
from backend.types_and_constants import AppConfig, FieldConstraints
from backend.validation_utils import InputSanitizer

logger = logging.getLogger(__name__)


class TimeUtilities:
    """Time and datetime utilities"""
    
    @staticmethod
    def utc_now() -> str:
        """
        Get current UTC time as ISO format string.
        
        Returns:
            ISO format datetime string
        """
        return datetime.now(timezone.utc).isoformat()
    
    @staticmethod
    def utc_now_datetime() -> datetime:
        """
        Get current UTC datetime object.
        
        Returns:
            datetime object in UTC
        """
        return datetime.now(timezone.utc)


class FormatUtilities:
    """Data formatting utilities"""
    
    @staticmethod
    def format_count(value: int) -> str:
        """
        Format integer with thousand separators.
        
        Args:
            value: Number to format
            
        Returns:
            Formatted number string
        """
        if not isinstance(value, int):
            return "0"
        
        return f"{abs(value):,}"
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """
        Format file size in human-readable format.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            Human-readable size string
        """
        if not isinstance(size_bytes, int) or size_bytes < 0:
            return "0 B"
        
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        size = float(size_bytes)
        unit_index = 0
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        
        return f"{size:.2f} {units[unit_index]}"


class SecurityUtilities:
    """Security-related utilities"""
    
    @staticmethod
    def generate_claim_code() -> str:
        """
        Generate secure random claim code.
        
        Format: 8 alphanumeric characters
        
        Returns:
            Random claim code
        """
        return secrets.token_urlsafe(6)[:AppConfig.CLAIM_CODE_LENGTH].upper()
    
    @staticmethod
    def generate_otp() -> str:
        """
        Generate random 6-digit OTP.
        
        Returns:
            6-digit OTP code
        """
        return ''.join(secrets.choice('0123456789') for _ in range(6))
    
    @staticmethod
    def generate_session_token() -> str:
        """
        Generate secure session token.
        
        Returns:
            Secure random token
        """
        return secrets.token_urlsafe(32)


class FileUtilities:
    """File handling utilities"""
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """
        Extract file extension from filename.
        
        Args:
            filename: Filename to process
            
        Returns:
            File extension (lowercase) without dot, or empty string
        """
        if not filename or '.' not in filename:
            return ""
        
        return filename.rsplit('.', 1)[1].lower()
    
    @staticmethod
    def generate_safe_filename(original_filename: str) -> str:
        """
        Generate safe filename for storage.
        
        Args:
            original_filename: Original filename
            
        Returns:
            Safe filename with timestamp
        """
        from backend.validation_utils import InputSanitizer
        
        sanitized = InputSanitizer.sanitize_filename(original_filename)
        extension = FileUtilities.get_file_extension(original_filename)
        
        # Add timestamp for uniqueness
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if extension:
            return f"{timestamp}_{sanitized}.{extension}"
        else:
            return f"{timestamp}_{sanitized}"
    
    @staticmethod
    def ensure_upload_directory_exists() -> Path:
        """
        Ensure upload directory exists, create if needed.
        
        Returns:
            Path object to upload directory
        """
        upload_dir = Path(AppConfig.UPLOAD_DIR)
        upload_dir.mkdir(exist_ok=True)
        return upload_dir
    
    @staticmethod
    def delete_file_safely(file_path: str) -> bool:
        """
        Safely delete a file if it exists.
        
        Args:
            file_path: Path to file to delete
            
        Returns:
            True if deleted, False otherwise
        """
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
                logger.info(f"File deleted: {file_path}")
                return True
        except Exception as e:
            logger.error(f"Failed to delete file {file_path}: {e}")
        
        return False


class ConfigUtilities:
    """Configuration utilities"""
    
    @staticmethod
    def get_config(key: str, default: str = "") -> str:
        """
        Get configuration value from environment variables.
        
        Args:
            key: Environment variable name
            default: Default value if not set
            
        Returns:
            Configuration value
        """
        value = os.environ.get(key, default).strip()
        return value if value else default
    
    @staticmethod
    def is_production() -> bool:
        """
        Check if running in production mode.
        
        Returns:
            True if in production, False otherwise
        """
        env = os.environ.get('FLASK_ENV', 'development').lower()
        return env == 'production'
    
    @staticmethod
    def is_debug_mode() -> bool:
        """
        Check if running in debug mode.
        
        Returns:
            True if in debug mode, False otherwise
        """
        debug = os.environ.get('FLASK_DEBUG', 'false').lower()
        return debug in ('true', '1', 'yes', 'on')


class CodeUtilities:
    """Code generation utilities"""
    
    @staticmethod
    def generate_random_string(length: int = 10, charset: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') -> str:
        """
        Generate random string of specified length.
        
        Args:
            length: Length of string to generate
            charset: Characters to choose from
            
        Returns:
            Random string
        """
        if length <= 0:
            return ""
        
        return ''.join(secrets.choice(charset) for _ in range(length))
    
    @staticmethod
    def generate_user_id_prefix() -> str:
        """
        Generate random prefix for user identifiers.
        
        Returns:
            Random 4-character prefix
        """
        return CodeUtilities.generate_random_string(4, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')


class DataValidationUtilities:
    """Data validation utilities"""
    
    @staticmethod
    def validate_json_structure(data: dict, required_fields: List[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate JSON structure has all required fields.
        
        Args:
            data: Dictionary to validate
            required_fields: List of required field names
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(data, dict):
            return False, "Invalid data format"
        
        missing_fields = [field for field in required_fields if field not in data or data[field] is None]
        
        if missing_fields:
            return False, f"Missing required fields: {', '.join(missing_fields)}"
        
        return True, None
    
    @staticmethod
    def validate_pagination_params(page: int, page_size: int) -> Tuple[int, int]:
        """
        Validate and normalize pagination parameters.
        
        Args:
            page: Page number
            page_size: Items per page
            
        Returns:
            Tuple of (normalized_page, normalized_page_size)
        """
        from backend.types_and_constants import PaginationConfig
        
        # Ensure page is positive
        page = max(1, int(page) if isinstance(page, (int, str)) else 1)
        
        # Ensure page_size is within limits
        default_size = 20
        max_size = 100
        page_size = max(1, min(int(page_size) if isinstance(page_size, (int, str)) else default_size, max_size))
        
        return page, page_size


class CsvUtilities:
    """CSV export utilities"""
    
    @staticmethod
    def create_csv_response_headers(filename: str) -> dict:
        """
        Create headers for CSV file download response.
        
        Args:
            filename: Desired filename for download
            
        Returns:
            Dictionary of response headers
        """
        safe_name = InputSanitizer.sanitize_filename(filename)
        return {
            'Content-Disposition': f'attachment; filename="{safe_name}.csv"',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    
    @staticmethod
    def format_csv_row(data: List[str]) -> str:
        """
        Format data as CSV row.
        
        Args:
            data: List of values to format
            
        Returns:
            CSV formatted row string
        """
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(data)
        return output.getvalue().rstrip('\r\n')
