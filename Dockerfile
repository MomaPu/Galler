FROM python:3.11-slim

WORKDIR /app

# Устанавливаем системные зависимости для PostgreSQL
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Создаем необходимые директории
RUN mkdir -p uploads/artworks app/static app/templates client-profile

EXPOSE 8001

CMD ["uvicorn", "app.main_simple:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]