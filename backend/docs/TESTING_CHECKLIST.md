# TraceFound - Complete Testing Checklist

**Comprehensive Test Suite | All Features**

---

## 🧪 Testing Overview

This document provides a complete testing checklist to verify all TraceFound features are working correctly.

**Estimated Time**: 30-45 minutes for full test suite
**Browser**: Chrome/Firefox/Edge (Desktop + Mobile)

---

## ✅ Pre-Test Checklist

- [ ] Application running: `python app.py`
- [ ] Server accessible: http://127.0.0.1:5000
- [ ] No console errors (F12)
- [ ] Database exists: `instance/tracefound.db`
- [ ] Uploads folder exists: `static/uploads/`
- [ ] Network connection stable
- [ ] JavaScript enabled in browser

---

## 🎯 TEST SUITE 1: Public Pages

### Test 1.1: Landing Page
- [ ] Visit http://127.0.0.1:5000
- [ ] See "TraceFound" heading
- [ ] "Browse Items" button visible
- [ ] "Login" button visible
- [ ] Images load correctly
- [ ] Responsive on mobile

### Test 1.2: Landing Page Links
- [ ] Click "Browse Items" → navigates to `/browse`
- [ ] Click "Login" → navigates to `/login`
- [ ] Click logo → returns to landing page

---

## 👤 TEST SUITE 2: User Registration

### Test 2.1: Registration Page Load
- [ ] Visit http://127.0.0.1:5000/register
- [ ] See registration form
- [ ] Fields visible: Name, Email, Password, Confirm Password
- [ ] "Create Account" button present

### Test 2.2: Valid Registration
- [ ] Name: "John Doe"
- [ ] Email: "john@example.com"
- [ ] Password: "Password123"
- [ ] Confirm: "Password123"
- [ ] Click "Create Account"
- [ ] Redirected to login page
- [ ] Message displays success

### Test 2.3: Registration Validation
- [ ] Leave Name empty → Shows error
- [ ] Invalid email (missing @) → Shows error
- [ ] Password too short → Shows error
- [ ] Passwords don't match → Shows error
- [ ] Email already exists → Shows error

### Test 2.4: Database Verification
- [ ] User appears in database
- [ ] Password is hashed (not plain text)
- [ ] Role is 'user' (not 'admin')

---

## 🔐 TEST SUITE 3: User Login

### Test 3.1: Login Page
- [ ] Visit http://127.0.0.1:5000/login
- [ ] See login form
- [ ] Email field present
- [ ] Password field present
- [ ] "Login to Dashboard" button visible

### Test 3.2: Valid Login
- [ ] Email: "john@example.com"
- [ ] Password: "Password123"
- [ ] Click login
- [ ] Redirected to `/dashboard`
- [ ] User name displayed in dashboard

### Test 3.3: Invalid Login
- [ ] Wrong email → Shows error
- [ ] Wrong password → Shows error
- [ ] Empty fields → Shows error
- [ ] Not redirected

### Test 3.4: Session Management
- [ ] After login, session created
- [ ] Browser stores session cookie
- [ ] F12 → Application → Cookies shows session
- [ ] Refresh page → Still logged in
- [ ] Close and reopen browser → Still logged in

### Test 3.5: Blocked User Login
- [ ] Admin blocks user (test later)
- [ ] User cannot login
- [ ] Error message displays

---

## 🏠 TEST SUITE 4: User Dashboard

### Test 4.1: Dashboard Access
- [ ] Log in as user
- [ ] Visit `/dashboard`
- [ ] Dashboard loads correctly
- [ ] No 404 error

### Test 4.2: Dashboard Layout
- [ ] Header with user name visible
- [ ] "Report Lost Item" button
- [ ] "Report Found Item" button
- [ ] "Claim an Item" button
- [ ] Three sections: Lost Items, Found Items, Claims
- [ ] Sections collapsible/expandable

### Test 4.3: Empty Dashboard
- [ ] New user with no items
- [ ] All sections show "No items yet"
- [ ] Buttons still clickable

---

## 📝 TEST SUITE 5: Report Lost Item

### Test 5.1: Form Page Load
- [ ] From dashboard, click "Report Lost Item"
- [ ] Form loads at `/report-lost`
- [ ] Form fields visible:
  - [ ] Item Name (required)
  - [ ] Category dropdown (required)
  - [ ] Description (optional)
  - [ ] Location (required)
  - [ ] Picture upload (optional)

### Test 5.2: Required Field Validation
- [ ] Leave Item Name empty → Error on submit
- [ ] Leave Category empty → Error on submit
- [ ] Leave Location empty → Error on submit
- [ ] Fill all required → No error

### Test 5.3: Text Submission (No Picture)
- [ ] Item Name: "Car Keys"
- [ ] Category: Select from dropdown
- [ ] Description: "Silver Honda key fob"
- [ ] Location: "Downtown Coffee Shop"
- [ ] Skip picture
- [ ] Click "Submit Report"
- [ ] Success message displays
- [ ] Redirected to dashboard

### Test 5.4: Picture Upload
- [ ] Same form as 5.3
- [ ] Click "Choose Picture"
- [ ] Select image file (PNG/JPG)
- [ ] Preview shows in form
- [ ] Can remove picture with X button
- [ ] Click submit → File saved to `/static/uploads/`

### Test 5.5: Invalid Picture Upload
- [ ] Try to upload .txt file → Error
- [ ] Try to upload .pdf file → Error
- [ ] Try to upload >5MB file → Error
- [ ] Try to upload 0 byte file → Error

### Test 5.6: Picture Types Supported
- [ ] PNG image → Uploads successfully ✓
- [ ] JPG image → Uploads successfully ✓
- [ ] GIF image → Uploads successfully ✓
- [ ] WebP image → Uploads successfully ✓

### Test 5.7: Dashboard Update
- [ ] After submission, new item appears in "Lost Items" section
- [ ] Item shows name, category, location
- [ ] Picture displays if uploaded

### Test 5.8: Email Notification (Optional)
- [ ] If email configured in .env:
  - [ ] Confirmation email received
  - [ ] Email subject: "Lost Item Report Confirmation"
  - [ ] Email contains item details
  - [ ] Email contains tracking link

---

## 📝 TEST SUITE 6: Report Found Item

### Test 6.1: Form Page Load
- [ ] From dashboard, click "Report Found Item"
- [ ] Form loads at `/report-found`
- [ ] Fields identical to lost item form
- [ ] Instructions say "Report Found Item"

### Test 6.2: Submission Without Picture
- [ ] Item Name: "Red Wallet"
- [ ] Category: Select from dropdown
- [ ] Description: "Contains ID cards"
- [ ] Location: "Central Park Bench"
- [ ] Submit without picture
- [ ] Success message
- [ ] Appears in "Found Items" section

### Test 6.3: Submission With Picture
- [ ] Same form
- [ ] Add picture of item
- [ ] Picture previews
- [ ] Submit
- [ ] Success and image displays

### Test 6.4: Dashboard Update
- [ ] New found item appears in "Found Items" section
- [ ] Separate from Lost Items

---

## 🔍 TEST SUITE 7: Browse & Search

### Test 7.1: Browse Page Access
- [ ] Visit http://127.0.0.1:5000/browse (not logged in)
- [ ] Page loads successfully
- [ ] Public access (no login required)

### Test 7.2: Browse Page Layout
- [ ] Search bar visible at top
- [ ] Type filter dropdown (All/Lost/Found)
- [ ] Category filter dropdown
- [ ] Items grid displays (3 columns on desktop)
- [ ] Pagination controls visible
- [ ] Pagination shows page numbers

### Test 7.3: No Filters (All Items)
- [ ] Page loads with all items
- [ ] Both lost and found items display
- [ ] Pictures show if uploaded
- [ ] Item names and locations visible

### Test 7.4: Type Filter - Lost Only
- [ ] Click "Type" dropdown
- [ ] Select "Lost"
- [ ] Page filters to only lost items
- [ ] Found items disappear
- [ ] Page reloads with ?type=lost in URL

### Test 7.5: Type Filter - Found Only
- [ ] Click "Type" dropdown
- [ ] Select "Found"
- [ ] Page filters to only found items
- [ ] Lost items disappear
- [ ] URL shows ?type=found

### Test 7.6: Category Filtering
- [ ] Click "Category" dropdown
- [ ] Select category (e.g., "Electronics")
- [ ] Items filter to that category only
- [ ] Combine with type filter
- [ ] URL shows both filters

### Test 7.7: Text Search
- [ ] Type in search bar: "keys"
- [ ] Search items by name, location, description
- [ ] Results update as you type
- [ ] Matching items display
- [ ] Non-matching items hidden

### Test 7.8: Search Operators
- [ ] Search "Silver Honda" → finds "Silver Honda key fob"
- [ ] Search "Downtown" → finds items at "Downtown Coffee Shop"
- [ ] Search "LosT" → case-insensitive (still finds "Lost")
- [ ] Search with spaces works

### Test 7.9: Pagination
- [ ] If > 12 items exist:
  - [ ] First page shows 12 items max
  - [ ] Pagination links visible
  - [ ] Click "Next" → shows items 13-24
  - [ ] Click "Prev" → back to first page
  - [ ] Click page number → jumps to page
  - [ ] "First" button → page 1
  - [ ] "Last" button → last page

### Test 7.10: Mobile Responsiveness
- [ ] Test on mobile (F12, toggle device toolbar)
- [ ] Search bar stack vertically ✓
- [ ] Grid becomes 1-2 columns ✓
- [ ] Pagination readable ✓
- [ ] Buttons clickable ✓

---

## 🎫 TEST SUITE 8: Claim Item

### Test 8.1: Claim Form Access
- [ ] From browse page, Click "Claim Item" button
- [ ] Form loads at `/claim-item`
- [ ] Form fields visible:
  - [ ] Claim Code input
  - [ ] Item Type radio (Lost/Found)
  - [ ] Submit button

### Test 8.2: Claim Code Format
- [ ] Input: "CLAIM123"
- [ ] Input: "claim456" (lowercase converts to uppercase)
- [ ] Input: "" (empty) → Error on submit
- [ ] Input: "Tool long code 12345" → Accepts (no length limit in UI)

### Test 8.3: Item Type Selection
- [ ] Select "Lost Item" radio
- [ ] Select "Found Item" radio
- [ ] At least one required

### Test 8.4: Valid Claim Submission
- [ ] Claim Code: "TEST123"
- [ ] Item Type: Select one
- [ ] Click "Submit Claim"
- [ ] Success message
- [ ] Redirected to dashboard

### Test 8.5: Claim Appears in Dashboard
- [ ] New claim appears in "Claims" section
- [ ] Status shows "PENDING"
- [ ] Code displayed
- [ ] Item type shown

### Test 8.6: Multiple Claims
- [ ] Submit multiple claims
- [ ] All appear in dashboard
- [ ] Each has unique ID

---

## 👨‍💼 TEST SUITE 9: Admin Login

### Test 9.1: Admin Login Page
- [ ] Visit http://127.0.0.1:5000/admin/login
- [ ] Login form displays
- [ ] Email input
- [ ] Password input
- [ ] "Admin Login" button

### Test 9.2: Default Admin Account
- [ ] Email: "admin@tracefound.com"
- [ ] Password: "admin123"
- [ ] Submit login
- [ ] Success message
- [ ] Redirected to `/admin/dashboard`

### Test 9.3: Admin Session
- [ ] After login, admin session created
- [ ] Cookies show session
- [ ] Refresh → Still logged in
- [ ] Browser close/reopen → Still logged in

### Test 9.4: Wrong Credentials
- [ ] Wrong email → Error
- [ ] Wrong password → Error
- [ ] Not redirected

---

## 📊 TEST SUITE 10: Admin Dashboard

### Test 10.1: Dashboard Access
- [ ] Log in as admin
- [ ] Dashboard loads at `/admin/dashboard`
- [ ] No 404 errors

### Test 10.2: Dashboard Metrics
- [ ] Total Lost Items count visible
- [ ] Total Found Items count visible
- [ ] Active Claims (pending) count visible
- [ ] Returned Items (approved claims) count visible
- [ ] Numbers match actual data in database

### Test 10.3: Sidebar Navigation
- [ ] Sidebar shows all menu items:
  - [ ] Dashboard
  - [ ] Lost Items
  - [ ] Found Items
  - [ ] Claims Requests
  - [ ] Users
  - [ ] Activity Logs
  - [ ] Logout

### Test 10.4: Theme Toggle
- [ ] Dark/Light mode toggle visible
- [ ] Click toggle → Colors change
- [ ] Refresh → Theme persists
- [ ] All pages respect theme

---

## 📋 TEST SUITE 11: Admin - Manage Claims

### Test 11.1: Claims List
- [ ] Click "Claim Requests" in sidebar
- [ ] Page loads at `/admin/claims`
- [ ] All claims display in table
- [ ] Columns: ID, Code, Claimant, Status, Item Type

### Test 11.2: Pending Claims
- [ ] New claims show status "PENDING"
- [ ] Each claim has "Approve" and "Reject" buttons
- [ ] Buttons clickable

### Test 11.3: Approve Claim
- [ ] Click "Approve" on pending claim
- [ ] Status changes to "APPROVED"
- [ ] Item status updates (Lost: open→claimed, Found: stored→claimed)
- [ ] Activity log records action
- [ ] Buttons become disabled

### Test 11.4: Reject Claim
- [ ] Click "Reject" on pending claim
- [ ] Status changes to "REJECTED"
- [ ] Item stays available (status unchanged)
- [ ] Activity logs records rejection
- [ ] Can submit new claims for rejected items

### Test 11.5: Approved/Rejected History
- [ ] Approved claims display with green status
- [ ] Rejected claims display with red status
- [ ] No action buttons on completed claims
- [ ] Date shows when reviewed

---

## 👥 TEST SUITE 12: Admin - Manage Users

### Test 12.1: Users List
- [ ] Click "Users" in sidebar
- [ ] Page loads at `/admin/users`
- [ ] All registered users display
- [ ] Columns: ID, Name, Email, Role, Status

### Test 12.2: User Information
- [ ] User name displays correctly
- [ ] Email shows exactly as registered
- [ ] Role shows "user" for regular users
- [ ] Status shows "active" or "blocked"

### Test 12.3: Block User
- [ ] Find a test user
- [ ] Click "Block" button
- [ ] User status changes to "blocked"
- [ ] Activity logged

### Test 12.4: Blocked User Cannot Login
- [ ] Try to login as blocked user
- [ ] Error message: "Account blocked"
- [ ] Failed login logged

### Test 12.5: Unblock User
- [ ] Click "Unblock" on blocked user
- [ ] Status changes back to "active"
- [ ] User can login again

---

## 📋 TEST SUITE 13: Admin - Lost Items Management

### Test 13.1: Lost Items List
- [ ] Click "Lost Items" in sidebar
- [ ] Page loads at `/admin/lost-items`
- [ ] All lost items display
- [ ] Columns: ID, Name, Category, Location, Status

### Test 13.2: Item Details
- [ ] Click on item name
- [ ] Full details display:
  - [ ] Complete description
  - [ ] Full location
  - [ ] Picture (if uploaded)
  - [ ] Date reported
  - [ ] Current status

### Test 13.3: Item Status
- [ ] New items show "OPEN"
- [ ] Claimed items show "CLAIMED"
- [ ] Can see which claim is associated

---

## 📋 TEST SUITE 14: Admin - Found Items Management

### Test 14.1: Found Items List
- [ ] Click "Found Items" in sidebar
- [ ] Page loads at `/admin/found-items`
- [ ] All found items display

### Test 14.2: Item Details
- [ ] Click on item → Details display
- [ ] Picture shows if uploaded
- [ ] All information complete

---

## 📝 TEST SUITE 15: Admin - Activity Logs

### Test 15.1: Logs Page
- [ ] Click "Activity Logs" in sidebar
- [ ] Page loads at `/admin/activity-logs`
- [ ] All actions logged and displayed

### Test 15.2: Log Content
- [ ] Logs show: Actor, Action, Entity, Date/Time
- [ ] User registrations logged
- [ ] Item reports logged
- [ ] Claims submitted logged
- [ ] Claims approved/rejected logged
- [ ] User blocks logged

### Test 15.3: Log Order
- [ ] Most recent logs at top
- [ ] Can sort by date (if implemented)

---

## 🚪 TEST SUITE 16: Logout

### Test 16.1: User Logout
- [ ] Dashboard → Click user menu or logout link
- [ ] Click "Logout"
- [ ] Redirected to landing page
- [ ] Session cleared

### Test 16.2: User Session After Logout
- [ ] After logout, cannot access `/dashboard`
- [ ] Redirected to login page
- [ ] Browser shows login form

### Test 16.3: Admin Logout
- [ ] Admin dashboard → Click logout
- [ ] Redirected to landing page
- [ ] Session cleared

### Test 16.4: Admin Session After Logout
- [ ] After logout, cannot access `/admin/dashboard`
- [ ] Try to access → Redirected to admin login

---

## 🖼️ TEST SUITE 17: Picture Uploads

### Test 17.1: Picture Storage
- [ ] After upload, picture stored in `/static/uploads/`
- [ ] File name is unique (prevent conflicts)
- [ ] Original filename not preserved for security

### Test 17.2: Picture Display
- [ ] Picture displays on user dashboard
- [ ] Picture displays on admin pages
- [ ] Image loads without 404
- [ ] Correct dimensions

### Test 17.3: Picture File Types
- [ ] PNG uploads ✓
- [ ] JPG uploads ✓
- [ ] GIF uploads ✓
- [ ] WebP uploads ✓
- [ ] No text files
- [ ] No executables

### Test 17.4: File Size Limit
- [ ] Small file (1MB) uploads ✓
- [ ] Large file (5MB exactly) uploads ✓
- [ ] Oversized file (6MB) rejected ✓
- [ ] Error message displays

---

## 🌐 TEST SUITE 18: Responsive Design

### Test 18.1: Desktop (1920x1080)
- [ ] All elements visible
- [ ] Layout correct
- [ ] No horizontal scroll
- [ ] Buttons easily clickable

### Test 18.2: Tablet (768x1024)
- [ ] Elements stack properly
- [ ] Navigation responsive
- [ ] Grid becomes 2 columns
- [ ] Pictures scale appropriately

### Test 18.3: Mobile (375x667)
- [ ] Single column layout
- [ ] Menu collapses
- [ ] Text readable
- [ ] Buttons tap-friendly
- [ ] Forms easy to fill
- [ ] No horizontal scroll

---

## 🎨 TEST SUITE 19: UI/UX

### Test 19.1: Colors & Contrast
- [ ] Text readable on all backgrounds
- [ ] Color-blind friendly (not relying only on color)
- [ ] Status badges clear (approved=green, pending=yellow)

### Test 19.2: Loading States
- [ ] Submit buttons show loading (if implemented)
- [ ] Forms disable while submitting
- [ ] No duplicate submissions

### Test 19.3: Error Messages
- [ ] Error messages clear and helpful
- [ ] Form persists data on error (repopulates)
- [ ] Error messages highlight problematic fields

### Test 19.4: Success Messages
- [ ] Success messages display after actions
- [ ] Messages auto-dismiss (optional)
- [ ] Redirect timing reasonable

---

## ⚡ TEST SUITE 20: Performance

### Test 20.1: Page Load Times
- [ ] Landing page < 2 seconds
- [ ] Dashboard < 2 seconds
- [ ] Browse with 100 items < 3 seconds
- [ ] Admin pages < 3 seconds

### Test 20.2: Database Performance
- [ ] Search responds instantly for 100 items
- [ ] Pagination load time constant
- [ ] Filter operations fast

### Test 20.3: File Upload
- [ ] 5MB file upload < 5 seconds
- [ ] Image preview renders instantly
- [ ] No UI lag during upload

---

## 🔒 TEST SUITE 21: Security

### Test 21.1: SQL Injection Prevention
- [ ] Search for: `'; DROP TABLE users; --`
- [ ] System remains stable
- [ ] Data not deleted
- [ ] Error handled gracefully

### Test 21.2: XSS Prevention
- [ ] Enter HTML in search: `<script>alert('xss')</script>`
- [ ] Script not executed
- [ ] Text displayed safely

### Test 21.3: Password Security
- [ ] Passwords hashed in database (not plain text)
- [ ] Cannot retrieve original password
- [ ] Hash changes on re-register

### Test 21.4: Session Security
- [ ] Session cookie is HttpOnly (not accessible via JS)
- [ ] Session regenerates on login
- [ ] Session expires on logout

### Test 21.5: File Upload Security
- [ ] Cannot upload executable (.exe, .bat)
- [ ] Filename sanitized
- [ ] File extension validated
- [ ] MIME type checked

---

## 📧 TEST SUITE 22: Email Notifications (Optional)

### Test 22.1: Setup
- [ ] Configure .env with email credentials
- [ ] .env file in project root
- [ ] Variables: TRACEFOUND_EMAIL, TRACEFOUND_EMAIL_PASSWORD

### Test 22.2: Report Lost Item Email
- [ ] Submit lost item report
- [ ] Check email (wait 10 seconds)
- [ ] Email received
- [ ] Subject line correct
- [ ] Item details in email
- [ ] Claim code included

### Test 22.3: Report Found Item Email
- [ ] Submit found item report
- [ ] Check email
- [ ] Email received with found item details

### Test 22.4: Email Content
- [ ] Items details accurate
- [ ] Links work
- [ ] Images display (if included)
- [ ] Text formatting proper

---

## 🗄️ TEST SUITE 23: Database Integrity

### Test 23.1: Data Consistency
- [ ] All items in database
- [ ] No duplicate entries
- [ ] Relationships correct
- [ ] Foreign keys intact

### Test 23.2: Database Backup
- [ ] Backup `instance/tracefound.db`
- [ ] App continues working
- [ ] Can restore from backup

### Test 23.3: Database Recovery
- [ ] Stop app
- [ ] Delete `instance/tracefound.db`
- [ ] Restart app
- [ ] New database created
- [ ] App functions normally

---

## 🧪 TEST SUITE 24: Browser Compatibility

### Test 24.1: Chrome/Chromium
- [ ] All tests pass ✓

### Test 24.2: Firefox
- [ ] All tests pass ✓

### Test 24.3: Safari
- [ ] All tests pass ✓

### Test 24.4: Edge
- [ ] All tests pass ✓

---

## 📊 Test Results Summary

Copy this template to track results:

```
TEST SUITE             | PASSED | FAILED | NOTES
--------------------  |--------|--------|----------
1: Public Pages       | [ ]    | [ ]    |
2: Registration       | [ ]    | [ ]    |
3: User Login         | [ ]    | [ ]    |
4: User Dashboard     | [ ]    | [ ]    |
5: Report Lost        | [ ]    | [ ]    |
6: Report Found       | [ ]    | [ ]    |
7: Browse & Search    | [ ]    | [ ]    |
8: Claim Item         | [ ]    | [ ]    |
9: Admin Login        | [ ]    | [ ]    |
10: Admin Dashboard   | [ ]    | [ ]    |
11: Manage Claims     | [ ]    | [ ]    |
12: Manage Users      | [ ]    | [ ]    |
13: Lost Items        | [ ]    | [ ]    |
14: Found Items       | [ ]    | [ ]    |
15: Activity Logs     | [ ]    | [ ]    |
16: Logout            | [ ]    | [ ]    |
17: Picture Uploads   | [ ]    | [ ]    |
18: Responsive        | [ ]    | [ ]    |
19: UI/UX             | [ ]    | [ ]    |
20: Performance       | [ ]    | [ ]    |
21: Security          | [ ]    | [ ]    |
22: Email (Optional)  | [ ]    | [ ]    |
23: Database          | [ ]    | [ ]    |
24: Browser Compat    | [ ]    | [ ]    |
```

**Overall Status**: [ ] Ready for Production | [ ] Needs Fixes

---

## 🐛 Bug Report Template

If issues found, use this template:

```
BUG TITLE: [Clear, concise title]
TEST SUITE: [Number and name]
SEVERITY: [ ] Critical | [ ] High | [ ] Medium | [ ] Low
STEPS TO REPRODUCE:
1. [Step 1]
2. [Step 2]
3. [Step 3]

EXPECTED: [What should happen]
ACTUAL: [What actually happened]
BROWSER: [Chrome/Firefox/Safari/Edge] v[version]
ATTACHMENTS: [Screenshots, error messages]
```

---

## ✅ Sign-Off

**QA Tester**: __________________ **Date**: __________

**Result**: [ ] PASS - Ready for Production
           [ ] FAIL - Requires Fixes

**Sign-Off Admin**: __________________ **Date**: __________

---

**End of Testing Checklist**
