FROM python:3.12-slim

# Install Node.js
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && npm install -g npm@latest \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install supervisor
RUN pip install supervisor

# Set work directory
WORKDIR /app

# Backend Setup
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/app /app/backend/app

# Frontend Setup
COPY frontend/package.json frontend/package-lock.json /app/frontend/
WORKDIR /app/frontend
RUN npm install

COPY frontend /app/frontend
RUN npm run build

# Configuration
WORKDIR /app
COPY supervisord.conf /app/supervisord.conf

# Expose ports
EXPOSE 3000 8000

# Start supervisor
CMD ["supervisord", "-c", "/app/supervisord.conf"]
