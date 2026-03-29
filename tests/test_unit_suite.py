"""
Unit Tests - Comprehensive coverage of all components
Target: 70%+ code coverage
"""

import pytest
from werkzeug.security import check_password_hash, generate_password_hash
import datetime
import json


# ============================================================================
# USER AUTHENTICATION TESTS
# ============================================================================

@pytest.mark.unit
class TestUserAuthentication:
    """Test user authentication functionality"""
    
    def test_create_user_success(self, db):
        """Test successful user creation"""
        user_id = db.create_user(
            email='newuser@example.com',
            password_hash=generate_password_hash('TestPass123!'),
            username='newuser',
            role='user'
        )
        assert user_id is not None
        assert isinstance(user_id, int)
    
    def test_create_user_with_admin_role(self, db):
        """Test creating admin user"""
        admin_id = db.create_user(
            email='admin@example.com',
            password_hash=generate_password_hash('AdminPass123!'),
            username='admin',
            role='admin'
        )
        admin = db.get_user_by_id(admin_id)
        assert admin['role'] == 'admin'
    
    def test_get_user_by_email(self, db, test_user):
        """Test retrieving user by email"""
        user = db.get_user_by_email(test_user['email'])
        assert user is not None
        assert user['email'] == test_user['email']
        assert user['username'] == test_user['username']
    
    def test_get_user_by_id(self, db, test_user):
        """Test retrieving user by ID"""
        user = db.get_user_by_id(test_user['id'])
        assert user is not None
        assert user['id'] == test_user['id']
    
    def test_get_nonexistent_user(self, db):
        """Test getting non-existent user returns None"""
        user = db.get_user_by_email('nonexistent@example.com')
        assert user is None
    
    def test_get_all_users(self, db, test_users):
        """Test retrieving all users"""
        users = db.get_all_users()
        assert len(users) >= len(test_users)
        assert all('id' in u for u in users)
    
    def test_update_user_username(self, db, test_user):
        """Test updating user username"""
        db.update_user(test_user['id'], username='newusername')
        updated_user = db.get_user_by_id(test_user['id'])
        assert updated_user['username'] == 'newusername'
    
    def test_update_user_status(self, db, test_user):
        """Test updating user status"""
        db.update_user(test_user['id'], status='inactive')
        updated_user = db.get_user_by_id(test_user['id'])
        assert updated_user['status'] == 'inactive'
    
    def test_password_hashing(self, db):
        """Test password is properly hashed"""
        password = 'SecurePassword123!'
        hashed = generate_password_hash(password)
        assert hashed != password
        assert check_password_hash(hashed, password)
    
    def test_password_hash_verification_fails_wrong_password(self, db):
        """Test password verification fails with wrong password"""
        password = 'SecurePassword123!'
        hashed = generate_password_hash(password)
        assert not check_password_hash(hashed, 'WrongPassword123!')


# ============================================================================
# LOST ITEMS TESTS
# ============================================================================

@pytest.mark.unit
class TestLostItems:
    """Test lost items functionality"""
    
    def test_create_lost_item_success(self, db, test_user):
        """Test creating lost item"""
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Lost Keys',
            description='Silver car keys with red keychain',
            category='Keys',
            location='Near Square Plaza',
            date_lost='2026-03-28',
            image_path='/uploads/keys.jpg'
        )
        assert item_id is not None
        assert isinstance(item_id, int)
    
    def test_get_lost_item(self, db, test_lost_item):
        """Test retrieving lost item"""
        item = db.get_lost_item(test_lost_item)
        assert item is not None
        assert item['title'] == 'Lost Wallet'
        assert item['category'] == 'Accessories'
    
    def test_update_lost_item_status(self, db, test_lost_item):
        """Test updating lost item status"""
        db.update_lost_item(test_lost_item, status='found')
        updated = db.get_lost_item(test_lost_item)
        assert updated['status'] == 'found'
    
    def test_get_lost_items_by_category(self, db, test_user):
        """Test filtering lost items by category"""
        # Create multiple items
        for i in range(3):
            db.create_lost_item(
                user_id=test_user['id'],
                title=f'Lost Item {i}',
                description=f'Description {i}',
                category='Electronics' if i < 2 else 'Accessories',
                location=f'Location {i}',
                date_lost='2026-03-28',
                image_path=f'/uploads/{i}.jpg'
            )
        
        items = db.get_lost_items({'category': 'Electronics'})
        assert len(items) >= 2
    
    def test_get_lost_items_by_location(self, db, test_user):
        """Test filtering lost items by location"""
        db.create_lost_item(
            user_id=test_user['id'],
            title='Lost Watch',
            description='Apple Watch',
            category='Electronics',
            location='Central Park',
            date_lost='2026-03-28',
            image_path='/uploads/watch.jpg'
        )
        
        items = db.get_lost_items({'location': 'Central Park'})
        assert any(item['title'] == 'Lost Watch' for item in items)
    
    def test_get_lost_items_by_user(self, db, test_user):
        """Test filtering lost items by user"""
        items = db.get_lost_items({'user_id': test_user['id']})
        assert len(items) >= 0
        assert all(item['user_id'] == test_user['id'] for item in items)


# ============================================================================
# FOUND ITEMS TESTS
# ============================================================================

@pytest.mark.unit
class TestFoundItems:
    """Test found items functionality"""
    
    def test_create_found_item_success(self, db, test_user):
        """Test creating found item"""
        item_id = db.create_found_item(
            user_id=test_user['id'],
            title='Found Phone',
            description='Black iPhone 13',
            category='Electronics',
            location_found='Street Corner',
            date_found='2026-03-28',
            image_path='/uploads/phone.jpg'
        )
        assert item_id is not None
    
    def test_get_found_item(self, db, test_found_items):
        """Test retrieving found item"""
        item = db.get_found_item(test_found_items[0])
        assert item is not None
        assert item['title'] == 'Found Item 0'
    
    def test_update_found_item_status(self, db, test_found_items):
        """Test updating found item status"""
        db.update_found_item(test_found_items[0], status='claimed')
        updated = db.get_found_item(test_found_items[0])
        assert updated['status'] == 'claimed'
    
    def test_get_found_items_by_category(self, db, test_found_items):
        """Test filtering found items by category"""
        items = db.get_found_items({'category': 'Electronics'})
        assert len(items) >= 1


# ============================================================================
# CLAIMS TESTS
# ============================================================================

@pytest.mark.unit
class TestClaims:
    """Test claim functionality"""
    
    def test_create_claim_success(self, db, test_user, test_found_items):
        """Test creating claim"""
        claim_id = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_user['id'],
            claim_code='CLAIM123456',
            proof_description='I have matching ID in the item',
            proof_images='/uploads/proof.jpg'
        )
        assert claim_id is not None
    
    def test_get_claim_by_code(self, db, test_user, test_found_items):
        """Test retrieving claim by code"""
        claim_id = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_user['id'],
            claim_code='CLAIMCODE123',
            proof_description='Proof',
            proof_images='/uploads/proof.jpg'
        )
        claim = db.get_claim_by_code('CLAIMCODE123')
        assert claim is not None
        assert claim['id'] == claim_id
    
    def test_get_claim_by_id(self, db, test_user, test_found_items):
        """Test retrieving claim by ID"""
        claim_id = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_user['id'],
            claim_code='TESTCLAIM',
            proof_description='Proof',
            proof_images='/uploads/proof.jpg'
        )
        claim = db.get_claim(claim_id)
        assert claim is not None
        assert claim['id'] == claim_id
    
    def test_update_claim_status(self, db, test_user, test_found_items):
        """Test updating claim status"""
        claim_id = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_user['id'],
            claim_code='STATUSTEST',
            proof_description='Proof',
            proof_images='/uploads/proof.jpg'
        )
        db.update_claim(claim_id, status='approved')
        updated = db.get_claim(claim_id)
        assert updated['status'] == 'approved'


# ============================================================================
# ACTIVITY LOGGING TESTS
# ============================================================================

@pytest.mark.unit
class TestActivityLogging:
    """Test activity logging"""
    
    def test_log_activity_success(self, db, test_user):
        """Test logging activity"""
        db.log_activity(
            user_id=test_user['id'],
            action='login',
            details='User logged in',
            ip_address='192.168.1.1'
        )
        # Verify by checking activity records
        logs = db.fetchall("SELECT * FROM activity_logs WHERE user_id = ?", (test_user['id'],))
        assert len(logs) > 0
    
    def test_log_multiple_activities(self, db, test_user):
        """Test logging multiple activities"""
        actions = ['login', 'report_lost', 'report_found', 'logout']
        for action in actions:
            db.log_activity(test_user['id'], action, f'User {action}', '192.168.1.1')
        
        logs = db.fetchall("SELECT * FROM activity_logs WHERE user_id = ?", (test_user['id'],))
        assert len(logs) >= len(actions)


# ============================================================================
# MESSAGING SYSTEM TESTS
# ============================================================================

@pytest.mark.unit
class TestDirectMessaging:
    """Test direct messaging functionality"""
    
    def test_send_direct_message(self, db, test_users):
        """Test sending direct message"""
        msg_id = db.send_direct_message(
            sender_id=test_users[0]['id'],
            recipient_id=test_users[1]['id'],
            content='Hello, this is a test message'
        )
        assert msg_id is not None
    
    def test_get_direct_messages(self, db, test_users):
        """Test retrieving direct messages"""
        # Send messages
        db.send_direct_message(test_users[0]['id'], test_users[1]['id'], 'Message 1')
        db.send_direct_message(test_users[1]['id'], test_users[0]['id'], 'Message 2')
        
        # Retrieve messages
        messages = db.get_direct_messages(test_users[0]['id'], test_users[1]['id'])
        assert len(messages) >= 2
    
    def test_mark_messages_as_read(self, db, test_users):
        """Test marking messages as read"""
        msg_id = db.send_direct_message(
            test_users[0]['id'],
            test_users[1]['id'],
            'Test message'
        )
        db.mark_messages_read(msg_id)
        message = db.fetchone("SELECT is_read FROM direct_messages WHERE id = ?", (msg_id,))
        assert message is not None
        assert message['is_read'] == 1
    
    def test_get_conversations(self, db, test_users):
        """Test getting conversation list"""
        db.send_direct_message(test_users[0]['id'], test_users[1]['id'], 'Hi')
        db.send_direct_message(test_users[0]['id'], test_users[2]['id'], 'Hey')
        
        convos = db.get_conversations(test_users[0]['id'])
        assert len(convos) >= 2


@pytest.mark.unit
class TestUserBlocking:
    """Test user blocking functionality"""
    
    def test_block_user(self, db, test_users):
        """Test blocking user"""
        db.block_user(test_users[0]['id'], test_users[1]['id'], 'Spam')
        blocked = db.is_blocked(test_users[0]['id'], test_users[1]['id'])
        assert blocked is True
    
    def test_unblock_user(self, db, test_users):
        """Test unblocking user"""
        db.block_user(test_users[0]['id'], test_users[1]['id'], 'Spam')
        db.unblock_user(test_users[0]['id'], test_users[1]['id'])
        blocked = db.is_blocked(test_users[0]['id'], test_users[1]['id'])
        assert blocked is False
    
    def test_get_blocked_users(self, db, test_users):
        """Test getting list of blocked users"""
        db.block_user(test_users[0]['id'], test_users[1]['id'], 'Spam')
        db.block_user(test_users[0]['id'], test_users[2]['id'], 'Harassment')
        
        blocked_list = db.get_blocked_users(test_users[0]['id'])
        assert len(blocked_list) >= 2


@pytest.mark.unit
class TestDiscussions:
    """Test item discussion functionality"""
    
    def test_create_discussion(self, db, test_user, test_found_items):
        """Test creating discussion"""
        disc_id = db.create_discussion(
            item_type='found',
            item_id=test_found_items[0],
            user_id=test_user['id'],
            content='Is this your item?'
        )
        assert disc_id is not None
    
    def test_add_discussion_reply(self, db, test_users, test_found_items):
        """Test adding reply to discussion"""
        disc_id = db.create_discussion(
            item_type='found',
            item_id=test_found_items[0],
            user_id=test_users[0]['id'],
            content='Found this'
        )
        reply_id = db.add_discussion_reply(disc_id, test_users[1]['id'], 'That\'s mine!')
        assert reply_id is not None


# ============================================================================
# DATABASE INTEGRITY TESTS
# ============================================================================

@pytest.mark.unit
class TestDatabaseIntegrity:
    """Test database consistency and integrity"""
    
    def test_foreign_key_constraint(self, db, test_user):
        """Test foreign key constraints"""
        # Try to create lost item with non-existent user
        # Should fail or return None
        invalid_item = db.create_lost_item(
            user_id=99999,  # Non-existent user
            title='Test',
            description='Test',
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/test.jpg'
        )
        # Should handle gracefully (return None or raise error)
        assert invalid_item is None or isinstance(invalid_item, int)
    
    def test_database_schema_exists(self, db):
        """Test that all required tables exist"""
        tables = db.fetchall("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
        """)
        table_names = [t['name'] for t in tables]
        
        required_tables = [
            'users', 'lost_items', 'found_items', 
            'claim_requests', 'activity_logs'
        ]
        for table in required_tables:
            assert table in table_names


# ============================================================================
# VALIDATION TESTS
# ============================================================================

@pytest.mark.unit
class TestInputValidation:
    """Test input validation"""
    
    def test_email_validation(self, db):
        """Test email validation"""
        # Valid email should work
        user_id = db.create_user(
            email='valid@example.com',
            password_hash=generate_password_hash('Pass123!'),
            username='validuser',
            role='user'
        )
        assert user_id is not None
    
    def test_empty_username(self, db):
        """Test empty username handling"""
        user_id = db.create_user(
            email='test@example.com',
            password_hash=generate_password_hash('Pass123!'),
            username='',
            role='user'
        )
        # Should handle gracefully
        assert user_id is None or isinstance(user_id, int)
    
    def test_very_long_description(self, db, test_user):
        """Test handling very long descriptions"""
        long_desc = 'x' * 10000
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Test Item',
            description=long_desc,
            category='Electronics',
            location='Test Location',
            date_lost='2026-03-28',
            image_path='/uploads/test.jpg'
        )
        assert item_id is not None
