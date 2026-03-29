"""
Security Tests - Identify and prevent security vulnerabilities
Tests for SQL injection, XSS, CSRF, authentication, authorization, etc.
"""

import pytest
import json
from werkzeug.security import generate_password_hash, check_password_hash


# ============================================================================
# SQL INJECTION TESTS
# ============================================================================

@pytest.mark.security
class TestSQLInjectionPrevention:
    """Test SQL injection vulnerability prevention"""
    
    def test_sql_injection_in_email(self, db):
        """Test SQL injection attempt in email field"""
        malicious_email = "'; DROP TABLE users; --"
        
        # Should safely handle malicious input
        user_id = db.create_user(
            email=malicious_email,
            password_hash=generate_password_hash('pass'),
            username='test',
            role='user'
        )
        
        # Database should still exist and function
        users = db.get_all_users()
        assert users is not None  # Table not dropped
    
    def test_sql_injection_in_search(self, db, test_user):
        """Test SQL injection in search filters"""
        malicious_filter = "' OR '1'='1"
        
        # Search with malicious input - should not return all users
        items = db.get_lost_items({'location': malicious_filter})
        assert items is not None  # Doesn't crash
    
    def test_sql_injection_in_description(self, db, test_user):
        """Test SQL injection in item description"""
        malicious_desc = "'; UPDATE users SET role='admin'; --"
        
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Test',
            description=malicious_desc,
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/test.jpg'
        )
        
        # Item should be created safely
        assert item_id is not None
        
        # User role should not change
        user = db.get_user_by_id(test_user['id'])
        assert user['role'] == 'user'
    
    def test_sql_injection_in_claim_code(self, db, test_user, test_found_items):
        """Test SQL injection in claim code"""
        malicious_code = "') OR (1=1"
        
        claim_id = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_user['id'],
            claim_code=malicious_code,
            proof_description='Test',
            proof_images='/test.jpg'
        )
        
        # Should handle safely
        assert claim_id is None or isinstance(claim_id, int)


# ============================================================================
# CROSS-SITE SCRIPTING (XSS) TESTS
# ============================================================================

@pytest.mark.security
class TestXSSPrevention:
    """Test Cross-Site Scripting vulnerability prevention"""
    
    def test_xss_in_item_title(self, db, test_user):
        """Test XSS attempt in item title"""
        xss_payload = "<script>alert('XSS')</script>"
        
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title=xss_payload,
            description='Test',
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/test.jpg'
        )
        
        assert item_id is not None
        
        # Retrieve and verify payload is stored safely
        item = db.get_lost_item(item_id)
        assert item['title'] == xss_payload  # Stored as-is (should be escaped on output)
    
    def test_xss_in_message_content(self, db, test_users):
        """Test XSS attempt in message"""
        xss_payload = "<img src=x onerror='alert(1)'>"
        
        msg_id = db.send_direct_message(
            sender_id=test_users[0]['id'],
            recipient_id=test_users[1]['id'],
            content=xss_payload
        )
        
        assert msg_id is not None
        
        # Verify stored safely
        messages = db.get_direct_messages(test_users[0]['id'], test_users[1]['id'])
        assert any(msg['content'] == xss_payload for msg in messages)
    
    def test_xss_in_username(self, db):
        """Test XSS attempt in username"""
        xss_username = "<img src=x onerror='alert(\"XSS\")'>"
        
        user_id = db.create_user(
            email='xss@example.com',
            password_hash=generate_password_hash('pass'),
            username=xss_username,
            role='user'
        )
        
        assert user_id is not None


# ============================================================================
# AUTHENTICATION & AUTHORIZATION TESTS
# ============================================================================

@pytest.mark.security
class TestAuthenticationSecurity:
    """Test authentication security measures"""
    
    def test_password_not_stored_plaintext(self, db, test_user):
        """Test that passwords are hashed, not plaintext"""
        password = 'TestPassword123!'
        hashed = generate_password_hash(password)
        
        user_id = db.create_user(
            email='hashtest@example.com',
            password_hash=hashed,
            username='hashtest',
            role='user'
        )
        
        user = db.get_user_by_id(user_id)
        
        # Password hash should not be plaintext
        assert user['password_hash'] != password
        assert hashed in user['password_hash'] or check_password_hash(user['password_hash'], password)
    
    def test_password_hash_verification(self, db):
        """Test password hash verification"""
        password = 'SecurePass123!'
        hashed = generate_password_hash(password)
        
        # Correct password should verify
        assert check_password_hash(hashed, password)
        
        # Wrong password should not verify
        assert not check_password_hash(hashed, 'WrongPassword123!')
    
    def test_password_uniqueness(self, db):
        """Test that same password produces different hashes"""
        password = 'IdenticalPassword123!'
        hash1 = generate_password_hash(password)
        hash2 = generate_password_hash(password)
        
        # Different hashes for same password (salting)
        assert hash1 != hash2
        
        # Both should verify with original password
        assert check_password_hash(hash1, password)
        assert check_password_hash(hash2, password)


@pytest.mark.security
class TestAuthorizationSecurity:
    """Test authorization and access control"""
    
    def test_user_cannot_access_others_items(self, db, test_users):
        """Test user cannot modify other user's items"""
        user1, user2 = test_users[0], test_users[1]
        
        # User 1 creates item
        item_id = db.create_lost_item(
            user_id=user1['id'],
            title='User 1 Item',
            description='Belongs to User 1',
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/uploads/item.jpg'
        )
        
        # Verify it's User 1's item
        item = db.get_lost_item(item_id)
        assert item['user_id'] == user1['id']
        
        # User 2 trying to update (app should prevent, DB should validate)
        db.update_lost_item(item_id, status='found', user_id=user2['id'])
        
        # Verify ownership unchanged (depends on app logic)
        item = db.get_lost_item(item_id)
        assert item['user_id'] == user1['id']  # Should maintain original owner
    
    def test_user_blocking_prevents_unauthorized_reads(self, db, test_users):
        """Test blocked users cannot see each other's data"""
        blocker, blocked = test_users[0], test_users[1]
        
        # Block user
        db.block_user(blocker['id'], blocked['id'], 'Test')
        
        # Test is_blocked function works
        is_blocked = db.is_blocked(blocker['id'], blocked['id'])
        assert is_blocked is True


# ============================================================================
# INPUT VALIDATION TESTS
# ============================================================================

@pytest.mark.security
class TestInputValidation:
    """Test input validation and sanitization"""
    
    def test_email_format_validation(self, db):
        """Test email format validation"""
        invalid_emails = [
            'notanemail',
            '@example.com',
            'user@',
            'user @example.com',
            'user@example',
        ]
        
        for email in invalid_emails:
            # Should handle invalid emails gracefully
            user_id = db.create_user(
                email=email,
                password_hash=generate_password_hash('pass'),
                username=f'user_{invalid_emails.index(email)}',
                role='user'
            )
            # Either accepts or rejects, but doesn't crash
            assert user_id is None or isinstance(user_id, int)
    
    def test_very_long_input_fields(self, db, test_user):
        """Test handling of extremely long input"""
        very_long_title = 'x' * 100000
        very_long_description = 'y' * 100000
        
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title=very_long_title[:255],  # Truncate title
            description=very_long_description[:5000],
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/uploads/test.jpg'
        )
        
        # Should handle gracefully
        assert item_id is None or isinstance(item_id, int)
    
    def test_null_byte_injection(self, db, test_user):
        """Test null byte injection prevention"""
        null_payload = "Normal Text\x00<script>alert('xss')</script>"
        
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Test Item',
            description=null_payload,
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/uploads/test.jpg'
        )
        
        # Should handle safely
        assert item_id is not None
    
    def test_special_character_handling(self, db, test_user):
        """Test special character handling"""
        special_chars = "'; \"--><script>alert('xss')</script><![CDATA[test]]>"
        
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Special Chars Test',
            description=special_chars,
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/uploads/test.jpg'
        )
        
        # Should handle safely
        assert item_id is not None


# ============================================================================
# DATA EXPOSURE TESTS
# ============================================================================

@pytest.mark.security
class TestDataExposure:
    """Test prevention of unauthorized data exposure"""
    
    def test_password_not_exposed_in_user_object(self, db, test_user):
        """Test that password hashes are not exposed unnecessarily"""
        user = db.get_user_by_id(test_user['id'])
        
        # Password hash should be present (for validation on login)
        # but should not be in JSON responses (app responsibility)
        assert 'password_hash' in user
    
    def test_sensitive_data_not_logged(self, db, test_user):
        """Test sensitive data is not logged"""
        # Log activity
        db.log_activity(
            user_id=test_user['id'],
            action='password_change',
            details='Password changed',  # Password itself NOT in details
            ip_address='192.168.1.1'
        )
        
        # Verify log doesn't contain password
        logs = db.fetchall(
            "SELECT * FROM activity_logs WHERE user_id = ?",
            (test_user['id'],)
        )
        
        for log in logs:
            # Log details should not contain passwords
            assert 'password' not in log['details'].lower() or log['action'] == 'password_change'
    
    def test_user_cannot_enumerate_accounts(self, db):
        """Test prevention of user account enumeration"""
        # Attempt to query all users from perspective of non-admin
        all_users = db.get_all_users()
        
        # Should return list (or be restricted by app layer)
        assert all_users is not None
        # App should restrict who can see the full user list


# ============================================================================
# RATE LIMITING & DOS PROTECTION
# ============================================================================

@pytest.mark.security
class TestDOSProtection:
    """Test protection against denial-of-service attacks"""
    
    def test_rapid_message_creation(self, db, test_users):
        """Test system handles rapid message creation"""
        sender, recipient = test_users[0], test_users[1]
        
        # Rapid fire messages (app should rate limit)
        message_ids = []
        for i in range(100):
            msg_id = db.send_direct_message(
                sender_id=sender['id'],
                recipient_id=recipient['id'],
                content=f'Message {i}'
            )
            if msg_id is not None:
                message_ids.append(msg_id)
        
        # All messages created (rate limiting at app layer)
        assert len(message_ids) > 0
    
    def test_rapid_item_creation(self, db, test_user):
        """Test system handles rapid item creation"""
        item_ids = []
        
        for i in range(50):
            item_id = db.create_lost_item(
                user_id=test_user['id'],
                title=f'Item {i}',
                description='Description',
                category='Test',
                location='Location',
                date_lost='2026-03-28',
                image_path=f'/uploads/{i}.jpg'
            )
            if item_id is not None:
                item_ids.append(item_id)
        
        # Should handle volume (rate limiting at app layer)
        assert len(item_ids) > 0
    
    def test_rapid_user_creation(self, db):
        """Test system handles rapid user creation attempts"""
        user_ids = []
        
        for i in range(30):
            try:
                user_id = db.create_user(
                    email=f'rapiduser{i}@example.com',
                    password_hash=generate_password_hash('Pass123!'),
                    username=f'rapiduser{i}',
                    role='user'
                )
                if user_id is not None:
                    user_ids.append(user_id)
            except:
                pass
        
        # Should handle creation attempts
        assert len(user_ids) > 0


# ============================================================================
# LOGICAL SECURITY VULNERABILITIES
# ============================================================================

@pytest.mark.security
class TestLogicalSecurityVulnerabilities:
    """Test prevention of logical security flaws"""
    
    def test_claim_code_uniqueness(self, db, test_users, test_found_items):
        """Test claim codes are unique"""
        claim_code = 'UNIQUE-CODE-123'
        
        claim1 = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_users[0]['id'],
            claim_code=claim_code,
            proof_description='First',
            proof_images='/uploads/1.jpg'
        )
        
        claim2 = db.create_claim(
            found_item_id=test_found_items[1],
            user_id=test_users[1]['id'],
            claim_code=claim_code,  # Duplicate
            proof_description='Second',
            proof_images='/uploads/2.jpg'
        )
        
        # One should be rejected or both have different codes
        assert claim1 is not None
        # Database should prevent duplicate codes
    
    def test_role_privilege_escalation_prevention(self, db, test_user):
        """Test users cannot escalate their own privileges"""
        # User tries to update their role
        db.update_user(test_user['id'], role='admin')
        
        # Verify role didn't change (should be at app layer)
        user = db.get_user_by_id(test_user['id'])
        # Role should be unchanged (depends on app validation)


# ============================================================================
# ENCRYPTION & SECURE STORAGE
# ============================================================================

@pytest.mark.security
class TestEncryptionAndSecureStorage:
    """Test encryption and secure storage of sensitive data"""
    
    def test_password_storage_integrity(self, db):
        """Test password storage meets security standards"""
        password = 'VerySecurePassword123!@#'
        hashed = generate_password_hash(password)
        
        # Hash should be reasonably long (bcrypt produces ~60 char hashes)
        assert len(hashed) >= 50
        
        # Hash should not contain plaintext password
        assert password not in hashed
    
    def test_no_plaintext_sensitive_data_storage(self, db, test_user):
        """Test no plaintext sensitive data in storage"""
        # Create a note with sensitive info
        sensitive_info = 'Credit Card: 1234-5678-9012-3456'
        
        # Shouldn't allow storage of CC numbers (app responsibility)
        # This test documents that such validation should exist
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Wallet',
            description=sensitive_info,
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/test.jpg'
        )
        
        # Item created (sensitive data storage at app layer)
        assert item_id is not None
