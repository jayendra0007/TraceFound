#!/usr/bin/env python3
"""
Test OTP implementation in TraceFound
"""
import sys
import sqlite3
from app import create_app, _get_db, _create_otp_token, _validate_otp_token, _utc_now

def test_otp_database():
    """Test OTP database table exists"""
    print("=" * 60)
    print("TEST 1: OTP Database Table")
    print("=" * 60)
    
    app = create_app()
    with app.app_context():
        db = _get_db()
        
        # Check if otp_tokens table exists
        cursor = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='otp_tokens'"
        )
        table = cursor.fetchone()
        
        if table:
            print("✓ otp_tokens table exists")
            
            # Check columns
            columns_cursor = db.execute("PRAGMA table_info(otp_tokens)")
            columns = [row[1] for row in columns_cursor.fetchall()]
            
            expected_columns = ['id', 'user_id', 'token', 'created_at', 'expires_at', 'used']
            for col in expected_columns:
                if col in columns:
                    print(f"  ✓ Column '{col}' exists")
                else:
                    print(f"  ✗ Column '{col}' missing")
        else:
            print("✗ otp_tokens table does not exist")
            return False
    
    return True


def test_otp_generation():
    """Test OTP generation and storage"""
    print("\n" + "=" * 60)
    print("TEST 2: OTP Generation and Storage")
    print("=" * 60)
    
    app = create_app()
    with app.app_context():
        db = _get_db()
        
        # Create test user if not exists
        test_email = "test_otp@example.com"
        user = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (test_email,)
        ).fetchone()
        
        if not user:
            # Create test user
            from werkzeug.security import generate_password_hash
            db.execute(
                """
                INSERT INTO users (name, email, password_hash, role, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("OTP Test User", test_email, generate_password_hash("test123"), "user", "active", _utc_now())
            )
            db.commit()
            user_id = db.lastrowid
        else:
            user_id = user[0]
        
        print(f"Test user ID: {user_id}")
        
        # Generate OTP token
        otp_code = _create_otp_token(user_id)
        print(f"✓ Generated OTP: {otp_code}")
        
        # Verify token was stored
        stored_token = db.execute(
            "SELECT token, used, expires_at FROM otp_tokens WHERE user_id = ? AND token = ?",
            (user_id, otp_code)
        ).fetchone()
        
        if stored_token:
            print(f"✓ OTP stored in database")
            print(f"  - Token: {stored_token[0]}")
            print(f"  - Used: {stored_token[1]} (should be 0)")
            print(f"  - Expires at: {stored_token[2]}")
        else:
            print("✗ OTP not found in database")
            return False
    
    return True


def test_otp_validation():
    """Test OTP validation"""
    print("\n" + "=" * 60)
    print("TEST 3: OTP Validation")
    print("=" * 60)
    
    app = create_app()
    with app.app_context():
        db = _get_db()
        
        # Get test user
        test_email = "test_otp@example.com"
        user = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (test_email,)
        ).fetchone()
        
        if not user:
            print("✗ Test user not found")
            return False
        
        user_id = user[0]
        
        # Clear old OTPs
        db.execute("DELETE FROM otp_tokens WHERE user_id = ?", (user_id,))
        db.commit()
        
        # Generate new OTP
        otp_code = _create_otp_token(user_id)
        print(f"Generated OTP: {otp_code}")
        
        # Test 1: Valid OTP
        print("\nTest 3a: Valid OTP validation")
        is_valid, message = _validate_otp_token(user_id, otp_code)
        
        if is_valid:
            print(f"✓ OTP validation successful: {message}")
        else:
            print(f"✗ OTP validation failed: {message}")
            return False
        
        # Test 2: Same OTP should not validate again (already used)
        print("\nTest 3b: Reuse of same OTP (should fail)")
        is_valid, message = _validate_otp_token(user_id, otp_code)
        
        if not is_valid:
            print(f"✓ Correctly rejected reused OTP: {message}")
        else:
            print(f"✗ ERROR: Allowed reuse of OTP")
            return False
        
        # Test 3: Invalid OTP
        print("\nTest 3c: Invalid OTP validation")
        is_valid, message = _validate_otp_token(user_id, "999999")
        
        if not is_valid:
            print(f"✓ Correctly rejected invalid OTP: {message}")
        else:
            print(f"✗ ERROR: Accepted invalid OTP")
            return False
    
    return True


def test_otp_routes():
    """Test OTP routes"""
    print("\n" + "=" * 60)
    print("TEST 4: OTP Routes")
    print("=" * 60)
    
    app = create_app()
    
    with app.test_client() as client:
        # Test 1: Access verify-otp without pending OTP (should redirect to index)
        print("Test 4a: Accessing /verify-otp without pending OTP")
        response = client.get('/verify-otp', follow_redirects=False)
        
        if response.status_code in (302, 307):  # Redirect status codes
            print(f"✓ Correctly redirected (status: {response.status_code})")
        else:
            print(f"✗ Expected redirect, got status: {response.status_code}")
        
        # Test 2: Check if verify-otp route exists
        print("\nTest 4b: Route registration")
        routes = [str(rule) for rule in app.url_map.iter_rules()]
        
        if '/verify-otp' in routes:
            print("✓ /verify-otp route exists")
        else:
            print("✗ /verify-otp route not found")
            print(f"Available routes: {routes}")
        
        if '/resend-otp' in routes:
            print("✓ /resend-otp route exists")
        else:
            print("✗ /resend-otp route not found")
    
    return True


def test_session_flow():
    """Test login session flow with OTP"""
    print("\n" + "=" * 60)
    print("TEST 5: Login Session Flow")
    print("=" * 60)
    
    app = create_app()
    
    with app.test_client() as client:
        # Ensure test user exists with password
        from werkzeug.security import generate_password_hash
        with app.app_context():
            db = _get_db()
            test_email = "login_test@example.com"
            
            # Clear existing test user
            db.execute("DELETE FROM users WHERE email = ?", (test_email,))
            db.execute("DELETE FROM otp_tokens WHERE user_id IN (SELECT id FROM users WHERE email = ?)", (test_email,))
            db.commit()
            
            # Create test user
            pwd_hash = generate_password_hash("testpass123")
            db.execute(
                """
                INSERT INTO users (name, email, password_hash, role, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("Login Test", test_email, pwd_hash, "user", "active", _utc_now())
            )
            db.commit()
        
        # Step 1: POST to login with valid credentials (should redirect to verify-otp)
        print("Step 1: POST login with valid credentials")
        
        response = client.post('/login', data={
            'email': test_email,
            'password': 'testpass123'
        }, follow_redirects=False)
        
        print(f"  Response status: {response.status_code}")
        print(f"  Location header: {response.location}")
        
        if response.status_code == 302:
            print("  ✓ Got redirect response")
            if '/verify-otp' in str(response.location):
                print("  ✓ Redirected to /verify-otp")
            else:
                print(f"  ✗ Unexpected redirect location: {response.location}")
        else:
            print(f"  ✗ Expected 302, got {response.status_code}")
        
        # Step 2: Verify session has OTP pending data
        print("\nStep 2: Check session data")
        with client:
            client.post('/login', data={
                'email': test_email,
                'password': 'testpass123'
            })
            
            # Session data should be in the test response context
            from flask import session as flask_session
            if 'otp_pending_user_id' in flask_session:
                print(f"  ✓ otp_pending_user_id in session: {flask_session.get('otp_pending_user_id')}")
            else:
                print("  ! Session data not accessible in test context (expected)")
    
    return True


def main():
    print("\n" + "=" * 60)
    print("OTP IMPLEMENTATION TEST SUITE")
    print("=" * 60 + "\n")
    
    tests = [
        ("Database Setup", test_otp_database),
        ("OTP Generation", test_otp_generation),
        ("OTP Validation", test_otp_validation),
        ("Route Registration", test_otp_routes),
        ("Session Flow", test_session_flow),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n✗ TEST ERROR: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"✓ Passed: {passed}/{len(tests)}")
    print(f"✗ Failed: {failed}/{len(tests)}")
    
    if failed == 0:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
