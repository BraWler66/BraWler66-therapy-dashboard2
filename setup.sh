#!/bin/bash

# Therapy Dashboard - Quick Start Script
# This script helps you set up the project quickly

echo "🚀 Therapy Dashboard - Quick Start"
echo "=================================="
echo ""

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed!"
    echo "Please install Node.js from https://nodejs.org/"
    exit 1
fi

echo "✅ Node.js version: $(node --version)"
echo "✅ npm version: $(npm --version)"
echo ""

# Check if we're in the right directory
if [ ! -f "package.json" ]; then
    echo "❌ Error: package.json not found!"
    echo "Please run this script from the therapy-dashboard directory"
    exit 1
fi

echo "📦 Installing dependencies..."
npm install

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo ""
echo "✅ Dependencies installed successfully!"
echo ""

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo "📝 Creating .env.local file..."
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
    echo "✅ Created .env.local with default backend URL"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env.local and set your backend API URL!"
    echo ""
else
    echo "ℹ️  .env.local already exists"
    echo ""
fi

echo "=================================="
echo "🎉 Setup Complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Edit .env.local and set your backend API URL:"
echo "   NEXT_PUBLIC_API_URL=https://your-backend-api.com"
echo ""
echo "2. Make sure your backend is running"
echo ""
echo "3. Start the development server:"
echo "   npm run dev"
echo ""
echo "4. Open http://localhost:3000 in your browser"
echo ""
echo "For deployment to Vercel:"
echo "   npm install -g vercel"
echo "   vercel"
echo ""
echo "📚 For detailed instructions, see:"
echo "   - README.md"
echo "   - SETUP_GUIDE.md"
echo "   - DEPLOYMENT.md"
echo ""
