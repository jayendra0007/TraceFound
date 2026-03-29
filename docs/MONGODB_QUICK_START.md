# MongoDB Migration - Quick Start Checklist

## ✅ Step 1: MongoDB Atlas Account (5 min)

```
[ ] Go to https://www.mongodb.com/cloud/atlas
[ ] Click "Sign Up" (or Sign In)
[ ] Create Project named "TraceFound"
[ ] Create M0 (Free) Cluster
[ ] Select AWS region closest to you
[ ] Wait for cluster to be created (~5 mins)
```

## ✅ Step 2: Create Database User (2 min)

In MongoDB Atlas:
```
[ ] Click "Database Access" (left menu)
[ ] Click "+ Add New Database User"
[ ] Username: tracefounduser
[ ] Password: Create strong password (save it!)
[ ] Permission: "Read and write to any database"
[ ] Click "Add User"
```

## ✅ Step 3: IP Whitelist (1 min)

Still in MongoDB Atlas:
```
[ ] Click "Network Access" (left menu)
[ ] Click "+ Add IP Address"
[ ] Click "Allow Access from Anywhere" (development only)
[ ] Confirm
```

## ✅ Step 4: Get Connection String (2 min)

In MongoDB Atlas:
```
[ ] Go to "Database" → "Clusters"
[ ] Click "Connect" button
[ ] Choose "Drivers" → Python → 3.11 or later
[ ] Copy the connection string that looks like:
    mongodb+srv://USER:PASSWORD@cluster0.xxx.mongodb.net/?retryWrites=true&w=majority
```

## ✅ Step 5: Update .env File (1 min)

In your TraceFound Project:
```
[ ] Open .env file
[ ] Find line: MONGODB_URI=...
[ ] Replace with your connection string
[ ] Example:
    MONGODB_URI=mongodb+srv://tracefounduser:mypassword@cluster0.abc123.mongodb.net/tracefound?retryWrites=true&w=majority
[ ] Save file
```

⚠️ **IMPORTANT:** Never commit `.env` to GitHub!

## ✅ Step 6: Run Migration Script (5 min)

```bash
# Open PowerShell in TraceFound Project folder
# Activate virtual environment
.\.venv\Scripts\activate

# Run migration
python migrate_to_mongodb.py
```

Expected output:
```
✅ Connected to MongoDB Atlas!
📊 Creating indexes...
✅ Indexes created!
👥 Migrating users...
✅ Migrated 5 users
📋 Migrating lost items...
✅ Migrated 12 lost items
... (all collections)
✅ MIGRATION COMPLETE!
```

If you get an error:
- ❌ "Connection timeout" → Check IP whitelist in Atlas
- ❌ "Authentication failed" → Check username/password
- ❌ "Database not found" → Check connection string

## ✅ Step 7: Verify in MongoDB Compass (3 min)

```bash
# Download MongoDB Compass from:
# https://www.mongodb.com/products/tools/compass

# Open Compass
[ ] Click "New Connection"
[ ] Paste your MongoDB URI
[ ] Click "Connect"
[ ] Look for database "tracefound"
[ ] Check collections exist:
    - users
    - lost_items
    - found_items
    - claim_requests
    - activity_logs
    - otp_tokens
```

## ✅ Step 8: Test Your App (5 min)

```bash
# In PowerShell
.\.venv\Scripts\activate
python app.py

# Open browser: http://localhost:5000

# Test:
[ ] Landing page loads
[ ] Login page loads
[ ] Can login with existing account
[ ] Can create new item
[ ] Can submit claim
[ ] Check data in MongoDB Compass
```

## ✅ Step 9: Enable MongoDB Mode (Optional)

To use MongoDB instead of SQLite:

```
[ ] Open .env file
[ ] Find line: USE_MONGODB=false
[ ] Change to: USE_MONGODB=true
[ ] Save and restart the app
```

For now, keep `USE_MONGODB=false` while SQLite still works.

## 🎯 You're Done!

Your database is now in MongoDB Atlas! 🎉

### What You Have:
- ✅ Data migrated to MongoDB
- ✅ Verified in MongoDB Compass
- ✅ App still works with SQLite
- ✅ Can test MongoDB anytime by setting `USE_MONGODB=true`

### Next: (Optional)
- Update app code to use MongoDB
- Remove SQLite
- Deploy to production

### Troubleshooting

**Problem: Script says "Connection failed"**
```
Solution:
1. Check MongoDB Atlas is running
2. Check IP whitelist includes your IP
3. Verify connection string is correct
4. Check username/password
```

**Problem: "Authentication failed"**
```
Solution:
1. Check username and password in connection string
2. Make sure user was created in MongoDB Atlas
3. Reset password and try again
```

**Problem: Data doesn't appear in Compass**
```
Solution:
1. Close and reopen Compass
2. Click "Refresh" on left panel
3. Make sure you're connected to right cluster
4. Check database name is "tracefound"
```

## 📞 Quick Commands

```powershell
# Activate environment
.\.venv\Scripts\activate

# Run migration
python migrate_to_mongodb.py

# Run app (SQLite)
python app.py

# Test MongoDB connection
python -c "from pymongo import MongoClient; client = MongoClient('YOUR_URI'); print('OK')"
```

## 📝 Key Info to Keep

```
MongoDB Atlas: https://cloud.mongodb.com
Database Name: tracefound
Username: tracefounduser
Password: [your password]
Cluster: [your cluster name]
```

Save these somewhere safe!

---

**Total Time: ~20 minutes** ⏱️

**Status:** Ready to begin! 🚀
