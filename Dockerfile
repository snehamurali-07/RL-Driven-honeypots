# Dockerfile for RL-Driven Adaptive Honeypot
FROM python:3.11-slim

LABEL maintainer="Academic Cybersecurity Project Team"
LABEL description="RL-Driven Adaptive Honeypot for Cyber Threat Intelligence"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    libffi-dev \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy project source code
COPY . /app/

# Expose Honeypot SSH port and Streamlit Dashboard port
EXPOSE 2222 8501

# Default entrypoint: Run Streamlit dashboard and Honeypot daemon
CMD ["sh", "-c", "python -m simulation.run_benchmark --sessions 30 && streamlit run dashboard/app.py --server.port=8501 --server.address=0.0.0.0"]
