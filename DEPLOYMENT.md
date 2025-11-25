# Vercel Deployment Guide

## Quick Deploy to Vercel

### Option 1: Deploy via Vercel CLI (Recommended)

1. Install Vercel CLI:
```bash
npm install -g vercel
```

2. Navigate to project directory:
```bash
cd therapy-dashboard
```

3. Login to Vercel:
```bash
vercel login
```

4. Deploy:
```bash
vercel
```

5. Follow the prompts:
   - Set up and deploy? **Yes**
   - Which scope? Select your account
   - Link to existing project? **No**
   - Project name? **therapy-dashboard** (or your choice)
   - Directory? **./** (current directory)
   - Override settings? **No**

6. Set environment variables in Vercel dashboard:
   - Go to your project settings
   - Navigate to Environment Variables
   - Add: `NEXT_PUBLIC_API_URL` = `your-backend-url`

7. Redeploy to apply environment variables:
```bash
vercel --prod
```

### Option 2: Deploy via Vercel Website

1. **Push to GitHub**:
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin <your-github-repo-url>
git push -u origin main
```

2. **Import to Vercel**:
   - Go to [vercel.com](https://vercel.com)
   - Click "New Project"
   - Import your GitHub repository
   - Vercel will auto-detect Next.js

3. **Configure Project**:
   - Framework Preset: **Next.js** (auto-detected)
   - Root Directory: **./**
   - Build Command: `npm run build` (default)
   - Output Directory: `.next` (default)
   - Install Command: `npm install` (default)

4. **Add Environment Variables**:
   ```
   NEXT_PUBLIC_API_URL=https://your-backend-api.com
   ```

5. **Deploy**: Click "Deploy"

## Environment Variables

### Required Variables

```env
NEXT_PUBLIC_API_URL=https://your-backend-api.com
```

### How to Add in Vercel

1. Go to your project in Vercel dashboard
2. Click on "Settings"
3. Click on "Environment Variables"
4. Add each variable:
   - Name: `NEXT_PUBLIC_API_URL`
   - Value: Your backend API URL
   - Environment: Production, Preview, Development (select all)
5. Click "Save"
6. Redeploy your application

## Custom Domain

### Add Custom Domain

1. Go to your project in Vercel
2. Click on "Settings" → "Domains"
3. Enter your domain name
4. Follow DNS configuration instructions
5. Wait for DNS propagation (can take up to 48 hours)

### Domain Configuration Example

For domain: `therapy.example.com`

Add these DNS records at your domain provider:
```
Type: A
Name: therapy
Value: 76.76.21.21

Type: AAAA
Name: therapy
Value: 2606:4700:10::6816:15d5
```

Or use CNAME:
```
Type: CNAME
Name: therapy
Value: cname.vercel-dns.com
```

## Build Configuration

### Next.js Config

The project uses default Next.js 14 configuration:
- **Build Command**: `next build`
- **Dev Command**: `next dev`
- **Start Command**: `next start`

### Build Settings in Vercel

```
Framework Preset: Next.js
Build Command: npm run build
Output Directory: .next
Install Command: npm install
Development Command: npm run dev
```

## Troubleshooting

### Build Fails

**Issue**: Build fails with module not found errors

**Solution**:
1. Ensure all dependencies are in `package.json`
2. Delete `node_modules` and `package-lock.json`
3. Run `npm install` again
4. Try deploying again

### Environment Variables Not Working

**Issue**: API calls fail or show undefined

**Solution**:
1. Ensure variables start with `NEXT_PUBLIC_` for client-side access
2. Redeploy after adding variables
3. Check browser console for the actual variable values

### API Connection Issues

**Issue**: Cannot connect to backend API

**Solution**:
1. Verify backend URL is correct
2. Ensure backend allows CORS from your Vercel domain
3. Check backend is accessible from internet
4. Verify HTTPS is used for production

### Spline 3D Model Not Loading

**Issue**: 3D model doesn't appear on login page

**Solution**:
1. Check internet connection
2. Verify Spline URL is accessible
3. Check browser console for WebGL errors
4. Ensure browser supports WebGL

## Performance Optimization

### Already Implemented

- ✅ Dynamic imports for Spline (reduces initial load)
- ✅ Image optimization with Next.js Image component
- ✅ Automatic code splitting
- ✅ Tree shaking
- ✅ Minification

### Recommended

1. **Enable Analytics**:
   - Go to project settings
   - Enable Vercel Analytics
   - Monitor Core Web Vitals

2. **Set up Monitoring**:
   - Enable Vercel Logs
   - Monitor API response times
   - Track error rates

## Continuous Deployment

Once connected to GitHub, Vercel will automatically:
- Deploy every push to `main` branch to production
- Create preview deployments for pull requests
- Run build checks on commits

### Deployment Workflow

```
Developer pushes to GitHub
    ↓
Vercel detects changes
    ↓
Builds the application
    ↓
Runs tests (if configured)
    ↓
Deploys to production/preview
    ↓
Sends deployment notification
```

## Production Checklist

Before going live:

- [ ] Environment variables configured
- [ ] Backend API is live and accessible
- [ ] CORS configured on backend
- [ ] Custom domain added (if applicable)
- [ ] SSL certificate active (automatic with Vercel)
- [ ] Admin access codes generated
- [ ] Test admin account creation
- [ ] Test user login
- [ ] Test chat functionality
- [ ] Test report generation
- [ ] Monitor initial traffic

## Support

For Vercel-specific issues:
- [Vercel Documentation](https://vercel.com/docs)
- [Next.js Documentation](https://nextjs.org/docs)
- [Vercel Community](https://github.com/vercel/vercel/discussions)

For application issues:
- Check application logs in Vercel dashboard
- Review browser console errors
- Verify API endpoint responses
