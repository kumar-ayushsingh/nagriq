FROM python:3.12-slim

WORKDIR /srv/nagriq

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY index.html ./index.html
COPY assets ./assets
COPY backend/app ./backend/app
COPY backend/seed_schemes.py ./backend/seed_schemes.py

WORKDIR /srv/nagriq/backend

EXPOSE 5000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-5000}"]
