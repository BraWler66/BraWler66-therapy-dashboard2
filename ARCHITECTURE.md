# Architecture Diagram

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                           │
│                                                                   │
│  ┌──────────────┐              ┌──────────────┐                 │
│  │  Login Page  │              │ Admin Portal │                 │
│  │  (3D Spline) │              │              │                 │
│  │              │─────┬────────│ • Dashboard  │                 │
│  │ • Admin      │     │        │ • Users      │                 │
│  │ • User       │     │        │ • Sessions   │                 │
│  └──────────────┘     │        │ • Analytics  │                 │
│                       │        └──────────────┘                 │
│                       │                                          │
│                       │        ┌──────────────┐                 │
│                       │        │ User Portal  │                 │
│                       └────────│              │                 │
│                                │ • Chat UI    │                 │
│                                │ • Sessions   │                 │
│                                │ • Reports    │                 │
│                                └──────────────┘                 │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │
                              │ HTTP/HTTPS
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      NEXT.JS APPLICATION                         │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   API Layer  │  │    State     │  │  Components  │          │
│  │              │  │  Management  │  │              │          │
│  │ • Axios      │  │              │  │ • Button     │          │
│  │ • Endpoints  │  │ • Zustand    │  │ • Input      │          │
│  │ • Auth       │  │ • Auth Store │  │ • Card       │          │
│  │ • Interceptor│  │ • Chat Store │  │ • Custom UI  │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │
                              │ REST API
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND API (FastAPI)                       │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │    Admin     │  │     User     │  │   Therapy    │          │
│  │  Endpoints   │  │  Endpoints   │  │   Services   │          │
│  │              │  │              │  │              │          │
│  │ • Verify     │  │ • Login      │  │ • Whisper    │          │
│  │ • Create     │  │ • Sessions   │  │ • Mistral    │          │
│  │ • Manage     │  │ • Chat       │  │ • DeepSeek   │          │
│  │ • Stats      │  │ • Reports    │  │ • ElevenLabs │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         DATABASE                                 │
│                                                                   │
│  • Users                                                         │
│  • Admins                                                        │
│  • Sessions                                                      │
│  • Messages                                                      │
│  • Reports                                                       │
│  • Activity Logs                                                 │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Authentication Flow

### Admin Authentication
```
┌─────────┐
│  Admin  │
└────┬────┘
     │
     │ 1. Enter Access Code
     ▼
┌─────────────────────┐
│  Verify Access Code │
└──────────┬──────────┘
           │
           │ 2. Generate Credentials
           ▼
┌─────────────────────┐
│   Save Username &   │
│      Password       │
└──────────┬──────────┘
           │
           │ 3. Login with Credentials
           ▼
┌─────────────────────┐
│   Generate JWT      │
│      Token          │
└──────────┬──────────┘
           │
           │ 4. Access Admin Portal
           ▼
┌─────────────────────┐
│  Admin Dashboard    │
└─────────────────────┘
```

### User Authentication
```
┌─────────┐
│  User   │
└────┬────┘
     │
     │ 1. Enter Credentials
     │    (provided by admin)
     ▼
┌─────────────────────┐
│   Verify Login      │
└──────────┬──────────┘
           │
           │ 2. Generate JWT Token
           ▼
┌─────────────────────┐
│  Access User Portal │
└─────────────────────┘
```

## Chat Flow

```
┌──────────┐
│   User   │
└────┬─────┘
     │
     │ 1. Create Session
     ▼
┌──────────────────────┐
│   New Session ID     │
└──────────┬───────────┘
           │
           │ 2. Send Message (Text/Audio)
           ▼
┌──────────────────────┐
│  Process Message     │
│  • Transcribe (audio)│
│  • Send to Mistral   │
│  • Refine w/DeepSeek │
└──────────┬───────────┘
           │
           │ 3. Return Response
           ▼
┌──────────────────────┐
│  Display in Chat     │
└──────────┬───────────┘
           │
           │ 4. Continue Conversation
           │    OR
           │ 5. Generate Report
           ▼
┌──────────────────────┐
│  • Analyze Session   │
│  • Generate PDF      │
│  • Download Report   │
└──────────────────────┘
```

## Data Flow

### User Creation Flow
```
Admin                     Backend                    Database
  │                          │                          │
  │ 1. Create User           │                          │
  │─────────────────────────>│                          │
  │                          │ 2. Generate Credentials  │
  │                          │                          │
  │                          │ 3. Store User            │
  │                          │─────────────────────────>│
  │                          │                          │
  │                          │ 4. Return Credentials    │
  │<─────────────────────────│                          │
  │                          │                          │
  │ 5. Display to Admin      │                          │
  │    (copy & share)        │                          │
  │                          │                          │
```

### Chat Message Flow
```
User                     Frontend                   Backend                  AI Services
  │                         │                          │                          │
  │ 1. Type Message         │                          │                          │
  │────────────────────────>│                          │                          │
  │                         │ 2. Send to Backend       │                          │
  │                         │─────────────────────────>│                          │
  │                         │                          │ 3. Process with Mistral  │
  │                         │                          │─────────────────────────>│
  │                         │                          │                          │
  │                         │                          │ 4. Refine with DeepSeek  │
  │                         │                          │<─────────────────────────│
  │                         │                          │─────────────────────────>│
  │                         │                          │                          │
  │                         │ 5. Return Response       │                          │
  │                         │<─────────────────────────│                          │
  │ 6. Display Response     │                          │                          │
  │<────────────────────────│                          │                          │
  │                         │                          │                          │
```

## Component Hierarchy

```
App
├── Layout
│   └── Providers
│       ├── Toast Provider
│       └── Query Provider
│
├── Login Page
│   ├── Spline 3D Model
│   ├── Login Form
│   │   ├── Type Selector (Admin/User)
│   │   ├── Username Input
│   │   ├── Password Input
│   │   └── Submit Button
│   └── Modals
│       ├── Access Code Modal
│       └── Credentials Display Modal
│
├── Admin Portal
│   ├── Sidebar Navigation
│   ├── Dashboard
│   │   ├── Stats Cards
│   │   ├── Active Users List
│   │   └── Quick Actions
│   ├── Users Management
│   │   ├── User List
│   │   ├── Search/Filter
│   │   └── Create User Modal
│   ├── Sessions View
│   │   ├── Session List
│   │   └── Filters
│   └── Analytics
│       ├── Activity Feed
│       └── Stats Summary
│
└── User Portal
    ├── Sidebar (Session History)
    ├── Chat Interface
    │   ├── Message List
    │   │   ├── User Messages
    │   │   └── Bot Messages
    │   └── Input Area
    │       ├── Text Input
    │       ├── Audio Upload
    │       └── Send Button
    └── Report Generation
        └── Download Modal
```

## State Management

```
Zustand Stores
├── Auth Store
│   ├── user
│   ├── userType
│   ├── isAuthenticated
│   ├── setUser()
│   └── logout()
│
├── Chat Store
│   ├── currentSession
│   ├── messages
│   ├── setCurrentSession()
│   ├── addMessage()
│   ├── clearMessages()
│   └── setMessages()
│
└── UI Store
    ├── sidebarOpen
    ├── toggleSidebar()
    └── setSidebarOpen()
```

## Folder Structure (Detailed)

```
therapy-dashboard/
│
├── app/                              # Next.js App Router
│   ├── admin/                        # Admin routes
│   │   ├── dashboard/                
│   │   │   └── page.tsx              # Main dashboard
│   │   ├── users/
│   │   │   └── page.tsx              # User management
│   │   ├── sessions/
│   │   │   └── page.tsx              # Sessions view
│   │   └── analytics/
│   │       └── page.tsx              # Analytics page
│   │
│   ├── user/                         # User routes
│   │   └── dashboard/
│   │       └── page.tsx              # Chat interface
│   │
│   ├── login/
│   │   └── page.tsx                  # Login page
│   │
│   ├── layout.tsx                    # Root layout
│   ├── page.tsx                      # Home (redirect)
│   └── globals.css                   # Global styles
│
├── components/
│   └── ui/                           # Reusable components
│       ├── Button.tsx
│       ├── Input.tsx
│       └── Card.tsx
│
├── lib/                              # Utilities
│   ├── api.ts                        # API config
│   ├── store.ts                      # State management
│   ├── types.ts                      # TypeScript types
│   └── utils.ts                      # Helpers
│
├── public/                           # Static files
│
└── Configuration files
    ├── .env.local                    # Environment vars
    ├── next.config.js                # Next.js config
    ├── tailwind.config.js            # Tailwind config
    ├── tsconfig.json                 # TypeScript config
    └── package.json                  # Dependencies
```

## Technology Stack Diagram

```
┌─────────────────────────────────────────────┐
│           Frontend Stack                    │
├─────────────────────────────────────────────┤
│                                             │
│  Framework:  Next.js 14                     │
│  Language:   TypeScript                     │
│  Styling:    Tailwind CSS                   │
│  State:      Zustand                        │
│  HTTP:       Axios                          │
│  3D:         Spline                         │
│  UI:         Custom Components              │
│  Icons:      Lucide React                   │
│  Toast:      React Hot Toast                │
│                                             │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│           Backend Stack                     │
├─────────────────────────────────────────────┤
│                                             │
│  Framework:  FastAPI                        │
│  AI:         Mistral + DeepSeek             │
│  Speech:     Whisper                        │
│  Voice:      ElevenLabs                     │
│  Database:   (Your choice)                  │
│  Auth:       JWT                            │
│                                             │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│         Deployment Stack                    │
├─────────────────────────────────────────────┤
│                                             │
│  Hosting:    Vercel                         │
│  CDN:        Vercel Edge Network            │
│  Analytics:  Vercel Analytics               │
│  Logs:       Vercel Logs                    │
│  Domain:     Custom domain support          │
│                                             │
└─────────────────────────────────────────────┘
```

## Security Architecture

```
┌─────────────────────────────────────────────┐
│         Security Layers                     │
├─────────────────────────────────────────────┤
│                                             │
│  1. HTTPS Encryption                        │
│     └─> All traffic encrypted               │
│                                             │
│  2. JWT Authentication                      │
│     ├─> Token-based auth                    │
│     ├─> Automatic expiration                │
│     └─> Refresh handling                    │
│                                             │
│  3. CORS Protection                         │
│     └─> Whitelist origins                   │
│                                             │
│  4. Input Validation                        │
│     ├─> Client-side validation              │
│     └─> Server-side validation              │
│                                             │
│  5. XSS Protection                          │
│     └─> React automatic escaping            │
│                                             │
│  6. Environment Variables                   │
│     └─> Secure credential storage           │
│                                             │
└─────────────────────────────────────────────┘
```

---

**Note**: This is a text-based representation. For visual diagrams, consider using tools like:
- draw.io
- Lucidchart
- Figma
- Mermaid.js
