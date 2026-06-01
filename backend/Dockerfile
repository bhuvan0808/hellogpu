FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# sample_data is mounted from the repo root in docker-compose so demo mode works.
ENV HELLOGPU_DB_PATH=/data/hellogpu.db
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
