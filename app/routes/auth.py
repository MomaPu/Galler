from fastapi import APIRouter, HTTPException, Form
from app.database import db
from app.models import APIResponse
from app.utils.security import verify_password, hash_password

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", response_model=APIResponse)
async def register_user(
        email: str = Form(...),
        full_name: str = Form(...),
        password: str = Form(...),
        role: str = Form("student")
):
    """Регистрация пользователя"""
    # Проверяем, существует ли пользователь
    existing_user = db.get_user_by_email(email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

    # Создаем пользователя
    user_data = {
        "email": email,
        "full_name": full_name,
        "password": password,
        "role": role
    }

    user = db.create_user(user_data)

    # Убираем пароль из ответа
    safe_user = user.copy()
    safe_user.pop("password_hash", None)

    return APIResponse(
        message="Регистрация успешна",
        data={"user": safe_user}
    )


@router.post("/login", response_model=APIResponse)
async def login_user(
        email: str = Form(...),
        password: str = Form(...)
):
    """Вход пользователя"""
    user = db.get_user_by_email(email)
    if not user or not verify_password(password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    # Убираем пароль из ответа
    safe_user = user.copy()
    safe_user.pop("password_hash", None)

    return APIResponse(
        message="Вход выполнен",
        data={"user": safe_user}
    )