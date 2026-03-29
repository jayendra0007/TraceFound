"""
Comprehensive Tests for TraceFound Messaging System
Tests all messaging features including DMs, discussions, blocking, and moderation
"""

import unittest
import sys
import os
from datetime import datetime, timezone
import json

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.sqlite_wrapper import SQLiteWrapper
from backend.messaging_service import MessagingService


class TestMessagingSystem(unittest.TestCase):
    """Test suite for messaging system"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test database"""
        # Use in-memory database for testing
        cls.db = SQLiteWrapper(":memory:")
        cls.messaging_service = MessagingService(cls.db)
        
        # Create test users
        cls.user1_id = cls.db.create_user(
            email="user1@test.com",
            password_hash="hash1",
            name="User One"
        )
        
        cls.user2_id = cls.db.create_user(
            email="user2@test.com",
            password_hash="hash2",
            name="User Two"
        )
        
        cls.user3_id = cls.db.create_user(
            email="user3@test.com",
            password_hash="hash3",
            name="User Three"
        )
        
        cls.admin_id = cls.db.create_user(
            email="admin@test.com",
            password_hash="admin_hash",
            name="Admin User",
            role="admin"
        )
        
        print(f"\n✅ Test environment set up")
        print(f"   - User 1 ID: {cls.user1_id}")
        print(f"   - User 2 ID: {cls.user2_id}")
        print(f"   - Admin ID: {cls.admin_id}")
    
    # ========================= DIRECT MESSAGING TESTS =========================
    
    def test_01_send_direct_message(self):
        """Test sending a direct message"""
        result = self.messaging_service.send_message(
            self.user1_id,
            self.user2_id,
            "Hello, this is a test message!"
        )
        
        self.assertTrue(result['success'])
        self.assertIn('message_id', result)
        self.assertIsNotNone(result['message_id'])
        print("✅ test_01: Send direct message")
    
    def test_02_get_conversation(self):
        """Test retrieving conversation between two users"""
        # Send a few messages
        self.messaging_service.send_message(self.user1_id, self.user2_id, "Message 1")
        self.messaging_service.send_message(self.user2_id, self.user1_id, "Message 2")
        self.messaging_service.send_message(self.user1_id, self.user2_id, "Message 3")
        
        result = self.messaging_service.get_conversation(self.user1_id, self.user2_id)
        
        self.assertTrue(result['success'])
        self.assertGreater(len(result['messages']), 0)
        print(f"✅ test_02: Get conversation - {len(result['messages'])} messages retrieved")
    
    def test_03_mark_messages_read(self):
        """Test marking messages as read"""
        self.messaging_service.send_message(self.user1_id, self.user2_id, "Test message")
        self.messaging_service.mark_messages_read(self.user2_id, self.user1_id)
        
        # Check that messages are marked as read
        messages = self.db.fetchall("""
            SELECT is_read FROM direct_messages 
            WHERE recipient_id = ? AND sender_id = ?
        """, (self.user2_id, self.user1_id))
        
        if messages:
            self.assertTrue(all(msg['is_read'] for msg in messages))
        print("✅ test_03: Mark messages as read")
    
    def test_04_get_inbox(self):
        """Test getting user's inbox"""
        result = self.messaging_service.get_inbox(self.user1_id)
        
        self.assertTrue(result['success'])
        self.assertIn('conversations', result)
        print(f"✅ test_04: Get inbox - {len(result['conversations'])} conversations")
    
    def test_05_get_unread_count(self):
        """Test getting unread message count"""
        # Send message and don't mark as read
        self.messaging_service.send_message(self.user1_id, self.user2_id, "Unread message")
        
        count = self.db.get_unread_count(self.user2_id)
        self.assertGreater(count, 0)
        print(f"✅ test_05: Get unread count - {count} unread messages")
    
    def test_06_empty_message_validation(self):
        """Test that empty messages are rejected"""
        result = self.messaging_service.send_message(self.user1_id, self.user2_id, "   ")
        
        self.assertFalse(result['success'])
        self.assertIn('error', result)
        print("✅ test_06: Empty message validation")
    
    def test_07_message_length_validation(self):
        """Test that very long messages are rejected"""
        long_message = "x" * 10000
        result = self.messaging_service.send_message(self.user1_id, self.user2_id, long_message)
        
        self.assertFalse(result['success'])
        self.assertIn('error', result)
        print("✅ test_07: Message length validation")
    
    # ========================= USER BLOCKING TESTS =========================
    
    def test_08_block_user(self):
        """Test blocking a user"""
        result = self.messaging_service.block_user(
            self.user1_id,
            self.user3_id,
            "Test block reason"
        )
        
        self.assertTrue(result['success'])
        print("✅ test_08: Block user")
    
    def test_09_check_if_blocked(self):
        """Test checking if a user is blocked"""
        # User 1 blocked User 3
        is_blocked = self.db.is_blocked(self.user1_id, self.user3_id)
        self.assertTrue(is_blocked)
        
        # User 2 hasn't blocked User 3
        is_not_blocked = self.db.is_blocked(self.user2_id, self.user3_id)
        self.assertFalse(is_not_blocked)
        print("✅ test_09: Check if user is blocked")
    
    def test_10_blocked_user_cannot_send_message(self):
        """Test that blocked user cannot send message"""
        result = self.messaging_service.send_message(
            self.user3_id,
            self.user1_id,
            "You blocked me!"
        )
        
        self.assertFalse(result['success'])
        self.assertTrue(result.get('blocked'))
        print("✅ test_10: Blocked user cannot send message")
    
    def test_11_unblock_user(self):
        """Test unblocking a user"""
        result = self.messaging_service.unblock_user(self.user1_id, self.user3_id)
        
        self.assertTrue(result['success'])
        
        # Verify user is no longer blocked
        is_blocked = self.db.is_blocked(self.user1_id, self.user3_id)
        self.assertFalse(is_blocked)
        print("✅ test_11: Unblock user")
    
    def test_12_get_blocked_users(self):
        """Test getting list of blocked users"""
        self.messaging_service.block_user(self.user1_id, self.user2_id, "Test")
        self.messaging_service.block_user(self.user1_id, self.user3_id, "Test")
        
        result = self.messaging_service.get_blocked_users(self.user1_id)
        
        self.assertTrue(result['success'])
        self.assertGreater(len(result['blocked_users']), 0)
        print(f"✅ test_12: Get blocked users - {len(result['blocked_users'])} blocked")
    
    # ========================= ITEM DISCUSSION TESTS =========================
    
    def test_13_create_discussion(self):
        """Test creating a discussion on an item"""
        result = self.messaging_service.add_discussion_comment(
            'lost',
            1,
            self.user1_id,
            "Has anyone seen this item?"
        )
        
        self.assertTrue(result['success'])
        self.assertIn('discussion_id', result)
        print("✅ test_13: Create discussion")
    
    def test_14_add_discussion_reply(self):
        """Test adding a reply to discussion"""
        # Create discussion first
        disc_result = self.messaging_service.add_discussion_comment(
            'found',
            1,
            self.user1_id,
            "I found something!"
        )
        
        # Add reply
        reply_result = self.messaging_service.add_discussion_reply(
            disc_result['discussion_id'],
            self.user2_id,
            "That sounds like the item I'm looking for!"
        )
        
        self.assertTrue(reply_result['success'])
        self.assertIn('reply_id', reply_result)
        print("✅ test_14: Add discussion reply")
    
    def test_15_get_item_discussions(self):
        """Test retrieving discussions for an item"""
        # Create multiple discussions
        self.messaging_service.add_discussion_comment('lost', 1, self.user1_id, "Discussion 1")
        self.messaging_service.add_discussion_comment('lost', 1, self.user2_id, "Discussion 2")
        self.messaging_service.add_discussion_comment('lost', 1, self.user3_id, "Discussion 3")
        
        result = self.messaging_service.get_item_discussions('lost', 1)
        
        self.assertTrue(result['success'])
        self.assertGreater(len(result['discussions']), 0)
        print(f"✅ test_15: Get item discussions - {len(result['discussions'])} discussions")
    
    def test_16_empty_discussion_validation(self):
        """Test that empty discussions are rejected"""
        result = self.messaging_service.add_discussion_comment('lost', 1, self.user1_id, "   ")
        
        self.assertFalse(result['success'])
        print("✅ test_16: Empty discussion validation")
    
    def test_17_discussion_length_validation(self):
        """Test that very long discussions are rejected"""
        long_text = "x" * 2000
        result = self.messaging_service.add_discussion_comment('lost', 1, self.user1_id, long_text)
        
        self.assertFalse(result['success'])
        print("✅ test_17: Discussion length validation")
    
    # ========================= MODERATION TESTS =========================
    
    def test_18_report_message(self):
        """Test reporting a message for moderation"""
        result = self.messaging_service.report_message(
            'direct',
            1,
            self.user2_id,
            "This message is inappropriate"
        )
        
        self.assertTrue(result['success'])
        print("✅ test_18: Report message")
    
    def test_19_get_pending_reports(self):
        """Test getting pending moderation reports"""
        # Report multiple messages
        self.messaging_service.report_message('direct', 1, self.user2_id, "Reason 1")
        self.messaging_service.report_message('discussion', 2, self.user1_id, "Reason 2")
        
        result = self.messaging_service.get_pending_reports(self.admin_id)
        
        self.assertTrue(result['success'])
        self.assertGreater(len(result['reports']), 0)
        print(f"✅ test_19: Get pending reports - {len(result['reports'])} pending")
    
    def test_20_moderate_message_non_admin(self):
        """Test that non-admins cannot moderate"""
        result = self.messaging_service.moderate_message(1, self.user1_id, 'approved')
        
        self.assertFalse(result['success'])
        self.assertTrue(result.get('unauthorized'))
        print("✅ test_20: Non-admin cannot moderate")
    
    def test_21_moderate_message_admin(self):
        """Test moderating a message as admin"""
        result = self.messaging_service.moderate_message(
            1,
            self.admin_id,
            'deleted',
            'Inappropriate content'
        )
        
        self.assertTrue(result['success'])
        print("✅ test_21: Admin moderate message")
    
    # ========================= REACTION TESTS =========================
    
    def test_22_add_reaction(self):
        """Test adding reaction to a message"""
        result = self.messaging_service.add_reaction('direct', 1, self.user1_id, '👍')
        
        self.assertTrue(result['success'])
        print("✅ test_22: Add reaction")
    
    def test_23_get_reactions(self):
        """Test getting reactions for a message"""
        self.messaging_service.add_reaction('direct', 1, self.user1_id, '👍')
        self.messaging_service.add_reaction('direct', 1, self.user2_id, '👍')
        self.messaging_service.add_reaction('direct', 1, self.user1_id, '❤️')
        
        reactions = self.db.get_reactions('direct', 1)
        
        self.assertGreater(len(reactions), 0)
        print(f"✅ test_23: Get reactions - {len(reactions)} reaction types")
    
    def test_24_remove_reaction(self):
        """Test removing a reaction"""
        self.messaging_service.add_reaction('direct', 2, self.user1_id, '👍')
        self.messaging_service.remove_reaction('direct', 2, self.user1_id, '👍')
        
        reactions = self.db.get_reactions('direct', 2)
        
        # Should have no 👍 reaction from user1
        for reaction in reactions:
            if reaction['emoji'] == '👍':
                self.assertNotIn(str(self.user1_id), reaction['user_ids'] or '')
        
        print("✅ test_24: Remove reaction")
    
    # ========================= SESSION TRACKING TESTS =========================
    
    def test_25_user_online_status(self):
        """Test tracking user online status"""
        self.messaging_service.register_session(self.user1_id, "session_123")
        
        is_online = self.messaging_service.is_user_online(self.user1_id)
        self.assertTrue(is_online)
        
        self.messaging_service.unregister_session(self.user1_id, "session_123")
        
        is_online = self.messaging_service.is_user_online(self.user1_id)
        self.assertFalse(is_online)
        
        print("✅ test_25: User online status tracking")
    
    # ========================= INTEGRATION TESTS =========================
    
    def test_26_full_conversation_flow(self):
        """Test complete conversation flow"""
        user_a_id = self.db.create_user(
            email="flowtest_a@test.com",
            password_hash="hash_a",
            name="Flow Test A"
        )
        
        user_b_id = self.db.create_user(
            email="flowtest_b@test.com",
            password_hash="hash_b",
            name="Flow Test B"
        )
        
        # User A sends message
        result1 = self.messaging_service.send_message(user_a_id, user_b_id, "Hello B!")
        self.assertTrue(result1['success'])
        
        # User B responds
        result2 = self.messaging_service.send_message(user_b_id, user_a_id, "Hi A! How are you?")
        self.assertTrue(result2['success'])
        
        # Get conversation from both perspectives
        conv_a = self.messaging_service.get_conversation(user_a_id, user_b_id)
        conv_b = self.messaging_service.get_conversation(user_b_id, user_a_id)
        
        self.assertTrue(conv_a['success'])
        self.assertTrue(conv_b['success'])
        self.assertEqual(len(conv_a['messages']), len(conv_b['messages']))
        
        print("✅ test_26: Full conversation flow")
    
    def test_27_discussion_with_replies_flow(self):
        """Test complete discussion flow with replies"""
        # Create discussion
        disc = self.messaging_service.add_discussion_comment(
            'lost', 1, self.user1_id, "Has anyone seen my keys?"
        )
        self.assertTrue(disc['success'])
        
        # Add replies
        reply1 = self.messaging_service.add_discussion_reply(
            disc['discussion_id'], self.user2_id, "I saw them near the park"
        )
        reply2 = self.messaging_service.add_discussion_reply(
            disc['discussion_id'], self.user3_id, "I think I found them!"
        )
        
        self.assertTrue(reply1['success'])
        self.assertTrue(reply2['success'])
        
        # Get full discussion
        discussions = self.messaging_service.get_item_discussions('lost', 1)
        self.assertTrue(discussions['success'])
        self.assertGreater(len(discussions['discussions']), 0)
        
        print("✅ test_27: Discussion with replies flow")


class TestMessagingPerformance(unittest.TestCase):
    """Performance tests for messaging system"""
    
    @classmethod
    def setUpClass(cls):
        """Set up performance test environment"""
        cls.db = SQLiteWrapper(":memory:")
        cls.messaging_service = MessagingService(cls.db)
        
        # Create users
        cls.user_ids = []
        for i in range(10):
            uid = cls.db.create_user(
                email=f"perf_user_{i}@test.com",
                password_hash=f"hash_{i}",
                name=f"Performance User {i}"
            )
            cls.user_ids.append(uid)
    
    def test_01_send_many_messages(self):
        """Test sending many messages"""
        user_a = self.user_ids[0]
        user_b = self.user_ids[1]
        
        for i in range(100):
            result = self.messaging_service.send_message(
                user_a,
                user_b,
                f"Performance test message {i}"
            )
            self.assertTrue(result['success'])
        
        print("✅ Performance: Sent 100 messages successfully")
    
    def test_02_retrieve_many_messages(self):
        """Test retrieving many messages"""
        user_a = self.user_ids[0]
        user_b = self.user_ids[1]
        
        result = self.messaging_service.get_conversation(user_a, user_b, page=1, per_page=50)
        self.assertTrue(result['success'])
        
        print(f"✅ Performance: Retrieved {len(result['messages'])} messages")


def run_tests():
    """Run all tests"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestMessagingSystem))
    suite.addTests(loader.loadTestsFromTestCase(TestMessagingPerformance))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*60)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
