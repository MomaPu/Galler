from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.database import db
from app.models import APIResponse

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/", response_model=APIResponse)
async def api_root():
    """Корень API"""
    return APIResponse(
        message="🎨 Student Gallery API",
        data={
            "endpoints": {
                "GET /api": "Информация об API",
                "GET /api/health": "Проверка здоровья",
                "GET /api/artworks": "Список работ",
                "GET /api/users": "Список пользователей",
                "GET /api/stats": "Статистика"
            },
            "version": "1.0.0"
        }
    )


@router.get("/health", response_model=APIResponse)
async def health_check():
    """Проверка здоровья API"""
    return APIResponse(
        message="API здоров",
        data={"status": "healthy"}
    )


@router.get("/artworks", response_model=APIResponse)
async def get_artworks(
        limit: int = Query(100, ge=1, le=100),
        status: Optional[str] = None
):
    """Получить список работ"""
    artworks = db.load_artworks()

    if status:
        artworks = [a for a in artworks if a.get("status") == status]

    # Добавляем имена пользователей
    users = db.load_users()
    user_dict = {u["id"]: u["full_name"] for u in users}

    for artwork in artworks:
        artwork["student_name"] = user_dict.get(artwork["student_id"], "Неизвестно")

    # Сортируем по дате
    artworks.sort(key=lambda x: x.get("created_at", ""), reverse=True)

    return APIResponse(
        message=f"Найдено {len(artworks)} работ",
        data={
            "artworks": artworks[:limit],
            "total": len(artworks),
            "count": len(artworks[:limit])
        }
    )


@router.get("/users", response_model=APIResponse)
async def get_users():
    """Получить список пользователей"""
    users = db.load_users()
    # Убираем пароли из ответа
    safe_users = []
    for user in users:
        if user.get("is_active", True):
            safe_user = user.copy()
            safe_user.pop("password_hash", None)
            safe_users.append(safe_user)

    return APIResponse(
        message=f"Найдено {len(safe_users)} пользователей",
        data={
            "users": safe_users,
            "count": len(safe_users)
        }
    )


@router.get("/stats", response_model=APIResponse)
async def get_stats():
    """Получить статистику"""
    users = db.load_users()
    artworks = db.load_artworks()

    # Статистика по статусам работ
    status_counts = {"pending": 0, "approved": 0, "rejected": 0}
    for artwork in artworks:
        status = artwork.get("status", "pending")
        if status in status_counts:
            status_counts[status] += 1

    # Статистика по ролям пользователей
    role_counts = {"student": 0, "teacher": 0}
    for user in users:
        if user.get("is_active", True):
            role = user.get("role", "student")
            if role in role_counts:
                role_counts[role] += 1

    return APIResponse(
        message="Статистика системы",
        data={
            "artworks": {
                "total": len(artworks),
                **status_counts
            },
            "users": {
                "total": len([u for u in users if u.get("is_active", True)]),
                **role_counts
            }
        }
    )