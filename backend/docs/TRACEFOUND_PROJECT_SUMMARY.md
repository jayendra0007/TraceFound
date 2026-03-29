# TraceFound - Lost & Found Management System

## Starting Slide (Title Page)

**Presented By:** Chauhan Jayendra K. Mevada Shrushti B
**Guide:** Patel Chinkal K.
**Semester:** 6 - Information Technology

## Project Overview

TraceFound is a comprehensive web-based Lost & Found management system designed to help users report lost items, browse found items, and claim items with a secure verification process.

**Project Type:** Web Application
**Tech Stack:** Python Flask (Backend), HTML/CSS/JavaScript (Frontend)
**Database:** SQLite/Database (TBD by implementation)

---

## Key Features

### 1. User Management
- User Registration with email verification
- User Login/Logout functionality
- User Dashboard with personal statistics
- Role-based access control (Regular Users & Admins)
- Secure authentication system

### 2. Lost Item Reporting
- Users can report lost items with details
- Item description, location, date lost, category
- Image upload capability
- Item status tracking (Active, Claimed, Resolved)
- Edit and delete own lost items

### 3. Found Item Reporting
- Users can report found items
- Detailed item information
- Photo documentation
- Item categorization
- Location and date found tracking

### 4. Item Browsing
- Browse all found items
- Browse all lost items
- Search and filter functionality
- Category-based filtering
- Location-based search

### 5. Claim Management
- Users can claim items they found/lost
- Claim request system with verification
- Admin review of claims
- Verification code validation
- Claim status tracking (Pending, Verified, Rejected, Completed)

### 6. Admin Dashboard
- Manage all users
- Manage all items (lost and found)
- Review and verify claims
- Monitor system statistics
- User activity logs
- Item status management

---

## System Architecture

### Frontend (Presentation Layer)
- **HTML:** Page structure and templates
- **CSS:** Styling with Tailwind CSS
- **JavaScript:** Interactive features and validation
- **Responsive Design:** Works on desktop and mobile

### Backend (Business Logic)
- **Flask:** Web framework
- **Python:** Server-side logic
- **Jinja2:** Template rendering
- **Flask Routes:** URL routing and request handling

### Database Layer
- **SQLite:** Data persistence
- **Tables:** Users, Lost Items, Found Items, Claims, Categories

---

## Technology Stack

### Backend
- **Framework:** Flask 3.0.3
- **Server:** Werkzeug 3.x
- **Templating:** Jinja2 3.x
- **Environment:** python-dotenv

### Frontend
- **Framework:** HTML5 / CSS3
- **Styling:** Tailwind CSS
- **JavaScript:** Vanilla JavaScript (no frameworks)
- **Icons:** Unicode/Emoji icons

### Development Tools
- **Package Manager:** pip
- **Virtual Environment:** Python venv
- **Database:** SQLite

---

## Project Structure

```
TraceFound Project/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── instance/                       # Instance folder (configs, database)
├── static/                         # Static files
│   ├── css/                       # Stylesheets
│   ├── images/                    # Images & icons
│   ├── js/                        # JavaScript files
│   └── uploads/                   # User uploaded files
├── templates/                      # HTML templates
│   ├── admin_base.html            # Admin base template
│   ├── admin_dashboard.html       # Admin dashboard
│   ├── admin_login.html           # Admin login
│   ├── user_dashboard.html        # User dashboard
│   ├── user_login.html            # User login
│   ├── user_register.html         # User registration
│   ├── browse_items.html          # Browse items page
│   ├── found_items.html           # Found items listing
│   ├── lost_items.html            # Lost items listing
│   ├── report_found_item.html     # Report found item form
│   ├── report_lost_item.html      # Report lost item form
│   ├── claim_item.html            # Claim item form
│   ├── claim_requests.html        # Claim requests page
│   ├── user_management.html       # User management page
│   └── partials/                  # Reusable components
│       ├── user_header.html       # User navigation header
│       ├── admin_header.html      # Admin navigation header
│       └── admin_sidebar.html     # Admin sidebar navigation
└── ui/                            # UI Design Files (reference)
    └── [Various wireframes & mockups]
```

---

## User Roles & Workflows

### 1. Regular User Workflow
- **Registration** → Account Creation → Email Verification
- **Login** → Access Personal Dashboard
- **Dashboard Features:**
  - View profile information
  - View reported items (lost & found)
  - View claimed items
  - View claim history
  - Edit profile settings
  
- **Report Lost Item:**
  - Fill item details
  - Upload photos
  - Select category & location
  - Submit report
  
- **Report Found Item:**
  - Document found item
  - Upload photos
  - Provide location details
  - Submit report
  
- **Browse & Claim:**
  - Browse found/lost items
  - View item details
  - Submit claim request
  - Receive claim verification code
  - Claim completion

### 2. Admin Workflow
- **Login** → Access Admin Dashboard
- **Dashboard Features:**
  - View system statistics
  - Manage all users (view, search, filter)
  - Manage items (view, approve, reject, delete)
  - Review claims (pending, verify, approve, reject)
  - Monitor user activities
  
- **Admin Actions:**
  - Send verification codes to users
  - Approve/reject claims
  - Deactivate suspicious accounts
  - Remove inappropriate items
  - Generate reports

---

## Database Schema

### Users Table
- user_id (Primary Key)
- username (Unique)
- email (Unique)
- password (Hashed)
- full_name
- phone
- address
- profile_picture
- role (USER / ADMIN)
- is_verified
- created_at
- updated_at

### Lost Items Table
- item_id (Primary Key)
- user_id (Foreign Key)
- item_name
- description
- category
- location_lost
- date_lost
- status (ACTIVE / CLAIMED / RESOLVED)
- image_url
- created_at
- updated_at

### Found Items Table
- item_id (Primary Key)
- user_id (Foreign Key)
- item_name
- description
- category
- location_found
- date_found
- status (AVAILABLE / CLAIMED / HANDED_OVER)
- image_url
- created_at
- updated_at

### Claims Table
- claim_id (Primary Key)
- claimant_id (Foreign Key - User)
- item_id (Foreign Key - Item)
- item_type (LOST / FOUND)
- claim_date
- verification_code
- status (PENDING / VERIFIED / APPROVED / REJECTED)
- admin_notes
- created_at
- updated_at

### Categories Table
- category_id (Primary Key)
- category_name
- icon
- description

---

## Key Features Implementation Details

### 1. Authentication & Security
- Password hashing (bcrypt/werkzeug)
- Session management
- CSRF protection
- SQL injection prevention
- Email verification on registration

### 2. Item Management
- CRUD operations for items
- Image upload & storage
- Category organization
- Status tracking workflow
- Search & filter capabilities

### 3. Claim Verification
- Unique verification codes
- Email notifications
- Admin dashboard review
- Claim status updates
- Dispute resolution mechanism

### 4. Responsive Design
- Mobile-friendly interface
- Dark mode support
- Accessibility features
- Cross-browser compatibility
- Touch-friendly buttons

---

## Installation & Setup

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- Modern web browser
- Virtual environment tool

### Installation Steps

1. **Create Virtual Environment**
   ```
   python -m venv .venv
   ```

2. **Activate Virtual Environment**
   - Windows: `.venv\Scripts\activate`
   - Mac/Linux: `source .venv/bin/activate`

3. **Install Dependencies**
   ```
   pip install -r requirements.txt
   ```

4. **Configure Environment**
   - Create `.env` file
   - Set required variables (DATABASE_URL, SECRET_KEY, etc.)

5. **Initialize Database**
   - Run database initialization script
   - Create tables and seed initial data

6. **Run Application**
   ```
   python app.py
   ```

7. **Access Application**
   - Open browser to `http://localhost:5000`

---

## API Endpoints Overview

### Authentication Routes
- `POST /register` - User registration
- `POST /login` - User login
- `GET /logout` - User logout
- `POST /admin/login` - Admin login

### User Routes
- `GET /user/dashboard` - User dashboard
- `GET /user/profile` - User profile
- `POST /user/profile/update` - Update profile
- `GET /user/my-items` - User's items
- `GET /user/claims` - User's claims

### Item Routes
- `GET /items/found` - List found items
- `GET /items/lost` - List lost items
- `GET /items/search` - Search items
- `POST /items/report/found` - Report found item
- `POST /items/report/lost` - Report lost item
- `GET /items/<id>` - Item details
- `DELETE /items/<id>` - Delete item

### Claim Routes
- `POST /claims/create` - Create claim
- `GET /claims` - List claims
- `GET /claims/<id>` - Claim details
- `POST /claims/<id>/verify` - Verify claim

### Admin Routes
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/users` - Manage users
- `GET /admin/items` - Manage items
- `GET /admin/claims` - Manage claims
- `POST /admin/claims/<id>/approve` - Approve claim
- `POST /admin/claims/<id>/reject` - Reject claim

---

## Security Features

1. **Authentication:** Secure login with hashed passwords
2. **Authorization:** Role-based access control (User/Admin)
3. **Data Protection:** HTTPS ready, secure session management
4. **Input Validation:** Client-side and server-side validation
5. **File Upload Security:** File type validation, size limits
6. **CSRF Protection:** Anti-CSRF tokens in forms
7. **SQL Injection Prevention:** Parameterized queries
8. **XSS Protection:** HTML escaping in templates

---

## Testing Checklist

- [ ] User registration and login
- [ ] Item reporting (lost and found)
- [ ] Item browsing and searching
- [ ] Claim submission and verification
- [ ] Admin dashboard functionality
- [ ] User management operations
- [ ] Image upload functionality
- [ ] Responsive design on mobile
- [ ] Dark mode switching
- [ ] Form validation
- [ ] Email notifications
- [ ] Database operations

---

## Deployment Information

### Development Environment
- Local machine with Flask development server
- SQLite database for testing
- Hot reload enabled for development

### Production Deployment
- Use production WSGI server (Gunicorn/uWSGI)
- PostgreSQL or MySQL for production database
- Environment variables for sensitive data
- HTTPS/SSL certificate
- Reverse proxy (Nginx/Apache)
- Database backups
- Error logging and monitoring

### Deployment Platforms
- Heroku, AWS, Azure, Google Cloud, or DigitalOcean
- Docker containerization recommended
- CI/CD pipeline for automated deployment

---

## Project Timeline & Status

- **Phase 1:** Core Features (Authentication, Item Management, Basic Claims)
- **Phase 2:** Admin Dashboard & Verification System
- **Phase 3:** UI/UX Enhancement & Responsive Design
- **Phase 4:** Testing & Bug Fixes
- **Phase 5:** Deployment & Production Ready

---

## Future Enhancements

1. **Notifications System**
   - Email notifications for claims
   - In-app notifications
   - SMS alerts option

2. **Advanced Search**
   - Location-based search with maps
   - AI-powered item matching
   - Similarity detection for items

3. **Payment Integration**
   - Optional rewards/incentives
   - Transaction tracking

4. **Mobile App**
   - Native iOS/Android applications
   - Offline functionality

5. **Analytics & Reports**
   - User behavior analytics
   - Item recovery statistics
   - System performance metrics

6. **Community Features**
   - User ratings and reviews
   - Community messaging
   - Item discussion forums

---

## Support & Documentation

- **User Guide:** Available in-app and online
- **Admin Manual:** Comprehensive admin documentation
- **Technical Documentation:** API documentation and setup guides
- **FAQ:** Common questions and troubleshooting
- **Contact Support:** Email support channel

---

## Conclusion

TraceFound is a complete, secure, and user-friendly solution for managing lost and found items in any community, organization, or campus. With its comprehensive features, intuitive interface, and robust security measures, it provides an effective way to unite lost items with their rightful owners.

