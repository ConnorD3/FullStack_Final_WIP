FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies if using aioodbc / pyodbc (uncomment if needed)
RUN apt-get update && apt-get install -y --no-install-recommends unixodbc-dev gcc g++ && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt uvicorn

COPY . .

EXPOSE 8000

# Replace 'main:app' with 'your_filename:your_fastapi_instance'
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
