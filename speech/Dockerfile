FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# The Whisper model is downloaded on the first start into /models, which is a volume
RUN useradd --create-home app && mkdir /models && chown app /models
ENV MODEL_DIR=/models HF_HOME=/models
USER app

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
