#!/usr/bin/env python3
"""
Seed database with test data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone

def seed_database():
    """Populate database with test data"""
    db = SQLiteWrapper()
    
    # Test users
    users = [
        {
            "name": "Admin User",
            "email": "admin@tracefound.com",
            "password": "Admin@123456",
            "role": "admin",
            "status": "active"
        },
        {
            "name": "John Doe",
            "email": "john@example.com", 
            "password": "John@123456",
            "role": "user",
            "status": "active"
        },
        {
            "name": "Jane Smith",
            "email": "jane@example.com",
            "password": "Jane@123456",
            "role": "user",
            "status": "active"
        },
        {
            "name": "Bob Johnson",
            "email": "bob@example.com",
            "password": "Bob@123456",
            "role": "user",
            "status": "active"
        }
    ]
    
    print("Creating users...")
    user_ids = {}
    for user in users:
        existing = db.get_user_by_email(user["email"])
        if not existing:
            user_id = db.create_user(
                name=user["name"],
                email=user["email"],
                password_hash=generate_password_hash(user["password"]),
                role=user["role"],
                status=user["status"]
            )
            db.update_user(user_id, is_email_verified=True)
            user_ids[user["email"]] = user_id
            print(f"  ✓ Created user: {user['email']}")
        else:
            user_ids[user["email"]] = existing["id"]
            print(f"  ✓ User already exists: {user['email']}")
    
    # Lost items
    print("\nCreating lost items...")
    lost_items = [
        {
            "item_name": "iPhone 14 Pro",
            "category": "electronics",
            "description": "Black iPhone 14 Pro with gold accents, cracked screen protector",
            "location": "Library, 2nd Floor",
            "status": "open",
            "user_id": user_ids["john@example.com"]
        },
        {
            "item_name": "Blue Nike Backpack",
            "category": "accessories",
            "description": "Navy blue Nike backpack with laptop compartment, contains textbooks",
            "location": "Main Campus Parking Lot",
            "status": "open",
            "user_id": user_ids["jane@example.com"]
        },
        {
            "item_name": "Silver Casio Watch",
            "category": "accessories",
            "description": "Casio silver digital watch with black strap",
            "location": "University Cafeteria",
            "status": "open",
            "user_id": user_ids["bob@example.com"]
        },
        {
            "item_name": "Red Leather Wallet",
            "category": "accessories",
            "description": "Red leather bifold wallet, had credit cards and ID",
            "location": "Gym Locker Room",
            "status": "open",
            "user_id": user_ids["john@example.com"]
        },
        {
            "item_name": "MacBook Pro 16 inch",
            "category": "electronics",
            "description": "Space gray MacBook Pro 16 inch with case, very valuable",
            "location": "Computer Lab Building",
            "status": "open",
            "user_id": user_ids["jane@example.com"]
        }
    ]
    
    for item in lost_items:
        db.create_lost_item(
            item_name=item["item_name"],
            category=item["category"],
            description=item["description"],
            location=item["location"],
            status=item["status"],
            user_id=item["user_id"]
        )
        print(f"  ✓ Created lost item: {item['item_name']}")
    
    # Found items
    print("\nCreating found items...")
    found_items = [
        {
            "item_name": "Black Umbrella",
            "category": "accessories",
            "description": "Black folding umbrella with automatic open",
            "location": "Main Entrance",
            "status": "available",
            "user_id": user_ids["bob@example.com"]
        },
        {
            "item_name": "Blue Water Bottle",
            "category": "accessories",
            "description": "Insulated blue water bottle with stickers, 32oz",
            "location": "Lecture Hall C",
            "status": "available",
            "user_id": user_ids["john@example.com"]
        },
        {
            "item_name": "MacBook Pro Charger",
            "category": "electronics",
            "description": "White 97W MacBook Pro charger, still working",
            "location": "Computer Lab Room 305",
            "status": "available",
            "user_id": user_ids["jane@example.com"]
        },
        {
            "item_name": "Samsung Galaxy Earbuds",
            "category": "electronics",
            "description": "White Samsung Galaxy Buds with charging case",
            "location": "Dormitory Common Room",
            "status": "available",
            "user_id": user_ids["bob@example.com"]
        },
        {
            "item_name": "Keys with Keychain",
            "category": "keys",
            "description": "Set of 5 keys with red plastic keychain",
            "location": "Library Front Desk",
            "status": "available",
            "user_id": user_ids["admin@tracefound.com"]
        }
    ]
    
    for item in found_items:
        db.create_found_item(
            item_name=item["item_name"],
            category=item["category"],
            description=item["description"],
            location=item["location"],
            status=item["status"],
            user_id=item["user_id"]
        )
        print(f"  ✓ Created found item: {item['item_name']}")
    
    print("\n✅ Database seeded successfully!")
    print(f"   Users: {len(user_ids)}")
    print(f"   Lost items: {len(lost_items)}")
    print(f"   Found items: {len(found_items)}")

if __name__ == "__main__":
    try:
        seed_database()
    except Exception as e:
        print(f"❌ Error seeding database: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
