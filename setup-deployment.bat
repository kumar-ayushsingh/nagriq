@echo off
REM Quick setup script for GitHub deployment

echo ===============================================
echo NagrIQ - Vercel & Railway Deployment Setup
echo ===============================================
echo.

REM Check if git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed. Please install from https://git-scm.com
    exit /b 1
)

echo Step 1: Initialize Git Repository
git init

echo.
echo Step 2: Add all files to git
git add .

echo.
echo Step 3: Create initial commit
git commit -m "Initial commit: NagrIQ full-stack application ready for deployment"

echo.
echo ===============================================
echo Next Steps:
echo ===============================================
echo.
echo 1. Create a new GitHub repository:
echo    - Go to https://github.com/new
echo    - Name it: nagriq
echo    - Do NOT initialize with README (we already have files)
echo.
echo 2. Copy the URL of your new repository
echo.
echo 3. Add remote and push:
echo    git remote add origin https://github.com/YOUR_USERNAME/nagriq.git
echo    git branch -M main
echo    git push -u origin main
echo.
echo 4. Deploy on Vercel:
echo    - Go to https://vercel.com/new
echo    - Import your GitHub repository
echo    - Vercel will auto-deploy your frontend
echo.
echo 5. Deploy on Railway:
echo    - Go to https://railway.app/new
echo    - Select "Deploy from GitHub"
echo    - Railway will auto-deploy your backend (Dockerfile detected)
echo.
echo For detailed instructions, see: DEPLOYMENT_VERCEL_RAILWAY.md
echo.
pause
