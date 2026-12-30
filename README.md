# NagrIQ — Local Development Setup

Digital Governance Platform MVP: **FastAPI + SQLite** backend serving REST APIs and a prebuilt static **React** frontend bundle.

> **No Redis or external API keys required.** SQLite (`backend/nagriq.db`) and built-in mock services handle OTP generation/verification (logged to console) and DigiLocker Aadhaar/land-record lookups locally.

> **Frontend source note:** This repository contains only the built frontend bundle (`index.html`, `assets/index-CeqOfeSW.js`, `assets/index-qZNf9KSo.css`), not the original React source files.

---

## Prerequisites

- **Python 3.11+** (tested with Python 3.12.10) with `pip`
- **Node.js 18+** (tested with Node v25.9.0) — used only to run `server.js` for the static frontend

---

## Quick Start

### 1. Start the Backend (Port 5000)

**Windows (PowerShell) — with demo login enabled (`9999999999` / `123456`):**
```powershell
cd backend
python -m pip install -r requirements.txt
python seed_schemes.py
$env:DEMO_MODE="true"
python -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```
Or double-click / run `backend\run.bat` (set `DEMO_MODE=true` first if you want demo login).

**macOS / Linux:**
```bash
cd backend
python3 -m pip install -r requirements.txt
python3 seed_schemes.py
DEMO_MODE=true python3 -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```
Or run `bash backend/run.sh`.

Backend URLs:
- Health check: http://localhost:5000/health
- Swagger UI: http://localhost:5000/docs
- ReDoc: http://localhost:5000/redoc

### 2. Start the Frontend (Port 8000)

Open a **second terminal** in the repository root:

```powershell
node server.js
```

Frontend URL:
- App: http://localhost:8000/

> Do **not** open `index.html` directly via `file://` — ES module scripts and client-side routes require an HTTP server.

---

## Environment Variables

See `.env.example`. All defaults work without creating a `.env` file:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./nagriq.db` | SQLAlchemy DB URL (relative to `backend/`) |
| `API_HOST` | `0.0.0.0` | Backend bind address |
| `API_PORT` | `5000` | Backend port |
| `DEMO_MODE` | `false` | Enables demo login (`9999999999` / `123456`) when `true` |
| `OTP_EXPIRE_MINUTES` | `5` | OTP expiry TTL in minutes |
| `OTP_MAX_ATTEMPTS` | `5` | Max failed OTP attempts before lockout |
| `MOCK_SMS_RETURN_OTP` | `false` | Return generated OTP in API response for local non-demo testing |
| `JWT_SECRET` | dev default | HS256 signing secret (change in production) |
| `JWT_EXPIRE_HOURS` | `24` | JWT lifetime in hours |
| `CORS_ORIGINS` | localhost `:8000` / `:3000` | Comma-separated allowed browser origins |
| `FRONTEND_PORT` | `8000` | Static server port read by `server.js` |
| `API_URL` | `http://localhost:5000` on localhost | Auto-selected by `index.html` on `localhost`/`127.0.0.1` |

---

## Verify Both Servers

```powershell
curl http://localhost:5000/health
curl http://localhost:5000/api/schemes/
curl -I http://localhost:8000/
```

Reset the SQLite database if needed:
```powershell
cd backend
Remove-Item nagriq.db -ErrorAction SilentlyContinue
python seed_schemes.py
```

---

## Tests & Linting

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m ruff check --select E,F,B --ignore E501,B008,B904 app seed_schemes.py tests
python -m pytest -v
```

## Mock Fallbacks

- **OTP / SMS:** `backend/app/services/otp_service.py` generates a 6-digit OTP, stores it in SQLite (`otp_records`), and prints it to the backend console (no Twilio/MSG91/Redis needed). Demo OTP `123456` for `9999999999` works **only** when `DEMO_MODE=true`. Raw OTP is omitted from API responses unless `DEMO_MODE=true` (for demo phone) or `MOCK_SMS_RETURN_OTP=true`.
- **DigiLocker:** `backend/app/services/digilocker_service.py` returns mock Aadhaar and land-record payloads clearly labelled as demo data (`is_demo_data: true`).
- **Chat / Translation:** `backend/app/routes/chat.py` provides mock multilingual replies (English, Telugu, Hindi) backed by SQLite profile/scheme/application data and labelled as demo/mock translation.

## Current Limitations

- Only the built frontend bundle exists (no React source files).
- No Profile view/edit page, dedicated DigiLocker link/review page, or status-update UI/API.
- Language dropdown translates `/api/chat` replies only (static UI labels remain English).
- No offline PWA support (no `manifest.json`, `sw.js`, IndexedDB queue, or live offline detection).
