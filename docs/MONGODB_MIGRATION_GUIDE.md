# MongoDB Migration Guide - TraceFound

## Step-by-Step Setup & Migration

### 1. Install MongoDB Locally (if not already done)

**Windows:**
```bash
# Download MongoDB Community Edition
# https://www.mongodb.com/try/download/community

# Or use Homebrew if you have it
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb-community
```

**Or use MongoDB Atlas (Cloud):**
- Create free account: https://www.mongodb.com/cloud/atlas
- Create a cluster
- Get connection string: `mongodb+srv://username:password@cluster.mongodb.net/tracefound`

### 2. Set Environment Variables

Create or update `.env` file in your project root:

```env
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=tracefound

# Optional: For MongoDB Atlas
# MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/tracefound

# Flask Configuration
FLASK_SECRET=your-secret-key
FLASK_DEBUG=False
```

### 3. Install PyMongo (if not already installed)

```bash
pip install pymongo python-dotenv
```

### 4. Run the Migration Script

This will migrate all data from SQLite to MongoDB:

```bash
cd "c:\Users\j9376\Desktop\TraceFound Project"
.venv\Scripts\activate

# Run the migration
python backend/migrate_sqlite_to_mongodb.py
```

**Expected Output:**
```
============================================================
Starting SQLite → MongoDB Migration
============================================================
✅ Connected to SQLite: instance/tracefound.db
✅ Connected to MongoDB: tracefound
Found 8 tables: ['users', 'lost_items', 'found_items', 'claim_requests', 'activity_logs', 'otp_tokens', 'app_config', 'email_verification_tokens']
✅ Migrated table 'users': 5 documents
✅ Migrated table 'lost_items': 12 documents
...
✅ Indexes created successfully

============================================================
MIGRATION SUMMARY
============================================================
Total tables: 8
Successfully migrated: 8/8
Total documents migrated: 145
============================================================
```

### 5. Key MongoDB Query Patterns (for app.py)

Replace SQLite patterns with MongoDB:

#### SELECT → find()
```python
# SQLite
cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
user = cursor.fetchone()

# MongoDB
user = db.users.find_one({"email": email})
```

#### INSERT → insert_one()
```python
# SQLite
cursor.execute("INSERT INTO users (email, name) VALUES (?, ?)", (email, name))

# MongoDB
db.users.insert_one({"email": email, "name": name})
```

#### UPDATE → update_one()
```python
# SQLite
cursor.execute("UPDATE users SET status = ? WHERE id = ?", ("active", user_id))

# MongoDB
db.users.update_one(
    {"_id": user_id},
    {"$set": {"status": "active"}}
)
```

#### DELETE → delete_one()
```python
# SQLite
cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))

# MongoDB
db.users.delete_one({"_id": user_id})
```

#### COUNT → count_documents()
```python
# SQLite
cursor.execute("SELECT COUNT(*) FROM users WHERE status = ?", ("active",))
count = cursor.fetchone()[0]

# MongoDB
count = db.users.count_documents({"status": "active"})
```

#### GROUP BY → aggregation()
```python
# SQLite
cursor.execute("SELECT category, COUNT(*) FROM lost_items GROUP BY category")

# MongoDB
db.lost_items.aggregate([
    {"$group": {"_id": "$category", "count": {"$sum": 1}}}
])
```

### 6. Update `app.py` to Use MongoDB

Replace:
```python
from backend.sqlite_db import SQLiteConnection

db = SQLiteConnection()
```

With:
```python
from backend.mongo_db import MongoDBConnection

db = MongoDBConnection()
```

Then replace all SQLite queries with MongoDB equivalents.

### 7. Common MongoDB Helper Functions

```python
from backend.mongodb_helper import MongoDB

mongo = MongoDB()
mongo.connect()

# Get all documents
users = mongo.get_all_documents("users")

# Get one document
user = mongo.get_one_document("users", {"email": "test@example.com"})

# Insert document
user_id = mongo.insert_document("users", {
    "email": "test@example.com",
    "name": "John Doe"
})

# Update document
mongo.update_document("users", 
    {"_id": user_id},
    {"status": "active"}
)

# Delete document
mongo.delete_document("users", {"_id": user_id})

# Count documents
count = mongo.count_documents("users")

# Custom query
lost_items = mongo.get_all_documents(
    "lost_items",
    query={"status": "open", "category": "electronics"},
    sort=[("reported_at", -1)],
    limit=10
)
```

### 8. Reference: Database Structure

MongoDB will have these collections (migrated from SQLite):

- **users** - User accounts with email, password_hash, role, status, etc.
- **lost_items** - Lost item reports with images, descriptions, etc.
- **found_items** - Found item reports
- **claim_requests** - Claims for lost/found items
- **activity_logs** - System activity audit trail
- **otp_tokens** - One-time password tokens
- **app_config** - Application configuration key-value pairs
- **email_verification_tokens** - Email verification tokens

### 9. Verify Migration Success

```bash
# Start Python shell
python

# Test MongoDB connection
from backend.mongo_db import MongoDBConnection
db = MongoDBConnection()
print("Connected:", db._db is not None)

# Check document count
print("Users:", db._db.users.count_documents({}))
print("Lost Items:", db._db.lost_items.count_documents({}))
```

### 10. Start the App with MongoDB

```bash
python app.py
```

The app will now use MongoDB instead of SQLite!

## Troubleshooting

### Connection Error: "No auth mechanism configured"
**Solution:** Enable authentication in MongoDB or remove password from URI

### Duplicate Key Error During Migration
**Solution:** The migration script handles this gracefully - duplicates are logged but won't block migration

### MongoDB Not Running
**Solution:** Start MongoDB service:
```bash
# Windows
net start MongoDB

# macOS
brew services start mongodb-community

# Linux
sudo systemctl start mongod
```

### "No module named pymongo"
**Solution:** Install PyMongo:
```bash
pip install pymongo
```

## Benefits of MongoDB

✅ Native `_id` field (no more column errors!)
✅ Schema flexibility
✅ Easier to scale horizontally
✅ Better for nested data structures
✅ Atomic operations built-in
✅ Full-text search support
