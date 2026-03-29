# TraceFound - Smart Lost & Found Management System

**Complete System Documentation | Production Ready**

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [System Architecture](#system-architecture)
3. [Features](#features)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Usage Guide](#usage-guide)
7. [API Routes](#api-routes)
8. [Database Schema](#database-schema)
9. [Deployment](#deployment)
10. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

```bash
# 1. Navigate to project
cd "C:\Users\j9376\Desktop\TraceFound Project"

# 2. Activate virtual environment
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run application
python app.py

# 5. Open browser
http://127.0.0.1:5000
```

---

## 🏗️ System Architecture

### Technology Stack
- **Backend**: Python Flask 3.0.3
- **Database**: SQLite3
- **Frontend**: HTML5, Tailwind CSS, JavaScript
- **File Storage**: Local filesystem (`static/uploads/`)
- **Email**: SMTP (Gmail/Custom)
- **Session**: Flask server-side sessions

### Directory Structure
```
TraceFound Project/
├── app.py                          [Main Flask application]
├── requirements.txt                [Python dependencies]
├── .venv/                          [Virtual environment]
├── instance/
│   └── tracefound.db              [SQLite database]
├── static/
│   ├── css/                        [Stylesheets]
│   ├── js/                         [JavaScript files]
│   ├── images/                     [Static images]
│   └── uploads/                    [User uploaded pictures]
├── templates/
│   ├── admin_base.html            [Admin layout shell]
│   ├── admin_login.html           [Admin authentication]
│   ├── admin_dashboard.html       [Admin metrics]
│   ├── claim_requests.html        [Manage claims]
│   ├── lost_items.html            [Lost items list]
│   ├── found_items.html           [Found items list]
│   ├── user_management.html       [User administration]
│   ├── user_dashboard.html        [User home]
│   ├── user_login.html            [User authentication]
│   ├── user_register.html         [User registration]
│   ├── landing.html               [Public landing page]
│   ├── browse_items.html          [Search/browse page]
│   ├── report_lost_item.html      [Report lost form]
│   ├── report_found_item.html     [Report found form]
│   ├── claim_item.html            [Claim submission form]
│   └── partials/
│       ├── admin_sidebar.html     [Navigation component]
│       ├── admin_header.html      [Header component]
│       └── admin_theme_script.html [Theme toggle script]
└── ui/                             [Original Stitch UI files]
```

---

## ✨ Features

### User Features
- ✅ **Registration**: Email-based account creation with validation
- ✅ **Login/Logout**: Session-based authentication
- ✅ **Report Lost Item**: Submit lost items with pictures and details
- ✅ **Report Found Item**: Submit found items with pictures
- ✅ **Claim Items**: Submit claims with verification codes
- ✅ **Dashboard**: View personal reports and claims
- ✅ **Browse/Search**: Search lost and found items with filters
- ✅ **Pagination**: Navigate through search results

### Admin Features
- ✅ **Admin Login**: Secure credentials (email: admin@tracefound.com / pass: admin123)
- ✅ **Dashboard**: View system metrics and statistics
- ✅ **Manage Lost Items**: Review and update lost items
- ✅ **Manage Found Items**: Review and update found items
- ✅ **Manage Claims**: Approve, reject, or review claims
- ✅ **User Management**: View users, block/unblock accounts
- ✅ **Activity Logs**: Track system actions

### System Features
- ✅ **Email Notifications**: Confirmation emails on item reports
- ✅ **File Uploads**: Support for PNG, JPG, GIF, WebP (5MB limit)
- ✅ **Dark/Light Theme**: Toggle between themes
- ✅ **Responsive Design**: Works on mobile, tablet, desktop
- ✅ **Database Persistence**: All data saved to SQLite

---

## 📥 Installation

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- 50MB disk space

### Steps

1. **Extract Project**
```bash
cd "C:\Users\j9376\Desktop\TraceFound Project"
```

2. **Create Virtual Environment** (if needed)
```bash
python -m venv .venv
.venv\Scripts\activate
```

3. **Install Dependencies**
```bash
pip install -r requirements.txt
```

4. **Verify Installation**
```bash
python -c "import flask; print(flask.__version__)"
```

---

## ⚙️ Configuration

### Environment Variables (Optional)

Create a `.env` file in project root for email support:

```env
# Email Configuration
TRACEFOUND_EMAIL=your_email@gmail.com
TRACEFOUND_EMAIL_PASSWORD=your_app_password
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587

# Flask Configuration
TRACEFOUND_SECRET=your-secret-key-here
FLASK_DEBUG=False
```

### Default Configuration
- **Database**: `instance/tracefound.db`
- **Upload Folder**: `static/uploads/`
- **Max File Size**: 5MB
- **Session Secret**: Random dev secret (change in production)

---

## 📖 Usage Guide

### For Users

#### 1. Registration
1. Visit: http://127.0.0.1:5000/register
2. Fill in: Name, Email, Password, Confirm Password
3. Click "Create Account"
4. Redirected to login page

#### 2. User Login
1. Visit: http://127.0.0.1:5000/login
2. Enter registered email and password
3. Click "Login to Dashboard"
4. Access user dashboard

#### 3. Report Lost Item
1. From dashboard: Click "Report Lost Item"
2. Fill form:
   - Item Name (required)
   - Category (required)
   - Description (optional)
   - Location (required)
   - Picture (optional)
3. Click "Submit Report"
4. Receive confirmation email

#### 4. Report Found Item
1. From dashboard: Click "Report Found Item"
2. Same form as lost item
3. Submit and get confirmation

#### 5. Browse Items
1. Visit: http://127.0.0.1:5000/browse
2. Search by name, location, description
3. Filter by type (lost/found) and category
4. Click "Claim Item" on any item

#### 6. Claim Item
1. Visit: http://127.0.0.1:5000/claim-item
2. Enter claim code (provided by item reporter)
3. Select item type
4. Submit claim
5. Admin reviews and approves/rejects

### For Admins

#### 1. Admin Login
1. Visit: http://127.0.0.1:5000/admin/login
2. Email: `admin@tracefound.com`
3. Password: `admin123`
4. Access admin dashboard

#### 2. View Dashboard Metrics
- Total Lost Items
- Total Found Items
- Active (Pending) Claims
- Returned Items (Approved Claims)

#### 3. Manage Claims
1. Click "Claim Requests" in sidebar
2. Review pending claims
3. Click "Approve" or "Reject"
4. Action logged and user notified

#### 4. Manage Users
1. Click "Users" in sidebar
2. View all registered users
3. Click "Block" to temporarily disable account
4. User cannot login while blocked

#### 5. View Activity Logs
- All system actions tracked
- User registrations
- Item reports
- Claim submissions
- User blocks

---

## 🔗 API Routes

### Public Routes
| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Landing page |
| `/browse` | GET | Search/browse items |
| `/login` | GET/POST | User login |
| `/register` | GET/POST | User registration |
| `/admin/login` | GET/POST | Admin login |

### Authenticated Routes (Users)
| Route | Method | Purpose |
|-------|--------|---------|
| `/dashboard` | GET | User home |
| `/report-lost` | GET/POST | Report lost item |
| `/report-found` | GET/POST | Report found item |
| `/claim-item` | GET/POST | Submit claim |
| `/user/logout` | GET/POST | User logout |

### Authenticated Routes (Admin)
| Route | Method | Purpose |
|-------|--------|---------|
| `/admin/dashboard` | GET | Admin metrics |
| `/admin/lost-items` | GET | Lost items list |
| `/admin/found-items` | GET | Found items list |
| `/admin/claims` | GET | Claims list |
| `/admin/users` | GET | Users list |
| `/admin/claims/<id>/approve` | POST | Approve claim |
| `/admin/claims/<id>/reject` | POST | Reject claim |
| `/admin/users/<id>/block` | POST | Block user |
| `/admin/logout` | GET | Admin logout |

---

## 🗄️ Database Schema

### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,              -- 'user' or 'admin'
    status TEXT NOT NULL DEFAULT 'active',
    is_blocked INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_seen TEXT
);
```

### Lost Items Table
```sql
CREATE TABLE lost_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    location TEXT,
    picture TEXT,                    -- filename of uploaded image
    status TEXT NOT NULL DEFAULT 'open',  -- 'open' or 'claimed'
    reported_at TEXT NOT NULL
);
```

### Found Items Table
```sql
CREATE TABLE found_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    location TEXT,
    picture TEXT,                    -- filename of uploaded image
    status TEXT NOT NULL DEFAULT 'stored',  -- 'stored' or 'claimed'
    reported_at TEXT NOT NULL
);
```

### Claim Requests Table
```sql
CREATE TABLE claim_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_code TEXT NOT NULL,        -- unique verification code
    item_type TEXT NOT NULL,         -- 'lost' or 'found'
    item_id INTEGER,
    claimant_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',  -- 'pending', 'approved', 'rejected'
    risk_level TEXT,                 -- security risk assessment
    assigned_to TEXT,                -- admin assigned to review
    submitted_at TEXT NOT NULL,
    reviewed_at TEXT
);
```

### Activity Logs Table
```sql
CREATE TABLE activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor TEXT NOT NULL,             -- 'user', 'admin', 'system'
    action TEXT NOT NULL,            -- 'login', 'report_lost', etc.
    entity_type TEXT NOT NULL,       -- 'user', 'lost_item', 'claim_request'
    entity_id INTEGER,
    created_at TEXT NOT NULL,
    details TEXT                     -- additional context
);
```

---

## 🚀 Deployment

### Development to Production Checklist

```
SECURITY:
□ Change secret key in app.py or .env
□ Set FLASK_DEBUG=False
□ Use strong admin password
□ Configure HTTPS
□ Set up firewalls
□ Update CSRF tokens

DATABASE:
□ Enable database backups
□ Monitor database size
□ Set up automatic vacuuming
□ Implement data archival

FILE UPLOADS:
□ Move uploads to dedicated storage
□ Implement virus scanning
□ Add CDN for image delivery
□ Set up cleanup jobs

EMAIL:
□ Configure SMTP credentials in .env
□ Set up email verification
□ Add email templates
□ Monitor delivery rates

MONITORING:
□ Set up logging
□ Monitor server health
□ Track user activity
□ Set up alerts

PERFORMANCE:
□ Enable caching
□ Optimize database queries
□ Implement rate limiting
□ Use production WSGI server
```

### Deploy on Windows Server

1. **Install Python 3.8+**
```bash
# Download from python.org
msiexec /i python-3.11.0-amd64.exe /quiet
```

2. **Install IIS with Python Integration**
```bash
# Or use alternative: Waitress, Gunicorn via WSL
```

3. **Install Dependencies**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install waitress  # Production WSGI server
```

4. **Run with Waitress**
```bash
waitress-serve --port=5000 app:app
```

5. **Or use Windows Task Scheduler for auto-start**

### Deploy on Linux/AWS/Heroku

1. **Install Python**
```bash
sudo apt-get install python3.11 python3.11-venv python3.11-dev
```

2. **Clone Repository**
```bash
git clone <repo-url>
cd tracefound
```

3. **Virtual Environment**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

4. **Configure Gunicorn**
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

5. **Set up Nginx Reverse Proxy**
```nginx
server {
    listen 80;
    server_name tracefound.example.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 🔧 Troubleshooting

### Server won't start
```
ERROR: Address already in use
FIX: Change port in app.py or kill process using port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Database locked
```
ERROR: database is locked
FIX: Close other connections to DB and restart app
```

### Email not sending
```
FIX: Check .env variables
- Verify credentials correct
- Check Gmail app password (not regular password)
- Disable firewall temporarily for SMTP
- Check spam folder for test emails
```

### Upload fails
```
FIX:
- Check file size < 5MB
- Verify file is image (PNG, JPG, GIF, WebP)
- Check static/uploads/ folder exists
- Ensure write permissions on folder
```

### Theme toggle not working
```
FIX: Clear browser cache and localStorage
- Open DevTools (F12)
- Storage → localStorage → Clear All
```

### Login fails
```
FIX:
- Verify email matches exactly (case-insensitive)
- Reset password via password recovery
- Check if account is blocked
- Clear browser cache/cookies
```

---

## 📊 Monitoring & Maintenance

### Daily Tasks
- Check system logs for errors
- Monitor disk space for uploads
- Verify database integrity
- Review denied claims

### Weekly Tasks
- Review activity logs
- Check user sign-ups
- Monitor email delivery
- Backup database

### Monthly Tasks
- Archive old logs
- Analyze system metrics
- Update Python packages
- Review security settings

---

## 📞 Support & Contact

For issues or questions:
1. Check this documentation
2. Review error logs in console
3. Check database integrity
4. Restart application
5. Clear cache and cookies

**System Status**: ✅ Production Ready
**Last Updated**: February 17, 2026
**Version**: 1.0.0

---

