import os
from datetime import datetime
from typing import Optional
from app.config import config


def save_uploaded_file(file, user_id: int) -> Optional[str]:
    """Сохраняет загруженный файл и возвращает его путь"""
    try:
        # Проверяем расширение
        _, ext = os.path.splitext(file.filename)
        if ext.lower() not in config.ALLOWED_EXTENSIONS:
            return None

        # Генерируем имя файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"artwork_{user_id}_{timestamp}{ext}"
        filepath = os.path.join(config.UPLOAD_FOLDER, filename)

        # Сохраняем файл
        with open(filepath, "wb") as buffer:
            content = file.file.read()
            buffer.write(content)

        return f"/{filepath.replace(os.sep, '/')}"
    except Exception:
        return None


def format_date(date_string: str) -> str:
    """Форматирует дату для отображения"""
    try:
        dt = datetime.fromisoformat(date_string)
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return date_string