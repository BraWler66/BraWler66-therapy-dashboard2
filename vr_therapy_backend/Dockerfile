# Build from this folder:  docker build -t vr-therapy-backend .
# Models are mounted, not copied. From the project folder:
#   docker run --gpus all -p 8000:8000 --env-file vr_therapy_backend/.env \
#     -v "$PWD/Chat_bot (Mistralai):/app/Chat_bot (Mistralai):ro" \
#     -v "$PWD/Emotion Reader (RoBERTa):/app/Emotion Reader (RoBERTa):ro" \
#     -v "$PWD/Auto Tagger (Bert):/app/Auto Tagger (Bert):ro" \
#     -v "$PWD/AI Analyzer (T5):/app/AI Analyzer (T5):ro" \
#     -v "$PWD/Text CNN (custom):/app/Text CNN (custom):ro" \
#     -v therapy-data:/app/vr_therapy_backend/data \
#     -v hf-cache:/home/app/.cache/huggingface vr-therapy-backend
FROM python:3.11-slim

WORKDIR /app/vr_therapy_backend
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cu121
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home app \
    && mkdir -p logs data /home/app/.cache/huggingface \
    && chown -R app logs data /home/app/.cache
USER app

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
