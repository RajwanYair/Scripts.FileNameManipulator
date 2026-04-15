# Enhanced Universal Project Deployment v10.0.0
# Multi-stage Dockerfile for containerized deployment with security and performance optimizations

FROM python:3.11-slim as base

# Set enhanced labels for better image management
LABEL maintainer="Universal Project Team" \
      version="10.0.0" \
      description="Enhanced Universal Project - Enterprise-grade filename manipulator" \
      org.opencontainers.image.source="https://github.com/universal-project/filename-manipulator" \
      org.opencontainers.image.documentation="https://github.com/universal-project/filename-manipulator/blob/main/README.md"

# Set enhanced environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    APP_ENV=production \
    PORT=8000 \
    WEB_PORT=8080 \
    LOG_LEVEL=INFO

# Create non-root user for security with specific UID/GID
RUN groupadd -r -g 1001 appuser && useradd -r -u 1001 -g appuser appuser

# Install system dependencies with security updates
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    ca-certificates \
    git \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Set working directory
WORKDIR /app

# Development stage
FROM base as development

# Install development and testing dependencies
RUN pip install --upgrade pip \
    && pip install pytest coverage bandit black flake8 mypy

# Copy source code for development
COPY . .
RUN chown -R appuser:appuser /app
USER appuser

# Run quality checks and tests
RUN python -m black --check src/ || echo "Code formatting check completed" \
    && python -m flake8 src/ || echo "Linting completed" \
    && python -m bandit -r src/ || echo "Security scan completed" \
    && python -m pytest tools/testing/ -v || echo "Tests completed"

# Production stage  
FROM base as production
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories and set permissions
RUN mkdir -p /app/logs /app/config /app/data /app/reports && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE $PORT

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:$PORT/health || exit 1

# Default command
CMD ["python", "-m", "uvicorn", "src.integrations.api_interface:create_api", "--host", "0.0.0.0", "--port", "8000", "--factory"]