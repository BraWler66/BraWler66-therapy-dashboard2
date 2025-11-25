# Quick Reference Card

## 🚀 Quick Start (5 Minutes)

```bash
cd therapy-dashboard
npm install
cp .env.local.example .env.local
# Edit .env.local with your backend URL
npm run dev
# Open http://localhost:3000
```

## 🔑 Essential Commands

| Command | Purpose |
|---------|---------|
| `npm install` | Install dependencies |
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm start` | Run production build |
| `npm run lint` | Check code quality |
| `vercel` | Deploy to Vercel |

## 📁 Key Files

| File | Purpose |
|------|---------|
| `.env.local` | Environment variables |
| `app/login/page.tsx` | Login page with 3D model |
| `app/admin/dashboard/page.tsx` | Admin dashboard |
| `app/user/dashboard/page.tsx` | User chat interface |
| `lib/api.ts` | API configuration |
| `lib/store.ts` | State management |
| `lib/types.ts` | TypeScript types |

## 🌐 API Endpoints Quick Reference

### Admin
- `POST /api/v1/dashboard/admin/verify-code` - Verify access code
- `POST /api/v1/dashboard/admin/login` - Admin login
- `POST /api/v1/dashboard/admin/users/create` - Create user
- `GET /api/v1/dashboard/admin/users` - List users
- `GET /api/v1/dashboard/admin/stats` - Get statistics

### User
- `POST /api/v1/dashboard/user/login` - User login
- `POST /api/v1/dashboard/sessions/create` - New session
- `POST /api/v1/dashboard/chat/message` - Send message
- `POST /api/v1/dashboard/chat/audio` - Send audio
- `GET /api/v1/dashboard/reports/{id}/download` - Download report

## 🎨 Color Theme

```css
Black: #000000
White: #FFFFFF
Space Gray: #1F2937
Gray 800: #1E293B
Gray 900: #0F172A
```

## 🔧 Environment Variables

```env
NEXT_PUBLIC_API_URL=https://your-backend-api.com
```

## 📱 Responsive Breakpoints

```
Mobile: 375px+
Tablet: 768px+
Laptop: 1366px+
Desktop: 1920px+
```

## 🔐 User Flow

### Admin
1. Create account with access code
2. Save credentials (shown once!)
3. Login
4. Create users
5. Monitor dashboard

### User
1. Login with admin credentials
2. Create session
3. Chat with AI
4. Generate report
5. Download PDF

## 🐛 Quick Troubleshooting

| Issue | Fix |
|-------|-----|
| API connection error | Check `.env.local` URL |
| Auth failed | Clear localStorage, re-login |
| Build error | `rm -rf node_modules && npm install` |
| 3D not loading | Check internet, WebGL support |
| Page not found | Check route in `app/` folder |

## 📊 Component Import Patterns

```typescript
// UI Components
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card } from '@/components/ui/Card';

// API & State
import { apiClient, API_ENDPOINTS } from '@/lib/api';
import { useAuthStore, useChatStore } from '@/lib/store';

// Utils
import { cn, formatDate } from '@/lib/utils';

// Types
import { User, Session, Message } from '@/lib/types';
```

## 🚢 Deploy to Vercel

```bash
# One-time setup
npm install -g vercel
vercel login

# Deploy
vercel

# Deploy to production
vercel --prod
```

## 📝 Common Tasks

### Add New Page
1. Create `app/your-page/page.tsx`
2. Add to navigation
3. Test routing

### Add API Endpoint
1. Add to `lib/api.ts` in `API_ENDPOINTS`
2. Use with `apiClient.get()` or `.post()`
3. Handle response

### Style Component
```typescript
className="bg-gray-900 text-white hover:bg-gray-800"
```

### Add State
```typescript
// In lib/store.ts
export const useYourStore = create((set) => ({
  data: null,
  setData: (data) => set({ data }),
}));
```

## 🔍 Debug Checklist

- [ ] Check browser console
- [ ] Check network tab
- [ ] Verify API response
- [ ] Check localStorage
- [ ] Verify environment variables
- [ ] Check Vercel logs

## 📚 Documentation Files

1. `README.md` - Overview
2. `SETUP_GUIDE.md` - Detailed setup
3. `DEPLOYMENT.md` - Deploy instructions
4. `PROJECT_SUMMARY.md` - Architecture
5. This file - Quick reference

## 🎯 Testing Checklist

- [ ] Admin create account
- [ ] Admin login
- [ ] Create user
- [ ] User login
- [ ] Send message
- [ ] Upload audio
- [ ] Generate report
- [ ] Download report

## 💡 Pro Tips

1. Use TypeScript strict mode
2. Always type API responses
3. Handle loading states
4. Show error messages
5. Test on mobile
6. Monitor Vercel analytics
7. Keep dependencies updated
8. Use Git branches
9. Write meaningful commits
10. Backup `.env.local`

## 🆘 Emergency Fixes

### Reset Everything
```bash
rm -rf node_modules package-lock.json .next
npm install
npm run dev
```

### Clear Browser Data
1. Open DevTools (F12)
2. Application → Storage
3. Clear Site Data
4. Refresh page

### Redeploy on Vercel
```bash
vercel --force
```

## 📞 Get Help

1. Check docs above
2. Review error messages
3. Search GitHub issues
4. Check Vercel logs
5. Contact dev team

---

**Keep this card handy for quick reference!**

Print or bookmark for easy access during development.
