# MongoDB Authentication Setup Guide

## 🔐 Secure Your MongoDB with Authentication

This guide walks you through setting up username/password authentication for MongoDB Compass and your TraceFound application.

---

## Step 1: Enable Authentication in MongoDB

### Windows (MongoDB as Service)

1. **Locate MongoDB configuration file:**
   ```
   C:\Program Files\MongoDB\Server\[version]\mongod.cfg
   ```

2. **Edit the file and add security section:**
   ```yaml
   # mongod.cfg
   
   security:
     authorization: enabled
   ```

3. **Restart MongoDB service:**
   ```powershell
   # Open PowerShell as Administrator
   Restart-Service MongoDB
   
   # Or manually:
   net stop MongoDB
   net start MongoDB
   ```

### macOS/Linux

1. **Find your mongod.conf:**
   ```bash
   sudo nano /etc/mongod.conf
   ```

2. **Add security section:**
   ```yaml
   security:
     authorization: enabled
   ```

3. **Restart MongoDB:**
   ```bash
   sudo systemctl restart mongod
   # Or:
   brew services restart mongodb-community
   ```

---

## Step 2: Create MongoDB Users Automatically

Run the setup script:

```bash
python setup_mongodb_auth.py
```

This will automatically:
- ✅ Create admin user (admin / AdminPass@123456)
- ✅ Create app user (tracefound_user / TraceFoundApp@2026)
- ✅ Verify all users are created

---

## Step 3: Manual User Creation (If Script Fails)

If the script doesn't work, create users manually:

### Open MongoDB Shell

```bash
mongosh
# Or for older versions:
mongo
```

### Create Admin User

```javascript
use admin

db.createUser({
  user: "admin",
  pwd: "AdminPass@123456",
  roles: ["root"]
})
```

### Create App User

```javascript
use tracefound

db.createUser({
  user: "tracefound_user",
  pwd: "TraceFoundApp@2026",
  roles: [
    { role: "readWrite", db: "tracefound" },
    { role: "dbAdmin", db: "tracefound" }
  ]
})
```

### Verify Users

```javascript
use admin
db.getUsers()

use tracefound
db.getUsers()
```

---

## Step 4: Connect with MongoDB Compass

### In MongoDB Compass

1. **Click "New Connection"**
2. **Fill in connection details:**
   - **Host:** `localhost`
   - **Port:** `27017`
   - **Username:** `tracefound_user`
   - **Password:** `TraceFoundApp@2026`
   - **Auth Database:** `tracefound`

3. **Or use connection string:**
   ```
   mongodb://tracefound_user:TraceFoundApp@2026@localhost:27017/tracefound?authSource=tracefound
   ```

4. **Click "Connect"**

---

## Step 5: Verify in TraceFound App

Your `.env` file is already updated with:
```env
MONGODB_URI=mongodb://tracefound_user:TraceFoundApp@2026@localhost:27017/tracefound?authSource=tracefound
```

Test connection:

```bash
python -c "
from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv('MONGODB_URI')
client = MongoClient(uri)
print('✅ Connected to MongoDB')
print(f'Databases: {client.list_database_names()}')
"
```

---

## 🔑 Connection Strings Reference

### Admin Connection
```
mongodb://admin:AdminPass@123456@localhost:27017/?authSource=admin
```

### App Connection  
```
mongodb://tracefound_user:TraceFoundApp@2026@localhost:27017/tracefound?authSource=tracefound
```

### Components Explained
- `tracefound_user` - Username
- `TraceFoundApp@2026` - Password
- `localhost:27017` - Host and port
- `tracefound` - Database name (after `/`)
- `?authSource=tracefound` - Auth database

---

## ⚠️ Security Best Practices

1. **Change Default Passwords:**
   ```javascript
   use admin
   db.changeUserPassword("admin", "your-new-strong-password")
   
   use tracefound
   db.changeUserPassword("tracefound_user", "your-new-app-password")
   ```

2. **Update .env with new passwords:**
   ```env
   MONGODB_URI=mongodb://tracefound_user:YOUR-NEW-PASSWORD@localhost:27017/tracefound?authSource=tracefound
   ```

3. **Never commit .env to Git:**
   ```bash
   # Already in .gitignore, but verify:
   echo ".env" >> .gitignore
   ```

4. **Use Strong Passwords:**
   - Minimum 12 characters
   - Mix of uppercase, lowercase, numbers, special chars
   - Example: `T@ceFound.Auth.2026!Secure`

5. **Limit User Roles:**
   - Don't give all users `root` role
   - Use `readWrite` for app users
   - Use `dbAdmin` only if needed

6. **Backup Authentication:**
   ```bash
   # Export user list regularly
   mongosh admin --eval "db.getUsers()" > users_backup.json
   ```

---

## 🚨 Troubleshooting

### Error: "Authentication failed"

**Issue:** Wrong username/password
```
Solution: Verify credentials in .env and MongoDB
```

### Error: "Authentication required"

**Issue:** Authentication enabled but no user set
```
Solution: Ensure MongoDB auth is enabled in mongod.cfg
```

### Error: "ECONNREFUSED"

**Issue:** MongoDB not running
```bash
# Windows
net start MongoDB

# macOS
brew services start mongodb-community

# Linux
sudo systemctl start mongod
```

### Error: "User is not allowed to access database"

**Issue:** User doesn't have proper roles for the database
```javascript
use tracefound
db.grantRolesToUser("tracefound_user", [
  { role: "readWrite", db: "tracefound" },
  { role: "dbAdmin", db: "tracefound" }
])
```

---

## 📝 Checklist

- [ ] MongoDB service enabled with `authorization: enabled`
- [ ] Admin user created (admin / AdminPass@123456)
- [ ] App user created (tracefound_user / TraceFoundApp@2026)
- [ ] .env updated with authenticated connection string
- [ ] Passwords changed from defaults
- [ ] .env added to .gitignore
- [ ] MongoDB Compass connected successfully
- [ ] TraceFound app can connect to MongoDB
- [ ] Users verified in MongoDB shell

---

## 🎯 Next Steps

1. **Restart MongoDB** with authentication enabled
2. **Run:** `python setup_mongodb_auth.py`
3. **Connect** MongoDB Compass
4. **Update** passwords in .env
5. **Test** TraceFound app connection
6. **Commit** changes (except .env)

Your MongoDB is now secured! 🔒

