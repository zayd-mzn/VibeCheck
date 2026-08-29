FROM python:3.12-slim

WORKDIR /app

# Install system dependencies (git for cloning, semgrep needs it)
RUN apt-get update --fix-missing && apt-get install -y --no-install-recommends \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code
COPY app/ ./app/

# Create temp dir
RUN mkdir -p /tmp/vibecheck

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
