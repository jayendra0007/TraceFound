# TraceFound User Testing Guide

## Recent Updates Completed

### ✅ Success Messages on Report Forms
- Lost item reports now show confirmation messages instead of redirecting immediately
- Found item reports display success feedback with navigation options
- Users can choose to go to dashboard or report another item

### ✅ AI Image Detection
- System rejects AI-generated images (Midjourney, DALL-E, Stable Diffusion, etc.)
- Validates image metadata and EXIF data
- Prevents fake item reports with synthetic images

### ✅ Enhanced Claim Verification
- 3 detailed verification questions required
- Proof text description (minimum 20 characters)
- Optional proof image upload (also scanned for AI)
- Risk-level scoring (Low/Medium/High) based on verification completeness

### ✅ User-Friendly Landing Page
- Prominent action cards for main features
- Simplified 3-step process explanation
- Clear call-to-action buttons

---

## Testing Checklist

### 1. Test Success Messages (NEW)

#### A. Report Lost Item
1. Navigate to http://127.0.0.1:5000/report-lost
2. Fill in the form with test data:
   - Item Name: "Red Notebook"
   - Category: "electronics"
   - Location: "Library 3rd Floor"
   - Color: "Red"
   - Description: "Has 'CS101' written on cover"
3. Submit the form
4. **VERIFY**: Success message displays with green check icon
5. **VERIFY**: Two buttons appear: "Go to Dashboard" and "Report Another Item"
6. Click "Report Another Item"
7. **VERIFY**: Form resets and is ready for new entry

#### B. Report Found Item
1. Navigate to http://127.0.0.1:5000/report-found
2. Fill in the form:
   - Item Name: "Black Headphones"
   - Category: "electronics"
   - Location: "Cafeteria Table 5"
   - Color: "Black"
   - Description: "Sony brand, wireless"
3. Submit the form
4. **VERIFY**: Success message displays
5. **VERIFY**: Navigation options available
6. Click "Go to Dashboard"
7. **VERIFY**: Dashboard shows the newly reported found item

---

### 2. Test AI Image Detection (NEW)

#### A. Test with Normal Images
1. Go to http://127.0.0.1:5000/report-lost
2. Fill in form and upload a normal photo from your phone/camera
3. Submit
4. **VERIFY**: Upload succeeds without errors

#### B. Test with AI-Generated Images (Optional)
If you have access to AI-generated images:
1. Try uploading an image generated from Midjourney/DALL-E
2. **VERIFY**: System rejects with error message about AI-generated content
3. **VERIFY**: Form data is preserved (don't lose user's input)

---

### 3. Test Enhanced Claim Workflow (NEW)

#### A. Browse and Select Item to Claim
1. Navigate to http://127.0.0.1:5000/browse
2. **VERIFY**: Lost and Found items are displayed
3. Click "Claim This Item" button on any lost item
4. **VERIFY**: URL includes item_id and type parameters

#### B. Fill Verification Questions
1. On the claim form, **VERIFY** the following elements are present:
   - Item preview box showing selected item details
   - Question 1: "When and where did you last have this item?"
   - Question 2: "What distinctive features or markings can you identify?"
   - Question 3: "Can you describe the circumstances of losing this item?"
   - Proof description text area (minimum 20 characters)
   - Optional proof image upload button
   - Risk level notice

2. Fill in detailed answers to all 3 questions (at least 10 characters each)

3. Add proof description (at least 20 characters)

4. Optionally upload a proof image

5. Submit the claim

6. **VERIFY**: Claim is submitted successfully

#### C. Check Risk Level Calculation
Test different scenarios:

**Scenario 1: Low Risk (Complete Verification)**
- Fill all 3 questions with detailed answers (>10 chars each)
- Add proof description (>20 chars)
- Upload proof image
- **EXPECTED**: Risk level = Low

**Scenario 2: Medium Risk (Partial Verification)**
- Fill 2 questions with good answers
- Leave 1 question empty or very short
- Add proof description
- No proof image
- **EXPECTED**: Risk level = Medium

**Scenario 3: High Risk (Minimal Verification)**
- Fill all questions with very short answers (<5 characters)
- Minimal proof description
- No proof image
- **EXPECTED**: Risk level = High

---

### 4. Test Landing Page UX (NEW)

1. Navigate to http://127.0.0.1:5000/
2. **VERIFY** the page displays:
   - Clear hero section with main headline
   - 4 prominent action cards:
     * Report Lost Item (orange)
     * Report Found Item (blue)
     * Browse Items (purple)
     * Claim Your Item (green)
3. Hover over each action card
4. **VERIFY**: Cards have smooth hover animations
5. Click each action card
6. **VERIFY**: Each navigates to correct page
7. Scroll down to "How It Works" section
8. **VERIFY**: 3 simple steps are shown
9. Scroll to Features section
10. **VERIFY**: "AI Protection" feature is highlighted

---

### 5. Test User Dashboard Integration

1. Login as a regular user (not admin)
2. Navigate to dashboard
3. **VERIFY** dashboard shows:
   - Your reported lost items
   - Your reported found items
   - Your pending claims
   - Recent activity

4. Click "Report Lost Item" from dashboard
5. Submit a new lost item report
6. **VERIFY**: Success message displays
7. Click "Go to Dashboard"
8. **VERIFY**: New item appears in "Your Lost Items" section

---

### 6. Admin Testing (Claim Review)

1. Login as admin at http://127.0.0.1:5000/admin/login
   - Username: admin
   - Password: admin123

2. Navigate to "Claim Requests" section

3. **VERIFY** each claim displays:
   - Verification question answers
   - Proof description
   - Proof image (if uploaded)
   - Risk level badge (color-coded)

4. Review a High Risk claim
5. **VERIFY**: Red warning badge is displayed
6. Check verification answers for completeness

7. Approve or reject claims based on verification quality

---

## Known Issues to Watch For

1. **Image Upload**: Ensure file size is reasonable (< 5MB)
2. **Form Validation**: All required fields must be filled
3. **Session Timeout**: If logged out, redirects to login page
4. **Browser Compatibility**: Test on Chrome/Edge (Tailwind CSS support)

---

## Test Data Available

- **Users**: 4 test users (IDs 1-4)
- **Lost Items**: 4 items already in database
- **Found Items**: 3 items already in database
- **Claims**: 2 existing pending claims

---

## Reporting Issues

If you encounter any bugs or unexpected behavior:

1. Note the exact URL where the issue occurred
2. Record the steps to reproduce
3. Check the browser console for JavaScript errors (F12 → Console tab)
4. Check the terminal running Flask for Python errors
5. Take a screenshot if visual issue

---

## Next Features to Test (Coming Soon)

- [ ] Image preview before upload
- [ ] Match suggestions (based on AI similarity)
- [ ] Real-time notifications for claims
- [ ] Advanced search filters
- [ ] Mobile responsive design improvements

---

## Success Criteria

✅ All report forms show success messages  
✅ AI images are rejected with clear error messages  
✅ Claim verification requires detailed answers  
✅ Risk levels calculate correctly  
✅ Landing page is intuitive and user-friendly  
✅ No crashes or Python errors during testing  
✅ Database updates correctly for all operations  

---

**Server URL**: http://127.0.0.1:5000  
**Admin Login**: admin / admin123  
**Test User**: testuser / password123  

Happy Testing! 🎉
