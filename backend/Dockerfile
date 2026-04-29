FROM python:3.10-slim

WORKDIR /app

# Install system dependencies if any needed (e.g. for pandas/numpy sometimes)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from root and backend
COPY requirements.txt .
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt -r ./backend/requirements.txt

# Copy everything (src, backend, .env if present)
COPY src/ ./src/
COPY backend/ ./backend/
COPY config.py .
COPY .env .

# Set working directory to backend to run uvicorn
WORKDIR /app/backend

# Add /app to PYTHONPATH so src is discoverable
ENV PYTHONPATH=/app

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
