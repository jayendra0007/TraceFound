"""
Type Hints and Constants Module
Centralizes all type definitions and constants used across the application
"""

from typing import Dict, List, Tuple, Optional, Any, Union, Callable
from enum import Enum
from datetime import datetime

# Type aliases for clarity
UserId = int
ItemId = int
ConversationId = int
ClaimId = int

UserDict = Dict[str, Any]
ItemDict = Dict[str, Any]
ClaimDict = Dict[str, Any]
MessageDict = Dict[str, Any]

JsonResponse = Tuple[Dict[str, Any], int]
ValidationResult = Tuple[bool, Optional[str]]
EmailResult = Tuple[bool, Optional[str]]
FileUploadResult = Tuple[Optional[str], Optional[str]]

# Response status enums
class ItemStatus(str, Enum):
    """Item status enumeration"""
    ACTIVE = "active"
    CLAIMED = "claimed"
    RESOLVED = "resolved"
    ARCHIVED = "archived"


class ClaimStatus(str, Enum):
    """Claim status enumeration"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class UserRole(str, Enum):
    """User role enumeration"""
    USER = "user"
    ADMIN = "admin"


class AIDetectionResult(str, Enum):
    """AI detection result enumeration"""
    AUTHENTIC = "authentic"
    AI_GENERATED = "ai_generated"
    UNKNOWN = "unknown"


# Constants
class AppConfig:
    """Application configuration constants"""
    
    # File upload
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    UPLOAD_DIR = 'uploads'
    
    # Email
    EMAIL_OTP_TTL = 600  # 10 minutes
    EMAIL_VERIFICATION_TTL = 3600  # 1 hour
    
    # Validation
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    MIN_USERNAME_LENGTH = 3
    MAX_USERNAME_LENGTH = 50
    MAX_INPUT_LENGTH = 500
    
    # Rate limiting
    RATE_LIMIT_LOGIN = "5 per minute"
    RATE_LIMIT_OTP = "3 per minute"
    RATE_LIMIT_API = "100 per minute"
    
    # Database
    DB_PATH = 'instance/tracefound.db'
    
    # Cache
    CACHE_TTL = 300  # 5 minutes
    
    # Pagination
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100
    
    # Claim code
    CLAIM_CODE_LENGTH = 8


class ErrorMessages:
    """Standardized error messages"""
    
    # Authentication errors
    INVALID_EMAIL = "Invalid email address format"
    EMAIL_REQUIRED = "Email address is required"
    PASSWORD_REQUIRED = "Password is required"
    INVALID_PASSWORD = "Password does not meet security requirements (min 8 chars, upper, lower, digit, special char)"
    EMAIL_EXISTS = "Email address already registered"
    INVALID_CREDENTIALS = "Invalid email or password"
    USER_NOT_FOUND = "User not found"
    NOT_AUTHENTICATED = "Authentication required"
    INSUFFICIENT_PERMISSIONS = "Insufficient permissions"
    
    # Validation errors
    INVALID_INPUT = "Invalid input provided"
    FILE_REQUIRED = "File upload required"
    INVALID_FILE_TYPE = "Invalid file type. Allowed: jpg, jpeg, png, gif, webp"
    FILE_TOO_LARGE = "File size exceeds maximum limit (10MB)"
    INVALID_IMAGE = "Invalid or corrupted image file"
    
    # Item errors
    ITEM_NOT_FOUND = "Item not found"
    ITEM_NOT_OWNED = "You do not have permission to modify this item"
    INVALID_ITEM_TYPE = "Invalid item type specified"
    
    # Claim errors
    CLAIM_NOT_FOUND = "Claim not found"
    INVALID_CLAIM_CODE = "Invalid claim code"
    CLAIM_ALREADY_PROCESSED = "Claim has already been processed"
    
    # Messaging errors
    CONVERSATION_NOT_FOUND = "Conversation not found"
    USER_BLOCKED = "This user has blocked you"
    BLOCK_SELF_ERROR = "Cannot block yourself"
    
    # Server errors
    DATABASE_ERROR = "Database operation failed"
    EMAIL_ERROR = "Failed to send email"
    FILE_OPERATION_ERROR = "File operation failed"
    SERVER_ERROR = "An unexpected server error occurred"


class SuccessMessages:
    """Standardized success messages"""
    
    REGISTRATION_SUCCESS = "Registration successful. Please verify your email."
    LOGIN_SUCCESS = "Login successful"
    LOGOUT_SUCCESS = "Logged out successfully"
    PROFILE_UPDATED = "Profile updated successfully"
    ITEM_CREATED = "Item reported successfully"
    ITEM_UPDATED = "Item updated successfully"
    CLAIM_SUBMITTED = "Claim submitted successfully"
    CLAIM_APPROVED = "Claim approved successfully"
    MESSAGE_SENT = "Message sent successfully"
    PROFILE_PICTURE_UPDATED = "Profile picture updated successfully"


# Email templates mapping
class EmailTemplate(str, Enum):
    """Email template identifiers"""
    
    WELCOME = "welcome"
    EMAIL_VERIFICATION = "email_verification"
    OTP = "otp"
    ITEM_FOUND = "item_found"
    CLAIM_RECEIVED = "claim_received"
    CLAIM_APPROVED = "claim_approved"
    PASSWORD_RESET = "password_reset"


# Database field constraints
class FieldConstraints:
    """Database field constraints"""
    
    # User fields
    USER_EMAIL_MAX_LENGTH = 255
    USER_USERNAME_MAX_LENGTH = 50
    USER_ROLE_MAX_LENGTH = 20
    
    # Item fields
    ITEM_TITLE_MAX_LENGTH = 200
    ITEM_DESCRIPTION_MAX_LENGTH = 2000
    ITEM_CATEGORY_MAX_LENGTH = 50
    ITEM_LOCATION_MAX_LENGTH = 500
    ITEM_STATUS_MAX_LENGTH = 20
    
    # Message fields
    MESSAGE_CONTENT_MAX_LENGTH = 5000
    
    # Claim fields
    CLAIM_CODE_MAX_LENGTH = 20
    CLAIM_PROOF_MAX_LENGTH = 2000
