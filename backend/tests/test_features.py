"""
Test script to verify all TraceFound features are working
"""
import requests
import json
from datetime import datetime, timezone

BASE_URL = "http://127.0.0.1:5000"
SESSION = requests.Session()

def _utc_now():
    return datetime.now(timezone.utc).isoformat()

def test_admin_login():
    print("\n🔐 Testing Admin Login...")
    response = SESSION.get(f"{BASE_URL}/admin/login")
    if response.status_code == 200 and "Admin Security Login" in response.text:
        print("   ✅ Admin login page loads correctly")
        return True
    else:
        print("   ❌ Admin login page failed")
        return False

def test_user_registration():
    print("\n👤 Testing User Registration...")
    response = SESSION.get(f"{BASE_URL}/register")
    if response.status_code == 200 and "Register" in response.text:
        print("   ✅ User registration page loads correctly")
        return True
    else:
        print("   ❌ User registration page failed")
        return False

def test_landing_page():
    print("\n🏠 Testing Landing Page...")
    response = SESSION.get(f"{BASE_URL}/")
    if response.status_code == 200 and "TraceFound" in response.text:
        print("   ✅ Landing page loads correctly")
        return True
    else:
        print("   ❌ Landing page failed")
        return False

def test_legal_pages():
    print("\n⚖️ Testing Legal Pages...")
    pages = {
        "/terms-of-service": "Terms of Service",
        "/privacy-policy": "Privacy Policy",
        "/cookies": "Cookies"
    }
    
    all_ok = True
    for url, title in pages.items():
        response = SESSION.get(f"{BASE_URL}{url}")
        if response.status_code == 200:
            print(f"   ✅ {title} page loads correctly")
        else:
            print(f"   ❌ {title} page failed")
            all_ok = False
    
    return all_ok

def test_browse_items():
    print("\n📋 Testing Browse Items Page...")
    response = SESSION.get(f"{BASE_URL}/browse")
    if response.status_code == 200:
        print("   ✅ Browse items page loads correctly")
        return True
    else:
        print("   ❌ Browse items page failed")
        return False

def test_database_access():
    print("\n🗄️ Testing Database Access...")
    import sqlite3
    import os
    
    db_path = "instance/tracefound.db"
    if not os.path.exists(db_path):
        print("   ❌ Database file not found")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check admin user
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
        admin_count = cursor.fetchone()[0]
        print(f"   ✅ Admin users: {admin_count}")
        
        # Check lost items
        cursor.execute("SELECT COUNT(*) FROM lost_items")
        lost_count = cursor.fetchone()[0]
        print(f"   ✅ Lost items in database: {lost_count}")
        
        # Check found items
        cursor.execute("SELECT COUNT(*) FROM found_items")
        found_count = cursor.fetchone()[0]
        print(f"   ✅ Found items in database: {found_count}")
        
        # Check claim requests
        cursor.execute("SELECT COUNT(*) FROM claim_requests")
        claims_count = cursor.fetchone()[0]
        print(f"   ✅ Claim requests in database: {claims_count}")
        
        conn.close()
        return True
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return False

def main():
    print("=" * 60)
    print("🧪 TraceFound Feature Test Suite")
    print("=" * 60)
    
    results = []
    results.append(("Landing Page", test_landing_page()))
    results.append(("User Registration", test_user_registration()))
    results.append(("Admin Login", test_admin_login()))
    results.append(("Legal Pages", test_legal_pages()))
    results.append(("Browse Items", test_browse_items()))
    results.append(("Database Access", test_database_access()))
    
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! TraceFound is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review above.")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
