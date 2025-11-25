# Download Issue Troubleshooting Guide

## Problem: "Failed to download" error when clicking download button

### Quick Fixes

#### 1. **Check if Report Was Generated First**

**The most common issue:** Trying to download before generating a report.

**Solution:**
1. Complete your therapy session (send at least a few messages)
2. Click "Generate Report" button first
3. Wait for success message
4. Then click download

---

#### 2. **Backend Not Responding**

**Check your backend API:**

```bash
# Test the backend endpoint directly
curl -X GET "http://your-backend/api/v1/dashboard/reports/{session_id}/download" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Common backend issues:**
- Backend server not running
- Report generation endpoint not implemented
- PDF generation library not installed
- Database doesn't have the report

---

#### 3. **CORS Issues**

**Symptoms:** 
- Download fails silently
- Console shows CORS error

**Fix in Backend:**
```python
# In your FastAPI backend
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-vercel-app.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

#### 4. **Check Browser Console**

Open Developer Tools (F12) and check:

**Console Tab:**
- Look for error messages
- Check if API call was made
- See the actual error details

**Network Tab:**
- Find the download request
- Check status code (should be 200)
- Check response type (should be PDF)
- Look at response headers

---

### Step-by-Step Debugging

#### Step 1: Verify Session Has Messages

```typescript
// The fixed code now checks:
if (messages.length === 0) {
  toast.error('Cannot generate report for empty session');
  return;
}
```

**User Action:** Send at least 3-4 messages before generating report.

---

#### Step 2: Generate Report First

**Before:**
```
User clicks Download → Fails ❌
```

**After (Correct):**
```
User completes session
  ↓
User clicks "Generate Report"
  ↓
Wait for "Report generated successfully!" message
  ↓
User clicks "Download" or report auto-downloads
  ↓
Success! ✅
```

---

#### Step 3: Check Backend Endpoint

The backend should have this endpoint implemented:

```python
@dashboard_router.get("/reports/{session_id}/download")
async def download_web_report(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Download report as PDF"""
    try:
        # Get report
        report = await db_manager.get_final_report(session_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        # Generate PDF
        from utils import generate_pdf_report
        pdf_data = await generate_pdf_report(report)
        
        return StreamingResponse(
            io.BytesIO(pdf_data),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=therapy_report_{session_id}.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
```

---

#### Step 4: Verify PDF Generation

**Backend needs a PDF library:**

```bash
# Install reportlab for PDF generation
pip install reportlab --break-system-packages
```

**Example PDF generator (add to backend utils.py):**

```python
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

async def generate_pdf_report(report_data):
    """Generate PDF from report data"""
    buffer = io.BytesIO()
    
    # Create PDF
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Add content
    y = height - 50
    
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y, "Therapy Session Report")
    y -= 30
    
    p.setFont("Helvetica", 12)
    p.drawString(50, y, f"Session ID: {report_data['session_id']}")
    y -= 20
    
    p.drawString(50, y, f"User: {report_data['user_name']}")
    y -= 30
    
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Conversation Summary:")
    y -= 20
    
    p.setFont("Helvetica", 10)
    # Add summary (wrap text if needed)
    summary = report_data.get('conversation_summary', 'No summary available')
    for line in summary.split('\n'):
        if y < 50:  # New page if needed
            p.showPage()
            y = height - 50
        p.drawString(50, y, line[:100])  # Limit line length
        y -= 15
    
    y -= 20
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Underlying Cause:")
    y -= 20
    
    p.setFont("Helvetica", 10)
    cause = report_data.get('underlying_cause', 'Not analyzed')
    p.drawString(50, y, cause[:100])
    
    p.save()
    
    pdf_data = buffer.getvalue()
    buffer.close()
    
    return pdf_data
```

---

### Frontend Error Messages Explained

The updated code now shows specific errors:

| Error Message | Meaning | Fix |
|--------------|---------|-----|
| "No active session" | No session selected | Create/select a session |
| "Report not found. Please generate a report first." | Report doesn't exist | Click "Generate Report" first |
| "You do not have permission to download this report." | Not your session | Login with correct account |
| "Download timeout. Please try again." | Took too long | Check network/backend |
| "Empty response received" | Backend sent no data | Check backend PDF generation |

---

### Test Backend Independently

**Create test script (test_download.py):**

```python
import requests

# Configuration
BASE_URL = "http://localhost:8000"
TOKEN = "your_jwt_token_here"
SESSION_ID = "your_session_id"

# Headers
headers = {
    "Authorization": f"Bearer {TOKEN}"
}

# Test 1: Generate report
print("Testing report generation...")
response = requests.post(
    f"{BASE_URL}/api/v1/dashboard/sessions/{SESSION_ID}/report",
    headers=headers,
    json={"include_conversation": True}
)
print(f"Generate Report Status: {response.status_code}")
print(f"Response: {response.json()}")

# Test 2: Download report
print("\nTesting report download...")
response = requests.get(
    f"{BASE_URL}/api/v1/dashboard/reports/{SESSION_ID}/download",
    headers=headers
)
print(f"Download Status: {response.status_code}")
print(f"Content-Type: {response.headers.get('content-type')}")
print(f"Content-Length: {len(response.content)} bytes")

# Save PDF
if response.status_code == 200:
    with open("test_report.pdf", "wb") as f:
        f.write(response.content)
    print("✅ PDF saved as test_report.pdf")
else:
    print(f"❌ Error: {response.text}")
```

**Run test:**
```bash
python test_download.py
```

---

### Browser-Specific Issues

#### Chrome
- Check if download was blocked
- Look for download bar at bottom
- Check chrome://settings/content/pdfDocuments

#### Firefox
- Check if popup was blocked
- Verify PDF viewer settings
- Check about:config → pdfjs.disabled

#### Safari
- Check download preferences
- Verify pop-up blocker settings
- Check Safari → Preferences → Websites → Downloads

---

### Quick Checklist

Before reporting the issue, verify:

- [ ] Backend server is running
- [ ] Session has messages (3+ exchanges)
- [ ] Clicked "Generate Report" first
- [ ] Saw success message
- [ ] Waited 2-3 seconds after generation
- [ ] Browser console shows no errors
- [ ] Network tab shows 200 response
- [ ] Token is valid (not expired)
- [ ] User has permission to access session
- [ ] PDF generation library installed on backend
- [ ] Backend endpoint implemented correctly
- [ ] CORS configured properly

---

### Still Not Working?

#### Temporary Workaround

If download keeps failing, try manual download:

1. Open browser DevTools (F12)
2. Go to Network tab
3. Click download button
4. Find the request in Network tab
5. Right-click → Copy → Copy as cURL
6. Run cURL command in terminal
7. Save output to file

**Or use this JavaScript in console:**

```javascript
// Get current session ID
const sessionId = "your_session_id_here";

// Make request
fetch(`/api/v1/dashboard/reports/${sessionId}/download`, {
  headers: {
    'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
  }
})
.then(res => res.blob())
.then(blob => {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `report_${sessionId}.pdf`;
  a.click();
});
```

---

### Contact Support

If still not working, provide:

1. Browser console errors (screenshot)
2. Network tab details (screenshot)
3. Backend logs
4. Steps to reproduce
5. Browser and OS version
6. Whether report generation succeeded

---

## Summary of Fixes Applied

The code has been updated with:

✅ Better error messages
✅ Loading states during download
✅ Check for empty sessions
✅ Explicit blob type for PDF
✅ Timeout handling (30 seconds)
✅ Proper cleanup of URLs
✅ Detailed error logging
✅ Response validation
✅ Status code checking

**The main change:** The app now provides much clearer error messages to help identify the exact problem!
