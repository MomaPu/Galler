#!/bin/bash

# start.sh - Скрипт для запуска Student Gallery с PostgreSQL

set -e

echo "🚀 Запуск Student Gallery с PostgreSQL..."

# Проверяем наличие Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен. Установите Docker и повторите попытку."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose не установлен. Установите Docker Compose и повторите попытку."
    exit 1
fi

# Создаем необходимые директории
echo "📁 Создание директорий..."
mkdir -p uploads/artworks app/static app/templates client-profile

# Проверяем наличие .env файла
if [ ! -f ".env" ]; then
    echo "📝 Создание .env файла..."
    cat > .env << EOF
# Настройки приложения
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=dev-secret-key-change-me-in-production

# PostgreSQL настройки
DB_PASSWORD=strong_password_here
DATABASE_URL=postgresql://student_user:strong_password_here@db:5432/student_gallery
DB_HOST=db
DB_PORT=5432
DB_NAME=student_gallery
DB_USER=student_user

# pgAdmin настройки
PGADMIN_PASSWORD=admin123

# Настройки загрузки файлов
UPLOAD_FOLDER=/app/uploads
MAX_FILE_SIZE=10485760
ALLOWED_EXTENSIONS=.jpg,.jpeg,.png,.gif,.webp

# Настройки сессий
SESSION_LIFETIME=604800

# CORS настройки
CORS_ORIGINS=http://localhost:8001,http://localhost:3000
EOF
    echo "✅ .env файл создан"
    echo "⚠️  Обязательно измените пароли в .env файле!"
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
asyncpg==0.29.0
psycopg2-binary==2.9.9
sqlalchemy==2.0.23
alembic==1.13.0
redis==5.0.1
python-dotenv==1.0.0
python-magic==0.4.27
Pillow==10.1.0
EOF
    echo "✅ requirements.txt создан"
fi

# Проверяем наличие init.sql
if [ ! -f "init.sql" ]; then
    echo "🗄️  Создание init.sql..."
    cat > init.sql << EOF
-- SQL инициализации базы данных
-- Этот файл будет выполнен при первом запуске контейнера PostgreSQL
SELECT 'База данных Student Gallery инициализирована' as status;
EOF
    echo "✅ init.sql создан (замените содержимое на актуальное из документации)"
fi

# Собираем и запускаем контейнеры
echo "🐳 Сборка Docker образов..."
docker-compose build

echo "🚀 Запуск контейнеров..."
docker-compose up -d

echo "⏳ Ожидание запуска сервисов..."
echo "   PostgreSQL..."
sleep 10

# Проверяем статус контейнеров
if docker-compose ps | grep -q "Up"; then
    echo "✅ Student Gallery успешно запущен!"
    echo ""
    echo "🌐 Доступные сервисы:"
    echo "   • Веб-приложение:    http://localhost:8001"
    echo "   • API документация:  http://localhost:8001/api/docs"
    echo "   • PostgreSQL:        localhost:5432"
    echo "   • pgAdmin (UI для БД): http://localhost:5050"
    echo "   • Redis:             localhost:6379"
    echo ""
    echo "📊 Данные для подключения к БД:"
    echo "   • База данных: student_gallery"
    echo "   • Пользователь: student_user"
    echo "   • Пароль: strong_password_here"
    echo ""
    echo "👤 Демо аккаунты:"
    echo "   • Студент: student@example.com / password123"
    echo "   • Преподаватель: teacher@example.com / password123"
    echo "   • Администратор: admin@example.com / admin123"
    echo ""
    echo "🛠️  Команды управления:"
    echo "   • Просмотр логов: docker-compose logs -f"
    echo "   • Остановка: docker-compose down"
    echo "   • Перезагрузка: docker-compose restart"
    echo "   • Обновление: docker-compose up -d --build"
    echo "   • Доступ к БД: docker-compose exec db psql -U student_user -d student_gallery"
    echo ""
    echo "⚠️  Для pgAdmin:"
    echo "   • Email: admin@studentgallery.com"
    echo "   • Пароль: admin123"
    echo "   • При добавлении сервера в pgAdmin используйте:"
    echo "     Host: db (внутри Docker) или localhost (снаружи)"
    echo "     Port: 5432"
    echo "     Database: student_gallery"
    echo "     Username: student_user"
    echo "     Password: strong_password_here"
else
    echo "❌ Ошибка при запуске контейнеров"
    docker-compose logs
    exit 1
fi