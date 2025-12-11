#!/bin/bash

# start.sh - Скрипт для запуска Student Gallery

set -e

echo "🚀 Запуск Student Gallery..."

# Проверяем наличие Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен. Установите Docker и повторите попытку."
    exit 1
fi

# Проверяем наличие docker-compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose не установлен. Установите Docker Compose и повторите попытку."
    exit 1
fi

# Создаем необходимые директории
echo "📁 Создание директорий..."
mkdir -p data uploads/artworks app/static app/templates

# Копируем React профиль если его нет
if [ ! -d "client-profile" ]; then
    echo "⚠️  Директория client-profile не найдена. Создайте React профиль."
    echo "Создайте файлы в client-profile/ как указано в документации."
    exit 1
fi

# Проверяем наличие .env файла
if [ ! -f ".env" ]; then
    echo "📝 Создание .env файла..."
    cat > .env << EOF
# Настройки приложения
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=dev-secret-key-change-in-production

# Настройки базы данных
DATABASE_URL=file:///app/data/db.sqlite

# Настройки загрузки файлов
UPLOAD_FOLDER=/app/uploads
MAX_FILE_SIZE=10485760
ALLOWED_EXTENSIONS=.jpg,.jpeg,.png,.gif,.webp

# Настройки сессий
SESSION_LIFETIME=604800
EOF
    echo "✅ .env файл создан"
fi

# Проверяем наличие requirements.txt
if [ ! -f "requirements.txt" ]; then
    echo "📦 Создание requirements.txt..."
    cat > requirements.txt << EOF
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6
jinja2==3.1.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
pydantic==2.5.0
pydantic-settings==2.1.0
aiofiles==23.2.1
watchfiles==0.21.0
EOF
    echo "✅ requirements.txt создан"
fi

# Собираем и запускаем контейнеры
echo "🐳 Сборка Docker образов..."
docker-compose build

echo "🚀 Запуск контейнеров..."
docker-compose up -d

echo "⏳ Ожидание запуска приложения..."
sleep 10

# Проверяем статус контейнера
if docker-compose ps | grep -q "Up"; then
    echo "✅ Student Gallery успешно запущен!"
    echo ""
    echo "🌐 Доступные URL:"
    echo "   • Веб-приложение: http://localhost:8001"
    echo "   • API документация: http://localhost:8001/api/docs"
    echo "   • Альтернативная документация: http://localhost:8001/api/redoc"
    echo ""
    echo "🛠️  Команды управления:"
    echo "   • Просмотр логов: docker-compose logs -f"
    echo "   • Остановка: docker-compose down"
    echo "   • Перезагрузка: docker-compose restart"
    echo "   • Обновление: docker-compose up -d --build"
    echo ""
    echo "👤 Демо аккаунты:"
    echo "   • Студент: student@example.com / password123"
    echo "   • Преподаватель: teacher@example.com / password123"
else
    echo "❌ Ошибка при запуске контейнеров"
    docker-compose logs
    exit 1
fi