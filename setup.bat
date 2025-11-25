@echo off
REM Therapy Dashboard - Quick Start Script for Windows
REM This script helps you set up the project quickly

echo.
echo ========================================
echo Therapy Dashboard - Quick Start
echo ========================================
echo.

REM Check if Node.js is installed
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo X Node.js is not installed!
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

echo [OK] Node.js is installed
node --version
echo [OK] npm is installed
npm --version
echo.

REM Check if package.json exists
if not exist "package.json" (
    echo X Error: package.json not found!
    echo Please run this script from the therapy-dashboard directory
    pause
    exit /b 1
)

echo Installing dependencies...
echo.
call npm install

if %errorlevel% neq 0 (
    echo X Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [OK] Dependencies installed successfully!
echo.

REM Create .env.local if it doesn't exist
if not exist ".env.local" (
    echo Creating .env.local file...
    echo NEXT_PUBLIC_API_URL=http://localhost:8000 > .env.local
    echo [OK] Created .env.local with default backend URL
    echo.
    echo WARNING: Edit .env.local and set your backend API URL!
    echo.
) else (
    echo [INFO] .env.local already exists
    echo.
)

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo.
echo 1. Edit .env.local and set your backend API URL:
echo    NEXT_PUBLIC_API_URL=https://your-backend-api.com
echo.
echo 2. Make sure your backend is running
echo.
echo 3. Start the development server:
echo    npm run dev
echo.
echo 4. Open http://localhost:3000 in your browser
echo.
echo For deployment to Vercel:
echo    npm install -g vercel
echo    vercel
echo.
echo For detailed instructions, see:
echo    - README.md
echo    - SETUP_GUIDE.md
echo    - DEPLOYMENT.md
echo.
pause
