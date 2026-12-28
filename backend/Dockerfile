FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
COPY traffic/requirements.txt traffic/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt -r traffic/requirements.txt pyproj==3.7.2 tzdata==2026.6
COPY backend backend
COPY traffic traffic
COPY geospatial/integrity.py geospatial/integrity.py
COPY geospatial/inputs/sources.json geospatial/inputs/sources.json
COPY simulation/frame.py simulation/frame.json simulation/
USER 10001
CMD ["python","-m","uvicorn","backend.api:app","--host","0.0.0.0","--no-access-log","--limit-concurrency","48","--ws-max-size","4096","--ws-max-queue","4"]
