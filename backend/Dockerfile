# ── Facade Generation API ─────────────────────────────────────────────────
FROM python:3.10-slim

# System dependencies (inference runtime + postgresql-client for entrypoint health check)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r facade && useradd -r -g facade -d /app -s /bin/false facade

WORKDIR /app

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ .

# Uploads directory (can be overridden with a volume at runtime)
RUN mkdir -p /app/uploads && chown -R facade:facade /app

USER facade

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
