# 🧪 TraceFound Phase-1 Testing Checklist

**Date:** February 17, 2026  
**Server:** Running at `http://127.0.0.1:5000`  
**Status:** Ready for testing

---

## 📋 PRE-TESTING SETUP

### ✅ Before You Start:
- [ ] Server is running (`python app.py`)
- [ ] Open browser to `http://127.0.0.1:5000`
- [ ] Have a notepad to track any issues

### Test Accounts Available:
- **Admin:** `admin@tracefound.com` / `admin123`
- **Regular User:** Create your own during testing

---

## 🎯 TEST SUITE 1: USER AUTHENTICATION

### Test 1.1 - User Registration
**Steps:**
1. Go to `http://127.0.0.1:5000/register`
2. Fill form with:
   - Full Name: "Test User"
   - Email: "testuser@example.com"
   - Password: "password123"
   - Confirm Password: "password123"
3. Click "Register"

**Expected Result:** 
- ✅ Form submits
- ✅ Redirects to login page
- ✅ Can login with new account

**Test Result:** ☐ PASS 
Notes: ___PASS______________

---

### Test 1.2 - User Login
**Steps:**
1. Go to `http://127.0.0.1:5000/login`
2. Enter username: `testuser@example.com`
3. Enter password: `password123`
4. Click "Login"

**Expected Result:**
- ✅ Form submits
- ✅ Redirects to `/dashboard`
- ✅ Dashboard shows username

**Test Result:** ☐ PASS
Notes: _________________

---

### Test 1.3 - Admin Login
**Steps:**
1. Go to `http://127.0.0.1:5000/admin/login`
2. Enter email: `admin@tracefound.com`
3. Enter password: `admin123`
4. Click "Login"

**Expected Result:**
- ✅ Redirects to `/admin/dashboard`
- ✅ Shows Admin Dashboard with stats
- ✅ Header shows "Admin" navigation

**Test Result:** ☐ PASS  
Notes: _________________

---

## 🎯 TEST SUITE 2: DARK/LIGHT MODE

### Test 2.1 - Theme Toggle (Admin)
**Steps:**
1. Login as admin
2. Look for moon/sun icon (☀️/🌙) in top-right
3. Click icon
4. Observe page changes to dark mode
5. Click again to toggle back to light

**Expected Result:**
- ✅ Moon icon appears in light mode
- ✅ Sun icon appears in dark mode
- ✅ Theme persists after page refresh
- ✅ All text readable in both modes
- ✅ All colors change appropriately

**Test Result:**  ☐ FAIL  
Notes: TOGGLE IS WORKING BUT COLOR ISSUE IN DARK MODE  

---

### Test 2.2 - Theme Persistence
**Steps:**
1. Set theme to dark mode
2. Navigate to different page
3. Refresh browser
4. Check if dark mode persists

**Expected Result:**
- ✅ Dark mode stays active after navigation
- ✅ Dark mode stays after page refresh

**Test Result:** ☐ PASS 
Notes: _________________

---

## 🎯 TEST SUITE 3: USER DASHBOARD & REPORTING

### Test 3.1 - Report Lost Item
**Steps:**
1. Login as regular user
2. Click "Report Lost Item"
3. Fill form with:
   - Item Name: "Blue Backpack"
   - Category: "accessories"
   - Description: "Blue backpack with laptop inside, lost at library"
   - Location: "Central Library"
   - Picture: (Optional - upload an image)
4. Click "Submit"

**Expected Result:**
- ✅ Form validates
- ✅ Item saves to database
- ✅ Redirects to dashboard
- ✅ Item appears on dashboard in lost items list

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 3.2 - Report Found Item
**Steps:**
1. While logged in as user
2. Click "Report Found Item"
3. Fill form with:
   - Item Name: "Red Wallet"
   - Category: "wallet"
   - Description: "Red leather wallet found near coffee shop"
   - Location: "Coffee Shop Area"
   - Picture: (Optional)
4. Click "Submit"

**Expected Result:**
- ✅ Form validates
- ✅ Item saves to database
- ✅ Redirects to dashboard
- ✅ Item appears on dashboard in found items list

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 3.3 - User Dashboard Display
**Steps:**
1. Go to `/dashboard` as logged-in user
2. Look at the dashboard sections

**Expected Result:**
- ✅ Shows "My Lost Items" section
- ✅ Shows "My Found Items" section
- ✅ Shows "My Claims" section
- ✅ Items created in tests 3.1 & 3.2 appear here
- ✅ Can see item details (name, category, location)

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 4: BROWSE ITEMS

### Test 4.1 - Browse All Items
**Steps:**
1. Go to `http://127.0.0.1:5000/browse`
2. Look at items grid

**Expected Result:**
- ✅ Page loads without errors
- ✅ Shows 12 items per page (or fewer)
- ✅ Items display in nice card layout
- ✅ Each card shows:
  - ✅ Item image (or placeholder)
  - ✅ Item name
  - ✅ Category
  - ✅ Description
  - ✅ Location
  - ✅ Status badge (OPEN or STORED)
  - ✅ "Claim Item" button
- ✅ Items you created in tests 3.1 & 3.2 appear here

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 4.2 - Search by Item Name
**Steps:**
1. On browse page
2. In search box, type: "Blue Backpack"
3. Click "Search"

**Expected Result:**
- ✅ Results show only matching items
- ✅ Total count updates
- ✅ Your lost item from test 3.1 appears

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 4.3 - Filter by Item Type
**Steps:**
1. On browse page
2. Change "Item Type" dropdown to "Lost Items"
3. Click Search (or auto-submits)

**Expected Result:**
- ✅ Shows only lost items
- ✅ No found items visible
- ✅ Your lost item from test 3.1 appears

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 4.4 - Filter by Category
**Steps:**
1. On browse page
2. Change "Item Type" to "All Items"
3. Change "Category" to "wallet"
4. Click Search

**Expected Result:**
- ✅ Shows only wallet items
- ✅ Your found wallet from test 3.2 appears

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 4.5 - Pagination
**Steps:**
1. On browse page
2. Look at pagination buttons at bottom
3. Click "Next" if available

**Expected Result:**
- ✅ Shows different items on next page
- ✅ Previous/Next buttons work
- ✅ Page numbers displayed correctly

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 5: CLAIM SYSTEM

### Test 5.1 - Submit Item Claim
**Steps:**
1. Login as regular user
2. Click "Claim Item" (from browse or dashboard)
3. Go to `http://127.0.0.1:5000/claim-item`
4. Fill form with:
   - Claim Code: "CLAIM-001"
   - Item Type: Select "Lost Item"
   - Proof: "This is my backpack with my initials JD on the inside pocket. Has a MacBook Pro and charging cable inside."
5. Click "Submit Claim"

**Expected Result:**
- ✅ Form validates
- ✅ Shows success message with claim code
- ✅ Claim saves to database
- ✅ Appears in admin claims queue

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 5.2 - Claim Validation
**Steps:**
1. Go to claim page
2. Try submitting without proof (leave blank)
3. Try submitting with short proof (less than 10 chars)

**Expected Result:**
- ✅ Shows error message for missing proof
- ✅ Shows error for short proof
- ✅ Does not submit invalid claims

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 6: ADMIN DASHBOARD

### Test 6.1 - Admin Dashboard Stats
**Steps:**
1. Login as admin
2. Go to `/admin/dashboard`

**Expected Result:**
- ✅ Shows 4 stats cards:
  - Total Lost Items
  - Total Found Items
  - Active Claims
  - Returned Items
- ✅ Numbers match your created items
- ✅ All stat cards have icons

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 6.2 - Admin Pending Claims Table
**Steps:**
1. On admin dashboard
2. Look at "Pending Claims Review" section

**Expected Result:**
- ✅ Table shows data (claims you created)
- ✅ Shows columns: Claim ID, Item, Reporter, Risk, Status, Action
- ✅ Your claims from test 5.1 appear
- ✅ "Approve" button visible

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 7: ADMIN PAGES

### Test 7.1 - Admin Lost Items Page
**Steps:**
1. Login as admin
2. Navigate to `/admin/lost-items` (via sidebar or direct URL)

**Expected Result:**
- ✅ Page loads
- ✅ Table displays all lost items
- ✅ Shows: Item ID, Name, Status, Location, Last Update
- ✅ Your lost item from test 3.1 appears
- ✅ Items are sorted by date (newest first)

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 7.2 - Admin Found Items Page
**Steps:**
1. Navigate to `/admin/found-items`

**Expected Result:**
- ✅ Page loads
- ✅ Table displays all found items
- ✅ Shows item details
- ✅ Your found item from test 3.2 appears

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 7.3 - Admin Claims Page
**Steps:**
1. Navigate to `/admin/claims`

**Expected Result:**
- ✅ Page loads
- ✅ Table displays all claims
- ✅ Shows: Claim ID, Item, Reporter, Risk, Status, Action
- ✅ Your claims appear
- ✅ Approve/Reject buttons visible and functional

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 7.4 - Admin User Management
**Steps:**
1. Navigate to `/admin/users`

**Expected Result:**
- ✅ Page loads
- ✅ Table shows all users
- ✅ Shows: User, Role, Status, Activity, Actions
- ✅ New user you created appears
- ✅ Shows Active/Blocked status
- ✅ Can see block/unblock buttons

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 7.5 - Approve Claim (Admin Action)
**Steps:**
1. On admin claims page
2. Find a pending claim
3. Click "Approve" button

**Expected Result:**
- ✅ Claim status changes to "approved"
- ✅ Page updates or redirects
- ✅ Activity logged

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 8: DARK MODE ON ALL PAGES

### Test 8.1 - Toggle Dark Mode on Admin Pages
**Steps:**
1. Login as admin
2. Toggle to dark mode (moon icon)
3. Navigate through admin pages:
   - Admin Dashboard
   - Lost Items
   - Found Items
   - Claims
   - Users

**Expected Result:**
- ✅ All pages display in dark mode
- ✅ All text is readable
- ✅ Colors are consistent
- ✅ No white text on white background
- ✅ No unreadable combinations

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 8.2 - Toggle Dark Mode on User Pages
**Steps:**
1. Login as regular user
2. Toggle to dark mode
3. Navigate through pages:
   - Dashboard
   - Report Lost Item
   - Report Found Item
   - Browse Items
   - Claim Item

**Expected Result:**
- ✅ All pages readable in dark mode
- ✅ Consistent theming
- ✅ No color issues

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 TEST SUITE 9: ERROR HANDLING

### Test 9.1 - Form Validation
**Steps:**
1. Go to `/register`
2. Try submitting empty form
3. Try submitting with mismatched passwords
4. Try submitting with short password (<6 chars)

**Expected Result:**
- ✅ Shows error for empty fields
- ✅ Shows error for password mismatch
- ✅ Shows error for short password
- ✅ Form does not submit

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 9.2 - Duplicate Email Registration
**Steps:**
1. Try registering with email: `admin@tracefound.com` (already exists)

**Expected Result:**
- ✅ Shows error: "Email already registered"
- ✅ Form does not submit

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

### Test 9.3 - Session Management
**Steps:**
1. Login as user
2. Go to admin page directly (try `/admin/dashboard`)
3. Should redirect or show error

**Expected Result:**
- ✅ Redirects to admin login
- ✅ Cannot access admin pages without admin role

**Test Result:** ☐ PASS ☐ FAIL  
Notes: _________________

---

## 🎯 SUMMARY

### Total Tests: 27

**Passing Tests:** _____ / 27  
**Failing Tests:** _____ / 27  
**Pass Rate:** _____%

### Critical Issues Found:
1. _________________________________
2. _________________________________
3. _________________________________

### Minor Issues Found:
1. _________________________________
2. _________________________________

### Overall Phase-1 Status:
- ☐ READY FOR PRODUCTION
- ☐ NEEDS FIXES
- ☐ BLOCKED

---

## 📝 NOTES FOR DEVELOPERS

What worked well:
- _________________________________
- _________________________________

What needs improvement:
- _________________________________
- _________________________________

Performance observations:
- _________________________________

---

**Testing Date:** _______________  
**Tested By:** _______________  
**Approved By:** _______________

