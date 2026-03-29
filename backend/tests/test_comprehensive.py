"""
Automated Testing Script for TraceFound v2.0
Tests all critical fixes and security improvements
"""
import sqlite3
import os
from datetime import datetime

def test_database_schema():
    """Test that all new columns and tables exist"""
    print("\n" + "="*80)
    print("TEST 1: Database Schema Validation")
    print("="*80)
    
    db_path = os.path.join(os.path.dirname(__file__), "instance", "tracefound.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    tests_passed = 0
    tests_failed = 0
    
    # Check claim_requests columns
    print("\n📋 Checking claim_requests table...")
    cursor.execute("PRAGMA table_info(claim_requests)")
    columns = {row[1] for row in cursor.fetchall()}
    
    required_cols = ['verification_answers', 'proof_text', 'proof_image', 'verification_score']
    for col in required_cols:
        if col in columns:
            print(f"  ✅ Column exists: {col}")
            tests_passed += 1
        else:
            print(f"  ❌ Column missing: {col}")
            tests_failed += 1
    
    # Check color columns in items tables
    print("\n📋 Checking lost_items and found_items tables...")
    for table in ['lost_items', 'found_items']:
        cursor.execute(f"PRAGMA table_info({table})")
        columns = {row[1] for row in cursor.fetchall()}
        if 'color' in columns:
            print(f"  ✅ {table}.color exists")
            tests_passed += 1
        else:
            print(f"  ❌ {table}.color missing")
            tests_failed += 1
    
    # Check users security columns
    print("\n📋 Checking users security columns...")
    cursor.execute("PRAGMA table_info(users)")
    columns = {row[1] for row in cursor.fetchall()}
    
    security_cols = ['email_verified', 'failed_login_attempts', 'locked_until', 'last_password_change']
    for col in security_cols:
        if col in columns:
            print(f"  ✅ Column exists: {col}")
            tests_passed += 1
        else:
            print(f"  ❌ Column missing: {col}")
            tests_failed += 1
    
    # Check app_config table
    print("\n📋 Checking app_config table...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='app_config'")
    if cursor.fetchone():
        print(f"  ✅ app_config table exists")
        cursor.execute("SELECT COUNT(*) FROM app_config")
        config_count = cursor.fetchone()[0]
        print(f"  ✅ app_config has {config_count} configurations")
        tests_passed += 2
    else:
        print(f"  ❌ app_config table missing")
        tests_failed += 2
    
    # Check indexes
    print("\n📋 Checking database indexes...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()
    index_count = len(indexes)
    if index_count >= 18:
        print(f"  ✅ Found {index_count} indexes (expected: 18+)")
        tests_passed += 1
    else:
        print(f"  ⚠️  Found {index_count} indexes (expected: 18+)")
        tests_failed += 1
    
    conn.close()
    
    print(f"\n{'='*80}")
    print(f"Test 1 Results: {tests_passed} passed, {tests_failed} failed")
    return tests_passed, tests_failed


def test_data_integrity():
    """Test that existing data is intact"""
    print("\n" + "="*80)
    print("TEST 2: Data Integrity Check")
    print("="*80)
    
    db_path = os.path.join(os.path.dirname(__file__), "instance", "tracefound.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    tests_passed = 0
    tests_failed = 0
    
    # Check users
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]
    print(f"\n👥 Users: {user_count}")
    if user_count >= 4:
        print(f"  ✅ Users table intact")
        tests_passed += 1
    else:
        print(f"  ❌ Users missing data")
        tests_failed += 1
    
    # Check lost items
    cursor.execute("SELECT COUNT(*) FROM lost_items")
    lost_count = cursor.fetchone()[0]
    print(f"\n🔍 Lost Items: {lost_count}")
    if lost_count >= 3:
        print(f"  ✅ Lost items intact")
        tests_passed += 1
    else:
        print(f"  ❌ Lost items missing data")
        tests_failed += 1
    
    # Check found items
    cursor.execute("SELECT COUNT(*) FROM found_items")
    found_count = cursor.fetchone()[0]
    print(f"\n✨ Found Items: {found_count}")
    if found_count >= 2:
        print(f"  ✅ Found items intact")
        tests_passed += 1
    else:
        print(f"  ❌ Found items missing data")
        tests_failed += 1
    
    # Check claims
    cursor.execute("SELECT COUNT(*) FROM claim_requests")
    claim_count = cursor.fetchone()[0]
    print(f"\n📝 Claims: {claim_count}")
    if claim_count >= 1:
        print(f"  ✅ Claims intact")
        tests_passed += 1
    else:
        print(f"  ⚠️  No claims (this is okay)")
        tests_passed += 1
    
    # Check activity logs
    cursor.execute("SELECT COUNT(*) FROM activity_logs")
    log_count = cursor.fetchone()[0]
    print(f"\n📊 Activity Logs: {log_count}")
    if log_count >= 1:
        print(f"  ✅ Activity logs working")
        tests_passed += 1
    else:
        print(f"  ⚠️  No activity logs yet")
        tests_passed += 1
    
    conn.close()
    
    print(f"\n{'='*80}")
    print(f"Test 2 Results: {tests_passed} passed, {tests_failed} failed")
    return tests_passed, tests_failed


def test_helper_functions():
    """Test that helper functions exist in app.py"""
    print("\n" + "="*80)
    print("TEST 3: Helper Functions Check")
    print("="*80)
    
    tests_passed = 0
    tests_failed = 0
    
    app_path = os.path.join(os.path.dirname(__file__), "app.py")
    with open(app_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    required_functions = [
        '_is_valid_email',
        '_is_valid_password',
        '_sanitize_input',
        '_get_config',
        'require_login',
        'require_admin',
    ]
    
    print("\n🔧 Checking helper functions...")
    for func in required_functions:
        if f"def {func}" in content:
            print(f"  ✅ Function exists: {func}()")
            tests_passed += 1
        else:
            print(f"  ❌ Function missing: {func}()")
            tests_failed += 1
    
    # Check for security improvements
    print("\n🔒 Checking security features...")
    security_checks = [
        ('Session security config', 'SESSION_COOKIE_HTTPONLY'),
        ('Logging system', 'logging.basicConfig'),
        ('Email validation pattern', 'a-zA-Z0-9._%+-'),
        ('Password complexity', 'uppercase.*lowercase.*number'),
    ]
    
    for check_name, pattern in security_checks:
        if pattern in content:
            print(f"  ✅ {check_name} implemented")
            tests_passed += 1
        else:
            print(f"  ❌ {check_name} missing")
            tests_failed += 1
    
    # Check decorators applied
    print("\n🛡️ Checking route protection...")
    decorator_checks = [
        ('@require_admin', 'Admin routes protected'),
        ('@require_login', 'User routes protected'),
    ]
    
    for decorator, description in decorator_checks:
        count = content.count(decorator)
        if count >= 3:
            print(f"  ✅ {description} ({count} uses)")
            tests_passed += 1
        else:
            print(f"  ⚠️  {description} ({count} uses)")
            tests_failed += 1
    
    print(f"\n{'='*80}")
    print(f"Test 3 Results: {tests_passed} passed, {tests_failed} failed")
    return tests_passed, tests_failed


def test_template_fixes():
    """Test that template fixes are in place"""
    print("\n" + "="*80)
    print("TEST 4: Template Fixes Check")
    print("="*80)
    
    tests_passed = 0
    tests_failed = 0
    
    template_path = os.path.join(os.path.dirname(__file__), "templates", "browse_items.html")
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("\n🎨 Checking browse_items.html...")
    # Check that .get() is NOT used on Row objects
    if "item.get('item_type'" in content:
        print(f"  ❌ Still using .get() method on Row object")
        tests_failed += 1
    else:
        print(f"  ✅ Row .get() error fixed")
        tests_passed += 1
    
    # Check for success message blocks in report templates
    for template_name in ['report_lost_item.html', 'report_found_item.html']:
        template_path = os.path.join(os.path.dirname(__file__), "templates", template_name)
        if os.path.exists(template_path):
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"\n🎨 Checking {template_name}...")
            if "{% if success %}" in content:
                print(f"  ✅ Success message block present")
                tests_passed += 1
            else:
                print(f"  ❌ Success message block missing")
                tests_failed += 1
    
    print(f"\n{'='*80}")
    print(f"Test 4 Results: {tests_passed} passed, {tests_failed} failed")
    return tests_passed, tests_failed


def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════╗")
    print("║                                                                ║")
    print("║          TraceFound v2.0 - Automated Test Suite                ║")
    print("║                                                                ║")
    print("╚════════════════════════════════════════════════════════════════╝")
    
    total_passed = 0
    total_failed = 0
    
    # Run all tests
    p, f = test_database_schema()
    total_passed += p
    total_failed += f
    
    p, f = test_data_integrity()
    total_passed += p
    total_failed += f
    
    p, f = test_helper_functions()
    total_passed += p
    total_failed += f
    
    p, f = test_template_fixes()
    total_passed += p
    total_failed += f
    
    # Final summary
    print("\n" + "="*80)
    print("FINAL TEST RESULTS")
    print("="*80)
    print(f"\n✅ Tests Passed: {total_passed}")
    print(f"❌ Tests Failed: {total_failed}")
    
    success_rate = (total_passed / (total_passed + total_failed) * 100) if (total_passed + total_failed) > 0 else 0
    print(f"📊 Success Rate: {success_rate:.1f}%")
    
    if total_failed == 0:
        print("\n🎉 ALL TESTS PASSED! Your TraceFound application is ready!")
    elif success_rate >= 90:
        print("\n✅ Excellent! Minor issues detected but core functionality works.")
    elif success_rate >= 70:
        print("\n⚠️  Good progress, but some issues need attention.")
    else:
        print("\n❌ Multiple issues detected. Review the failures above.")
    
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
