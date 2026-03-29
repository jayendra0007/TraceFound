# 📊 DATABASE ARCHITECTURE & SETUP

## Current Database System: SQLite

**Status:** ✅ **PRODUCTION READY**

**Database Details:**
- **Type:** Relational Database (SQLite)
- **File Location:** `instance/tracefound.db`
- **Connection Type:** Persistent connection with connection pooling
- **Thread Safety:** Enabled (check_same_thread=False)
- **Row Factory:** SQLite Row objects for dict-like access

---

## Database Tables Structure

```
tracefound.db/
├── users
│   ├── id (PRIMARY KEY)
│   ├── email
│   ├── password_hash
│   ├── username
│   ├── role (user/admin)
│   ├── created_at
│   ├── status
│   └── preferences
│
├── lost_items
│   ├── id (PRIMARY KEY)
│   ├── user_id (FOREIGN KEY)
│   ├── title
│   ├── description
│   ├── category
│   ├── location
│   ├── date_lost
│   ├── image_path
│   ├── created_at
│   ├── status
│   └── ai_detection_result
│
├── found_items
│   ├── id (PRIMARY KEY)
│   ├── user_id (FOREIGN KEY)
│   ├── title
│   ├── description
│   ├── category
│   ├── location_found
│   ├── date_found
│   ├── image_path
│   ├── created_at
│   ├── status
│   └── ai_detection_result
│
├── claim_requests
│   ├── id (PRIMARY KEY)
│   ├── found_item_id (FOREIGN KEY)
│   ├── user_id (FOREIGN KEY)
│   ├── claim_code
│   ├── proof_description
│   ├── proof_images
│   ├── status (pending/approved/rejected)
│   ├── created_at
│   └── resolved_at
│
├── otp_records
│   ├── id (PRIMARY KEY)
│   ├── email
│   ├── otp_code
│   ├── expires_at
│   └── created_at
│
└── activity_logs
    ├── id (PRIMARY KEY)
    ├── user_id (FOREIGN KEY)
    ├── action
    ├── details
    ├── timestamp
    └── ip_address
```

---

## Key Features

- ✅ Automatic schema creation on first run
- ✅ Schema migration support (adds missing columns to existing tables)
- ✅ Connection pooling for optimal performance
- ✅ Error handling with detailed logging
- ✅ Backup support (database backup in `instance/tracefound.db.backup`)

---

## Database Methods Available

### User Operations
```python
get_user_by_email(email)                    # Get user by email address
get_user_by_id(user_id)                     # Get user by ID
create_user(email, password, username, role)  # Create new user account
update_user(user_id, **kwargs)              # Update user information
get_all_users()                             # Retrieve all users
```

### Lost Item Operations
```python
create_lost_item(user_id, title, description, category, location, date_lost, image_path)
get_lost_item(item_id)                      # Get specific lost item
get_lost_items(filters)                     # Get filtered lost items list
update_lost_item(item_id, **kwargs)         # Update lost item details
```

### Found Item Operations
```python
create_found_item(user_id, title, description, category, location_found, date_found, image_path)
get_found_item(item_id)                     # Get specific found item
get_found_items(filters)                    # Get filtered found items list
update_found_item(item_id, **kwargs)        # Update found item details
```

### Claim Operations
```python
create_claim(found_item_id, user_id, claim_code, proof_description, proof_images)
get_claim_by_code(claim_code)               # Get claim by claim code
get_claim(claim_id)                         # Get specific claim
update_claim(claim_id, **kwargs)            # Update claim status
```

### Activity Tracking
```python
log_activity(user_id, action, details, ip_address)  # Log user activities
```

### Authentication
```python
create_otp(email, otp_code, expires_at)     # Create OTP record
get_otp(email)                              # Get OTP for email
```

---

## Performance Optimization

- 🔄 Rotating log files (10 files max, 10MB each)
- ⚡ 5-minute TTL simple caching system
- 📊 Indexed queries for frequent lookups
- ✔️ Automated schema validation on startup

---

## Backup & Recovery

- 💾 Automatic backup file created: `instance/tracefound.db.backup`
- 🔄 Can restore from backup if needed
- 📝 Full activity logs maintained for audit trail

---

## Security Features

- 🔒 Parameterized queries (prevents SQL injection)
- 🔐 Password hashing with bcrypt/PBKDF2
- ✅ Connection validation on startup
- 🚫 Error logging without exposing sensitive data
- 🛡️ Rate limiting on authentication endpoints (5 attempts/minute)
- 📸 AI image detection on all uploads
- 🔏 CSRF token protection on all forms
- 🧹 HTML escaping for XSS prevention

---

## Database Initialization Code

```python
from backend.sqlite_wrapper import SQLiteWrapper

# Initialize database
db = SQLiteWrapper()

# Example: Get user by email
user = db.get_user_by_email("user@gmail.com")

# Example: Create lost item
lost_item = db.create_lost_item(
    user_id=user['id'],
    title="Lost Wallet",
    description="Brown leather wallet with ID",
    category="Accessories",
    location="Downtown Mall",
    date_lost="2026-03-28",
    image_path="/uploads/wallet.jpg"
)

# Example: Log activity
db.log_activity(
    user_id=user['id'],
    action="report_lost",
    details=f"Reported lost item: {lost_item['id']}",
    ip_address="192.168.1.1"
)
```

---

## Database File Information

| Attribute | Value |
|-----------|-------|
| File Type | SQLite 3 |
| Location | `instance/tracefound.db` |
| Size | ~2-5MB (typical) |
| Backup Location | `instance/tracefound.db.backup` |
| Connection Pool | Persistent (single connection) |
| Charset | UTF-8 |

---

## Common Issues & Solutions

### Issue: Database locked
**Solution:** Restart application - persistent connection releases lock

### Issue: Schema mismatch
**Solution:** Schema auto-migrates on startup, checks for missing columns

### Issue: Backup needed
**Solution:** Copy `instance/tracefound.db.backup` to restore previous state

### Issue: Performance degradation
**Solution:** Clear logs (>10 files), check cache, restart application

---

## Related Files

- Main Database Wrapper: `backend/sqlite_wrapper.py`
- App Integration: `backend/app.py` (line 155: `_get_db()` function)
- Backup File: `instance/tracefound.db.backup`
- Logs: `logs/tracefound.log` and `logs/security.log`
