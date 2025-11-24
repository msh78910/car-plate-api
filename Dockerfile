# Multi-stage Dockerfile for Persian License Plate Recognition API
# Using Python 3.10 slim base image for smaller size

FROM python:3.10-slim AS base

# Set working directory
WORKDIR /app

# Install system dependencies required by packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    libopencv-dev \
    python3-opencv \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# ============= Production Stage =============
FROM base AS production

WORKDIR /app

# Copy Python requirements (optimized for API only)
COPY requirements-api.txt .

# Install Python packages
RUN pip install --no-cache-dir -r requirements-api.txt

# Copy application files - Core API files
COPY api.py .
COPY api_without_gui.py .
COPY configParams.py .
COPY config.ini .
COPY crypto_utils.py .

# Copy helper modules and functions
COPY helper/ ./helper/

# Copy AI models module
COPY ai/ ./ai/

# Copy font file (used for Persian text rendering)
COPY vazir.ttf .

# Copy model files directory (contains plateYolo.pt, CharsYolo.pt)
COPY model/ ./model/

# Expose port for API
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PLATE_API_KEY=change_me \
    MAX_WORKERS=4

# Run API
CMD ["python", "api.py"]
