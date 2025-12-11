.PHONY: help build up down logs restart clean dev test

help: ## Показать это сообщение
	@echo "Student Gallery - Docker управление"
	@echo ""
	@echo "Использование:"
	@echo "  make [команда]"
	@echo ""
	@echo "Команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Собрать Docker образы
	docker-compose build

up: ## Запустить контейнеры
	docker-compose up -d

down: ## Остановить контейнеры
	docker-compose down

logs: ## Показать логи контейнеров
	docker-compose logs -f

restart: ## Перезапустить контейнеры
	docker-compose restart

clean: ## Очистить контейнеры и volumes
	docker-compose down -v
	docker system prune -f

dev: ## Запустить в режиме разработки
	docker-compose up

test: ## Запустить тесты
	docker-compose exec web python -m pytest

shell: ## Открыть shell в контейнере
	docker-compose exec web /bin/bash

db-backup: ## Создать бэкап базы данных
	@mkdir -p backups
	@docker-compose exec web tar czf /tmp/backup.tar.gz -C /app/data .
	@docker cp student-gallery:/tmp/backup.tar.gz ./backups/backup-$$(date +%Y%m%d-%H%M%S).tar.gz
	@echo "✅ Бэкап создан в ./backups/"

db-restore: ## Восстановить базу данных из бэкапа
	@if [ -z "$(BACKUP)" ]; then \
		echo "❌ Укажите файл бэкапа: make db-restore BACKUP=backups/backup-*.tar.gz"; \
		exit 1; \
	fi
	@docker cp $(BACKUP) student-gallery:/tmp/restore.tar.gz
	@docker-compose exec web tar xzf /tmp/restore.tar.gz -C /app/data
	@echo "✅ База данных восстановлена"

status: ## Показать статус контейнеров
	docker-compose ps

migrate: ## Выполнить миграции базы данных
	docker-compose exec web python -c "from app.main import init_database; init_database()"
	@echo "✅ Миграции выполнены"