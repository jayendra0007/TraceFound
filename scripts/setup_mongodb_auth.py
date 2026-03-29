#!/usr/bin/env python3
"""
Setup MongoDB authentication
Creates admin and app users for secure access
"""

import subprocess
import sys

def run_javascript_in_mongo(js_code):
    """Execute JavaScript in MongoDB shell"""
    try:
        # Try mongosh first (MongoDB 5.0+)
        result = subprocess.run(
            ['mongosh', '--eval', js_code],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            # Try mongo as fallback (older versions)
            result = subprocess.run(
                ['mongo', '--eval', js_code],
                capture_output=True,
                text=True,
                timeout=10
            )
        
        return result.returncode == 0, result.stdout, result.stderr
        
    except FileNotFoundError:
        return False, "", "MongoDB shell (mongosh or mongo) not found in PATH"
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"

def setup_mongodb_auth():
    """Setup MongoDB authentication"""
    
    print("=" * 70)
    print("MongoDB Authentication Setup")
    print("=" * 70)
    print()
    
    # Check if MongoDB is running
    print("🔍 Checking MongoDB connection...")
    check_code = "db.getSiblingDB('admin').version()"
    success, stdout, stderr = run_javascript_in_mongo(check_code)
    
    if not success:
        print("❌ MongoDB is not running or shell not found!")
        print("\n📌 Please ensure:")
        print("   1. MongoDB server is running")
        print("   2. mongosh is installed and in PATH")
        print("\n   Windows: mongosh should be auto-added to PATH")
        print("   Or set it manually in System Environment Variables")
        print()
        print(f"Error: {stderr}")
        return False
    
    print("✅ MongoDB is running")
    print()
    
    # Create admin user
    print("📝 Creating admin user...")
    admin_code = """
    use admin
    if (!db.getUser("admin")) {
        db.createUser({
            user: "admin",
            pwd: "AdminPass@123456",
            roles: ["root"]
        })
        print("✅ Admin user created: admin / AdminPass@123456")
    } else {
        print("ℹ️  Admin user already exists")
    }
    """
    
    success, stdout, stderr = run_javascript_in_mongo(admin_code)
    if success:
        print(stdout)
    else:
        print(f"⚠️  {stderr}")
    
    print()
    
    # Create app user
    print("📝 Creating tracefound app user...")
    app_user_code = """
    use tracefound
    if (!db.getUser("tracefound_user")) {
        db.createUser({
            user: "tracefound_user",
            pwd: "TraceFoundApp@2026",
            roles: [
                { role: "readWrite", db: "tracefound" },
                { role: "dbAdmin", db: "tracefound" }
            ]
        })
        print("✅ App user created: tracefound_user / TraceFoundApp@2026")
    } else {
        print("ℹ️  App user already exists")
    }
    """
    
    success, stdout, stderr = run_javascript_in_mongo(app_user_code)
    if success:
        print(stdout)
    else:
        print(f"⚠️  {stderr}")
    
    print()
    
    # List users
    print("📋 Verifying users...")
    list_code = """
    use admin
    print("Admin database users:")
    db.getUsers().forEach(u => {
        print("  - " + u.user + " (roles: " + u.roles.map(r => r.role).join(", ") + ")")
    })
    """
    
    success, stdout, stderr = run_javascript_in_mongo(list_code)
    if success:
        print(stdout)
    
    print()
    print("=" * 70)
    print("✅ MongoDB Authentication Setup Complete!")
    print("=" * 70)
    print()
    print("📌 Connection Credentials:")
    print()
    print("  Admin User:")
    print("    Username: admin")
    print("    Password: AdminPass@123456")
    print()
    print("  App User (TraceFound):")
    print("    Username: tracefound_user")
    print("    Password: TraceFoundApp@2026")
    print()
    print("📌 Connection Strings:")
    print()
    print("  Admin:")
    print("    mongodb://admin:AdminPass@123456@localhost:27017/?authSource=admin")
    print()
    print("  App (already in .env):")
    print("    mongodb://tracefound_user:TraceFoundApp@2026@localhost:27017/tracefound?authSource=tracefound")
    print()
    print("⚙️  MongoDB Configuration (`mongod.cfg`):")
    print()
    print("  Ensure this is enabled:")
    print("    security:")
    print("      authorization: enabled")
    print()
    print("  Then restart MongoDB service")
    print()
    
    return True

if __name__ == "__main__":
    success = setup_mongodb_auth()
    sys.exit(0 if success else 1)
