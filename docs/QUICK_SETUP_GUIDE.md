# ⚡ TraceFound - Quick Setup Guide (10 Minutes)

**Get TraceFound running in 10 minutes with minimal setup**

---

## 🚀 Super Quick Start

### 1. Copy & Paste These Commands (2 minutes)

```bash
# Activate virtual environment
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
copy .env.example .env
```

### 2. Configure .env (3 minutes)

Edit `.env` file and set these:

```env
# For TESTING ONLY (use SQLite, not MongoDB)
# Leave MONGODB_URI as default or comment it out

# Email (optional for basic testing)
TRACEFOUND_EMAIL=your-email@gmail.com
TRACEFOUND_EMAIL_PASSWORD=app-password

# Generate SECRET (run in Python)
TRACEFOUND_SECRET=your-secret-key-here
```

### 3. Initialize Database (2 minutes)

```bash
python verify_setup.py
python init_db.py
```

### 4. Run Application (3 minutes)

```bash
python app.py
```

Visit: **http://127.0.0.1:5000**

---

## 🔐 Login Credentials

Admin Account (created automatically):
```
Email: admin@tracefound.com
Password: admin123
```

---

## 📝 What Each Script Does

| Script | Purpose | Time |
|--------|---------|------|
| `verify_setup.py` | Check if everything is set up | 1 min |
| `init_db.py` | Initialize database | 1 min |
| `load_sample_data.py` | Add test data | 2 min |
| `test_api_endpoints.py` | Test all endpoints | 3 min |

---

## ✅ Test Your Setup

```bash
# Test API endpoints
python test_api_endpoints.py

# Load sample data
python load_sample_data.py

# Check everything
python verify_setup.py
```

---

## 🎯 First Steps in App

1. **Login:** admin@tracefound.com / admin123
2. **Report Item:** Navigate to "Report Lost Item"
3. **Upload Image:** Real camera photos only (AI detection enabled)
4. **View Dashboard:** Check reported items
5. **Browse:** Search for lost/found items

---

## 🐛 Quick Troubleshooting

### Port Already in Use
```bash
# Change port in app.py
flask run --port 5001
```

### Database Errors
```bash
# Reset database
python init_db.py --reset
```

### Import Errors
```bash
# Reinstall packages
pip install -r requirements.txt --force-reinstall
```

### Can't Upload Files
```bash
# Create uploads folder
mkdir static/uploads
# Fix permissions
icacls static/uploads /grant Everyone:F
```

---

## 📊 File Upload Testing

**System accepts:**
- ✅ JPG, PNG, GIF, WebP with real camera EXIF
- ✅ Real phone photos (iPhone, Samsung, etc)
- ❌ AI-generated images (Midjourney, DALL-E, etc)
- ❌ Downloaded web images (no EXIF)
- ❌ Files > 5MB

**Test file:** Use any real camera photo from your phone

---

## 🔄 Common Tasks

### Reset Everything
```bash
# Delete database
rm instance/tracefound.db

# Reinitialize
python init_db.py

# Reload sample data
python load_sample_data.py
```

### Run Tests
```bash
python test_api_endpoints.py
```

### Check Logs
```bash
# View application logs
Get-Content logs/tracefound.log -Tail 20

# View security logs
Get-Content logs/security.log -Tail 20
```

### Create New Admin
```bash
python -c "
from backend.app import create_app
from werkzeug.security import generate_password_hash
app = create_app()
with app.app_context():
    from backend.mongo_db import get_db
    db = get_db()
    db.create_user({
        'name': 'New Admin',
        'email': 'newadmin@test.com',
        'password_hash': generate_password_hash('Password123!'),
        'role': 'admin',
        'status': 'active',
        'is_blocked': False,
        'created_at': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
    })
    print('✓ Admin created')
"
```

---

## 📱 Test Features

### 1. User Registration
- Visit: http://127.0.0.1:5000/register
- Create account with strong password
- Email verification (if configured)

### 2. Report Lost Item
- Login to dashboard
- Click "Report Lost Item"
- Upload photo from camera
- Wait for AI verification
- See claim code

### 3. Report Found Item
- Click "Report Found Item"
- Upload photo
- Item appears in "Found Items"

### 4. Admin Dashboard
- Visit: http://127.0.0.1:5000/admin
- View all items, claims, users
- Approve/reject claims

### 5. Search & Browse
- Visit: http://127.0.0.1:5000/browse
- Filter by category
- Search by name
- View item details

---

## 🔐 Security Features Enabled

- ✅ Password hashing (PBKDF2)
- ✅ CSRF protection
- ✅ Input sanitization (XSS prevention)
- ✅ AI image detection
- ✅ File size/type validation
- ✅ Rate limiting
- ✅ Session management
- ✅ SQL injection prevention

---

## 📊 Database

### Default: SQLite (No setup needed)
- File: `instance/tracefound.db`
- Ready immediately after `init_db.py`

### Optional: MongoDB
- See [DATABASE_SETUP.md](DATABASE_SETUP.md)
- Takes ~20 minutes extra
- Better for scalability

---

## 🚨 Common Issues

| Issue | Fix |
|-------|-----|
| Port 5000 in use | `flask run --port 5001` |
| 404 on /static | Run `python verify_setup.py` |
| Can't upload files | Check `static/uploads` folder |
| Database locked | Delete `instance/tracefound.db` |
| Forgot admin password | Direct database edit |

---

## 📞 Need Help?

1. Check [COMPLETE_TECHNICAL_GUIDE.md](COMPLETE_TECHNICAL_GUIDE.md) for details
2. Run `python verify_setup.py` for diagnostics
3. Check logs: `logs/tracefound.log`
4. Review: [DATABASE_SETUP.md](DATABASE_SETUP.md) for MongoDB

---

**Total Setup Time:** ~10 minutes ⏱️

---

**Created:** March 18, 2026 | **Status:** ✅ Production Ready
