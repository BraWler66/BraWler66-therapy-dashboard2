# Therapy Dashboard

A modern, AI-powered therapy management platform with separate admin and user portals.

## Features

### Admin Features
- Secure admin account creation with access codes
- User management (create, view, update, deactivate)
- Dashboard analytics and statistics
- Session monitoring across all users
- Activity logs and reporting

### User Features
- ChatGPT-inspired conversation interface
- Text and audio message support
- Session history management
- AI-powered therapy conversations
- Downloadable PDF reports with analysis

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: Zustand
- **HTTP Client**: Axios
- **3D Graphics**: Spline
- **UI Components**: Custom components with Radix UI patterns
- **Notifications**: React Hot Toast

## Color Theme

The application uses a professional black, white, and space gray color scheme:
- Primary: Black (#000000)
- Secondary: Space Gray (#1F2937)
- Accent: White (#FFFFFF)
- Text: White on dark backgrounds

## Getting Started

### Prerequisites

- Node.js 18+ installed
- Backend API running (see backend setup)

### Installation

1. Clone the repository:
```bash
git clone <your-repo-url>
cd therapy-dashboard
```

2. Install dependencies:
```bash
npm install
```

3. Create environment file:
```bash
cp .env.local.example .env.local
```

4. Update the API URL in `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

5. Run the development server:
```bash
npm run dev
```

6. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Deployment on Vercel

### Deploy to Vercel

1. Push your code to GitHub

2. Import your repository in Vercel:
   - Go to [vercel.com](https://vercel.com)
   - Click "New Project"
   - Import your GitHub repository

3. Configure environment variables:
   - Add `NEXT_PUBLIC_API_URL` with your production backend URL

4. Deploy!

### Environment Variables

Set these in Vercel dashboard:

```
NEXT_PUBLIC_API_URL=https://your-backend-api.com
```

## Project Structure

```
therapy-dashboard/
├── app/
│   ├── admin/
│   │   ├── dashboard/          # Admin dashboard
│   │   └── users/              # User management
│   ├── user/
│   │   └── dashboard/          # User chat interface
│   ├── login/                  # Login page with Spline
│   ├── layout.tsx              # Root layout
│   ├── page.tsx                # Home (redirects)
│   └── globals.css             # Global styles
├── components/
│   └── ui/                     # Reusable UI components
├── lib/
│   ├── api.ts                  # API configuration
│   ├── store.ts                # Zustand stores
│   ├── types.ts                # TypeScript types
│   └── utils.ts                # Utility functions
└── public/                     # Static assets
```

## API Endpoints Used

### Admin Endpoints
- `POST /api/v1/dashboard/admin/verify-code` - Verify access code
- `POST /api/v1/dashboard/admin/login` - Admin login
- `POST /api/v1/dashboard/admin/users/create` - Create user
- `GET /api/v1/dashboard/admin/users` - List all users
- `GET /api/v1/dashboard/admin/stats` - Dashboard statistics

### User Endpoints
- `POST /api/v1/dashboard/user/login` - User login
- `POST /api/v1/dashboard/sessions/create` - Create session
- `GET /api/v1/dashboard/sessions/my-sessions` - Get user sessions
- `POST /api/v1/dashboard/chat/message` - Send text message
- `POST /api/v1/dashboard/chat/audio` - Send audio message
- `POST /api/v1/dashboard/sessions/{id}/report` - Generate report
- `GET /api/v1/dashboard/reports/{id}/download` - Download report

## User Flows

### Admin Flow
1. Click "Create Admin Account" on login page
2. Enter access code (provided by system administrator)
3. Save generated credentials (shown once!)
4. Login with credentials
5. Create user accounts
6. Monitor system activity and statistics

### User Flow
1. Login with credentials provided by admin
2. Create new therapy session
3. Chat with AI therapist (text or audio)
4. Generate report when session is complete
5. Download PDF report with analysis

## Key Features

### 3D Login Experience
The login page features an interactive 3D model powered by Spline, creating an engaging first impression.

### Real-time Chat
ChatGPT-inspired interface with smooth animations and instant message delivery.

### Audio Support
Users can send voice messages which are automatically transcribed and processed.

### Comprehensive Reports
AI-generated reports include:
- Conversation summary
- Underlying cause analysis
- Therapy tags
- Session statistics

### Admin Analytics
Real-time dashboard showing:
- Total users and sessions
- Active sessions
- Report generation stats
- Most active users

## Development

### Run Development Server
```bash
npm run dev
```

### Build for Production
```bash
npm run build
npm start
```

### Lint Code
```bash
npm run lint
```

## Troubleshooting

### API Connection Issues
- Ensure backend is running
- Check `NEXT_PUBLIC_API_URL` in `.env.local`
- Verify CORS is enabled on backend

### Spline Model Not Loading
- Check internet connection
- Verify Spline URL is accessible
- Ensure browser supports WebGL

### Authentication Issues
- Clear browser localStorage
- Check token expiration
- Verify credentials are correct

## Support

For issues or questions, please contact the development team or open an issue in the repository.

## License

Proprietary - All rights reserved
