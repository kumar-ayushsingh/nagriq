@echo off
REM Run script for NagrIQ Backend (Windows)

echo Installing dependencies...
pip install -r requirements.txt

echo Creating database and seeding schemes...
python seed_schemes.py

echo Starting FastAPI server...
uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
