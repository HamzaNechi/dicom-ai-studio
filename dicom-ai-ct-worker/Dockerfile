FROM python:3.11-slim

WORKDIR /app

RUN python -m pip install \
    --no-cache-dir \
    --default-timeout=300 \
    --retries=10 \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.4.0

COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    --default-timeout=300 \
    --retries=10 \
    -r requirements.txt

COPY app ./app

EXPOSE 8001

CMD ["uvicorn", "main:app", "--app-dir", "app", "--host", "0.0.0.0", "--port", "8001"]
