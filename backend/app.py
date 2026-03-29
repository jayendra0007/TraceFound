import os
import re
import logging
import json
from logging.handlers import RotatingFileHandler
from pathlib import Path
import traceback
import csv
import random
import datetime
from datetime import datetime as dt, timezone, timedelta
from functools import wraps
from werkzeug.utils import secure_filename
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from PIL import Image
from PIL.ExifTags import TAGS
import io
import secrets
import html

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

from flask import Flask, Response, current_app, g, redirect, render_template, request, session, url_for, abort, jsonify
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_socketio import SocketIO, emit, join_room, leave_room, rooms
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

from backend.messaging_service import MessagingService


load_dotenv(override=True)


def _setup_logging():
    """Configure application logging with rotating files"""

    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)

    file_handler = RotatingFileHandler(
        'logs/tracefound.log',
        maxBytes=10*1024*1024,
        backupCount=10,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_formatter)

    security_handler = RotatingFileHandler(
        'logs/security.log',
        maxBytes=5*1024*1024,
        backupCount=5,
        encoding='utf-8'
    )
    security_handler.setLevel(logging.WARNING)
    security_handler.setFormatter(file_formatter)
    security_logger = logging.getLogger('security')
    security_logger.addHandler(security_handler)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    root_logger.info("=" * 60)
    root_logger.info("TraceFound Application Started - Logging Initialized")
    root_logger.info("=" * 60)


_setup_logging()
logger = logging.getLogger(__name__)


class SimpleCache:
    def __init__(self, default_ttl: int = 300):
        self.cache = {}
        self.default_ttl = default_ttl

    def get(self, key: str):
        if key in self.cache:
            value, timestamp = self.cache[key]
            age = (dt.now(timezone.utc) - timestamp).total_seconds()
            if age < self.default_ttl:
                return value
            else:
                del self.cache[key]
        return None

    def set(self, key: str, value, ttl: int = None):
        self.cache[key] = (value, dt.now(timezone.utc))

    def invalidate(self, pattern: str = None):
        if pattern:
            to_delete = [k for k in self.cache.keys() if pattern in k]
            for k in to_delete:
                del self.cache[k]
        else:
            self.cache.clear()


cache = SimpleCache(default_ttl=300)
logger.info("✅ Cache system initialized (5-minute TTL)")

# Global database instance
_global_db = None


def _init_db():
    """Initialize the global database instance"""
    global _global_db
    try:
        from backend.sqlite_wrapper import SQLiteWrapper
        _global_db = SQLiteWrapper()
        logger.info("✅ SQLite database initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        raise


def _validate_db_instance(db_obj):
    required_methods = [
        'get_user_by_email', 'get_user_by_id', 'create_user', 'update_user',
        'get_all_users', 'create_lost_item', 'get_lost_item', 'get_lost_items',
        'create_claim', 'get_claim_by_code', 'get_claim', 'update_claim',
        'create_found_item', 'get_found_item', 'get_found_items',
        'log_activity', 'create_otp', 'get_otp',
    ]

    missing_methods = [m for m in required_methods if not hasattr(db_obj, m)]

    if missing_methods:
        logger.critical(f"❌ CRITICAL: Database object missing methods: {missing_methods}")
        raise AttributeError(
            f"Database initialization error: {type(db_obj).__name__} is missing required methods: {missing_methods}."
        )

    return True


def _get_db():
    """Get database instance, using global instance when outside app context"""
    global _global_db
    
    try:
        # Try to use Flask's request context if available
        if "db" not in g:
            if _global_db is None:
                raise RuntimeError("Database not initialized. Call _init_db() first.")
            _validate_db_instance(_global_db)
            g.db = _global_db
            logger.debug("✅ Database instance cached in request context")
        return g.db
    except RuntimeError as e:
        # Outside app context - return global instance directly
        if "Working outside of application context" in str(e):
            if _global_db is None:
                raise RuntimeError("Database not initialized. Call _init_db() first.")
            _validate_db_instance(_global_db)
            logger.debug("✅ Database instance retrieved from global scope")
            return _global_db
        raise
    except AttributeError as e:
        logger.critical(f"❌ FATAL: Cannot initialize database: {e}")
        raise
    except Exception as e:
        logger.critical(f"❌ FATAL: Unexpected database error: {e}")
        raise


def _close_db(e=None):
    pass


def _utc_now() -> str:
    return dt.now(timezone.utc).isoformat()


def _format_count(value: int) -> str:
    return f"{value:,}"


def _csv_download_response(filename: str, columns: list, rows: list) -> Response:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([header for _, header in columns])
    for row in rows:
        writer.writerow([row.get(column, "") if row.get(column) is not None else "" for column, _ in columns])
    content = output.getvalue()
    output.close()
    return Response(
        content,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _is_valid_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def _validate_email(email: str) -> tuple:
    if not email or len(email) > 255:
        return False, "Email is required and must be less than 255 characters"
    pattern = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
    if not re.match(pattern, email, re.IGNORECASE):
        return False, "Only Gmail addresses (@gmail.com) are allowed. Please use a valid Gmail account."
    return True, ""


def _sanitize_filename(filename: str) -> str:
    filename = filename.replace('/', '').replace('\\', '')
    filename = re.sub(r'[^\w\s.-]', '', filename)
    name, ext = os.path.splitext(filename)
    max_name_length = 100 - len(ext)
    name = name[:max_name_length]
    filename = name + ext
    if not filename:
        filename = "upload_" + secrets.token_hex(4)
    return filename


def _is_valid_password(password: str) -> tuple:
    if len(password) < 8:
        return (False, "Password must be at least 8 characters long.")
    if not any(c.isupper() for c in password):
        return (False, "Password must contain at least one uppercase letter (A-Z).")
    if not any(c.isdigit() for c in password):
        return (False, "Password must contain at least one number (0-9).")
    if not any(c in "!@#$%^&*()-_=+[]{}|;:',.<>?/~`" for c in password):
        return (False, "Password must contain at least one special character (!@#$%^&*).")
    return (True, "")


def _sanitize_input(text: str, max_length: int = 500) -> str:
    if not text:
        return ""
    text = text.replace("\x00", "")
    text = html.escape(text)
    text = ''.join(c for c in text if ord(c) >= 32 or c in '\n\t\r')
    text = text[:max_length]
    text = text.strip()
    return text


def _generate_claim_code() -> str:
    return "CL-" + ''.join(random.choices('0123456789', k=5))


def _get_config(key: str, default: str = "") -> str:
    try:
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT value FROM app_config WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default
    except:
        return default


def require_login(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("user_login"))
        return f(*args, **kwargs)
    return decorated_function


def require_admin(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            logger.warning("Unauthorized access attempt to admin route")
            return redirect(url_for("admin_login"))
        if session.get("user_role") != "admin":
            logger.warning(f"Non-admin user {session.get('user_id')} attempted to access admin route")
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


def _detect_ai_generated_image(file) -> tuple:
    try:
        file.seek(0)
        image_data = file.read()
        file.seek(0)

        img = Image.open(io.BytesIO(image_data))
        width, height = img.size

        ai_resolutions = [
            (512, 512), (768, 768), (1024, 1024), (512, 768), (768, 512),
            (1024, 768), (768, 1024), (512, 1024), (1024, 512),
            (1536, 1536), (2048, 2048), (640, 640), (1024, 576),
            (576, 1024), (1280, 720), (720, 1280), (1280, 800), (800, 1280),
            (1920, 1080), (1080, 1920)
        ]
        if (width, height) in ai_resolutions or (height, width) in ai_resolutions:
            if width % 128 == 0 and height % 128 == 0:
                return (True, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")

        has_exif = False
        has_legitimate_camera = False

        if hasattr(img, '_getexif') and img._getexif() is not None:
            exif_data = img._getexif()
            if exif_data:
                has_exif = True
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    value_str = str(value).lower() if value else ""

                    ai_markers = [
                        'midjourney', 'stable diffusion', 'dall-e', 'dalle',
                        'openai', 'ai generated', 'synthetic', 'runway',
                        'firefly', 'adobe firefly', 'deepdream', 'stylegan',
                        'neural', 'generator', 'ai art', 'generated by'
                    ]
                    for marker in ai_markers:
                        if marker in value_str:
                            return (True, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")

                    legitimate_cameras = [
                        'canon', 'nikon', 'sony', 'fujifilm', 'panasonic',
                        'olympus', 'pentax', 'leica', 'hasselblad',
                        'iphone', 'samsung', 'xiaomi', 'oppo', 'vivo',
                        'google pixel', 'motorola', 'oneplus', 'huawei',
                        'nokia', 'htc', 'lg', 'blackberry', 'drone'
                    ]
                    for camera in legitimate_cameras:
                        if camera in value_str:
                            has_legitimate_camera = True
                            break

        if not has_exif or not has_legitimate_camera:
            return (True, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")

        try:
            if HAS_NUMPY:
                if img.mode != 'RGB':
                    img_rgb = img.convert('RGB')
                else:
                    img_rgb = img

                img_array = np.array(img_rgb, dtype=np.float32)
                h, w = img_array.shape[:2]

                if h > 50 and w > 50:
                    center_y_start = h // 4
                    center_y_end = 3 * h // 4
                    center_x_start = w // 4
                    center_x_end = 3 * w // 4
                    center_area = img_array[center_y_start:center_y_end, center_x_start:center_x_end]

                    if center_area.shape[0] > 1 and center_area.shape[1] > 1:
                        dx = np.abs(np.diff(center_area[:, :, :3], axis=1))
                        dy = np.abs(np.diff(center_area[:, :, :3], axis=0))
                        gradient = (dx.mean() + dy.mean()) / 2
                        if gradient < 2:
                            return (True, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")
        except:
            pass

        return (False, "Image verified")

    except Exception as e:
        return (True, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")


def _validate_upload_file(file) -> tuple:
    if not file or file.filename == '':
        return False, "❌ No file selected. Please choose an image."

    file.seek(0, 2)
    file_size = file.tell()
    file.seek(0)

    MAX_SIZE = 5 * 1024 * 1024
    if file_size > MAX_SIZE:
        size_mb = file_size / 1024 / 1024
        return False, f"❌ File size exceeds 5MB limit. Your file: {size_mb:.1f}MB"

    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    filename = file.filename.lower()
    file_ext = os.path.splitext(filename)[1]

    if file_ext not in allowed_extensions:
        return False, f"❌ File type '{file_ext}' not allowed. Use: JPG, PNG, GIF, or WebP"

    allowed_mimes = {
        'image/jpeg': ['.jpg', '.jpeg'],
        'image/png': ['.png'],
        'image/gif': ['.gif'],
        'image/webp': ['.webp']
    }

    mime_type = file.content_type
    if mime_type not in allowed_mimes:
        return False, f"❌ Invalid file type detected: {mime_type}"

    if file_ext not in allowed_mimes.get(mime_type, []):
        return False, "❌ File extension doesn't match file type"

    return True, ""


def _save_upload_file(file) -> tuple:
    if not file or file.filename == "":
        return (None, "No file selected")

    is_valid, validation_error = _validate_upload_file(file)
    if not is_valid:
        return (None, validation_error)

    if not file.filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
        return (None, "Invalid file type. Only PNG, JPG, JPEG, GIF, and WebP are allowed")

    is_ai, ai_reason = _detect_ai_generated_image(file)
    if is_ai:
        return (None, "AI-generated imagery was detected. Kindly upload an authentic image to continue.")

    try:
        filename = secure_filename(f"{_utc_now().replace(':', '-')}-{file.filename}")
        filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)
        return (filename, None)
    except Exception as e:
        return (None, f"Failed to save file: {str(e)}")


def _is_truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _is_email_configured() -> bool:
    return bool(
        os.environ.get("TRACEFOUND_EMAIL", "").strip()
        and os.environ.get("TRACEFOUND_EMAIL_PASSWORD", "").strip()
    )


def _get_email_settings():
    sender_email = os.environ.get("TRACEFOUND_EMAIL", "").strip()
    sender_password = os.environ.get("TRACEFOUND_EMAIL_PASSWORD", "").strip()
    smtp_server = os.environ.get("TRACEFOUND_SMTP_SERVER", "smtp.gmail.com").strip()
    smtp_port_raw = os.environ.get("TRACEFOUND_SMTP_PORT", "587").strip()
    smtp_username = os.environ.get("TRACEFOUND_SMTP_USERNAME", sender_email).strip()

    # Users often paste App Passwords with spaces (e.g., xxxx xxxx xxxx xxxx).
    # SMTP auth expects the raw token without separators.
    sender_password = sender_password.replace(" ", "").strip('"').strip("'")
    smtp_username = smtp_username.strip('"').strip("'")

    if not sender_email:
        return None, "TRACEFOUND_EMAIL is not configured."
    if not sender_password:
        return None, "TRACEFOUND_EMAIL_PASSWORD is not configured. For Gmail, use an App Password."

    try:
        smtp_port = int(smtp_port_raw)
    except ValueError:
        return None, "TRACEFOUND_SMTP_PORT must be a valid integer."

    smtp_use_ssl = _is_truthy(os.environ.get("TRACEFOUND_SMTP_USE_SSL")) or smtp_port == 465

    return {
        "sender_email": sender_email,
        "sender_password": sender_password,
        "smtp_server": smtp_server,
        "smtp_port": smtp_port,
        "smtp_username": smtp_username,
        "smtp_use_ssl": smtp_use_ssl,
    }, None


def _send_email(to_email: str, subject: str, html_body: str) -> tuple:
    email_settings, config_error = _get_email_settings()
    if email_settings is None:
        logger.error("Email send skipped for %s: %s", to_email, config_error)
        return False, config_error

    sender_email = email_settings["sender_email"]
    sender_password = email_settings["sender_password"]
    smtp_server = email_settings["smtp_server"]
    smtp_port = email_settings["smtp_port"]
    smtp_username = email_settings["smtp_username"]
    smtp_use_ssl = email_settings["smtp_use_ssl"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        if smtp_use_ssl:
            with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=15) as server:
                server.login(smtp_username, sender_password)
                refused_recipients = server.sendmail(sender_email, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_username, sender_password)
                refused_recipients = server.sendmail(sender_email, [to_email], msg.as_string())

        if refused_recipients:
            message = f"SMTP server rejected the recipient address: {to_email}"
            logger.error("Email send failed for %s: %s", to_email, message)
            return False, message

        return True, None
    except smtplib.SMTPAuthenticationError:
        if "gmail.com" in smtp_server.lower() or "google" in smtp_server.lower():
            message = "SMTP authentication failed. For Gmail, TRACEFOUND_EMAIL_PASSWORD must be a valid App Password."
        else:
            message = (
                "SMTP authentication failed. Check TRACEFOUND_SMTP_USERNAME and "
                "TRACEFOUND_EMAIL_PASSWORD for the configured SMTP provider."
            )
    except smtplib.SMTPConnectError as exc:
        message = f"Unable to connect to SMTP server {smtp_server}:{smtp_port} ({exc})."
    except smtplib.SMTPRecipientsRefused:
        message = f"SMTP server rejected the recipient address: {to_email}"
    except TimeoutError:
        message = f"Connection to SMTP server {smtp_server}:{smtp_port} timed out."
    except OSError as exc:
        message = f"Unable to reach SMTP server {smtp_server}:{smtp_port} ({exc})."
    except smtplib.SMTPException as exc:
        message = f"SMTP error while sending email: {exc}"
    except Exception as exc:
        message = f"Unexpected email delivery error: {exc}"

    logger.error("Email send failed for %s: %s", to_email, message)
    return False, message


# ==================== EMAIL MESSAGE TEMPLATES ====================

def _email_item_found_notification(recipient_name, item_name, finder_name, item_description):
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#333;">
    <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
        <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
            <h1>✓ Your Item Has Been Found!</h1></div>
        <div style="padding:20px 0;line-height:1.6;">
            <p>Hi {recipient_name},</p>
            <p>Great news! Someone has found your <strong>{item_name}</strong>.</p>
            <p><strong>Finder:</strong> {finder_name}<br><strong>Description:</strong> {item_description}</p>
            <a href="http://127.0.0.1:5000/dashboard" style="display:inline-block;background:#4CAF50;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">View Your Items</a>
        </div>
    </div></body></html>"""


def _email_otp_verification(recipient_name, otp_code):
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#333;">
    <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
        <div style="background:#2196F3;color:white;padding:15px;border-radius:5px;text-align:center;">
            <h1>Verification Code</h1></div>
        <div style="padding:20px 0;line-height:1.6;">
            <p>Hi {recipient_name},</p>
            <p>Your verification code is:</p>
            <div style="background:#f5f5f5;padding:20px;text-align:center;border-radius:5px;margin:20px 0;">
                <div style="font-size:32px;font-weight:bold;color:#2196F3;letter-spacing:5px;">{otp_code}</div>
            </div>
            <p>This code will expire in 10 minutes. Do not share this code with anyone.</p>
        </div>
    </div></body></html>"""


def _email_welcome(recipient_name, recipient_email):
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#333;">
    <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
        <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
            <h1>Welcome to TraceFound!</h1></div>
        <div style="padding:20px 0;line-height:1.6;">
            <p>Hi {recipient_name}, thank you for joining TraceFound!</p>
            <a href="http://127.0.0.1:5000/dashboard" style="display:inline-block;background:#4CAF50;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">Go to Dashboard</a>
        </div>
    </div></body></html>"""


def _email_login_welcome(recipient_name, recipient_email):
    current_time = dt.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#333;">
    <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
        <div style="background:#2563EB;color:white;padding:15px;border-radius:5px;text-align:center;">
            <h1>Welcome Back to TraceFound</h1></div>
        <div style="padding:20px 0;line-height:1.6;">
            <p>Hi {recipient_name},</p>
            <p>Your login was successful. We are happy to see you again.</p>
            <p><strong>Login Email:</strong> {recipient_email}<br><strong>Login Time:</strong> {current_time}</p>
            <a href="http://127.0.0.1:5000/dashboard" style="display:inline-block;background:#2563EB;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">Go to Dashboard</a>
        </div>
    </div></body></html>"""


def _send_otp_email(recipient_email, recipient_name, otp_code):
    html_body = _email_otp_verification(recipient_name, otp_code)
    return _send_email(recipient_email, "Your TraceFound Verification Code", html_body)


def _send_welcome_email(recipient_email, recipient_name):
    html_body = _email_welcome(recipient_name, recipient_email)
    return _send_email(recipient_email, "Welcome to TraceFound!", html_body)


def _send_login_welcome_email(recipient_email, recipient_name):
    html_body = _email_login_welcome(recipient_name, recipient_email)
    return _send_email(recipient_email, "Welcome back to TraceFound", html_body)


def _send_item_found_notification(recipient_email, recipient_name, item_name, finder_name, item_description):
    html_body = _email_item_found_notification(recipient_name, item_name, finder_name, item_description)
    return _send_email(recipient_email, f"✓ Your {item_name} Has Been Found!", html_body)


def _send_claim_approved_email(user_email, user_name, item_type, item_name, host_url=None):
    if not host_url:
        try:
            host_url = request.host_url.rstrip('/')
        except:
            host_url = "http://127.0.0.1:5000"
    html_body = f"""
    <html><body style="font-family:Arial,sans-serif;line-height:1.6;color:#333;">
    <div style="max-width:600px;margin:0 auto;padding:20px;">
        <div style="background:#d4edda;padding:15px;border-radius:5px;border-left:4px solid #28a745;margin-bottom:20px;">
            <h2 style="color:#155724;margin-top:0;">✅ Your Claim Has Been Approved!</h2></div>
        <p>Hello {user_name},</p>
        <p>Your claim for <strong>{item_name}</strong> ({item_type}) has been <strong>approved</strong>.</p>
        <a href="{host_url}/dashboard" style="background:#007bff;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;display:inline-block;">View Your Claims</a>
    </div></body></html>"""
    return _send_email(user_email, f"✅ Your Claim Has Been Approved - {item_name}", html_body)


def _send_item_report_confirmation_email(user_email, user_name, item_name, item_type, claim_code, location, category):
    """
    Send confirmation email when user reports a lost or found item.
    Uses the app's existing email infrastructure.
    """
    item_type_display = "Lost Item" if item_type == "lost" else "Found Item"
    
    html_body = f"""
    <html><body style="font-family:Arial,sans-serif;line-height:1.6;color:#333;">
    <div style="max-width:600px;margin:0 auto;padding:20px;">
        <div style="background:#e3f2fd;padding:20px;border-radius:8px;border-left:4px solid #2196F3;margin-bottom:20px;">
            <h2 style="color:#1976D2;margin-top:0;">Your {item_type_display} Report - TraceFound</h2>
        </div>
        
        <p>Hi <strong>{user_name}</strong>,</p>
        
        <p>Thank you for reporting your {item_type_display.lower()} on TraceFound! We've received your report and will help you find it.</p>
        
        <div style="background:#f5f5f5;padding:20px;border-radius:8px;margin:20px 0;border-left:4px solid #2196F3;">
            <h3 style="color:#1976D2;margin-top:0;">📋 Item Details</h3>
            <table style="width:100%;border-collapse:collapse;">
                <tr>
                    <td style="padding:8px;border-bottom:1px solid #ddd;"><strong>Item Name:</strong></td>
                    <td style="padding:8px;border-bottom:1px solid #ddd;">{item_name}</td>
                </tr>
                <tr>
                    <td style="padding:8px;border-bottom:1px solid #ddd;"><strong>Category:</strong></td>
                    <td style="padding:8px;border-bottom:1px solid #ddd;">{category.title()}</td>
                </tr>
                <tr>
                    <td style="padding:8px;border-bottom:1px solid #ddd;"><strong>Location:</strong></td>
                    <td style="padding:8px;border-bottom:1px solid #ddd;">{location}</td>
                </tr>
                <tr>
                    <td style="padding:8px;border-bottom:1px solid #ddd;"><strong>Type:</strong></td>
                    <td style="padding:8px;border-bottom:1px solid #ddd;">{item_type_display}</td>
                </tr>
                <tr>
                    <td style="padding:8px;"><strong>Claim Code:</strong></td>
                    <td style="padding:8px;"><code style="background:#2196F3;color:white;padding:4px 8px;border-radius:4px;font-weight:bold;font-size:14px;">{claim_code}</code></td>
                </tr>
            </table>
        </div>
        
        <div style="background:#fff3e0;padding:15px;border-radius:8px;border-left:4px solid #FF9800;margin:20px 0;">
            <p style="margin:0;color:#E65100;font-size:14px;"><strong>⚠️ Important:</strong> Save your claim code - you'll need it when communicating about this item.</p>
        </div>
        
        <p style="margin-top:20px;">Take the next step:</p>
        <a href="http://127.0.0.1:5000/browse" style="display:inline-block;background:#2196F3;color:white;padding:12px 28px;border-radius:8px;text-decoration:none;font-weight:bold;margin:10px 0;">Browse Other Items</a>
        
        <p style="color:#999;font-size:12px;margin-top:30px;border-top:1px solid #eee;padding-top:20px;">
            This is an automated message from TraceFound. Please do not reply to this email.
        </p>
    </div></body></html>"""
    
    return _send_email(user_email, f"Your {item_type_display} Report Confirmed - TraceFound", html_body)


def _send_claim_rejected_email(user_email, user_name, item_type, item_name, reason="", host_url=None):
    if not host_url:
        try:
            host_url = request.host_url.rstrip('/')
        except:
            host_url = "http://127.0.0.1:5000"
    html_body = f"""
    <html><body style="font-family:Arial,sans-serif;line-height:1.6;color:#333;">
    <div style="max-width:600px;margin:0 auto;padding:20px;">
        <div style="background:#f8d7da;padding:15px;border-radius:5px;border-left:4px solid #dc3545;margin-bottom:20px;">
            <h2 style="color:#721c24;margin-top:0;">❌ Your Claim Has Been Rejected</h2></div>
        <p>Hello {user_name},</p>
        <p>Your claim for <strong>{item_name}</strong> ({item_type}) has been <strong>rejected</strong>.</p>
        {"<p><strong>Reason:</strong> " + reason + "</p>" if reason else ""}
        <a href="{host_url}/dashboard" style="background:#007bff;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;display:inline-block;">View Your Claims</a>
    </div></body></html>"""
    return _send_email(user_email, f"❌ Your Claim Has Been Rejected - {item_name}", html_body)


def _generate_otp() -> str:
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])


def _create_otp_token(user_id: int, expires_minutes: int = 10) -> str:
    token = _generate_otp()
    db = _get_db()
    now = _utc_now()
    expires_at = dt.fromisoformat(now) + timedelta(minutes=expires_minutes)
    db.create_otp(
        user_id=user_id,
        token=token,
        expires_at=expires_at.isoformat()
    )
    return token


def _discard_otp_token(user_id: int, token: str) -> None:
    db = _get_db()
    cursor = db._connection.cursor()
    cursor.execute("DELETE FROM otp_tokens WHERE user_id = ? AND token = ? AND used = 0", (user_id, token))
    db._connection.commit()


def _validate_otp_token(user_id: int, token: str) -> tuple:
    db = _get_db()
    cursor = db._connection.cursor()
    cursor.execute("SELECT id, expires_at FROM otp_tokens WHERE user_id = ? AND token = ? AND used = 0", (user_id, token))
    row = cursor.fetchone()

    if not row:
        return False, "Invalid or expired OTP"

    otp_id = row[0]
    expires_at = row[1]

    if dt.fromisoformat(expires_at) < dt.now(timezone.utc):
        return False, "OTP has expired"

    cursor.execute("UPDATE otp_tokens SET used = 1 WHERE id = ?", (otp_id,))
    db._connection.commit()
    return True, "OTP verified successfully"


def _generate_email_verification_token() -> str:
    return secrets.token_urlsafe(32)


def _send_verification_email(user_email: str, user_name: str, verification_token: str) -> tuple:
    verification_url = f"{request.host_url.rstrip('/')}/verify-email?token={verification_token}"
    html_body = f"""
    <html><body style="font-family:Arial,sans-serif;line-height:1.6;color:#333;">
    <div style="max-width:600px;margin:0 auto;padding:20px;">
        <h2 style="color:#007bff;">Welcome to TraceFound!</h2>
        <p>Hello {user_name},</p>
        <p>Please verify your email address to activate your account:</p>
        <div style="text-align:center;margin:30px 0;">
            <a href="{verification_url}" style="background:#007bff;color:white;padding:12px 30px;text-decoration:none;border-radius:5px;display:inline-block;font-weight:bold;">
                Verify Email Address
            </a>
        </div>
        <p style="color:#666;">Or copy this link: <span style="color:#007bff;">{verification_url}</span></p>
        <p style="color:#999;font-size:12px;">This link expires in 24 hours.</p>
    </div></body></html>"""
    return _send_email(user_email, "Verify Your Email - TraceFound", html_body)


def _ensure_admin_seed(db) -> None:
    existing = db.get_user_by_email("admin@tracefound.com")
    if existing is not None:
        return
    db.create_user(
        name="System Admin",
        email="admin@tracefound.com",
        password_hash=generate_password_hash("admin123"),
        role="admin",
        status="active"
    )


def _cleanup_expired_tokens() -> None:
    """
    Clean up expired password reset and OTP tokens.
    This is called on app startup and can be periodically triggered.
    """
    try:
        if _global_db is None:
            return
        
        # Clean up expired password reset tokens
        deleted_count = _global_db.cleanup_expired_password_reset_tokens()
        
        # Clean up old OTP tokens (older than 1 hour)
        now = dt.now(timezone.utc).isoformat()
        cursor = _global_db._connection.cursor()
        cursor.execute("""
            DELETE FROM otp_tokens
            WHERE expires_at < ? OR (used = 1 AND datetime(created_at, '+1 hour') < ?)
        """, (now, now))
        otp_deleted_count = cursor.rowcount
        _global_db._connection.commit()
        
        if deleted_count > 0 or otp_deleted_count > 0:
            logger.info(f"[TOKEN_CLEANUP] Removed {deleted_count} password reset tokens and {otp_deleted_count} OTP tokens")
    except Exception as e:
        logger.error(f"[TOKEN_CLEANUP_ERROR] Failed to cleanup tokens: {str(e)}")


def create_app():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        template_folder=os.path.join(project_root, "frontend", "templates"),
        static_folder=os.path.join(project_root, "frontend", "static"),
        static_url_path="/static",
    )
    app.secret_key = os.environ.get("TRACEFOUND_SECRET", "tracefound-dev-secret")

    csrf = CSRFProtect(app)

    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=[],
        storage_uri="memory://",
    )

    # Initialize database FIRST (before messaging service)
    _init_db()
    
    # Clean up expired tokens on startup
    _cleanup_expired_tokens()

    # Initialize SocketIO for real-time messaging
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
    
    # Initialize messaging service (now that database is ready)
    messaging_service = MessagingService(_get_db())

    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("FLASK_ENV") == "production"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=24)
    app.config["UPLOAD_FOLDER"] = os.path.join(project_root, "frontend", "static", "uploads")
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.teardown_appcontext(_close_db)

    @app.route('/static/<path:path>')
    def send_static(path):
        return app.send_static_file(path)

    @app.context_processor
    def inject_builtins():
        return {'range': range, 'max': max, 'min': min}

    @app.context_processor
    def inject_notifications():
        if session.get("user_role") == "admin":
            try:
                db = _get_db()
                cursor = db._connection.cursor()
                cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE status = ?", ("pending",))
                count = cursor.fetchone()[0]
                return {"pending_claims_count": count}
            except Exception as e:
                logger.warning(f"Error getting pending claims count: {e}")
                return {"pending_claims_count": 0}
        return {}

    @app.route("/")
    def index():
        return render_template("landing.html")

    @app.route("/terms-of-service")
    def terms_of_service():
        return render_template("terms_of_service.html")

    @app.route("/privacy-policy")
    def privacy_policy():
        return render_template("privacy_policy.html")

    @app.route("/cookies")
    def cookies():
        return render_template("cookies.html")

    @app.route("/security-features")
    def security_features():
        return render_template("security_features.html")

    # Language selection routes
    @app.route("/set-language/<language>")
    def set_language_route(language):
        """Set user language preference"""
        from backend.i18n import set_language as set_lang, get_all_languages
        
        if language not in get_all_languages():
            return jsonify({"error": "Unsupported language"}), 400
        
        if set_lang(language):
            return jsonify({"success": True, "language": language}), 200
        return jsonify({"error": "Failed to set language"}), 400

    @app.route("/api/languages")
    def get_languages():
        """Get all available languages"""
        from backend.i18n import get_all_languages, get_current_language
        
        return jsonify({
            "languages": get_all_languages(),
            "current": get_current_language()
        }), 200

    @app.route("/login/admin")
    @app.route("/admin")
    def admin_login_redirect():
        return redirect(url_for("admin_login"))

    @app.route("/admin/login", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def admin_login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            logger.info(f"[ADMIN_LOGIN_ATTEMPT] Email: {email}")
            db = _get_db()
            _ensure_admin_seed(db)
            user = db.get_user_by_email(email)

            if user is None:
                logger.warning(f"[ADMIN_LOGIN_FAILED] User not found - {email}")
                return render_template("admin_login.html", error="Invalid email or password.")

            if user.get("status") == "blocked" or user.get("is_blocked"):
                logger.warning(f"[ADMIN_LOGIN_BLOCKED] Blocked admin attempted login: {email}")
                return render_template("admin_login.html", error="Your account is blocked.")

            if user.get("role") != "admin":
                logger.warning(f"[ADMIN_LOGIN_DENIED] Non-admin user attempted admin access: {email}")
                return render_template("admin_login.html", error="Admin access only.")

            if not user.get("password_hash") or not check_password_hash(user["password_hash"], password):
                logger.warning(f"[ADMIN_LOGIN_FAILED] Invalid password - {email}")
                return render_template("admin_login.html", error="Invalid email or password.")

            session.clear()
            session["user_id"] = str(user["id"])
            session["user_name"] = user.get("name", user.get("full_name", "Administrator"))
            session["user_role"] = "admin"
            db.update_user(user["id"], last_seen=_utc_now())
            db.log_activity(
                actor=user["email"],
                action="admin_login_success",
                entity_type="admin",
                entity_id=user["id"],
                details="Admin login successful"
            )

            try:
                sent, mail_error = _send_login_welcome_email(
                    user["email"],
                    user.get("name", user.get("full_name", "Administrator"))
                )
                if sent:
                    logger.info(f"[LOGIN_WELCOME_EMAIL_SENT] User: {email}")
                else:
                    logger.warning(f"[LOGIN_WELCOME_EMAIL_FAILED] User: {email}, Error: {mail_error}")
            except Exception as mail_exc:
                logger.warning(f"[LOGIN_WELCOME_EMAIL_EXCEPTION] User: {email}, Error: {mail_exc}")

            logger.info(f"[ADMIN_LOGIN_SUCCESS] User: {email}")
            return redirect(url_for("admin_dashboard"))

        return render_template("admin_login.html")

    @app.route("/admin/logout")
    def admin_logout():
        session.clear()
        return redirect(url_for("admin_login"))

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/user/logout", methods=["GET", "POST"])
    def user_logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def user_login():
        if session.get("user_id"):
            return redirect(url_for("user_dashboard"))
        if session.get("otp_pending_user_id"):
            return redirect(url_for("verify_otp"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            logger.info(f"[LOGIN_ATTEMPT] Email: {email}")

            is_valid, error = _validate_email(email)
            if not is_valid:
                logger.warning(f"[LOGIN_FAILED] Invalid email format: {email}")
                return render_template("user_login.html", error=error)

            if not password:
                return render_template("user_login.html", error="Password is required.")

            db = _get_db()
            user = db.get_user_by_email(email)

            if user is None:
                logger.warning(f"[LOGIN_FAILED] User not found - {email}")
                return render_template("user_login.html", error="Invalid email or password.")

            if user.get("is_blocked") or user.get("status") == "blocked":
                logger.warning(f"[LOGIN_BLOCKED] Blocked user attempted login: {email}")
                return render_template("user_login.html", error="Your account is blocked.")

            if not user.get("password_hash") or not check_password_hash(user["password_hash"], password):
                logger.warning(f"[LOGIN_FAILED] Invalid password - {email}")
                return render_template("user_login.html", error="Invalid email or password.")

            user_id = int(user["id"])
            user_name = user.get("name", user.get("full_name", "User"))
            user_role = user.get("role", "user")

            # Issue a short-lived OTP and require verification before completing login.
            cursor = db._connection.cursor()
            cursor.execute("DELETE FROM otp_tokens WHERE user_id = ? AND used = 0", (user_id,))
            db._connection.commit()
            otp_code = _create_otp_token(user_id)
            sent, mail_error = _send_otp_email(user["email"], user_name, otp_code)
            if not sent:
                _discard_otp_token(user_id, otp_code)
                logger.warning(f"[LOGIN_OTP_SEND_FAILED] User: {email}, Error: {mail_error}")
                return render_template(
                    "user_login.html",
                    error=f"Unable to send verification code to your Gmail. {mail_error or 'Please try again.'}"
                )

            session.clear()
            session["otp_pending_user_id"] = user_id
            session["otp_pending_email"] = user["email"]
            session["otp_pending_name"] = user_name
            session["otp_pending_role"] = user_role

            db.log_activity(
                actor=user["email"],
                action="login_otp_sent",
                entity_type=user_role,
                entity_id=user_id,
                details="Login OTP sent; awaiting verification"
            )
            logger.info(f"[LOGIN_OTP_SENT] User: {email}")
            return redirect(url_for("verify_otp"))

        return render_template("user_login.html")

    @app.route("/verify-otp", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def verify_otp():
        if "otp_pending_user_id" not in session:
            return redirect(url_for("user_login"))

        try:
            user_id = int(session.get("otp_pending_user_id"))
        except (TypeError, ValueError):
            session.clear()
            return redirect(url_for("user_login"))

        user_email = session.get("otp_pending_email")
        user_name = session.get("otp_pending_name")
        user_role = session.get("otp_pending_role")

        if request.method == "POST":
            otp_code = request.form.get("otp", "").strip()
            if not otp_code or len(otp_code) != 6:
                return render_template("verify_otp.html", error="Please enter a valid 6-digit code.", email=user_email)

            is_valid, message = _validate_otp_token(user_id, otp_code)
            if not is_valid:
                return render_template("verify_otp.html", error=message, email=user_email)

            session.pop("otp_pending_user_id", None)
            session.pop("otp_pending_email", None)
            session.pop("otp_pending_name", None)
            session.pop("otp_pending_role", None)

            session["user_id"] = str(user_id)
            session["user_name"] = user_name
            session["user_role"] = user_role

            db = _get_db()
            db.update_user(user_id, last_seen=_utc_now())
            db.log_activity(
                actor=user_email,
                action="login_success_otp_verified",
                entity_type=user_role,
                entity_id=user_id,
                details="Successful login with OTP verification"
            )

            try:
                sent, mail_error = _send_login_welcome_email(user_email, user_name or "User")
                if sent:
                    logger.info(f"[LOGIN_WELCOME_EMAIL_SENT] User: {user_email}")
                else:
                    logger.warning(f"[LOGIN_WELCOME_EMAIL_FAILED] User: {user_email}, Error: {mail_error}")
            except Exception as mail_exc:
                logger.warning(f"[LOGIN_WELCOME_EMAIL_EXCEPTION] User: {user_email}, Error: {mail_exc}")

            if user_role == "admin":
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("user_dashboard"))

        return render_template("verify_otp.html", email=user_email)

    @app.route("/resend-otp", methods=["POST"])
    @limiter.limit("3 per minute")
    def resend_otp():
        if "otp_pending_user_id" not in session:
            return {"error": "No pending verification"}, 400

        try:
            user_id = int(session.get("otp_pending_user_id"))
        except (TypeError, ValueError):
            session.clear()
            return {"error": "Session expired. Please login again."}, 400

        user_email = session.get("otp_pending_email")
        user_name = session.get("otp_pending_name")

        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("DELETE FROM otp_tokens WHERE user_id = ? AND used = 0", (user_id,))
        db._connection.commit()

        otp_code = _create_otp_token(user_id)
        success, error_message = _send_otp_email(user_email, user_name, otp_code)

        if success:
            logger.info(f"[LOGIN_OTP_RESENT] User: {user_email}")
            return {"success": "OTP resent to your email"}, 200
        else:
            _discard_otp_token(user_id, otp_code)
            logger.warning(f"[LOGIN_OTP_RESEND_FAILED] User: {user_email}, Error: {error_message}")
            return {"error": f"Failed to resend OTP. {error_message or ''}"}, 500

    # ====================================================================
    # REGISTER ROUTE
    # ====================================================================
    @app.route("/register", methods=["GET", "POST"])
    @limiter.limit("10 per hour")
    def user_register():
        if session.get("user_id"):
            return redirect(url_for("user_dashboard"))

        if request.method == "POST":
            name = _sanitize_input(request.form.get("full_name", "").strip())
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")
            email_optin = request.form.get("email_optin", "") == "on"

            logger.info(f"[REGISTRATION_ATTEMPT] Email: {email}, Email Opt-in: {email_optin}")

            error = None

            if not name:
                error = "Full name is required."
            elif not email:
                error = "Email is required."
            else:
                is_valid, email_error = _validate_email(email)
                if not is_valid:
                    error = email_error
                elif not password:
                    error = "Password is required."
                elif password != confirm_password:
                    error = "Passwords do not match."
                else:
                    is_valid, password_error = _is_valid_password(password)
                    if not is_valid:
                        error = password_error

            if error is None:
                try:
                    db = _get_db()
                    existing = db.get_user_by_email(email)
                    if existing is not None:
                        logger.warning(f"[REGISTRATION_FAILED] Email already exists - {email}")
                        error = "Email already registered."
                except Exception as e:
                    logger.error(f"Database error during registration: {e}")
                    error = "An error occurred. Please try again."

            if error is not None:
                return render_template("user_register.html", error=error)

            try:
                db = _get_db()
                user_id = db.create_user(
                    name=name,
                    email=email,
                    password_hash=generate_password_hash(password),
                    role="user",
                    status="active"
                )

                # Auto-verify user since email verification is disabled
                db.update_user(user_id, is_email_verified=True)
                
                # Store email opt-in preference
                import json
                prefs = {"email_optin": email_optin}
                db.update_user(user_id, notification_preferences=json.dumps(prefs))
                
                # Send welcome email only if user opted in
                if email_optin:
                    try:
                        sent, mail_error = _send_welcome_email(email, name)
                        if sent:
                            logger.info(f"[WELCOME_EMAIL_SENT] User: {email}")
                        else:
                            logger.warning(f"[WELCOME_EMAIL_FAILED] User: {email}, Error: {mail_error}")
                    except Exception as email_error:
                        # Don't block registration if email fails
                        logger.warning(f"[WELCOME_EMAIL_FAILED] User: {email}, Error: {email_error}")
                
                logger.info(f"[REGISTRATION_SUCCESS] New user registered: {email}")
                
                success_msg = "Registration successful! You can now login with your credentials."
                if email_optin:
                    success_msg += " Welcome email sent!"
                
                return render_template("user_register.html",
                    success=True,
                    message=success_msg)
                    
            except Exception as e:
                logger.error(f"Error during user registration: {e}")
                import traceback
                traceback.print_exc()
                return render_template("user_register.html", error="Registration failed. Please try again.")

        # GET request - show registration form
        return render_template("user_register.html")

    # ====================================================================
    # VERIFY EMAIL ROUTE
    # ====================================================================
    @app.route("/verify-email", methods=["GET", "POST"])
    def verify_email():
        if request.method == "GET":
            token = request.args.get("token", "")

            if not token:
                logger.warning("[EMAIL_VERIFY_FAILED] No verification token provided")
                return render_template("verify_email.html", error="No verification token provided")

            db = _get_db()
            cursor = db._connection.cursor()
            cursor.execute("SELECT id, user_id, expires_at FROM otp_tokens WHERE token = ? AND used = 0", (token,))
            token_row = cursor.fetchone()

            if not token_row:
                logger.warning("[EMAIL_VERIFY_FAILED] Invalid or already used token")
                return render_template("verify_email.html", error="Invalid or expired verification token")

            token_id = token_row[0]
            user_id = token_row[1]
            expires_at = token_row[2]

            if dt.fromisoformat(expires_at) < dt.now(timezone.utc):
                logger.warning("[EMAIL_VERIFY_FAILED] Token expired")
                return render_template("verify_email.html", error="Verification token has expired. Please register again.")

            cursor.execute("UPDATE otp_tokens SET used = 1 WHERE id = ?", (token_id,))
            db._connection.commit()

            db.update_user(user_id, is_email_verified=True, status="active")

            logger.info(f"✅ Email verified for user {user_id}")

            return render_template(
                "verify_email.html",
                success=True,
                message="Email verified successfully! You can now log in."
            )

        return render_template("verify_email.html")

    @app.route("/verify-registration-otp", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def verify_registration_otp():
        pending_email = session.get("pending_registration_email")
        if not pending_email:
            return redirect(url_for("user_register"))

        if request.method == "POST":
            otp_code = request.form.get("otp", "").strip()
            if not otp_code or len(otp_code) != 6:
                return render_template("verify_registration_otp.html", error="Please enter a valid 6-digit code.", email=pending_email)

            pending_user_id = session.get("pending_registration_user_id")
            if not pending_user_id:
                return render_template("verify_registration_otp.html", error="Session expired. Please register again.", email=pending_email)

            is_valid, message = _validate_otp_token(pending_user_id, otp_code)
            if is_valid:
                try:
                    db = _get_db()
                    db.update_user(pending_user_id, is_email_verified=True, status="active")
                    db.log_activity(
                        actor=pending_email,
                        action="email_verified_registration",
                        entity_type="user",
                        entity_id=pending_user_id,
                        details="Email verified during registration"
                    )
                    session.pop("pending_registration_email", None)
                    session.pop("pending_registration_user_id", None)
                    logger.info(f"Email verified for new user: {pending_email}")
                    return redirect(url_for("user_login"))
                except Exception as e:
                    logger.error(f"Error marking email as verified: {e}")
                    return render_template("verify_registration_otp.html", error="Verification failed. Please try again.", email=pending_email)
            else:
                return render_template("verify_registration_otp.html", error="Invalid or expired OTP code.", email=pending_email)

        return render_template("verify_registration_otp.html", email=pending_email)

    @app.route("/forgot-password", methods=["GET", "POST"])
    @limiter.limit("3 per minute")
    def forgot_password():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            if not email:
                return render_template("forgot_password.html", error="Email is required.")

            try:
                db = _get_db()
                user = db.get_user_by_email(email)
                if user:
                    user_id = user["id"]
                    user_name = user.get("name", "User")
                    otp_code = _create_otp_token(user_id)
                    if otp_code:
                        email_sent, _ = _send_otp_email(email, user_name, otp_code)
                        if email_sent:
                            session["password_reset_email"] = email
                            session["password_reset_user_id"] = user_id
                            logger.info(f"Password reset OTP sent to: {email}")
                            return redirect(url_for("reset_password_otp"))
                        else:
                            return render_template("forgot_password.html", error="Failed to send reset email. Please try again.")
                    else:
                        return render_template("forgot_password.html", error="Failed to generate reset code. Please try again.")
                else:
                    return render_template("forgot_password.html",
                        success="If an account exists with that email, you'll receive a reset code shortly.")
            except Exception as e:
                logger.error(f"Error in forgot password: {e}")
                return render_template("forgot_password.html", error="An error occurred. Please try again.")

        return render_template("forgot_password.html")

    @app.route("/reset-password-otp", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def reset_password_otp():
        reset_email = session.get("password_reset_email")
        if not reset_email:
            return redirect(url_for("forgot_password"))

        if request.method == "POST":
            otp_code = request.form.get("otp", "").strip()
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not otp_code or len(otp_code) != 6:
                return render_template("reset_password_otp.html", error="Please enter a valid 6-digit OTP.", email=reset_email)
            if not new_password:
                return render_template("reset_password_otp.html", error="Please enter a new password.", email=reset_email)
            if new_password != confirm_password:
                return render_template("reset_password_otp.html", error="Passwords do not match.", email=reset_email)

            is_valid, password_error = _is_valid_password(new_password)
            if not is_valid:
                return render_template("reset_password_otp.html", error=password_error, email=reset_email)

            reset_user_id = session.get("password_reset_user_id")
            if not reset_user_id:
                return render_template("reset_password_otp.html", error="Session expired. Please try again.", email=reset_email)

            is_valid, message = _validate_otp_token(reset_user_id, otp_code)
            if is_valid:
                try:
                    db = _get_db()
                    db.update_user(
                        reset_user_id,
                        password_hash=generate_password_hash(new_password),
                        last_password_change=_utc_now()
                    )
                    db.log_activity(
                        actor=reset_email,
                        action="password_reset_success",
                        entity_type="user",
                        entity_id=reset_user_id,
                        details="Password reset via OTP"
                    )
                    session.pop("password_reset_email", None)
                    session.pop("password_reset_user_id", None)
                    logger.info(f"Password reset successfully for: {reset_email}")
                    return render_template("password_reset_success.html")
                except Exception as e:
                    logger.error(f"Error resetting password: {e}")
                    return render_template("reset_password_otp.html", error="Password reset failed. Please try again.", email=reset_email)
            else:
                return render_template("reset_password_otp.html", error="Invalid or expired OTP code.", email=reset_email)

        return render_template("reset_password_otp.html", email=reset_email)

    @app.route("/admin/dashboard")
    @require_admin
    def admin_dashboard():
        db = _get_db()
        try:
            cursor = db._connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM lost_items")
            total_lost = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM found_items")
            total_found = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE status = ?", ("pending",))
            active_claims = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE status = ?", ("approved",))
            returned_items = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM users WHERE role != ?", ("admin",))
            total_users = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE status = ?", ("rejected",))
            rejected_claims = cursor.fetchone()[0]
            cursor.execute("SELECT * FROM claim_requests WHERE status = ? ORDER BY submitted_at DESC LIMIT 5", ("pending",))
            cols = [description[0] for description in cursor.description]
            pending_claims = [dict(zip(cols, row)) for row in cursor.fetchall()]
            cursor.execute("SELECT * FROM lost_items ORDER BY reported_at DESC LIMIT 5")
            cols = [description[0] for description in cursor.description]
            recent_lost = [dict(zip(cols, row)) for row in cursor.fetchall()]
            cursor.execute("SELECT * FROM found_items ORDER BY reported_at DESC LIMIT 5")
            cols = [description[0] for description in cursor.description]
            recent_found = [dict(zip(cols, row)) for row in cursor.fetchall()]
            cursor.execute("SELECT * FROM activity_logs ORDER BY created_at DESC LIMIT 8")
            cols = [description[0] for description in cursor.description]
            recent_activity = [dict(zip(cols, row)) for row in cursor.fetchall()]
            cursor.execute("SELECT category, COUNT(*) as cnt FROM lost_items GROUP BY category ORDER BY cnt DESC")
            lost_categories = [{"_id": row[0], "cnt": row[1]} for row in cursor.fetchall()]
            cursor.execute("SELECT category, COUNT(*) as cnt FROM found_items GROUP BY category ORDER BY cnt DESC")
            found_categories = [{"_id": row[0], "cnt": row[1]} for row in cursor.fetchall()]
            cursor.execute("SELECT status, COUNT(*) as cnt FROM claim_requests GROUP BY status")
            claim_statuses = [{"_id": row[0], "cnt": row[1]} for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error loading admin dashboard: {e}")
            total_lost = total_found = active_claims = returned_items = total_users = rejected_claims = 0
            pending_claims = recent_lost = recent_found = recent_activity = []
            lost_categories = found_categories = claim_statuses = []

        return render_template(
            "admin_dashboard.html",
            total_lost=total_lost, total_found=total_found,
            active_claims=active_claims, returned_items=returned_items,
            total_users=total_users, rejected_claims=rejected_claims,
            pending_claims=pending_claims, recent_lost=recent_lost,
            recent_found=recent_found, recent_activity=recent_activity,
            lost_categories=lost_categories, found_categories=found_categories,
            claim_statuses=claim_statuses,
            page_title="Admin Dashboard", active_page="dashboard",
        )

    @app.route("/admin/lost-items")
    @require_admin
    def lost_items():
        db = _get_db()
        q = request.args.get("q", "").strip()
        category_filter = request.args.get("category", "").strip()
        status_filter = request.args.get("status", "").strip()
        page = request.args.get("page", 1, type=int)
        per_page = 20
        try:
            cursor = db._connection.cursor()
            query = "SELECT * FROM lost_items WHERE 1=1"
            params = []
            if q:
                query += " AND (item_name LIKE ? OR description LIKE ? OR location LIKE ?)"
                q_param = f"%{q}%"
                params.extend([q_param, q_param, q_param])
            if category_filter:
                query += " AND category = ?"
                params.append(category_filter)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            count_query = query.replace("SELECT *", "SELECT COUNT(*)")
            cursor.execute(count_query, params)
            total_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM lost_items WHERE status = ?", ("pending",))
            pending_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM lost_items WHERE status IN (?, ?)", ("claimed", "matched"))
            claimed_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE item_type = ?", ("lost",))
            claims_count = cursor.fetchone()[0]
            offset = (page - 1) * per_page
            query += " ORDER BY reported_at DESC LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
            cursor.execute(query, params)
            cols = [description[0] for description in cursor.description]
            items = [dict(zip(cols, row)) for row in cursor.fetchall()]
            total_pages = (total_count + per_page - 1) // per_page
            stats = {"total": total_count, "pending": pending_count, "claims": claims_count, "claimed": claimed_count}
            categories = ["electronics", "accessories", "books", "clothing", "keys", "documents", "jewelry", "wallet", "other"]
            statuses = ["open", "pending", "matched", "claimed", "closed"]
            return render_template("lost_items.html", items=items, stats=stats, q=q,
                category_filter=category_filter, status_filter=status_filter,
                categories=categories, statuses=statuses, page=page,
                total_pages=total_pages, total_count=total_count,
                page_title="Lost Items", active_page="lost")
        except Exception as e:
            logger.error(f"Error loading lost items: {e}")
            return render_template("lost_items.html", items=[], stats={}, page=1,
                total_pages=0, total_count=0, categories=[], statuses=[], error="Failed to load items")

    @app.route("/admin/found-items")
    @require_admin
    def found_items():
        db = _get_db()
        q = request.args.get("q", "").strip()
        category_filter = request.args.get("category", "").strip()
        status_filter = request.args.get("status", "").strip()
        page = request.args.get("page", 1, type=int)
        per_page = 20
        try:
            cursor = db._connection.cursor()
            query = "SELECT * FROM found_items WHERE 1=1"
            params = []
            if q:
                query += " AND (item_name LIKE ? OR description LIKE ? OR location LIKE ?)"
                q_param = f"%{q}%"
                params.extend([q_param, q_param, q_param])
            if category_filter:
                query += " AND category = ?"
                params.append(category_filter)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            count_query = query.replace("SELECT *", "SELECT COUNT(*)")
            cursor.execute(count_query, params)
            total_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM found_items WHERE status = ?", ("pending",))
            pending_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM found_items WHERE status IN (?, ?)", ("claimed", "matched"))
            claimed_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE item_type = ?", ("found",))
            claims_count = cursor.fetchone()[0]
            offset = (page - 1) * per_page
            query += " ORDER BY reported_at DESC LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
            cursor.execute(query, params)
            cols = [description[0] for description in cursor.description]
            items = [dict(zip(cols, row)) for row in cursor.fetchall()]
            total_pages = (total_count + per_page - 1) // per_page
            stats = {"total": total_count, "pending": pending_count, "claims": claims_count, "claimed": claimed_count}
            categories = ["electronics", "accessories", "books", "clothing", "keys", "documents", "jewelry", "wallet", "other"]
            statuses = ["stored", "pending", "matched", "claimed", "returned", "closed"]
            return render_template("found_items.html", items=items, stats=stats, q=q,
                category_filter=category_filter, status_filter=status_filter,
                categories=categories, statuses=statuses, page=page,
                total_pages=total_pages, total_count=total_count,
                page_title="Found Items", active_page="found")
        except Exception as e:
            logger.error(f"Error loading found items: {e}")
            return render_template("found_items.html", items=[], stats={}, page=1,
                total_pages=0, total_count=0, categories=[], statuses=[], error="Failed to load items")

    @app.route("/admin/claims")
    @require_admin
    def claim_requests():
        db = _get_db()
        try:
            cursor = db._connection.cursor()
            cursor.execute("SELECT * FROM claim_requests ORDER BY submitted_at DESC")
            cols = [description[0] for description in cursor.description]
            claims_data = [dict(zip(cols, row)) for row in cursor.fetchall()]
            claims = []
            for claim in claims_data:
                item_name = "Unknown Item"
                if claim.get("item_type") == "lost":
                    cursor.execute("SELECT item_name FROM lost_items WHERE id = ?", (claim.get("item_id"),))
                    row = cursor.fetchone()
                    if row:
                        item_name = row[0]
                elif claim.get("item_type") == "found":
                    cursor.execute("SELECT item_name FROM found_items WHERE id = ?", (claim.get("item_id"),))
                    row = cursor.fetchone()
                    if row:
                        item_name = row[0]
                claim["item_name"] = item_name
                claims.append(claim)
            return render_template("admin_claim_list.html", claims=claims, page_title="Claim Requests", active_page="claims")
        except Exception as e:
            logger.error(f"Error loading claims: {e}")
            return render_template("admin_claim_list.html", claims=[], error="Failed to load claims")

    @app.post("/admin/claims/<int:claim_id>/approve")
    @require_admin
    def approve_claim(claim_id: int):
        db = _get_db()
        try:
            cursor = db._connection.cursor()
            cursor.execute("SELECT * FROM claim_requests WHERE id = ?", (claim_id,))
            cols = [description[0] for description in cursor.description]
            claim_row = cursor.fetchone()
            if not claim_row:
                return redirect(url_for("claim_requests"))
            claim = dict(zip(cols, claim_row))
            cursor.execute("UPDATE claim_requests SET status = ?, reviewed_at = ? WHERE id = ?",
                          ("approved", _utc_now(), claim_id))
            db._connection.commit()
            user = db.get_user_by_id(claim["user_id"])
            if user and user.get("email"):
                try:
                    if claim["item_type"].lower() == "lost":
                        cursor.execute("SELECT item_name FROM lost_items WHERE id = ?", (claim["item_id"],))
                    else:
                        cursor.execute("SELECT item_name FROM found_items WHERE id = ?", (claim["item_id"],))
                    row = cursor.fetchone()
                    item_name = row[0] if row else "Unknown Item"
                    _send_claim_approved_email(user.get("email"), user.get("name", "User"), claim["item_type"], item_name)
                except Exception as e:
                    logger.error(f"Error sending claim approval email: {e}")
            db.log_activity(actor="admin", action="approve_claim", entity_type="claim_request",
                entity_id=claim_id, details="Claim approved")
        except Exception as e:
            logger.error(f"Error approving claim: {e}")
        return redirect(url_for("claim_requests"))

    @app.post("/admin/claims/<int:claim_id>/reject")
    @require_admin
    def reject_claim(claim_id: int):
        db = _get_db()
        try:
            cursor = db._connection.cursor()
            cursor.execute("SELECT * FROM claim_requests WHERE id = ?", (claim_id,))
            cols = [description[0] for description in cursor.description]
            claim_row = cursor.fetchone()
            if not claim_row:
                return redirect(url_for("claim_requests"))
            claim = dict(zip(cols, claim_row))
            reason = request.form.get("rejection_reason", "").strip()
            cursor.execute("UPDATE claim_requests SET status = ?, reviewed_at = ? WHERE id = ?",
                          ("rejected", _utc_now(), claim_id))
            db._connection.commit()
            user = db.get_user_by_id(claim["user_id"])
            if user and user.get("email"):
                try:
                    if claim["item_type"].lower() == "lost":
                        cursor.execute("SELECT item_name FROM lost_items WHERE id = ?", (claim["item_id"],))
                    else:
                        cursor.execute("SELECT item_name FROM found_items WHERE id = ?", (claim["item_id"],))
                    row = cursor.fetchone()
                    item_name = row[0] if row else "Unknown Item"
                    _send_claim_rejected_email(user.get("email"), user.get("name", "User"), claim["item_type"], item_name, reason)
                except Exception as e:
                    logger.error(f"Error sending claim rejection email: {e}")
            db.log_activity(actor="admin", action="reject_claim", entity_type="claim_request",
                entity_id=claim_id,
                details=f"Claim rejected{f' - Reason: {reason}' if reason else ''}")
        except Exception as e:
            logger.error(f"Error rejecting claim: {e}")
        return redirect(url_for("claim_requests"))

    @app.route("/admin/users")
    @require_admin
    def user_management():
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT id, email, full_name as name, status, is_blocked, created_at, last_seen FROM users WHERE role = ? ORDER BY created_at DESC", ("user",))
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        users = [dict(zip(columns, row)) for row in rows] if rows else []
        return render_template("user_management.html", users=users, page_title="User Management", active_page="users")

    @app.route("/admin/reports")
    @require_admin
    def admin_reports():
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = ?", ("user",))
        user_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM lost_items")
        lost_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM found_items")
        found_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM claim_requests")
        claims_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM activity_logs")
        logs_count = cursor.fetchone()[0]
        stats = {"users": user_count, "lost": lost_count, "found": found_count, "claims": claims_count, "logs": logs_count}
        cursor.execute("SELECT id, actor, action, entity_type, entity_id, details, created_at FROM activity_logs ORDER BY created_at DESC LIMIT 50")
        columns = [description[0] for description in cursor.description]
        log_rows = cursor.fetchall()
        logs = [dict(zip(columns, row)) for row in log_rows] if log_rows else []
        return render_template("admin_reports.html", stats=stats, logs=logs, page_title="Reports & Logs", active_page="reports")

    @app.get("/admin/export/<string:dataset>")
    @require_admin
    def admin_export(dataset: str):
        db = _get_db()
        timestamp = dt.now().strftime("%Y%m%d_%H%M%S")
        cursor = db._connection.cursor()
        if dataset == "lost-items":
            columns = [("id","ID"),("item_name","Item Name"),("category","Category"),("description","Description"),("location","Location"),("status","Status"),("reported_at","Reported At"),("user_id","User ID")]
            cursor.execute("SELECT id, item_name, category, description, location, status, reported_at, user_id FROM lost_items ORDER BY reported_at DESC")
            col_names = [description[0] for description in cursor.description]
            rows = [dict(zip(col_names, row)) for row in cursor.fetchall()]
            return _csv_download_response(f"lost_items_{timestamp}.csv", columns, rows)
        if dataset == "found-items":
            columns = [("id","ID"),("item_name","Item Name"),("category","Category"),("description","Description"),("location","Location"),("status","Status"),("reported_at","Reported At"),("user_id","User ID")]
            cursor.execute("SELECT id, item_name, category, description, location, status, reported_at, user_id FROM found_items ORDER BY reported_at DESC")
            col_names = [description[0] for description in cursor.description]
            rows = [dict(zip(col_names, row)) for row in cursor.fetchall()]
            return _csv_download_response(f"found_items_{timestamp}.csv", columns, rows)
        if dataset == "users":
            columns = [("id","ID"),("full_name","Name"),("email","Email"),("role","Role"),("status","Status"),("is_blocked","Is Blocked"),("created_at","Created At"),("last_seen","Last Seen")]
            cursor.execute("SELECT id, full_name, email, role, status, is_blocked, created_at, last_seen FROM users WHERE role = ? ORDER BY created_at DESC", ("user",))
            col_names = [description[0] for description in cursor.description]
            rows = [dict(zip(col_names, row)) for row in cursor.fetchall()]
            return _csv_download_response(f"users_{timestamp}.csv", columns, rows)
        abort(404)

    @app.post("/admin/users/<int:user_id>/block")
    @require_admin
    def block_user(user_id: int):
        db = _get_db()
        db.update_user(user_id, is_blocked=True, status="suspended")
        db.log_activity(actor="admin", action="block_user", entity_type="user",
            entity_id=user_id, details="User blocked")
        return redirect(url_for("user_management"))

    @app.post("/admin/users/<int:user_id>/unblock")
    @require_admin
    def unblock_user(user_id: int):
        db = _get_db()
        db.update_user(user_id, is_blocked=False, status="active")
        db.log_activity(actor="admin", action="unblock_user", entity_type="user",
            entity_id=user_id, details="User unblocked")
        return redirect(url_for("user_management"))

    @app.post("/admin/lost-items/<int:item_id>/status")
    @require_admin
    def update_lost_item_status(item_id: int):
        new_status = request.form.get("status", "").strip()
        if new_status not in ["open", "pending", "matched", "claimed", "closed"]:
            abort(400)
        db = _get_db()
        db.update_lost_item(item_id, status=new_status)
        db.log_activity(actor="admin", action="update_status", entity_type="lost_item",
            entity_id=item_id, details=f"Status changed to {new_status}")
        return redirect(url_for("lost_items"))

    @app.post("/admin/found-items/<int:item_id>/status")
    @require_admin
    def update_found_item_status(item_id: int):
        new_status = request.form.get("status", "").strip()
        if new_status not in ["stored", "pending", "matched", "claimed", "returned", "closed"]:
            abort(400)
        db = _get_db()
        db.update_found_item(item_id, status=new_status)
        db.log_activity(actor="admin", action="update_status", entity_type="found_item",
            entity_id=item_id, details=f"Status changed to {new_status}")
        return redirect(url_for("found_items"))

    @app.post("/admin/lost-items/<int:item_id>/delete")
    @require_admin
    def delete_lost_item(item_id: int):
        db = _get_db()
        db.delete_lost_item(item_id)
        db.log_activity(actor="admin", action="delete_item", entity_type="lost_item",
            entity_id=item_id, details="Lost item deleted")
        return redirect(url_for("lost_items"))

    @app.post("/admin/found-items/<int:item_id>/delete")
    @require_admin
    def delete_found_item(item_id: int):
        db = _get_db()
        db.delete_found_item(item_id)
        db.log_activity(actor="admin", action="delete_item", entity_type="found_item",
            entity_id=item_id, details="Found item deleted")
        return redirect(url_for("found_items"))

    @app.get("/admin/export/claims")
    @require_admin
    def export_claims():
        db = _get_db()
        timestamp = dt.now().strftime("%Y%m%d_%H%M%S")
        columns = [
            ("id","ID"),("claim_code","Claim Code"),("item_type","Item Type"),("item_id","Item ID"),
            ("claimant_name","Claimant"),("status","Status"),("risk_level","Risk Level"),
            ("verification_score","Score"),("submitted_at","Submitted"),("reviewed_at","Reviewed")
        ]
        cursor = db._connection.cursor()
        cursor.execute("SELECT id, claim_code, item_type, item_id, claimant_name, status, risk_level, verification_score, submitted_at, reviewed_at FROM claim_requests ORDER BY submitted_at DESC")
        col_names = [description[0] for description in cursor.description]
        rows = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        return _csv_download_response(f"claims_{timestamp}.csv", columns, rows)

    @app.route("/dashboard")
    @require_login
    def user_dashboard():
        user_id = session["user_id"]
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at FROM lost_items WHERE user_id = ? ORDER BY reported_at DESC", (user_id,))
        col_names = [description[0] for description in cursor.description]
        lost_items = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at FROM found_items WHERE user_id = ? ORDER BY reported_at DESC", (user_id,))
        col_names = [description[0] for description in cursor.description]
        found_items = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        cursor.execute("SELECT id, claim_code, item_type, item_id, status, submitted_at FROM claim_requests WHERE user_id = ? ORDER BY submitted_at DESC", (user_id,))
        col_names = [description[0] for description in cursor.description]
        claims_data = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        claims = []
        for claim in claims_data:
            item_name = "Unknown Item"
            if claim.get("item_type") == "lost":
                cursor.execute("SELECT item_name FROM lost_items WHERE id = ?", (claim.get("item_id"),))
                item_row = cursor.fetchone()
                if item_row:
                    item_name = item_row[0]
            elif claim.get("item_type") == "found":
                cursor.execute("SELECT item_name FROM found_items WHERE id = ?", (claim.get("item_id"),))
                item_row = cursor.fetchone()
                if item_row:
                    item_name = item_row[0]
            claim["item_name"] = item_name
            claims.append(claim)
        stats = {
            "lost_count": len(lost_items), "found_count": len(found_items),
            "claims_count": len(claims),
            "pending_count": sum(1 for c in claims if c.get("status") == "pending"),
            "approved_count": sum(1 for c in claims if c.get("status") == "approved"),
        }
        return render_template("user_dashboard.html", user_name=session.get("user_name", ""),
            lost_items=lost_items, found_items=found_items, claims=claims, stats=stats)

    @app.route("/profile", methods=["GET", "POST"])
    @require_login
    def user_profile():
        db = _get_db()
        user = db.get_user_by_id(session["user_id"])
        if not user:
            return redirect(url_for("user_login"))
        if request.method == "POST":
            action = request.form.get("action")
            if action == "update_profile":
                name = _sanitize_input(request.form.get("name", "").strip())
                if not name:
                    return render_template("user_profile.html", user=user, error="Name is required.")
                db.update_user(session["user_id"], name=name)
                session["user_name"] = name
                user = db.get_user_by_id(session["user_id"])
                return render_template("user_profile.html", user=user, success="Profile updated successfully!")
            if action == "change_password":
                current_password = request.form.get("current_password", "")
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")
                if not check_password_hash(user["password_hash"], current_password):
                    return render_template("user_profile.html", user=user, error="Current password is incorrect.")
                if new_password != confirm_password:
                    return render_template("user_profile.html", user=user, error="New passwords do not match.")
                is_valid, pw_error = _is_valid_password(new_password)
                if not is_valid:
                    return render_template("user_profile.html", user=user, error=pw_error)
                db.update_user(
                    session["user_id"],
                    password_hash=generate_password_hash(new_password),
                    last_password_change=_utc_now()
                )
                user = db.get_user_by_id(session["user_id"])
                return render_template("user_profile.html", user=user, success="Password changed successfully!")
        cursor = db._connection.cursor()
        cursor.execute("SELECT id, actor, action, entity_type, entity_id, details, created_at FROM activity_logs WHERE actor = ? ORDER BY created_at DESC LIMIT 15", (user.get("email"),))
        col_names = [description[0] for description in cursor.description]
        activity = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        return render_template("user_profile.html", user=user, activity=activity)

    @app.route("/report-lost", methods=["GET", "POST"])
    @require_login
    def report_lost_item():
        if request.method == "POST":
            item_name = _sanitize_input(request.form.get("item_name", "").strip())
            category = _sanitize_input(request.form.get("category", "").strip())
            description = _sanitize_input(request.form.get("description", "").strip())
            location = _sanitize_input(request.form.get("location", "").strip())
            color = _sanitize_input(request.form.get("color", "").strip())
            picture_file = request.files.get("picture")
            error = None
            if not item_name:
                error = "Item name is required."
            elif len(item_name) > 200:
                error = "Item name too long (max 200 characters)."
            elif not category:
                error = "Category is required."
            elif not location:
                error = "Location is required."
            elif len(description) > 1000:
                error = "Description too long (max 1000 characters)."
            if error:
                return render_template("report_lost_item.html", error=error)
            picture_filename = None
            if picture_file and picture_file.filename:
                picture_filename, upload_error = _save_upload_file(picture_file)
                if upload_error:
                    return render_template("report_lost_item.html", error=upload_error)
            try:
                db = _get_db()
                claim_code = _generate_claim_code()
                db.create_lost_item(
                    item_name=item_name,
                    category=category,
                    description=description,
                    location=location,
                    user_id=session["user_id"],
                    image_path=picture_filename
                )
                cache.invalidate("lost")
                db.log_activity(actor="user", action="report_lost", entity_type="lost_item",
                    details=f"Lost item reported: {item_name}")
                logger.info(f"Lost item reported: {item_name} by user {session['user_id']}")
                
                # Send confirmation email
                user = db.get_user_by_id(session["user_id"])
                if user and user.get("email"):
                    try:
                        _send_item_report_confirmation_email(
                            user_email=user.get("email"),
                            user_name=user.get("name", "User"),
                            item_name=item_name,
                            item_type="lost",
                            claim_code=claim_code,
                            location=location,
                            category=category
                        )
                        logger.info(f"Confirmation email sent to {user.get('email')}")
                    except Exception as email_error:
                        logger.warning(f"Failed to send confirmation email: {email_error}")
                
                return render_template("report_lost_item.html", success=True, claim_code=claim_code,
                    message=f"Lost item '{item_name}' reported successfully! Your claim code is {claim_code}.")
            except Exception as e:
                logger.error(f"Error reporting lost item: {e}")
                return render_template("report_lost_item.html", error="Failed to report item. Please try again.")
        return render_template("report_lost_item.html")

    @app.route("/report-found", methods=["GET", "POST"])
    @require_login
    def report_found_item():
        if request.method == "POST":
            item_name = _sanitize_input(request.form.get("item_name", "").strip())
            category = _sanitize_input(request.form.get("category", "").strip())
            description = _sanitize_input(request.form.get("description", "").strip())
            location = _sanitize_input(request.form.get("location", "").strip())
            color = _sanitize_input(request.form.get("color", "").strip())
            picture_file = request.files.get("picture")
            error = None
            if not item_name:
                error = "Item name is required."
            elif len(item_name) > 200:
                error = "Item name too long (max 200 characters)."
            elif not category:
                error = "Category is required."
            elif not location:
                error = "Location is required."
            elif len(description) > 1000:
                error = "Description too long (max 1000 characters)."
            if error:
                return render_template("report_found_item.html", error=error)
            picture_filename = None
            if picture_file and picture_file.filename:
                picture_filename, upload_error = _save_upload_file(picture_file)
                if upload_error:
                    return render_template("report_found_item.html", error=upload_error)
            try:
                db = _get_db()
                db.create_found_item(
                    item_name=item_name,
                    category=category,
                    description=description,
                    location=location,
                    user_id=session["user_id"],
                    image_path=picture_filename
                )
                cache.invalidate("found")
                db.log_activity(actor="user", action="report_found", entity_type="found_item",
                    details=f"Found item reported: {item_name}")
                logger.info(f"Found item reported: {item_name} by user {session['user_id']}")
                
                # Send confirmation email
                user = db.get_user_by_id(session["user_id"])
                if user and user.get("email"):
                    try:
                        _send_item_report_confirmation_email(
                            user_email=user.get("email"),
                            user_name=user.get("name", "User"),
                            item_name=item_name,
                            item_type="found",
                            claim_code="",
                            location=location,
                            category=category
                        )
                        logger.info(f"Confirmation email sent to {user.get('email')}")
                    except Exception as email_error:
                        logger.warning(f"Failed to send confirmation email: {email_error}")
                
                return render_template("report_found_item.html", success=True,
                    message=f"Found item '{item_name}' reported successfully!")
            except Exception as e:
                logger.error(f"Error reporting found item: {e}")
                return render_template("report_found_item.html", error="Failed to report item. Please try again.")
        return render_template("report_found_item.html")

    @app.route("/claim-item", methods=["GET", "POST"])
    @require_login
    def claim_item():
        item_id_str = request.args.get("item_id")
        item_type = request.args.get("type", "")
        db = _get_db()
        selected_item = None
        if item_id_str and item_type:
            try:
                item_id = int(item_id_str)
                cursor = db._connection.cursor()
                if item_type == "lost":
                    cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM lost_items WHERE id = ?", (item_id,))
                elif item_type == "found":
                    cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM found_items WHERE id = ?", (item_id,))
                row = cursor.fetchone()
                if row:
                    col_names = [description[0] for description in cursor.description]
                    selected_item = dict(zip(col_names, row))
            except (ValueError, TypeError):
                pass

        if request.method == "POST":
            claim_code = request.form.get("claim_code", "").strip().upper()
            item_type = request.form.get("item_type", "").strip()
            item_id = request.form.get("item_id", "").strip()
            proof_text = request.form.get("proof_text", "").strip()
            verification_q1 = request.form.get("verification_q1", "").strip()
            verification_q2 = request.form.get("verification_q2", "").strip()
            verification_q3 = request.form.get("verification_q3", "").strip()
            proof_image = request.files.get("proof_image")
            claimant_name = session.get("user_name", "")
            error = None
            if not claim_code:
                error = "Claim code is required."
            elif not re.match(r'^CL-\d{5}$', claim_code):
                error = "Claim code must be in the format CL-XXXXX (e.g., CL-12345)."
            elif not item_type or item_type not in ["lost", "found"]:
                error = "Invalid item type."
            elif not item_id:
                error = "Item ID is required."
            elif len(proof_text) < 20:
                error = "Please provide detailed proof (at least 20 characters)."
            elif not verification_q1 or not verification_q2:
                error = "Please answer all verification questions."
            if error:
                return render_template("claim_item.html", error=error, selected_item=selected_item, item_type=item_type)
            proof_image_filename = None
            if proof_image:
                proof_image_filename, upload_error = _save_upload_file(proof_image)
                if upload_error:
                    return render_template("claim_item.html", error=upload_error, selected_item=selected_item, item_type=item_type)
            try:
                item_id_int = int(item_id)
                cursor = db._connection.cursor()
                if item_type == "lost":
                    cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM lost_items WHERE id = ? AND status != ?", (item_id_int, "claimed"))
                else:
                    cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM found_items WHERE id = ? AND status != ?", (item_id_int, "claimed"))
                row = cursor.fetchone()
                if row:
                    col_names = [description[0] for description in cursor.description]
                    matching_item = dict(zip(col_names, row))
                else:
                    matching_item = None
            except (ValueError, TypeError) as e:
                return render_template("claim_item.html", error="An error occurred while processing your claim.", selected_item=selected_item, item_type=item_type)
            if not matching_item:
                return render_template("claim_item.html", error="Item not found or already claimed.", selected_item=selected_item, item_type=item_type)
            verification_score = 0
            if len(verification_q1) > 10: verification_score += 1
            if len(verification_q2) > 10: verification_score += 1
            if verification_q3 and len(verification_q3) > 5: verification_score += 1
            if proof_image_filename: verification_score += 2
            if verification_score >= 4: risk_level = "low"
            elif verification_score >= 2: risk_level = "medium"
            else: risk_level = "high"
            verification_data = f"Q1: {verification_q1} | Q2: {verification_q2} | Q3: {verification_q3 or 'N/A'}"
            try:
                claim_id = db.create_claim(
                    claim_code=claim_code,
                    item_type=item_type,
                    item_id=item_id,
                    claimant_name=claimant_name,
                    user_id=session["user_id"],
                    risk_level=risk_level
                )
                db.log_activity(actor="user", action="submit_claim", entity_type="claim_request",
                    entity_id=claim_id,
                    details=f"Claim: {claim_code} | Risk: {risk_level} | Score: {verification_score}")
                logger.info(f"Claim submitted: ID={claim_id}, User={session['user_id']}, Risk={risk_level}")
                return render_template("claim_item.html", success=True,
                    message=f"Claim submitted successfully! Claim ID: #{claim_id} | Risk Level: {risk_level.upper()}.")
            except Exception as e:
                logger.error(f"Error creating claim: {e}")
                return render_template("claim_item.html", error="Failed to submit claim. Please try again.",
                    selected_item=selected_item, item_type=item_type)
        return render_template("claim_item.html", selected_item=selected_item, item_type=item_type)

    @app.route("/lost")
    def public_lost_items():
        page = request.args.get("page", 1, type=int)
        per_page = 20
        cache_key = f"public_lost_items_page_{page}"
        cached_data = cache.get(cache_key)
        if cached_data:
            items, total_count = cached_data
        else:
            db = _get_db()
            cursor = db._connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM lost_items")
            total_count = cursor.fetchone()[0]
            offset = (page - 1) * per_page
            cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM lost_items ORDER BY reported_at DESC LIMIT ? OFFSET ?", (per_page, offset))
            col_names = [description[0] for description in cursor.description]
            items = [dict(zip(col_names, row)) for row in cursor.fetchall()]
            cache.set(cache_key, (items, total_count))
        total_pages = (total_count + per_page - 1) // per_page
        if page < 1 or (total_pages > 0 and page > total_pages):
            abort(404)
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM lost_items WHERE status = ?", ("pending",))
        pending_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE item_type = ?", ("lost",))
        claims_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM lost_items WHERE status IN (?, ?)", ("claimed", "matched"))
        claimed_count = cursor.fetchone()[0]
        stats = {'total': total_count, 'pending': pending_count, 'claims': claims_count, 'claimed': claimed_count}
        return render_template("lost_items.html", items=items, stats=stats, page=page,
            total_pages=total_pages, total_count=total_count, page_title="Lost Items", active_page="lost")

    @app.route("/found")
    def public_found_items():
        page = request.args.get("page", 1, type=int)
        per_page = 20
        cache_key = f"public_found_items_page_{page}"
        cached_data = cache.get(cache_key)
        if cached_data:
            items, total_count = cached_data
        else:
            db = _get_db()
            cursor = db._connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM found_items")
            total_count = cursor.fetchone()[0]
            offset = (page - 1) * per_page
            cursor.execute("SELECT id, item_name, category, description, location, image_path, status, reported_at, user_id FROM found_items ORDER BY reported_at DESC LIMIT ? OFFSET ?", (per_page, offset))
            col_names = [description[0] for description in cursor.description]
            items = [dict(zip(col_names, row)) for row in cursor.fetchall()]
            cache.set(cache_key, (items, total_count))
        total_pages = (total_count + per_page - 1) // per_page
        if page < 1 or (total_pages > 0 and page > total_pages):
            abort(404)
        db = _get_db()
        cursor = db._connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM found_items WHERE status = ?", ("pending",))
        pending_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM claim_requests WHERE item_type = ?", ("found",))
        claims_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM found_items WHERE status IN (?, ?)", ("claimed", "matched"))
        claimed_count = cursor.fetchone()[0]
        stats = {'total': total_count, 'pending': pending_count, 'claims': claims_count, 'claimed': claimed_count}
        return render_template("found_items.html", items=items, stats=stats, page=page,
            total_pages=total_pages, total_count=total_count, page_title="Found Items", active_page="found")

    @app.route("/browse")
    @require_login
    def browse_items():
        query = request.args.get("q", "").strip()
        item_type = request.args.get("type", "all")
        category = request.args.get("category", "")
        page = request.args.get("page", 1, type=int)
        per_page = 12
        db = _get_db()
        offset = (page - 1) * per_page
        if item_type == "lost":
            items, total_count = db.search_lost_items(query=query, category=category, status="open", limit=per_page, offset=offset)
            for item in items: item["item_type"] = "lost"
        elif item_type == "found":
            items, total_count = db.search_found_items(query=query, category=category, status="stored", limit=per_page, offset=offset)
            for item in items: item["item_type"] = "found"
        else:
            lost_items, lost_count = db.search_lost_items(query=query, category=category, status="open", limit=per_page // 2 + 1, offset=offset)
            found_items, found_count = db.search_found_items(query=query, category=category, status="stored", limit=per_page // 2 + 1, offset=offset)
            total_count = lost_count + found_count
            for item in lost_items: item["item_type"] = "lost"
            for item in found_items: item["item_type"] = "found"
            items = lost_items + found_items
            items.sort(key=lambda x: x.get("reported_at", ""), reverse=True)
            items = items[:per_page]
        total_pages = (total_count + per_page - 1) // per_page
        categories = ["electronics", "accessories", "books", "clothing", "keys", "documents", "jewelry", "wallet", "other"]
        return render_template("browse_items.html", items=items, query=query, item_type=item_type,
            category=category, page=page, total_pages=total_pages, total_count=total_count, categories=categories)

    @app.route("/admin/settings", methods=["GET", "POST"])
    @require_admin
    def admin_settings():
        if request.method == "POST":
            action = request.form.get("action")
            if action == "change_password":
                current_password = request.form.get("current_password", "")
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")
                error = None
                db = _get_db()
                admin = db.get_user_by_id(session["user_id"])
                if not admin or not check_password_hash(admin.get("password_hash", ""), current_password):
                    error = "Current password is incorrect."
                elif not new_password:
                    error = "New password is required."
                elif new_password != confirm_password:
                    error = "New passwords do not match."
                else:
                    is_valid, password_error = _is_valid_password(new_password)
                    if not is_valid:
                        error = password_error
                if error:
                    return render_template("admin_settings.html", error=error, page_title="System Settings", active_page="settings")
                try:
                    db.update_user(
                        session["user_id"],
                        password_hash=generate_password_hash(new_password),
                        last_password_change=_utc_now()
                    )
                    db.log_activity(actor="admin", action="password_changed", entity_type="user",
                        entity_id=session["user_id"], details="Admin password changed")
                    logger.info(f"Admin password changed for user {session['user_id']}")
                    session.pop("force_password_change", None)
                    return render_template("admin_settings.html", success="Password changed successfully!", page_title="System Settings", active_page="settings")
                except Exception as e:
                    logger.error(f"Error changing admin password: {e}")
                    return render_template("admin_settings.html", error="Failed to change password.", page_title="System Settings", active_page="settings")
        return render_template("admin_settings.html", page_title="System Settings", active_page="settings")

    @app.route("/item/<string:item_type>/<string:item_id>")
    def item_detail(item_type, item_id):
        if item_type not in ("lost", "found"):
            abort(404)
        try:
            item_id_int = int(item_id)
        except (ValueError, TypeError):
            abort(404)
        db = _get_db()
        item = db.get_lost_item(item_id_int) if item_type == "lost" else db.get_found_item(item_id_int)
        if item is None:
            abort(404)
        reporter = db.get_user_by_id(item.get("user_id"))
        is_owner = session.get("user_id") == item.get("user_id")
        return render_template("item_detail.html", item=item, item_type=item_type, reporter=reporter, is_owner=is_owner)

    @app.route("/item/<string:item_type>/<string:item_id>/edit", methods=["GET", "POST"])
    @require_login
    def edit_item(item_type, item_id):
        if item_type not in ("lost", "found"):
            abort(404)
        try:
            item_id_int = int(item_id)
        except (ValueError, TypeError):
            abort(404)
        db = _get_db()
        item = db.get_lost_item(item_id_int) if item_type == "lost" else db.get_found_item(item_id_int)
        if item is None:
            abort(404)
        if item.get("user_id") != session.get("user_id"):
            abort(403)
        if request.method == "POST":
            item_name = _sanitize_input(request.form.get("item_name", "").strip())
            category = _sanitize_input(request.form.get("category", "").strip())
            description = _sanitize_input(request.form.get("description", "").strip())
            location = _sanitize_input(request.form.get("location", "").strip())
            color = _sanitize_input(request.form.get("color", "").strip())
            error = None
            if not item_name: error = "Item name is required."
            elif not category: error = "Category is required."
            elif not location: error = "Location is required."
            if error:
                return render_template("edit_item.html", item=item, item_type=item_type, error=error)
            updates = {"item_name": item_name, "category": category, "description": description, "location": location}
            if item_type == "lost":
                db.update_lost_item(item_id_int, **updates)
            else:
                db.update_found_item(item_id_int, **updates)
            db.log_activity(actor=session.get("user_name", "user"), action="edit_item",
                entity_type=f"{item_type}_item", entity_id=item_id_int,
                details=f"User edited {item_type} item: {item_name}")
            return redirect(url_for("item_detail", item_type=item_type, item_id=item_id))
        return render_template("edit_item.html", item=item, item_type=item_type)

    @app.post("/item/<string:item_type>/<string:item_id>/delete")
    @require_login
    def delete_user_item(item_type, item_id):
        if item_type not in ("lost", "found"):
            abort(404)
        try:
            item_id_int = int(item_id)
        except (ValueError, TypeError):
            abort(404)
        db = _get_db()
        item = db.get_lost_item(item_id_int) if item_type == "lost" else db.get_found_item(item_id_int)
        if item is None:
            abort(404)
        if item.get("user_id") != session.get("user_id"):
            abort(403)
        if item_type == "lost":
            db.delete_lost_item(item_id_int)
        else:
            db.delete_found_item(item_id_int)
        db.log_activity(actor=session.get("user_name", "user"), action="delete_item",
            entity_type=f"{item_type}_item", entity_id=item_id_int,
            details=f"User deleted {item_type} item ID {item_id}")
        return redirect(url_for("user_dashboard"))

    @app.post("/item/<string:item_type>/<string:item_id>/mark-returned")
    @require_login
    def mark_item_returned(item_type, item_id):
        if item_type not in ("lost", "found"):
            abort(404)
        try:
            item_id_int = int(item_id)
        except (ValueError, TypeError):
            abort(404)
        db = _get_db()
        item = db.get_lost_item(item_id_int) if item_type == "lost" else db.get_found_item(item_id_int)
        if item is None:
            abort(404)
        if item.get("user_id") != session.get("user_id"):
            abort(403)
        new_status = "returned" if item_type == "found" else "closed"
        if item_type == "lost":
            db.update_lost_item(item_id_int, status=new_status)
        else:
            db.update_found_item(item_id_int, status=new_status)
        db.log_activity(actor=session.get("user_name", "user"), action="mark_returned",
            entity_type=f"{item_type}_item", entity_id=item_id_int,
            details=f"Item marked as {new_status}")
        return redirect(url_for("user_dashboard"))

    # ==================== ERROR HANDLERS ====================

    @app.errorhandler(400)
    def bad_request(e):
        logger.warning(f"[BAD_REQUEST] On {request.path}: {e}")
        return render_template("error.html", error="Bad Request", code=400), 400

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        logger.warning(f"[CSRF_ERROR] On {request.url}: {e.description}")
        error_msg = "Your session expired. Please try again."
        if "admin" in request.url:
            return render_template("admin_login.html", error=error_msg), 200
        return render_template("user_login.html", error=error_msg), 200

    @app.errorhandler(403)
    def forbidden(e):
        logger.warning(f"🔴 Forbidden access attempt on {request.path} by {session.get('user_id', 'unknown')}")
        return render_template("error_403.html"), 403

    @app.errorhandler(404)
    def page_not_found(e):
        logger.info(f"⚠️ Page not found: {request.path}")
        return render_template("error_404.html"), 404

    @app.errorhandler(429)
    def ratelimit_handler(e):
        logger.warning(f"🔴 Rate limit exceeded: {request.path} from {get_remote_address()}")
        return render_template("error.html", error="Too many requests. Please try again later.", code=429), 429

    @app.errorhandler(500)
    def internal_server_error(e):
        logger.error(f"🔴 Internal server error: {e}", exc_info=True)
        return render_template("error_500.html"), 500

    # ========================= MESSAGING ROUTES =========================
    
    @app.route('/messages', methods=['GET'])
    def messages_page():
        """Display messages/chat page"""
        if 'user_id' not in session:
            return redirect('/login')
        
        user_id = session['user_id']
        db = _get_db()
        inbox = messaging_service.get_inbox(user_id)
        
        return render_template('messages.html', **inbox)
    
    @app.route('/messages/conversation/<int:other_user_id>', methods=['GET'])
    def get_conversation(other_user_id):
        """Get conversation with another user"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        user_id = session['user_id']
        page = request.args.get('page', 1, type=int)
        
        result = messaging_service.get_conversation(user_id, other_user_id, page=page)
        return jsonify(result)
    
    @app.route('/messages/send', methods=['POST'])
    def send_message():
        """Send a direct message"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        data = request.get_json()
        sender_id = session['user_id']
        recipient_id = data.get('recipient_id')
        content = data.get('content')
        
        result = messaging_service.send_message(sender_id, recipient_id, content)
        
        # Notify recipient via SocketIO if online
        if result['success']:
            socketio.emit('new_message', {
                'sender_id': sender_id,
                'recipient_id': recipient_id,
                'content': content,
                'created_at': result['message']['created_at'] if result.get('message') else None
            }, room=f"user_{recipient_id}")
        
        return jsonify(result)
    
    @app.route('/messages/block/<int:blocked_id>', methods=['POST'])
    def block_user_messaging(blocked_id):
        """Block a user in messaging"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        blocker_id = session['user_id']
        reason = request.get_json().get('reason')
        
        result = messaging_service.block_user(blocker_id, blocked_id, reason)
        return jsonify(result)
    
    @app.route('/messages/unblock/<int:blocked_id>', methods=['POST'])
    def unblock_user_messaging(blocked_id):
        """Unblock a user in messaging"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        blocker_id = session['user_id']
        result = messaging_service.unblock_user(blocker_id, blocked_id)
        return jsonify(result)
    
    @app.route('/messages/blocked', methods=['GET'])
    def get_blocked_users():
        """Get list of blocked users"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        user_id = session['user_id']
        result = messaging_service.get_blocked_users(user_id)
        return jsonify(result)
    
    # ========================= ITEM DISCUSSION ROUTES =========================
    
    @app.route('/item/<item_type>/<int:item_id>/discussions', methods=['GET'])
    def get_item_discussions(item_type, item_id):
        """Get discussions for an item"""
        page = request.args.get('page', 1, type=int)
        result = messaging_service.get_item_discussions(item_type, item_id, page=page)
        return jsonify(result)
    
    @app.route('/item/<item_type>/<int:item_id>/discussion', methods=['POST'])
    def add_item_discussion(item_type, item_id):
        """Add a discussion comment to an item"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        data = request.get_json()
        user_id = session['user_id']
        content = data.get('content')
        
        result = messaging_service.add_discussion_comment(item_type, item_id, user_id, content)
        
        if result['success']:
            # Notify others viewing this item
            socketio.emit('new_discussion', {
                'item_type': item_type,
                'item_id': item_id,
                'discussion_id': result['discussion_id'],
                'user_id': user_id,
                'content': content
            }, room=f"item_{item_type}_{item_id}")
        
        return jsonify(result)
    
    @app.route('/discussion/<int:discussion_id>/reply', methods=['POST'])
    def add_discussion_reply(discussion_id):
        """Add a reply to a discussion"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        data = request.get_json()
        user_id = session['user_id']
        content = data.get('content')
        
        result = messaging_service.add_discussion_reply(discussion_id, user_id, content)
        
        if result['success']:
            socketio.emit('new_reply', {
                'discussion_id': discussion_id,
                'reply_id': result['reply_id'],
                'user_id': user_id,
                'content': content
            }, room=f"discussion_{discussion_id}")
        
        return jsonify(result)
    
    # ========================= MODERATION ROUTES =========================
    
    @app.route('/messages/report', methods=['POST'])
    def report_message():
        """Report a message for moderation"""
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        
        data = request.get_json()
        message_type = data.get('message_type')
        message_id = data.get('message_id')
        reason = data.get('reason')
        
        result = messaging_service.report_message(message_type, message_id, session['user_id'], reason)
        return jsonify(result)
    
    @app.route('/admin/moderation', methods=['GET'])
    def admin_moderation():
        """Admin moderation panel"""
        if session.get('user_role') != 'admin':
            abort(403)
        
        user_id = session.get('user_id')
        result = messaging_service.get_pending_reports(user_id)
        
        if not result['success']:
            abort(403)
        
        return render_template('admin_moderation.html', reports=result.get('reports', []))
    
    @app.route('/admin/moderation/moderate', methods=['POST'])
    def moderate_message_admin():
        """Moderate a reported message"""
        if session.get('user_role') != 'admin':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        data = request.get_json()
        report_id = data.get('report_id')
        action = data.get('action')
        notes = data.get('notes')
        
        result = messaging_service.moderate_message(report_id, session['user_id'], action, notes)
        return jsonify(result)
    
    # ========================= WEBSOCKET EVENTS =========================
    
    @socketio.on('connect')
    def handle_connect():
        """Handle user connecting to WebSocket"""
        if 'user_id' not in session:
            return False
        
        user_id = session['user_id']
        messaging_service.register_session(user_id, request.sid)
        join_room(f"user_{user_id}")
        
        logger.info(f"User {user_id} connected to WebSocket")
        emit('connected', {'user_id': user_id})
        return True
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle user disconnecting from WebSocket"""
        if 'user_id' in session:
            user_id = session['user_id']
            messaging_service.unregister_session(user_id, request.sid)
            logger.info(f"User {user_id} disconnected from WebSocket")
    
    @socketio.on('join_conversation')
    def on_join_conversation(data):
        """Join a conversation room"""
        if 'user_id' not in session:
            return False
        
        user_id = session['user_id']
        other_user_id = data.get('other_user_id')
        room = f"conversation_{min(user_id, other_user_id)}_{max(user_id, other_user_id)}"
        
        join_room(room)
        emit('user_joined', {
            'user_id': user_id,
            'room': room
        }, room=room)
        
        return True
    
    @socketio.on('send_message')
    def on_send_message(data):
        """Send a message via WebSocket"""
        if 'user_id' not in session:
            return False
        
        sender_id = session['user_id']
        recipient_id = data.get('recipient_id')
        content = data.get('content')
        
        result = messaging_service.send_message(sender_id, recipient_id, content)
        
        if result['success']:
            room = f"conversation_{min(sender_id, recipient_id)}_{max(sender_id, recipient_id)}"
            emit('message_sent', {
                'message_id': result['message_id'],
                'sender_id': sender_id,
                'recipient_id': recipient_id,
                'content': content,
                'created_at': result['message']['created_at'] if result.get('message') else None
            }, room=room)
            
            # Also send to recipient's notification
            emit('new_message_notification', {
                'from_user_id': sender_id,
                'content_preview': content[:50]
            }, room=f"user_{recipient_id}")
        
        return result
    
    @socketio.on('typing')
    def on_typing(data):
        """Broadcast typing indicator"""
        if 'user_id' not in session:
            return False
        
        user_id = session['user_id']
        recipient_id = data.get('recipient_id')
        room = f"conversation_{min(user_id, recipient_id)}_{max(user_id, recipient_id)}"
        
        emit('user_typing', {
            'user_id': user_id
        }, room=room, skip_sid=request.sid)
        
        return True
    
    @socketio.on('stop_typing')
    def on_stop_typing(data):
        """Broadcast stop typing indicator"""
        if 'user_id' not in session:
            return False
        
        user_id = session['user_id']
        recipient_id = data.get('recipient_id')
        room = f"conversation_{min(user_id, recipient_id)}_{max(user_id, recipient_id)}"
        
        emit('user_stopped_typing', {
            'user_id': user_id
        }, room=room, skip_sid=request.sid)
        
        return True
    
    @socketio.on('join_item')
    def on_join_item(data):
        """Join an item discussion room"""
        item_type = data.get('item_type')
        item_id = data.get('item_id')
        room = f"item_{item_type}_{item_id}"
        
        join_room(room)
        emit('user_viewing_item', {
            'item_type': item_type,
            'item_id': item_id
        }, room=room, skip_sid=request.sid)
        
        return True
    
    @socketio.on('leave_item')
    def on_leave_item(data):
        """Leave an item discussion room"""
        item_type = data.get('item_type')
        item_id = data.get('item_id')
        room = f"item_{item_type}_{item_id}"
        
        leave_room(room)
        return True

    @app.before_request
    def _validate_database_on_startup():
        if not hasattr(app, '_db_validated'):
            try:
                logger.info("🔍 Validating database configuration on startup...")
                db = _get_db()
                logger.info("✅ Database validation successful - SQLiteWrapper instance confirmed")
                app._db_validated = True
            except AttributeError as e:
                logger.critical(f"❌ DATABASE VALIDATION FAILED: {e}")
                abort(503)
            except Exception as e:
                logger.critical(f"❌ Unexpected database error during startup: {e}")
                abort(503)

    # Register Database Admin Blueprint
    from backend.blueprints_db_admin import create_db_admin_blueprint
    db_admin_blueprint = create_db_admin_blueprint(_get_db)
    app.register_blueprint(db_admin_blueprint)
    logger.info("✅ Database Admin Blueprint registered at /database")

    return app, socketio


if __name__ == "__main__":
    app, socketio = create_app()
    if os.environ.get("FLASK_ENV") == "production":
        from waitress import serve
        socketio.run(app, host="0.0.0.0", port=5000, debug=False)
    else:
        socketio.run(app, debug=True)