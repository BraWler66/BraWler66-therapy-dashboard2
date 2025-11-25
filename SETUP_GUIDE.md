# Therapy Dashboard - Complete Setup Guide

## 🎯 Project Overview

A modern, professional therapy management platform with:
- **Admin Portal**: User management, analytics, monitoring
- **User Portal**: ChatGPT-inspired therapy chat interface
- **3D Experience**: Spline-powered interactive login
- **Color Theme**: Black, White, Space Gray
- **Deployment**: Optimized for Vercel

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Development](#development)
5. [Deployment](#deployment)
6. [Usage Guide](#usage-guide)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software
- **Node.js**: v18.0 or higher
- **npm**: v9.0 or higher (comes with Node.js)
- **Git**: For version control

### Backend Requirements
- Your FastAPI backend must be running
- Backend URL must be accessible
- All API endpoints from the document must be implemented

### Accounts Needed
- **GitHub Account**: For version control
- **Vercel Account**: For deployment (free tier available)

## Installation

### Step 1: Extract Project

```bash
# Navigate to where you extracted the files
cd therapy-dashboard
```

### Step 2: Install Dependencies

```bash
npm install
```

This will install:
- Next.js 14
- React 18
- TypeScript
- Tailwind CSS
- Spline
- Axios
- Zustand
- All other dependencies

### Step 3: Create Environment File

```bash
cp .env.local.example .env.local
```

Edit `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Important**: Change this URL to your backend API address!

## Configuration

### Backend API Setup

Ensure your backend has these endpoints implemented:

#### Admin Endpoints
- `POST /api/v1/dashboard/admin/verify-code`
- `POST /api/v1/dashboard/admin/login`
- `POST /api/v1/dashboard/admin/users/create`
- `GET /api/v1/dashboard/admin/users`
- `GET /api/v1/dashboard/admin/users/{user_id}`
- `PUT /api/v1/dashboard/admin/users/{user_id}`
- `DELETE /api/v1/dashboard/admin/users/{user_id}`
- `GET /api/v1/dashboard/admin/stats`
- `GET /api/v1/dashboard/admin/activity`
- `GET /api/v1/dashboard/admin/sessions`

#### User Endpoints
- `POST /api/v1/dashboard/user/login`
- `POST /api/v1/dashboard/sessions/create`
- `GET /api/v1/dashboard/sessions/my-sessions`
- `POST /api/v1/dashboard/chat/message`
- `POST /api/v1/dashboard/chat/audio`
- `POST /api/v1/dashboard/sessions/{id}/report`
- `GET /api/v1/dashboard/reports/{id}/download`

### CORS Configuration

Your backend must allow requests from your frontend URL:

```python
# In your FastAPI app
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-vercel-domain.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Development

### Start Development Server

```bash
npm run dev
```

The app will run at `http://localhost:3000`

### Development Workflow

1. Make changes to code
2. Save files (hot reload is automatic)
3. Test in browser
4. Check console for errors

### Useful Commands

```bash
# Run development server
npm run dev

# Build for production
npm run build

# Start production server locally
npm run start

# Run linter
npm run lint
```

## Deployment

### Deploy to Vercel (Recommended)

#### Quick Deploy

```bash
# Install Vercel CLI
npm install -g vercel

# Login
vercel login

# Deploy
vercel
```

#### Via GitHub (Easier for Beginners)

1. **Push to GitHub**:
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/therapy-dashboard.git
git push -u origin main
```

2. **Connect to Vercel**:
   - Go to [vercel.com](https://vercel.com)
   - Click "New Project"
   - Import your GitHub repository
   - Vercel auto-detects Next.js

3. **Add Environment Variable**:
   - In project settings
   - Add `NEXT_PUBLIC_API_URL`
   - Set to your production backend URL

4. **Deploy**: Click "Deploy"

### Post-Deployment

1. Test all functionality
2. Verify API connections
3. Test admin account creation
4. Test user login and chat
5. Test report generation

## Usage Guide

### For Administrators

#### 1. Initial Setup

**Create Admin Account:**
1. Go to login page
2. Click "Create Admin Account"
3. Enter your access code (from backend configuration)
4. **SAVE THE GENERATED CREDENTIALS** (shown only once!)
5. Login with generated credentials

#### 2. Dashboard Overview

After logging in, you'll see:
- Total users count
- Active sessions
- Reports generated
- Download statistics
- Most active users

#### 3. User Management

**Create New User:**
1. Click "Create User" button
2. Fill in user information:
   - Name (required)
   - Email (optional)
   - Phone (optional)
   - Notes (optional)
3. Click "Create User"
4. **COPY AND SHARE CREDENTIALS** with the user

**Manage Users:**
- View all users in the Users page
- See session history for each user
- Deactivate users if needed
- View user statistics

#### 4. Monitor Sessions

- View all active sessions
- See session details
- Check which users have generated reports
- Monitor system activity

### For Users

#### 1. Login

1. Go to login page
2. Enter credentials provided by admin
3. Click "Sign In"

#### 2. Start Therapy Session

**Create New Session:**
1. Click "New Chat" button
2. Session is created automatically

**Send Messages:**
- Type message and press Enter
- OR click microphone icon to upload audio
- Bot responds automatically

#### 3. Generate Report

**After completing session:**
1. Click "Generate Report" button
2. Wait for analysis to complete
3. Download PDF report

#### 4. View Session History

- All past sessions appear in sidebar
- Click any session to view history
- Download previous reports

## Features in Detail

### 3D Login Experience
- Interactive Spline model on login page
- Responsive design
- Smooth animations

### Real-time Chat
- Instant message delivery
- Message history
- Audio message support
- Typing indicators

### Report Generation
- AI-powered analysis
- Conversation summary
- Underlying cause identification
- Therapy tags
- Session statistics
- Downloadable PDF

### Admin Dashboard
- Real-time statistics
- User activity monitoring
- Session tracking
- Analytics and insights

## Troubleshooting

### Common Issues

#### 1. "Cannot connect to API"

**Problem**: Frontend can't reach backend

**Solutions**:
- Verify backend is running
- Check `NEXT_PUBLIC_API_URL` in `.env.local`
- Ensure CORS is configured on backend
- Check firewall settings

#### 2. "Invalid token" or "Unauthorized"

**Problem**: Authentication issues

**Solutions**:
- Clear browser localStorage
- Login again
- Check token hasn't expired
- Verify credentials are correct

#### 3. Spline Model Not Loading

**Problem**: 3D model doesn't appear

**Solutions**:
- Check internet connection
- Verify WebGL is supported
- Clear browser cache
- Try different browser

#### 4. Build Errors

**Problem**: `npm run build` fails

**Solutions**:
```bash
# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Next.js cache
rm -rf .next

# Try building again
npm run build
```

#### 5. Slow Performance

**Problem**: App is slow

**Solutions**:
- Check backend response times
- Enable Vercel Analytics
- Optimize images
- Check network tab in DevTools

### Getting Help

1. Check browser console for errors
2. Check Vercel deployment logs
3. Verify all environment variables
4. Test backend endpoints directly
5. Check CORS configuration

## Project Structure

```
therapy-dashboard/
├── app/                          # Next.js App Router
│   ├── admin/                    # Admin portal pages
│   │   ├── dashboard/            # Main admin dashboard
│   │   ├── users/                # User management
│   │   ├── sessions/             # Session monitoring
│   │   └── analytics/            # Analytics page
│   ├── user/                     # User portal pages
│   │   └── dashboard/            # Chat interface
│   ├── login/                    # Login page (with Spline)
│   ├── layout.tsx                # Root layout
│   ├── page.tsx                  # Home page
│   └── globals.css               # Global styles
├── components/                   # Reusable components
│   └── ui/                       # UI components
│       ├── Button.tsx
│       ├── Input.tsx
│       └── Card.tsx
├── lib/                          # Utilities and config
│   ├── api.ts                    # API configuration
│   ├── store.ts                  # State management
│   ├── types.ts                  # TypeScript types
│   └── utils.ts                  # Utility functions
├── public/                       # Static files
├── .env.local.example            # Environment template
├── next.config.js                # Next.js config
├── tailwind.config.js            # Tailwind config
├── tsconfig.json                 # TypeScript config
├── package.json                  # Dependencies
├── README.md                     # Documentation
└── DEPLOYMENT.md                 # Deployment guide
```

## API Integration

### Making API Calls

The project uses Axios with automatic token handling:

```typescript
import { apiClient, API_ENDPOINTS } from '@/lib/api';

// Example: Fetch users
const response = await apiClient.get(API_ENDPOINTS.ADMIN_GET_USERS);
const users = response.data;

// Example: Create user
const response = await apiClient.post(
  API_ENDPOINTS.ADMIN_CREATE_USER,
  { name: 'John Doe', email: 'john@example.com' }
);
```

### Authentication

Tokens are automatically:
- Added to requests
- Stored in localStorage
- Removed on 401 errors
- Redirected to login on expiry

## Security Best Practices

1. **Environment Variables**:
   - Never commit `.env.local` to Git
   - Use different values for dev/prod
   - Rotate secrets regularly

2. **Authentication**:
   - Tokens expire after set time
   - Secure token storage
   - Automatic logout on invalid token

3. **API Security**:
   - Always use HTTPS in production
   - Validate all inputs
   - Implement rate limiting on backend

## Performance Tips

1. **Image Optimization**:
   - Use Next.js Image component
   - Compress images before upload
   - Use appropriate formats

2. **Code Splitting**:
   - Already implemented via Next.js
   - Dynamic imports for heavy components
   - Lazy loading where appropriate

3. **Caching**:
   - Vercel Edge Network caching
   - Browser caching headers
   - API response caching

## Customization

### Change Colors

Edit `app/globals.css`:
```css
:root {
  --background: 0 0% 100%;
  --foreground: 0 0% 3.9%;
  /* Add your custom colors */
}
```

### Change Spline Model

Edit `app/login/page.tsx`:
```tsx
<Spline scene="your-spline-url-here" />
```

### Add New Pages

1. Create folder in `app/`
2. Add `page.tsx` file
3. Use existing components
4. Add to navigation

## Support & Maintenance

### Regular Tasks

- Monitor Vercel analytics
- Check error logs
- Update dependencies monthly
- Review user feedback
- Backup database regularly

### Updates

```bash
# Check for updates
npm outdated

# Update all packages
npm update

# Or update specific package
npm update package-name
```

## License

Proprietary - All rights reserved

---

**Need Help?** Check the troubleshooting section or contact your development team.

**Ready to Deploy?** See `DEPLOYMENT.md` for detailed deployment instructions.
