import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Конфигурация приложения"""
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    DATABASE_URL = "data/"  # Папка с JSON файлами
    UPLOAD_FOLDER = "uploads/artworks"
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}

    # Настройки безопасности
    ACCESS_TOKEN_EXPIRE_MINUTES = 30


config = Config()