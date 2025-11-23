# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .
COPY proxy_handler.py .
COPY config.yaml .

# Expose ports (default range for proxy servers)
# You may need to expose additional ports based on your config.yaml
EXPOSE 8001-8010

# Run the application
CMD ["python", "main.py"]
