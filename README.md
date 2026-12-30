# NagrIQ

Digital Governance Platform MVP: a single **FastAPI** web service serving both the REST API and the prebuilt static **React** frontend bundle, backed by **PostgreSQL** on Render (or **SQLite** locally).

> **No Redis or external API keys required.** OTP/SMS, DigiLocker, and multilingual chat/translation use clearly labelled local mocks.

> **Frontend source note:** Only the prebuilt frontend bundle (`index.html`, `assets/index-CeqOfeSW.js`, `assets/index-qZNf9KSo.css`) exists in this repository—no `package.json`, `package-lock.json`, or React source files.

---

## Run Locally (Single Service)

```powershell
cd backend
python -m pip install -r requirements.txt
$env:DEMO_MODE="true"
python -m uvicorn app.main:app --host 0.0.0.0 --port 5000
```

Open **http://localhost:5000/** (API + UI share the same URL).
- Health check: `GET /health`
- API docs: `/docs` and `/redoc`
- Demo login (only when `DEMO_MODE=true`): phone `9999999999`, OTP `123456` (fake test account `Ramesh Kumar`).

Tables are created and demo schemes are seeded **automatically and idempotently** on startup.

---

## Run Tests & Lint

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m ruff check --select E,F,B --ignore E501,B008,B904 app seed_schemes.py tests
python -m pytest -v
```

---

## Deploy on Render (`render.yaml`)

1. Push this repo to GitHub.
2. In Render Dashboard: **New + → Blueprint** and select `kumar-ayushsingh/nagriq`.
3. Render provisions:
   - Web service `nagriq` (`pip install -r backend/requirements.txt` → `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`).
   - Free PostgreSQL database `nagriq-db` (automatically linked via `DATABASE_URL`).
4. `JWT_SECRET` is auto-generated securely; `ENV=production`, `DEMO_MODE=false`, and `MOCK_SMS_RETURN_OTP=false` are set by default.
5. *(Optional)* To enable the fake `9999999999` / `123456` demo account for a live demo, toggle `DEMO_MODE` to `true` in **Dashboard → nagriq → Environment**.

---

## Mocked Integrations

- **OTP / SMS:** Stored in DB (`otp_records`). Printed to console only in non-production (`ENV != production`). Never logged in production.
- **DigiLocker:** Deterministic fixture data clearly labelled `Mock DigiLocker (Demo Data)`.
- **Chat / Translation:** Template-based replies (English, Telugu, Hindi) using real DB matches/counts and labelled `(Demo/Mock Translation)`.
