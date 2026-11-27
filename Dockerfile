FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencias primero (aprovecha la caché de Docker). pytest no hace falta en producción.
COPY requirements.txt .
RUN grep -vi '^pytest' requirements.txt > requirements-prod.txt \
    && pip install --no-cache-dir -r requirements-prod.txt

COPY . .

# Todo lo que debe sobrevivir al contenedor vive en /app/storage (volumen)
ENV SIGVET_DB_URL=sqlite:////app/storage/sigvet.db \
    SIGVET_FACTURAS=/app/storage/facturas \
    SIGVET_IMAGENES=/app/storage/images \
    NICEGUI_STORAGE_PATH=/app/storage/.nicegui \
    SIGVET_SHOW=0 \
    SIGVET_PORT=8080

RUN mkdir -p /app/storage
VOLUME /app/storage
EXPOSE 8080

CMD ["python", "main.py"]