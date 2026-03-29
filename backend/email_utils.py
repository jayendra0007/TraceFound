"""
Email Service Utilities
Handles email configuration, sending, and templating
"""

import os
import logging
import smtplib
from typing import Tuple, Optional, Dict, Any
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from backend.types_and_constants import EmailResult, ErrorMessages

logger = logging.getLogger(__name__)


class EmailConfig:
    """Email configuration helper"""
    
    @staticmethod
    def _is_truthy(value: str) -> bool:
        """Check if environment variable string is truthy."""
        return value.lower() in ('true', '1', 'yes', 'on') if value else False
    
    @staticmethod
    def get_smtp_settings() -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get SMTP configuration from environment variables.
        
        Returns:
            Tuple of (settings_dict, error_message)
        """
        sender_email = os.environ.get("TRACEFOUND_EMAIL", "").strip()
        sender_password = os.environ.get("TRACEFOUND_EMAIL_PASSWORD", "").strip()
        smtp_server = os.environ.get("TRACEFOUND_SMTP_SERVER", "smtp.gmail.com").strip()
        smtp_port_raw = os.environ.get("TRACEFOUND_SMTP_PORT", "587").strip()
        smtp_username = os.environ.get("TRACEFOUND_SMTP_USERNAME", sender_email).strip()
        
        # Clean app passwords (Gmail adds spaces)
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
        
        smtp_use_ssl = EmailConfig._is_truthy(
            os.environ.get("TRACEFOUND_SMTP_USE_SSL", "")
        ) or smtp_port == 465
        
        return {
            "sender_email": sender_email,
            "sender_password": sender_password,
            "smtp_server": smtp_server,
            "smtp_port": smtp_port,
            "smtp_username": smtp_username,
            "smtp_use_ssl": smtp_use_ssl,
        }, None


class EmailSender:
    """Email sending utilities"""
    
    @staticmethod
    def send(to_email: str, subject: str, html_body: str) -> EmailResult:
        """
        Send email with HTML content.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_body: Email body in HTML format
            
        Returns:
            Tuple of (success, error_message)
        """
        settings, config_error = EmailConfig.get_smtp_settings()
        
        if settings is None:
            logger.error("Email send skipped for %s: %s", to_email, config_error)
            return False, config_error
        
        sender_email = settings["sender_email"]
        sender_password = settings["sender_password"]
        smtp_server = settings["smtp_server"]
        smtp_port = settings["smtp_port"]
        smtp_username = settings["smtp_username"]
        smtp_use_ssl = settings["smtp_use_ssl"]
        
        # Create email message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))
        
        try:
            # Connect and send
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
            
            logger.info("Email sent successfully to %s", to_email)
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


class EmailTemplates:
    """Email template generators"""
    
    @staticmethod
    def welcome_email(recipient_name: str, recipient_email: str) -> str:
        """Generate welcome email template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>Welcome to TraceFound!</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>Thank you for joining TraceFound, the platform for finding lost items and connecting with your community.</p>
                        <p>Your email <strong>{recipient_email}</strong> has been verified.</p>
                        <p>You can now:</p>
                        <ul>
                            <li>Report lost or found items</li>
                            <li>Browse items in your area</li>
                            <li>Connect with other users</li>
                            <li>Submit claims for found items</li>
                        </ul>
                        <p><a href="http://localhost:5000/dashboard" style="background:#4CAF50;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">Go to Dashboard</a></p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def otp_email(recipient_name: str, otp_code: str, purpose: str = "verification") -> str:
        """Generate OTP email template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#2196F3;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>Two-Factor Authentication</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>Your one-time password (OTP) for {purpose} is:</p>
                        <div style="background:#f5f5f5;padding:15px;border-radius:5px;text-align:center;margin:20px 0;">
                            <h2 style="letter-spacing:5px;color:#2196F3;">{otp_code}</h2>
                        </div>
                        <p><strong>Note:</strong> This OTP will expire in 10 minutes.</p>
                        <p>If you didn't request this code, please ignore this email.</p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def item_found_notification(
        recipient_name: str,
        item_name: str,
        finder_name: str,
        item_description: str,
        item_category: str
    ) -> str:
        """Generate item found notification template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>✓ Your Item Has Been Found!</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>Great news! Someone found an item matching your description:</p>
                        <div style="background:#f5f5f5;padding:15px;border-radius:5px;margin:20px 0;">
                            <p><strong>Item:</strong> {item_name}</p>
                            <p><strong>Category:</strong> {item_category}</p>
                            <p><strong>Description:</strong> {item_description}</p>
                            <p><strong>Found by:</strong> {finder_name}</p>
                        </div>
                        <p><a href="http://localhost:5000/dashboard" style="background:#4CAF50;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">View Details</a></p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def claim_received_notification(
        recipient_name: str,
        item_name: str,
        claimant_name: str
    ) -> str:
        """Generate claim received notification template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#FFC107;color:#333;padding:15px;border-radius:5px;text-align:center;">
                        <h1>📋 Claim Received</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p><strong>{claimant_name}</strong> has submitted a claim for your item:</p>
                        <p><strong style="font-size:16px;color:#333;">{item_name}</strong></p>
                        <p>Please review the claim and verification proof. You will receive a notification once the claim is reviewed.</p>
                        <p><a href="http://localhost:5000/dashboard" style="background:#FFC107;color:#333;padding:10px 20px;text-decoration:none;border-radius:5px;">Review Claim</a></p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def claim_approved_notification(
        recipient_name: str,
        item_name: str,
        claimer_contact: str
    ) -> str:
        """Generate claim approved notification template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>✓ Claim Approved!</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>Your claim for the following item has been <strong>approved</strong>:</p>
                        <p><strong style="font-size:16px;color:#4CAF50;">{item_name}</strong></p>
                        <p>The item owner will be contacting you shortly at:</p>
                        <p><strong>{claimer_contact}</strong></p>
                        <p>Thank you for using TraceFound!</p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def password_reset_email(recipient_name: str, reset_link: str) -> str:
        """Generate password reset email template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#2196F3;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>Password Reset Request</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>We received a request to reset your password. Click the link below to set a new password:</p>
                        <p><a href="{reset_link}" style="background:#2196F3;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">Reset Password</a></p>
                        <p><strong>Note:</strong> This link will expire in 30 minutes.</p>
                        <p>If you didn't request this, please ignore this email.</p>
                    </div>
                </div>
            </body>
        </html>
        """
    
    @staticmethod
    def password_reset_success_email(recipient_name: str) -> str:
        """Generate password reset success confirmation email template."""
        return f"""
        <html>
            <body style="font-family:Arial,sans-serif;color:#333;">
                <div style="max-width:600px;margin:20px auto;padding:20px;border:1px solid #ddd;border-radius:8px;">
                    <div style="background:#4CAF50;color:white;padding:15px;border-radius:5px;text-align:center;">
                        <h1>✓ Password Reset Successful</h1>
                    </div>
                    <div style="padding:20px 0;line-height:1.6;">
                        <p>Hi {recipient_name},</p>
                        <p>Your password has been successfully reset. Your account is now secure with your new password.</p>
                        <p>You can now login to TraceFound using your new password.</p>
                        <p><a href="http://localhost:5000/auth/login" style="background:#4CAF50;color:white;padding:10px 20px;text-decoration:none;border-radius:5px;">Go to Login</a></p>
                        <p style="margin-top:20px;padding-top:20px;border-top:1px solid #ddd;font-size:12px;color:#666;">
                            <strong>Security Reminder:</strong> If you didn't request this password reset, your account may have been compromised. 
                            Please contact support immediately.
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
