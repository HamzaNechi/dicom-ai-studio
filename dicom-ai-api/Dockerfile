FROM python:3.11-slim

WORKDIR /app

# PyTorch CPU uniquement : aucun téléchargement CUDA
RUN python -m pip install \
    --no-cache-dir \
    --default-timeout=300 \
    --retries=10 \
    --index-url https://download.pytorch.org/whl/cpu \
    torch torchvision

# Dépendances de l'application et du modèle médical
COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    --default-timeout=300 \
    --retries=10 \
    -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]