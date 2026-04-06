# NagrIQ - Vercel & Railway Deployment Guide

This guide walks you through deploying the NagrIQ application using Vercel (frontend) and Railway (backend).

## Architecture Overview

```
Frontend (React) --- Vercel
                       ↓ (API calls)
                       ↓
Backend (FastAPI) --- Railway
                       ↓
                       ↓
Database (PostgreSQL) --- Railway
```

---

## Prerequisites

1. **GitHub Account** - https://github.com
2. **Vercel Account** - https://vercel.com (free, sign in with GitHub)
3. **Railway Account** - https://railway.app (free tier: $5/month credits)
4. **Git installed** - https://git-scm.com

---

## Step 1: Prepare Code for Deployment

### 1.1 Update Frontend API Endpoint

Your frontend currently calls `localhost:5000`. We'll update it to use environment variables.

**File: `index.html`**

Find this line in your HTML:
```javascript
const API_URL = "http://localhost:5000";
```

Replace with:
```javascript
const API_URL = window.location.hostname === 'localhost' 
  ? "http://localhost:5000"
  : "https://your-backend-url.up.railway.app";  // Will update after deployment
```

OR use a `.env` file approach if using a build process.

### 1.2 Push to GitHub

```bash
cd "c:\Users\Aayush\Desktop\hackathon project"

# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit: NagrIQ full-stack app"

# Create new repo on GitHub: https://github.com/new
# Then:
git remote add origin https://github.com/YOUR_USERNAME/nagriq.git
git branch -M main
git push -u origin main
```

---

## Step 2: Deploy Backend on Railway (5 minutes)

### 2.1 Create Railway Project

1. Go to **https://railway.app**
2. Click **"New Project"**
3. Click **"Deploy from GitHub"**
4. Select your `nagriq` repository
5. Click **"Deploy"**

Railway automatically detects the `Dockerfile` and builds/deploys your backend.

### 2.2 Configure PostgreSQL Database

1. In Railway dashboard, click **"Add a Service"**
2. Select **"PostgreSQL"**
3. Click **"Add"**

Railway automatically creates the database and provides a `DATABASE_URL`.

### 2.3 Set Environment Variables

1. Click on your **FastAPI service** in Railway
2. Go to **"Variables"** tab
3. Copy the `DATABASE_URL` from PostgreSQL service
4. **Add new variable:**
   - Key: `DATABASE_URL`
   - Value: `postgresql://...` (paste from PostgreSQL)

### 2.4 Get Deployment URL

1. Go to **"Deployments"** tab
2. Click your latest deployment
3. Copy the **URL** - looks like: `https://nagriq-production.up.railway.app`

**Save this URL** - you'll need it for the frontend.

---

## Step 3: Deploy Frontend on Vercel (5 minutes)

### 3.1 Connect Vercel to GitHub

1. Go to **https://vercel.com/new**
2. Click **"Import Project"**
3. Paste your GitHub repo URL: `https://github.com/YOUR_USERNAME/nagriq`
4. Click **"Import"**

### 3.2 Configure Environment Variables

1. In the project settings, go to **"Environment Variables"**
2. Add: 
   - Name: `REACT_APP_API_URL`
   - Value: `https://nagriq-production.up.railway.app` (your Railway backend URL)
3. Click **"Add"**
4. Click **"Deploy"**

Vercel automatically deploys your frontend. Your site URL will look like:
```
https://nagriq-whatever.vercel.app
```

---

## Step 4: Test Your Deployment

### 4.1 Test Backend API

Open: `https://nagriq-production.up.railway.app/docs`

You should see the Swagger API documentation.

### 4.2 Test Frontend

Open: `https://nagriq-whatever.vercel.app`

Try the full flow:
1. Enter phone number
2. Check backend terminal for OTP code
3. Verify OTP in app
4. Fill user details
5. View matching schemes
6. Apply for a scheme

### 4.3 Test DigiLocker

Click "Link Aadhar" to test mock DigiLocker integration.

---

## Step 5: Update Database (First Time Only)

After PostgreSQL is set up, seed the database with schemes:

### Option A: Using Python Locally

```bash
# Set environment variable
$env:DATABASE_URL = "postgresql://user:password@your-railway-db-host:5432/nagriq"

# Run seed script
python backend/seed_schemes.py
```

### Option B: Using Railway Console

1. Go to PostgreSQL service in Railway
2. Click **"Connect"** tab
3. Execute SQL to create tables (from your models)
4. Insert sample schemes

---

## Troubleshooting

### Issue: Frontend can't reach backend

**Solution:** Check if `REACT_APP_API_URL` is correct in Vercel environment variables.

```bash
# Test backend is running:
curl https://nagriq-production.up.railway.app/health
```

Should return: `{"status": "healthy"}`

### Issue: Database connection error

**Solution:** Verify `DATABASE_URL` in Railway environment variables for FastAPI service.

```bash
# Test connection from Railway CLI
railway connect postgresql
```

### Issue: Build fails on Vercel

**Solution:** Ensure `vercel.json` exists and is correctly formatted.

---

## Production Checklist

- [ ] Update CORS in `backend/app/main.py`:
  ```python
  allow_origins=["https://nagriq-whatever.vercel.app"]
  ```

- [ ] Enable HTTPS (Vercel & Railway do this automatically)

- [ ] Set up error logging (optional: Sentry)

- [ ] Backup database regularly

- [ ] Monitor costs (Railway free tier = $5/month)

---

## Cost Estimate

| Service | Cost | Notes |
|---------|------|-------|
| Vercel | FREE | Static frontend hosting |
| Railway - Backend | $5/month | Includes compute + database |
| Railway - PostgreSQL | Included | Up to 50GB |
| **Total** | **$5/month** | 🎉 |

---

## Next Steps

1. ✅ Push code to GitHub
2. ✅ Deploy on Railway (backend)
3. ✅ Deploy on Vercel (frontend)
4. ✅ Test full flow
5. ✅ Share URL with team: `https://nagriq-whatever.vercel.app`

---

## Additional Resources

- **Vercel Docs:** https://vercel.com/docs
- **Railway Docs:** https://docs.railway.app
- **FastAPI Deployment:** https://fastapi.tiangolo.com/deployment/
- **PostgreSQL Migration:** https://docs.railway.app/databases/postgresql

---

**Questions?** Check server logs:

```bash
# Vercel logs
vercel logs

# Railway logs
railway logs
```

Good luck with your hackathon! 🚀
