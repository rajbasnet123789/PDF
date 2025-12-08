FROM python:3.10-slim

# Install system dependencies (LibreOffice + fonts + curl)
RUN apt-get update && apt-get install -y \
    libreoffice \
    libreoffice-writer \
    libreoffice-calc \
    libreoffice-impress \
    python3-uno \
    curl \
    fonts-dejavu \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install unoconv manually (since it's removed from apt)
RUN curl -L https://raw.githubusercontent.com/dagwieers/unoconv/master/unoconv \
    -o /usr/local/bin/unoconv && \
    chmod +x /usr/local/bin/unoconv

# Set UNO_HOME for LibreOffice
ENV UNO_PATH=/usr/lib/libreoffice/program

# Create app directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy FastAPI app
COPY . .

# Expose API port
EXPOSE 8000

# Start FastAPI using uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
