import hashlib
from datetime import datetime, timedelta
from fastapi import Request, HTTPException
from fastapi.responses import RedirectResponse
import secrets
import json
import os

# Файл для хранения сессий
SESSIONS_FILE = "data/sessions.json"


def init_auth():
    """Инициализация системы аутентификации"""
    if not os.path.exists("data"):
        os.makedirs("data")

    if not os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE, 'w') as f:
            json.dump({}, f)


def create_session(user_id: int, user_role: str = "student") -> str:
    """Создание новой сессии"""
    session_id = secrets.token_urlsafe(32)

    with open(SESSIONS_FILE, 'r') as f:
        sessions = json.load(f)

    sessions[session_id] = {
        "user_id": user_id,
        "user_role": user_role,
        "created_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(days=7)).isoformat()
    }

    with open(SESSIONS_FILE, 'w') as f:
        json.dump(sessions, f, indent=2)

    return session_id


def get_session(session_id: str):
    """Получение сессии по ID"""
    if not session_id:
        return None

    try:
        with open(SESSIONS_FILE, 'r') as f:
            sessions = json.load(f)

        if session_id in sessions:
            session = sessions[session_id]
            expires_at = datetime.fromisoformat(session["expires_at"])

            # Проверяем не истекла ли сессия
            if datetime.now() < expires_at:
                return session

        return None
    except:
        return None


def delete_session(session_id: str):
    """Удаление сессии"""
    try:
        with open(SESSIONS_FILE, 'r') as f:
            sessions = json.load(f)

        if session_id in sessions:
            del sessions[session_id]

        with open(SESSIONS_FILE, 'w') as f:
            json.dump(sessions, f, indent=2)
    except:
        pass


class AuthMiddleware:
    """Middleware для проверки аутентификации"""

    def __init__(self, require_auth=True, require_role=None):
        self.require_auth = require_auth
        self.require_role = require_role

    async def __call__(self, request: Request):
        # Получаем session_id из cookies
        session_id = request.cookies.get("session_id")

        # Проверяем сессию
        session = get_session(session_id) if session_id else None

        if self.require_auth and not session:
            # Если требуется аутентификация, но пользователь не авторизован
            return RedirectResponse("/login", status_code=302)

        if session and self.require_role and session["user_role"] not in self.require_role:
            # Если нужна определенная роль, но у пользователя её нет
            raise HTTPException(status_code=403, detail="Недостаточно прав")

        # Добавляем информацию о пользователе в request.state
        request.state.user = session
        request.state.user_id = session["user_id"] if session else None
        request.state.user_role = session["user_role"] if session else None

        return None


def get_current_user(request: Request):
    """Получить текущего пользователя"""
    return request.state.user if hasattr(request.state, 'user') else None


def login_required(func):
    """Декоратор для защиты маршрутов"""

    async def wrapper(request: Request, *args, **kwargs):
        if not request.state.user:
            return RedirectResponse("/login", status_code=302)
        return await func(request, *args, **kwargs)

    return wrapper


def role_required(roles):
    """Декоратор для проверки роли"""

    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            if not request.state.user:
                return RedirectResponse("/login", status_code=302)

            if request.state.user_role not in roles:
                raise HTTPException(status_code=403, detail="Недостаточно прав")

            return await func(request, *args, **kwargs)

        return wrapper

    return decorator