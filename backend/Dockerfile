FROM python:3.14-slim

WORKDIR /app

# Install the dependencies first, so Docker can reuse this layer when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a normal user, not as root
RUN useradd --create-home app
USER app

EXPOSE 8000

# Create the tables, load the catalogue into pgvector, then start the API.
# The API writes its own JSON log line per request, so the uvicorn access log is off.
CMD ["sh", "-c", "alembic upgrade head && python ingest.py && uvicorn main:app --host 0.0.0.0 --port 8000 --no-access-log"]
