# === Stage 1: Build ===
FROM python:3.9-slim as builder

WORKDIR /app

# Install dependencies terpisah untuk caching
COPY requirements.txt .
RUN pip install --user --no-warn-script-location -r requirements.txt

# === Stage 2: Runtime ===
FROM python:3.9-slim

WORKDIR /app

COPY --from=builder /root/.local /root/.local
COPY . .

RUN chmod +x ./entrypoint.sh

EXPOSE $PORT

ENV PATH=/root/.local/bin:$PATH \
    PYTHONUNBUFFERED=1

# Gunakan Gunicorn untuk produksi
CMD ["gunicorn", "your_project.wsgi:application", "--bind", "0.0.0.0:$PORT"]