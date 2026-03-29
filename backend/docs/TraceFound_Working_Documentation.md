
# TraceFound – Intelligent Lost & Found Management System

## Project Overview
TraceFound is an Intelligent Lost & Found Management System developed using Python (Flask) and MySQL.
It helps users report lost and found items, intelligently match them, and securely claim items using proof-based verification.

---

## Tech Stack
- Frontend: HTML, CSS, JavaScript
- Backend: Python (Flask)|
- Database: MySQL
- Authentication: Sessions / JWT
- Security: Password hashing, input validation

---

## Pages & Working (A to Z)

### 1. Registration Page
Purpose: Create new user account  
UI: Name, Email, Password  
Working:
- Validate input
- Hash password
- Store user in database
- Default trust score = 50

---

### 2. Login Page
Purpose: Secure login  
Working:
- Email verification
- Password hash check
- Create session

---

### 3. User Dashboard
Shows:
- Report Lost Item
- Report Found Item
- My Reports
- Matches
- Trust Score

---

### 4. Report Lost Item Page
UI Fields:
- Item Name
- Category
- Description
- Location
- Date
- Image

Working:
- Save item as LOST
- Status = REPORTED

---

### 5. Report Found Item Page
UI Fields:
- Category
- Location
- Date
- Description
- Anonymous Mode

Working:
- Save item as FOUND
- Anonymous flag stored

---

## Intelligent SQL Matching
Matching based on:
- Category
- Location
- Date range
- Keyword matching using SQL LIKE

Result:
- Items marked as MATCHED

---

## Proof-Based Claim System
User must:
- Answer item-specific questions
- Submit claim request

Status:
- UNDER_VERIFICATION
- Admin approval required

---

## Trust Score System
- Successful claim: +10
- Fake claim: -20
- Rejected claim: -10

Used to prioritize genuine users.

---

## Item Lifecycle Workflow
REPORTED → MATCHED → UNDER_VERIFICATION → CLAIMED

---

## Anonymous Finder Mode
- Finder identity hidden
- Admin acts as mediator

---

## Admin Module
Functions:
- View items
- Verify claims
- Approve / Reject
- Manage users
- Monitor trust scores

---

## Database Design (MySQL)

### users
- id
- name
- email
- password
- trust_score
- role

### items
- id
- user_id
- type
- category
- description
- location
- date
- status
- anonymous

### claims
- id
- item_id
- user_id
- proof_answers
- status

---

## Security
- Password hashing
- Input validation
- Role-based access
- Secure claims

---

## UI Guidelines
- Simple & clean
- Step-by-step forms
- Status badges
- Mobile responsive

---

## Conclusion
TraceFound is a secure, intelligent, and real-world Lost & Found Management System focusing on trust, verification, and structured workflows.
