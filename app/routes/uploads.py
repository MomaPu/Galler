from fastapi import APIRouter, HTTPException, File, UploadFile, Form
from app.database import db
from app.models import APIResponse
from app.utils.helpers import save_uploaded_file
from app.config import config
from datetime import datetime

router = APIRouter(prefix="/api", tags=["uploads"])


@router.post("/artworks", response_model=APIResponse)
async def create_artwork(
        title: str = Form(...),
        description: str = Form(""),
        student_id: int = Form(...),
        file: UploadFile = File(...)
):
    """Загрузить новую работу"""
    # Проверяем пользователя
    user = db.get_user_by_id(student_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    # Сохраняем файл
    file_url = save_uploaded_file(file, student_id)
    if not file_url:
        raise HTTPException(status_code=400, detail="Неподдерживаемый формат файла")

    # Создаем запись
    artwork_data = {
        "title": title,
        "description": description,
        "image_url": file_url,
        "student_id": student_id,
        "file_size": file.size,
        "content_type": file.content_type
    }

    artwork = db.create_artwork(artwork_data)

    return APIResponse(
        message="Работа успешно загружена",
        data={"artwork": artwork}
    )