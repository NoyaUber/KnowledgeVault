# Build stage
FROM python:3.12-slim AS builder

# Install system dependencies for building wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Runtime stage
FROM python:3.12-slim

# Install runtime deps (libgomp for torch, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY . .

# Create directories for persistent data
RUN mkdir -p /app/data/chromadb /app/data/uploads

# Make sure PATH includes user install
ENV PATH=/root/.local/bin:$PATH

# Expose port (Railway sets $PORT)
EXPOSE 8000

# Run with uvicorn, binding to $PORT
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
