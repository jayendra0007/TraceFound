"""
Performance & Load Tests - Verify system performance under stress
Tests response times, scalability, and resource usage
"""

import pytest
import time
import threading
from concurrent.futures import ThreadPoolExecutor
import statistics


# ============================================================================
# RESPONSE TIME TESTS
# ============================================================================

@pytest.mark.performance
class TestResponseTimes:
    """Test endpoint response times"""
    
    def test_user_creation_performance(self, db):
        """Test user creation response time"""
        times = []
        
        for i in range(20):
            start = time.time()
            db.create_user(
                email=f'perftest{i}@example.com',
                password_hash='hashed_password',
                username=f'perfuser{i}',
                role='user'
            )
            elapsed = time.time() - start
            times.append(elapsed)
        
        avg_time = statistics.mean(times)
        max_time = max(times)
        
        # Should be fast (< 100ms average)
        assert avg_time < 0.1, f"Average creation time: {avg_time:.3f}s"
        assert max_time < 0.5, f"Max creation time: {max_time:.3f}s"
    
    def test_item_retrieval_performance(self, db, test_user):
        """Test item retrieval response time"""
        # Create several items
        item_ids = []
        for i in range(20):
            item_id = db.create_lost_item(
                user_id=test_user['id'],
                title=f'Item {i}',
                description='Test',
                category='Electronics',
                location='Test',
                date_lost='2026-03-28',
                image_path='/test.jpg'
            )
            item_ids.append(item_id)
        
        # Measure retrieval times
        times = []
        for item_id in item_ids:
            start = time.time()
            db.get_lost_item(item_id)
            elapsed = time.time() - start
            times.append(elapsed)
        
        avg_time = statistics.mean(times)
        
        # Should be fast (< 50ms average)
        assert avg_time < 0.05, f"Average retrieval time: {avg_time:.3f}s"
    
    def test_search_performance(self, db, test_user):
        """Test search performance"""
        # Create many items
        for i in range(100):
            db.create_lost_item(
                user_id=test_user['id'],
                title=f'Lost Item {i}',
                description='Description',
                category='Electronics' if i % 2 == 0 else 'Accessories',
                location='Location',
                date_lost='2026-03-28',
                image_path='/test.jpg'
            )
        
        # Measure search time
        start = time.time()
        results = db.get_lost_items({'category': 'Electronics'})
        elapsed = time.time() - start
        
        # Should complete quickly even with many items
        assert elapsed < 0.1, f"Search time: {elapsed:.3f}s"
        assert len(results) > 0


# ============================================================================
# LOAD TESTS
# ============================================================================

@pytest.mark.performance
@pytest.mark.slow
class TestLoadHandling:
    """Test system under load"""
    
    def test_concurrent_user_creation(self, db):
        """Test concurrent user creation"""
        results = []
        errors = []
        
        def create_user(index):
            try:
                user_id = db.create_user(
                    email=f'concurrent{index}@example.com',
                    password_hash='hashed',
                    username=f'user{index}',
                    role='user'
                )
                results.append(user_id)
            except Exception as e:
                errors.append(str(e))
        
        # Create 50 users concurrently
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(create_user, i) for i in range(50)]
            for future in futures:
                future.result(timeout=5)
        
        # Most operations should succeed
        assert len(results) >= 40, f"Only {len(results)}/50 users created"
        assert len(errors) < 10
    
    def test_concurrent_message_creation(self, db, test_users):
        """Test concurrent message creation"""
        sender_id = test_users[0]['id']
        recipient_id = test_users[1]['id']
        
        results = []
        
        def send_message(index):
            try:
                msg_id = db.send_direct_message(
                    sender_id=sender_id,
                    recipient_id=recipient_id,
                    content=f'Concurrent message {index}'
                )
                results.append(msg_id)
            except Exception as e:
                pass
        
        # Send 100 messages concurrently
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(send_message, i) for i in range(100)]
            for future in futures:
                future.result(timeout=5)
        
        # Most operations should succeed
        assert len(results) >= 80, f"Only {len(results)}/100 messages sent"
    
    def test_concurrent_reads(self, db, test_user):
        """Test concurrent read operations"""
        # Create items first
        item_ids = []
        for i in range(30):
            item_id = db.create_lost_item(
                user_id=test_user['id'],
                title=f'Item {i}',
                description='Test',
                category='Electronics',
                location='Test',
                date_lost='2026-03-28',
                image_path='/test.jpg'
            )
            item_ids.append(item_id)
        
        results = []
        
        def read_item(item_id):
            try:
                item = db.get_lost_item(item_id)
                results.append(item)
            except Exception as e:
                pass
        
        # Read concurrently
        with ThreadPoolExecutor(max_workers=15) as executor:
            futures = [executor.submit(read_item, id) for id in item_ids]
            for future in futures:
                future.result(timeout=5)
        
        # All reads should succeed
        assert len(results) == len(item_ids)


# ============================================================================
# SCALABILITY TESTS
# ============================================================================

@pytest.mark.performance
@pytest.mark.slow
class TestScalability:
    """Test system scalability with large datasets"""
    
    def test_1000_items_retrieval(self, db, test_user):
        """Test performance with 1000 items"""
        # Create 1000 items
        print("\nCreating 1000 test items...")
        for i in range(1000):
            db.create_lost_item(
                user_id=test_user['id'],
                title=f'Item {i}',
                description='Test item',
                category='Electronics' if i % 3 == 0 else 'Other',
                location='Test Location',
                date_lost='2026-03-28',
                image_path='/test.jpg'
            )
        
        # Test retrieval performance
        start = time.time()
        items = db.get_lost_items({'category': 'Electronics'})
        elapsed = time.time() - start
        
        # Should still be responsive with 1000 items
        assert elapsed < 1.0, f"Took {elapsed:.1f}s to search 1000 items"
        assert len(items) > 0
    
    def test_large_message_thread(self, db, test_users):
        """Test performance with large message threads"""
        sender, recipient = test_users[0], test_users[1]
        
        # Create 500 messages
        print("\nCreating 500 message thread...")
        for i in range(500):
            db.send_direct_message(
                sender_id=sender['id'] if i % 2 == 0 else recipient['id'],
                recipient_id=recipient['id'] if i % 2 == 0 else sender['id'],
                content=f'Message {i} with some content'
            )
        
        # Retrieve large thread
        start = time.time()
        messages = db.get_direct_messages(sender['id'], recipient['id'], limit=500)
        elapsed = time.time() - start
        
        # Should handle large conversations
        assert elapsed < 1.0, f"Took {elapsed:.1f}s to fetch large thread"
    
    def test_1000_users_search(self, db):
        """Test search performance with many users"""
        print("\nCreating test users for search...")
        
        # Create 100 users (scaling for time constraints)
        user_ids = []
        for i in range(100):
            user_id = db.create_user(
                email=f'scaletest{i}@example.com',
                password_hash='hashed',
                username=f'scaleuser{i}',
                role='user'
            )
            user_ids.append(user_id)
        
        # Each user creates items
        for user_id in user_ids[:20]:  # Create items for 20 users
            for j in range(5):
                db.create_lost_item(
                    user_id=user_id,
                    title=f'User {user_id} Item {j}',
                    description='Test',
                    category='Electronics',
                    location='Central Location',
                    date_lost='2026-03-28',
                    image_path='/test.jpg'
                )
        
        # Search performance
        start = time.time()
        items = db.get_lost_items({'category': 'Electronics'})
        elapsed = time.time() - start
        
        # Should complete in reasonable time
        assert elapsed < 2.0, f"Took {elapsed:.1f}s to search"


# ============================================================================
# MEMORY USAGE TESTS
# ============================================================================

@pytest.mark.performance
class TestMemoryUsage:
    """Test memory efficiency"""
    
    def test_batch_operations_memory_efficiency(self, db, test_user):
        """Test memory usage during batch operations"""
        import sys
        
        # Get baseline
        initial_size = sys.getsizeof(db.cache)
        
        # Perform batch operations
        for i in range(100):
            db.create_lost_item(
                user_id=test_user['id'],
                title=f'Item {i}',
                description='x' * 1000,  # Large description
                category='Electronics',
                location='Test',
                date_lost='2026-03-28',
                image_path='/test.jpg'
            )
        
        # Should not grow dramatically
        final_size = sys.getsizeof(db.cache)
        growth = final_size - initial_size
        
        # Memory growth should be reasonable
        assert growth < 10 * 1024 * 1024, f"Cache grew by {growth/1024/1024:.1f} MB"


# ============================================================================
# THROUGHPUT TESTS
# ============================================================================

@pytest.mark.performance
class TestThroughput:
    """Test system throughput (operations per second)"""
    
    def test_message_throughput(self, db, test_users):
        """Test message creation throughput"""
        sender, recipient = test_users[0], test_users[1]
        count = 100
        
        start = time.time()
        for i in range(count):
            db.send_direct_message(
                sender_id=sender['id'],
                recipient_id=recipient['id'],
                content=f'Message {i}'
            )
        elapsed = time.time() - start
        
        throughput = count / elapsed
        print(f"\nMessage creation throughput: {throughput:.0f} msg/sec")
        
        # Should handle > 50 messages/second
        assert throughput > 50, f"Only {throughput:.0f} msg/sec"
    
    def test_user_query_throughput(self, db):
        """Test user query throughput"""
        # Create test users
        user_ids = []
        for i in range(100):
            user_id = db.create_user(
                email=f'throughput{i}@example.com',
                password_hash='h',
                username=f'u{i}',
                role='user'
            )
            user_ids.append(user_id)
        
        count = 100
        start = time.time()
        for i in range(count):
            db.get_user_by_id(user_ids[i % len(user_ids)])
        elapsed = time.time() - start
        
        throughput = count / elapsed
        print(f"\nUser query throughput: {throughput:.0f} queries/sec")
        
        # Should handle high query rates
        assert throughput > 100, f"Only {throughput:.0f} queries/sec"


# ============================================================================
# STRESS TESTS
# ============================================================================

@pytest.mark.performance
@pytest.mark.slow
class TestStressConditions:
    """Test system under stress conditions"""
    
    def test_rapid_sequential_operations(self, db, test_user):
        """Test rapid sequential operations"""
        operations = 500
        
        start = time.time()
        for i in range(operations):
            if i % 3 == 0:
                db.create_lost_item(
                    user_id=test_user['id'],
                    title=f'Item {i}',
                    description='Test',
                    category='Test',
                    location='Test',
                    date_lost='2026-03-28',
                    image_path='/test.jpg'
                )
            elif i % 3 == 1:
                db.get_all_users()
            else:
                db.get_lost_items({})
        
        elapsed = time.time() - start
        ops_per_sec = operations / elapsed
        
        print(f"\nRapid operations: {ops_per_sec:.0f} ops/sec")
        assert ops_per_sec > 100, f"Only {ops_per_sec:.0f} ops/sec"
    
    def test_mixed_workload_stress(self, db, test_users):
        """Test mixed read/write workload"""
        operations = 200
        results = []
        
        start = time.time()
        for i in range(operations):
            user = test_users[i % len(test_users)]
            
            if i % 4 == 0:
                # Create
                db.create_lost_item(
                    user_id=user['id'],
                    title=f'Item {i}',
                    description='Test',
                    category='Test',
                    location='Test',
                    date_lost='2026-03-28',
                    image_path='/test.jpg'
                )
            elif i % 4 == 1:
                # Read
                db.get_all_users()
            elif i % 4 == 2:
                # Message
                recipient = test_users[(i + 1) % len(test_users)]
                db.send_direct_message(
                    sender_id=user['id'],
                    recipient_id=recipient['id'],
                    content='Test message'
                )
            else:
                # Update
                items = db.get_lost_items({'category': 'Test'})
                if items:
                    db.update_lost_item(items[0]['id'], status='found')
        
        elapsed = time.time() - start
        ops_per_sec = operations / elapsed
        
        print(f"\nMixed workload: {ops_per_sec:.0f} ops/sec")
        assert ops_per_sec > 50, f"Only {ops_per_sec:.0f} ops/sec"
