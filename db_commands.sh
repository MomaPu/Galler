#!/bin/bash

# Команды для управления базой данных

case "$1" in
    backup)
        echo "💾 Создание бэкапа базы данных..."
        docker-compose exec db pg_dump -U student_user student_gallery > backup_$(date +%Y%m%d_%H%M%S).sql
        echo "✅ Бэкап создан"
        ;;

    restore)
        if [ -z "$2" ]; then
            echo "❌ Укажите файл для восстановления: ./db_commands.sh restore backup_file.sql"
            exit 1
        fi
        echo "🔄 Восстановление базы данных из $2..."
        docker-compose exec -T db psql -U student_user -d student_gallery < "$2"
        echo "✅ База данных восстановлена"
        ;;

    shell)
        echo "🐚 Запуск psql shell..."
        docker-compose exec db psql -U student_user -d student_gallery
        ;;

    reset)
        echo "⚠️  Сброс базы данных (удалит все данные!)"
        read -p "Вы уверены? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            docker-compose down -v
            docker-compose up -d
            echo "✅ База данных сброшена"
        else
            echo "❌ Отменено"
        fi
        ;;

    logs)
        echo "📋 Логи PostgreSQL..."
        docker-compose logs -f db
        ;;

    stats)
        echo "📊 Статистика базы данных..."
        docker-compose exec db psql -U student_user -d student_gallery -c "
            SELECT
                schemaname || '.' || tablename as table,
                pg_size_pretty(pg_total_relation_size(schemaname || '.' || tablename)) as size,
                pg_total_relation_size(schemaname || '.' || tablename) as size_bytes
            FROM pg_tables
            WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
            ORDER BY size_bytes DESC;
        "
        ;;

    migrate)
        echo "🔄 Применение миграций..."
        docker-compose exec web alembic upgrade head
        ;;

    makemigrations)
        echo "📝 Создание новой миграции..."
        if [ -z "$2" ]; then
            echo "❌ Укажите сообщение для миграции: ./db_commands.sh makemigrations 'описание миграции'"
            exit 1
        fi
        docker-compose exec web alembic revision --autogenerate -m "$2"
        ;;

    *)
        echo "Student Gallery - Команды управления базой данных"
        echo ""
        echo "Использование: ./db_commands.sh [команда]"
        echo ""
        echo "Команды:"
        echo "  backup                    - Создать бэкап базы данных"
        echo "  restore <file>           - Восстановить базу данных из файла"
        echo "  shell                    - Открыть psql shell"
        echo "  reset                    - Полный сброс базы данных (осторожно!)"
        echo "  logs                     - Показать логи PostgreSQL"
        echo "  stats                    - Показать статистику базы данных"
        echo "  migrate                  - Применить миграции"
        echo "  makemigrations <message> - Создать новую миграцию"
        ;;
esac