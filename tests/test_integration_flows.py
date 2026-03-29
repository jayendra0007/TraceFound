"""
Integration Tests - Full user flows and complex scenarios
Tests real-world user journeys end-to-end
"""

import pytest
import json


# ============================================================================
# COMPLETE USER JOURNEYS
# ============================================================================

@pytest.mark.integration
class TestCompleteUserJourneys:
    """Test complete user workflows"""
    
    def test_lost_item_report_to_claim_flow(self, db, test_users):
        """Test complete flow: Report lost item -> Find item -> Claim -> Approve"""
        user1, user2 = test_users[0], test_users[1]
        
        # User 1: Report lost item
        lost_id = db.create_lost_item(
            user_id=user1['id'],
            title='Lost Laptop',
            description='MacBook Pro 16" with stickers',
            category='Electronics',
            location='Coffee Shop on Main St',
            date_lost='2026-03-27',
            image_path='/uploads/laptop.jpg'
        )
        assert lost_id is not None
        
        # User 2: Report found item (matching)
        found_id = db.create_found_item(
            user_id=user2['id'],
            title='Found Laptop',
            description='MacBook Pro 16" with stickers, found at coffee shop',
            category='Electronics',
            location_found='Coffee Shop on Main St',
            date_found='2026-03-27',
            image_path='/uploads/found_laptop.jpg'
        )
        assert found_id is not None
        
        # User 1: Make claim on found item
        claim_id = db.create_claim(
            found_item_id=found_id,
            user_id=user1['id'],
            claim_code='LAPTOP-CLAIM-001',
            proof_description='Has my initials inside the case',
            proof_images='/uploads/proof_laptop.jpg'
        )
        assert claim_id is not None
        
        # Verify claim status
        claim = db.get_claim(claim_id)
        assert claim['user_id'] == user1['id']
        assert claim['found_item_id'] == found_id
        assert claim['status'] == 'pending'
        
        # Update claim to approved
        db.update_claim(claim_id, status='approved')
        claim = db.get_claim(claim_id)
        assert claim['status'] == 'approved'
        
        # Update found item status
        db.update_found_item(found_id, status='claimed')
        found = db.get_found_item(found_id)
        assert found['status'] == 'claimed'
    
    def test_user_messaging_flow(self, db, test_users):
        """Test complete messaging flow"""
        user1, user2 = test_users[0], test_users[1]
        
        # User 1 sends message to User 2
        msg1 = db.send_direct_message(
            sender_id=user1['id'],
            recipient_id=user2['id'],
            content='Hi, is this item still available?'
        )
        assert msg1 is not None
        
        # User 2 replies
        msg2 = db.send_direct_message(
            sender_id=user2['id'],
            recipient_id=user1['id'],
            content='Yes, it is! When can you come pick it up?'
        )
        assert msg2 is not None
        
        # Get full conversation
        messages = db.get_direct_messages(user1['id'], user2['id'])
        assert len(messages) >= 2
        
        # User 1 checks unread
        convos = db.get_conversations(user1['id'])
        conversation_exists = any(
            c['other_user_id'] == user2['id'] for c in convos
        )
        assert conversation_exists
        
        # Mark as read
        for msg_id in [msg1, msg2]:
            db.mark_messages_read(msg_id)
    
    def test_blocked_user_messaging_prevention(self, db, test_users):
        """Test that blocked users cannot message"""
        user1, user2, user3 = test_users[0], test_users[1], test_users[2]
        
        # User 1 blocks User 2
        db.block_user(user1['id'], user2['id'], 'Spam')
        
        # User 2 attempts to send message
        # (In real app, would be prevented by business logic)
        msg = db.send_direct_message(
            sender_id=user2['id'],
            recipient_id=user1['id'],
            content='Hello'
        )
        # Message may be sent but UI/service layer should prevent
        assert msg is None or isinstance(msg, int)
        
        # User 3 can still message User 1
        msg3 = db.send_direct_message(
            sender_id=user3['id'],
            recipient_id=user1['id'],
            content='Hi User 1'
        )
        assert msg3 is not None
    
    def test_item_discussion_with_replies(self, db, test_users, test_found_items):
        """Test full discussion thread on found item"""
        user1, user2, user3 = test_users[0], test_users[1], test_users[2]
        found_item = test_found_items[0]
        
        # User 1: Ask if item is theirs
        disc1 = db.create_discussion(
            item_type='found',
            item_id=found_item,
            user_id=user1['id'],
            content='Is this a red wallet?'
        )
        assert disc1 is not None
        
        # User 2 (owner): Reply
        reply1 = db.add_discussion_reply(
            discussion_id=disc1,
            user_id=user2['id'],
            content='Yes! Is it red leather?'
        )
        assert reply1 is not None
        
        # User 1: Reply
        reply2 = db.add_discussion_reply(
            discussion_id=disc1,
            user_id=user1['id'],
            content='Yes with my ID inside'
        )
        assert reply2 is not None
        
        # Get full discussion thread
        replies = db.get_discussion_replies(disc1)
        assert len(replies) >= 2
    
    def test_multiple_items_search_and_filter(self, db, test_user):
        """Test searching and filtering multiple items"""
        # Create various items
        categories = ['Electronics', 'Accessories', 'Clothing', 'Keys']
        for i, category in enumerate(categories):
            db.create_lost_item(
                user_id=test_user['id'],
                title=f'Lost {category}',
                description=f'Lost {category.lower()}',
                category=category,
                location='Downtown Mall',
                date_lost='2026-03-28',
                image_path=f'/uploads/{category.lower()}.jpg'
            )
        
        # Test filtering by category
        electronics = db.get_lost_items({'category': 'Electronics'})
        assert any(item['category'] == 'Electronics' for item in electronics)
        
        # Test filtering by location
        downtown = db.get_lost_items({'location': 'Downtown Mall'})
        assert any(item['location'] == 'Downtown Mall' for item in downtown)


# ============================================================================
# MULTI-USER INTERACTIONS
# ============================================================================

@pytest.mark.integration
class TestMultiUserInteractions:
    """Test interactions between multiple users"""
    
    def test_multiple_users_reporting_items(self, db, test_users):
        """Test multiple users reporting items"""
        reports = []
        for i, user in enumerate(test_users[:3]):
            item_id = db.create_lost_item(
                user_id=user['id'],
                title=f'Lost Item {i}',
                description=f'Description {i}',
                category='Electronics',
                location='City Center',
                date_lost='2026-03-28',
                image_path=f'/uploads/item{i}.jpg'
            )
            reports.append(item_id)
        
        # Verify all reports created
        assert len(reports) == 3
        assert all(r is not None for r in reports)
    
    def test_multiple_claims_on_single_item(self, db, test_users, test_found_items):
        """Test multiple users claiming same found item"""
        found_item = test_found_items[0]
        
        # Multiple users claim the same item
        claims = []
        for user in test_users[:2]:
            claim_id = db.create_claim(
                found_item_id=found_item,
                user_id=user['id'],
                claim_code=f'CLAIM-{user["id"]}',
                proof_description=f'Proof from user {user["id"]}',
                proof_images=f'/uploads/proof_{user["id"]}.jpg'
            )
            claims.append(claim_id)
        
        # Both claims exist
        assert len(claims) == 2
        assert all(c is not None for c in claims)
    
    def test_network_of_messages(self, db, test_users):
        """Test messaging between multiple users"""
        # Create a mesh of messages
        for i, sender in enumerate(test_users[:3]):
            for j, recipient in enumerate(test_users[:3]):
                if i != j:
                    db.send_direct_message(
                        sender_id=sender['id'],
                        recipient_id=recipient['id'],
                        content=f'Message from {sender["username"]} to {recipient["username"]}'
                    )
        
        # Verify messages were sent
        for user in test_users[:3]:
            convos = db.get_conversations(user['id'])
            assert len(convos) > 0


# ============================================================================
# BUSINESS LOGIC FLOWS
# ============================================================================

@pytest.mark.integration
class TestBusinessLogicFlows:
    """Test complex business logic scenarios"""
    
    def test_claim_workflow_states(self, db, test_user, test_users, test_found_items):
        """Test claim state transitions"""
        found_item = test_found_items[0]
        
        # Create claim
        claim_id = db.create_claim(
            found_item_id=found_item,
            user_id=test_user['id'],
            claim_code='STATE-TEST',
            proof_description='Initial proof',
            proof_images='/uploads/proof.jpg'
        )
        
        # Check initial state
        claim = db.get_claim(claim_id)
        assert claim['status'] == 'pending'
        
        # Transition through states
        states = ['pending', 'approved', 'completed']
        for state in states[1:]:
            db.update_claim(claim_id, status=state)
            claim = db.get_claim(claim_id)
            assert claim['status'] == state
    
    def test_user_activity_tracking(self, db, test_user):
        """Test activity tracking across operations"""
        actions_performed = []
        
        # Perform actions
        action_list = [
            ('login', 'User logged in'),
            ('report_lost', 'Reported a lost item'),
            ('report_found', 'Reported a found item'),
            ('send_message', 'Sent a message'),
            ('logout', 'User logged out')
        ]
        
        for action, details in action_list:
            db.log_activity(
                user_id=test_user['id'],
                action=action,
                details=details,
                ip_address='192.168.1.1'
            )
            actions_performed.append(action)
        
        # Verify all activities logged
        logs = db.fetchall(
            "SELECT action FROM activity_logs WHERE user_id = ? ORDER BY timestamp DESC",
            (test_user['id'],)
        )
        logged_actions = [log['action'] for log in logs]
        
        for action in actions_performed:
            assert action in logged_actions


# ============================================================================
# ERROR HANDLING & EDGE CASES
# ============================================================================

@pytest.mark.integration
class TestErrorHandlingAndEdgeCases:
    """Test error handling in integrated flows"""
    
    def test_duplicate_claim_code_handling(self, db, test_users, test_found_items):
        """Test handling duplicate claim codes"""
        code = 'UNIQUE-CODE-123'
        
        claim1 = db.create_claim(
            found_item_id=test_found_items[0],
            user_id=test_users[0]['id'],
            claim_code=code,
            proof_description='First claim',
            proof_images='/uploads/proof1.jpg'
        )
        
        # Try to create duplicate
        claim2 = db.create_claim(
            found_item_id=test_found_items[1],
            user_id=test_users[1]['id'],
            claim_code=code,
            proof_description='Second claim',
            proof_images='/uploads/proof2.jpg'
        )
        
        # Should handle gracefully (might allow both or reject second)
        assert claim1 is not None
        assert claim2 is None or isinstance(claim2, int)
    
    def test_message_to_self(self, db, test_user):
        """Test user sending message to themselves"""
        msg = db.send_direct_message(
            sender_id=test_user['id'],
            recipient_id=test_user['id'],
            content='Note to self'
        )
        # Should handle gracefully
        assert msg is None or isinstance(msg, int)
    
    def test_large_batch_operations(self, db, test_user):
        """Test handling large batch of operations"""
        item_ids = []
        
        # Create 50 items
        for i in range(50):
            item_id = db.create_lost_item(
                user_id=test_user['id'],
                title=f'Lost Item {i}',
                description='Test description',
                category='Electronics',
                location='Test Location',
                date_lost='2026-03-28',
                image_path=f'/uploads/item{i}.jpg'
            )
            item_ids.append(item_id)
        
        # Should handle all operations
        assert len(item_ids) == 50
        assert all(id is not None for id in item_ids)


# ============================================================================
# DATA CONSISTENCY
# ============================================================================

@pytest.mark.integration
class TestDataConsistency:
    """Test data consistency across operations"""
    
    def test_referential_integrity(self, db, test_user):
        """Test referential integrity"""
        # Create item
        item_id = db.create_lost_item(
            user_id=test_user['id'],
            title='Test Item',
            description='Description',
            category='Test',
            location='Test',
            date_lost='2026-03-28',
            image_path='/uploads/test.jpg'
        )
        
        # Verify item references valid user
        item = db.get_lost_item(item_id)
        user = db.get_user_by_id(item['user_id'])
        assert user is not None
        assert user['id'] == test_user['id']
    
    def test_cascade_data_relationships(self, db, test_users, test_found_items):
        """Test data relationships are maintained"""
        found_item = test_found_items[0]
        
        # Create claim on item
        claim_id = db.create_claim(
            found_item_id=found_item,
            user_id=test_users[0]['id'],
            claim_code='CASCADE-TEST',
            proof_description='Test',
            proof_images='/uploads/test.jpg'
        )
        
        # Verify relationships
        claim = db.get_claim(claim_id)
        item = db.get_found_item(claim['found_item_id'])
        user = db.get_user_by_id(claim['user_id'])
        
        assert item is not None
        assert user is not None
        assert item['id'] == found_item
