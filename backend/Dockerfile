FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY backend/seed_schemes.py ./seed_schemes.py

EXPOSE 5000

CMD ["sh", "-c", "python seed_schemes.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-5000}"]
