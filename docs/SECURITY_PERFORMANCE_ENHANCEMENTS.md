# TraceFound Security & Performance Enhancement Plan

## Overview
Comprehensive security hardening and performance optimization for MongoDB integration.

---

## 1. RATE LIMITING (Critical Security Issue)

### Current Issue
❌ No rate limiting on login attempts - brute force vulnerability

### Solution: Implement Login Rate Limiting

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://",
)

# Apply to login routes
@app.post("/user-login")
@limiter.limit("5 per minute")  # Max 5 login attempts per minute
def user_login():
    # ... existing code ...
    pass

@app.post("/admin-login")  
@limiter.limit("5 per minute")  # Max 5 login attempts per minute
def admin_login():
    # ... existing code ...
    pass
```

### Implementation Status
- [ ] Apply rate limiting to `/user-login`
- [ ] Apply rate limiting to `/admin-login`
- [ ] Add rate limiting to password reset endpoint
- [ ] Add rate limiting to registration endpoint
- [ ] Log rate limit violations for security monitoring

---

## 2. FILE UPLOAD SECURITY (Critical)

### Current Issue
❌ No file size validation
❌ No MIME type validation
❌ Potential arbitrary file upload vulnerability

### Solution: Enhanced File Upload Validation

```python
def _validate_upload_file(file) -> tuple[bool, str]:
    """Validate uploaded file for security"""
    
    # Check file exists
    if not file or file.filename == '':
        return False, "No file selected"
    
    # Check file size (5MB max)
    if file.content_length > 5 * 1024 * 1024:
        return False, "File size exceeds 5MB limit"
    
    # Validate file extension
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions:
        return False, f"File type '{file_ext}' not allowed. Use: JPG, PNG, GIF, WebP"
    
    # Validate MIME type
    allowed_mimes = {
        'image/jpeg': ['.jpg', '.jpeg'],
        'image/png': ['.png'],
        'image/gif': ['.gif'],
        'image/webp': ['.webp']
    }
    
    mime_type = file.content_type
    if mime_type not in allowed_mimes:
        return False, f"Invalid file type: {mime_type}"
    
    if file_ext not in allowed_mimes.get(mime_type, []):
        return False, "File extension doesn't match MIME type"
    
    return True, ""


# Usage in routes
@app.post("/report-lost-item")
@require_login
def report_lost_item():
    picture = request.files.get("picture")
    
    if picture:
        is_valid, error = _validate_upload_file(picture)
        if not is_valid:
            return jsonify({"error": error}), 400
```

### Implementation Status
- [ ] Add `_validate_upload_file()` function
- [ ] Apply to all file upload endpoints
- [ ] Add file cleanup on account deletion
- [ ] Implement scan for corrupted files

---

## 3. AI IMAGE DETECTION - BALANCED APPROACH (High)

### Current Issue
⚠️ Too strict - requires EXIF metadata (rejects legitimate images)
⚠️ Can be bypassed by adding fake EXIF data
⚠️ Usability problem - Google Images, screenshots rejected

### Solution: Multi-Layer Detection Strategy

```python
def _detect_ai_generated_image(image_path: str) -> tuple[bool, str]:
    """
    Multi-layer AI detection with balanced security/usability
    
    Returns: (is_ai, reason_if_ai)
    """
    try:
        with Image.open(image_path) as img:
            # Layer 1: Check for AI markers in EXIF
            exif_data = img._getexif() or {}
            ai_keywords = ['midjourney', 'dall-e', 'firefly', 'stable', 'ai', 'generated']
            
            for key, value in exif_data.items():
                if isinstance(value, str) and any(kw in value.lower() for kw in ai_keywords):
                    return True, f"AI marker detected in metadata: {value}"
            
            # Layer 2: Check image dimensions (AI-generated images often use standard dimensions)
            width, height = img.size
            suspicious_dimensions = {
                (512, 512), (768, 768), (1024, 1024), (1024, 576), (1536, 1024)
            }
            dimension_score = 1 if (width, height) in suspicious_dimensions else 0
            
            # Layer 3: Check for genuine camera EXIF (increases trust score)
            camera_brands = {
                'Canon', 'Nikon', 'Sony', 'Fujifilm', 'Pentax', 'Olympus',
                'Apple', 'iPhone', 'Samsung', 'Google Pixel', 'Motorola', 'OnePlus', 'Huawei'
            }
            has_camera_exif = any(brand in str(exif_data) for brand in camera_brands)
            camera_score = -2 if has_camera_exif else 0
            
            # Layer 4: Analyze image characteristics (requires numpy)
            if HAS_NUMPY:
                array = np.array(img)
                
                # Check for compression artifacts (AI images often have fewer artifacts)
                # This is a heuristic - genuine photos have more compression noise
                entropy = _calculate_entropy(array)
                entropy_score = 0 if entropy > 5.5 else 1
                
                # Check color distribution (AI images often have smoother gradients)
                color_variance = _calculate_color_variance(array)
                color_score = 0 if color_variance > 1000 else 0.5
                
                # Calculate total score
                ai_score = dimension_score + entropy_score + color_score + camera_score
            else:
                ai_score = dimension_score + camera_score
            
            # Decision logic
            if ai_score >= 2:
                return True, f"High confidence AI generation detected (score: {ai_score:.1f})"
            elif has_camera_exif:
                return False, "Camera EXIF detected - likely genuine photograph"
            elif ai_score >= 1:
                # Medium suspicion - log for review but allow
                logger.warning(f"Medium AI suspicion for image {image_path} (score: {ai_score:.1f})")
                return False, ""
            else:
                return False, ""
    
    except Exception as e:
        logger.error(f"Error analyzing image: {e}")
        # On error, allow upload but log for investigation
        return False, ""


def _calculate_entropy(array):
    """Calculate Shannon entropy of image (measures randomness)"""
    from collections import Counter
    pixels = array.flatten()
    pixel_counts = Counter(pixels)
    total = len(pixels)
    entropy = -sum((count/total) * np.log2(count/total) for count in pixel_counts.values())
    return entropy


def _calculate_color_variance(array):
    """Calculate color variance (AI images often have lower variance)"""
    if len(array.shape) == 3:  # Color image
        return np.var(array)
    else:  # Grayscale
        return np.var(array)
```

### Implementation Status
- [ ] Replace strict EXIF check with balanced detection
- [ ] Add entropy and color analysis
- [ ] Store AI detection results in database for analysis
- [ ] Create admin dashboard to review flagged images
- [ ] Allow users to appeal AI detection results
- [ ] Monitor false positive rate

---

## 4. INPUT VALIDATION & SANITIZATION (High)

### Current Implementation
```python
def _sanitize_input(text: str) -> str:
    """Basic HTML sanitization"""
    if not text:
        return ""
    return text.replace("<", "&lt;").replace(">", "&gt;")
```

### Enhanced Implementation

```python
import html
from urllib.parse import quote, unquote

def _sanitize_input(text: str, max_length: int = 500) -> str:
    """Enhanced input sanitization"""
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace("\x00", "")
    
    # HTML escape to prevent XSS
    text = html.escape(text)
    
    # Remove control characters (except newlines, tabs)
    text = ''.join(c for c in text if ord(c) >= 32 or c in '\n\t\r')
    
    # Limit length
    text = text[:max_length]
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def _validate_email(email: str) -> tuple[bool, str]:
    """Enhanced email validation"""
    if not email or len(email) > 255:
        return False, "Invalid email address"
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"
    
    # Check for common typos
    suspicious_domains = {'gmial.com', 'yahooo.com', 'hotmial.com'}
    domain = email.split('@')[1]
    if domain in suspicious_domains:
        return False, f"Did you mean @{domain.replace('iail', 'ail').replace('oo', 'o')}?"
    
    return True, ""


def _validate_password(password: str) -> tuple[bool, str]:
    """Existing password validation - already good"""
    if len(password) < 8:
        return (False, "Password must be at least 8 characters long.")
    
    if not any(c.isupper() for c in password):
        return (False, "Password must contain at least one uppercase letter.")
    
    if not any(c.isdigit() for c in password):
        return (False, "Password must contain at least one number.")
    
    if not any(c in "!@#$%^&*()-_=+[]{}|;:',.<>?/~`" for c in password):
        return (False, "Password must contain at least one special character.")
    
    # Check for common passwords
    common_passwords = {'Admin@123', 'Password@123', 'Tracefound@123'}
    if password in common_passwords:
        return (False, "This password is too common. Please choose something unique.")
    
    return True, ""


def _sanitize_filename(filename: str, max_length: int = 100) -> str:
    """Sanitize uploaded filename to prevent directory traversal"""
    # Remove path separators
    filename = filename.replace('/', '').replace('\\', '')
    
    # Remove special characters except dots
    filename = re.sub(r'[^\w\s.-]', '', filename)
    
    # Limit length
    name, ext = os.path.splitext(filename)
    name = name[:max_length - len(ext)]
    filename = name + ext
    
    # Ensure it's not empty
    if not filename:
        filename = "upload_" + secrets.token_hex(4)
    
    return filename
```

### Implementation Status
- [ ] Add `_validate_email()` function
- [ ] Add enhanced password validation
- [ ] Add `_sanitize_filename()` for uploads
- [ ] Apply to all user inputs
- [ ] Add validation messages to response

---

## 5. CSRF PROTECTION (High)

### Current Status
⚠️ Flask-WTF is configured but may not be applied to all forms

### Implementation

```python
# In app.py - already configured
csrf = CSRFProtect(app)

# In templates - all forms must include CSRF token
<form method="post" action="/action">
    {{ csrf_token() }}
    <!-- form fields -->
</form>

# For API endpoints (JSON), require CSRF token in header
@app.post("/api/lost-items")
def api_create_lost_item():
    # CSRF protection is automatic with Flask-WTF
    # No additional code needed
    pass
```

### Implementation Status
- [ ] Verify CSRF token in all POST/PUT/DELETE forms
- [ ] Add CSRF token to all HTML templates
- [ ] Test CSRF protection with forms
- [ ] Document CSRF token requirement for API users

---

## 6. ERROR HANDLING & LOGGING (High)

### Current Issue
❌ Limited error messages
❌ No structured logging
❌ No error recovery mechanism

### Solution: Comprehensive Error Handling

```python
# Configure structured logging
import logging
from logging.handlers import RotatingFileHandler

def _setup_logging(app):
    """Setup application logging"""
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    
    # File handler with rotation
    file_handler = RotatingFileHandler(
        'logs/tracefound.log',
        maxBytes=10*1024*1024,  # 10MB
        backupCount=10
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_formatter)
    
    # Security logger for sensitive events
    security_handler = RotatingFileHandler(
        'logs/security.log',
        maxBytes=5*1024*1024,
        backupCount=5
    )
    security_handler.setLevel(logging.WARNING)
    security_handler.setFormatter(file_formatter)
    
    # Add handlers
    logger = logging.getLogger()
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    security_logger = logging.getLogger('security')
    security_logger.addHandler(security_handler)
    
    logger.info("Logging system initialized")


# Enhanced error handler
@app.errorhandler(400)
def bad_request(e):
    logger.warning(f"Bad request: {request.path} - {e}")
    return jsonify({"error": "Bad request"}), 400

@app.errorhandler(404)
def not_found(e):
    logger.info(f"Page not found: {request.path}")
    return jsonify({"error": "Page not found"}), 404

@app.errorhandler(500)
def internal_error(e):
    logger.error(f"Internal server error: {e}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500

# Logging security events
def _log_security_event(event_type: str, details: dict):
    """Log security-related events"""
    security_logger = logging.getLogger('security')
    security_logger.warning(f"{event_type}: {details}")
```

### Implementation Status
- [ ] Setup rotating file handlers
- [ ] Create security logger
- [ ] Add error handlers for all HTTP status codes
- [ ] Log all authentication attempts
- [ ] Log all admin actions
- [ ] Monitor logs for suspicious patterns

---

## 7. DATABASE OPTIMIZATION (Medium)

### Current Status
⚠️ No caching
⚠️ No pagination
⚠️ Indexes created but need verification

### Solution: Caching with TTL

```python
from functools import lru_cache
from datetime import datetime, timedelta, timezone

class CachedQuery:
    """Simple caching layer for MongoDB queries"""
    
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl = ttl_seconds
    
    def get(self, key: str):
        """Get cached value if not expired"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            if datetime.now(timezone.utc) - timestamp < timedelta(seconds=self.ttl):
                return value
            else:
                del self.cache[key]
        return None
    
    def set(self, key: str, value):
        """Cache value with timestamp"""
        self.cache[key] = (value, datetime.now(timezone.utc))
    
    def invalidate(self, pattern: str = None):
        """Invalidate cache entries"""
        if pattern:
            to_delete = [k for k in self.cache if pattern in k]
            for k in to_delete:
                del self.cache[k]
        else:
            self.cache.clear()

# Usage
query_cache = CachedQuery(ttl_seconds=300)

@app.get("/lost-items")
def browse_lost_items():
    cache_key = f"lost_items_{request.args.get('category', 'all')}"
    
    # Check cache
    cached_result = query_cache.get(cache_key)
    if cached_result:
        return cached_result
    
    # Query database
    db = _get_db()
    items, total = db.get_lost_items(
        filters={"category": request.args.get('category')},
        limit=20
    )
    
    result = jsonify({"items": items, "total": total})
    query_cache.set(cache_key, result)
    return result
```

### Implementation Status
- [ ] Add caching layer
- [ ] Cache popular queries (recent items, statistics)
- [ ] Invalidate cache on data updates
- [ ] Monitor cache hit rate
- [ ] Add pagination to all list endpoints

---

## 8. OWASP Top 10 Security Checklist

- [ ] **Broken Access Control**: Verify all routes check user permissions
- [ ] **Cryptographic Failures**: Use secure password hashing (bcrypt, scrypt)
- [ ] **Injection**: Use parameterized queries (MongoDB native)
- [ ] **Insecure Design**: Rate limiting, input validation implemented
- [ ] **Security Misconfiguration**: HTTPS in production, security headers
- [ ] **Vulnerable Components**: Keep dependencies updated
- [ ] **Authentication Failures**: Implement 2FA, rate limiting
- [ ] **Data Integrity Failures**: Use HTTPS, validate signatures
- [ ] **Logging & Monitoring**: Comprehensive logging system
- [ ] **SSRF**: Input validation prevents file path injection

---

## Implementation Priority

1. **Critical** (This Week)
   - Rate limiting on auth endpoints
   - File upload validation
   - Input sanitization

2. **High** (Next Week)
   - AI detection rebalancing
   - CSRF protection verification
   - Error handling framework

3. **Medium** (Following Week)
   - Caching layer
   - Logging system
   - Performance optimization

4. **Low** (Ongoing)
   - Security monitoring
   - Dependency updates
   - Code audits

---

## Testing Strategy

### Security Testing
```python
def test_rate_limiting():
    """Test rate limiting on login"""
    for i in range(6):
        response = requests.post('/user-login', json={...})
        if i < 5:
            assert response.status_code == 200 or 401
        else:
            assert response.status_code == 429  # Too Many Requests

def test_file_upload_validation():
    """Test file upload validation"""
    # Test oversized file
    large_file = io.BytesIO(b'x' * (6 * 1024 * 1024))
    response = app.post('/upload', data={'file': large_file})
    assert response.status_code == 400
    
    # Test invalid file type
    response = app.post('/upload', data={'file': 'malware.exe'})
    assert response.status_code == 400

def test_input_sanitization():
    """Test XSS prevention"""
    payload = "<script>alert('xss')</script>"
    response = app.post('/item', json={'description': payload})
    # Should sanitize to &lt;script&gt;...&lt;/script&gt;
```

---

## Monitoring & Alerts

### Key Metrics to Monitor
- Authentication failure rate
- Rate limit violations
- File upload patterns
- Query performance
- Error rates by endpoint
- Security event frequency

### Alerting Thresholds
- 10+ failed login attempts in 5 minutes → Alert
- 50+ file upload failures in 1 hour → Alert
- Error rate > 5% → Alert
- Query latency > 1 second → Alert

---

**Last Updated**: March 18, 2026
**Status**: Ready for Implementation
