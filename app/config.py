import os
from typing import List
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()


class Settings:
    def __init__(self):
        # Настройки приложения
        self.ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
        self.DEBUG = os.getenv("DEBUG", "true").lower() == "true"
        self.SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")

        # Используем SQLite для простоты
        self.DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./student_gallery.db")

        # Настройки загрузки файлов
        self.UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
        self.MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB

        # Разрешенные расширения файлов
        extensions = os.getenv("ALLOWED_EXTENSIONS", ".jpg,.jpeg,.png,.gif,.webp")
        self.ALLOWED_EXTENSIONS = [ext.strip() for ext in extensions.split(",")]
        self.ALLOWED_EXTENSIONS_SET = set(self.ALLOWED_EXTENSIONS)

        # Настройки сессий
        self.SESSION_LIFETIME = int(os.getenv("SESSION_LIFETIME", "604800"))

        # CORS настройки
        origins = os.getenv("CORS_ORIGINS", "http://localhost:8001")
        self.CORS_ORIGINS = [origin.strip() for origin in origins.split(",")]


settings = Settings()