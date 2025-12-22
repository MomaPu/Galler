import hashlib
from datetime import datetime, timedelta
from fastapi import Request, HTTPException
from fastapi.responses import RedirectResponse
import secrets
import json
import os
from sqlalchemy.orm import Session
from sqlalchemy import text


# Функции для работы с сессиями в PostgreSQL
def create_session(user_id: int, user_role: str, db: Session) -> str:
    """Создание новой сессии в базе данных"""
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(days=7)

    db.execute(
        text("""
            INSERT INTO sessions (id, user_id, user_role, created_at, expires_at, last_activity)
            VALUES (:session_id, :user_id, :user_role, NOW(), :expires_at, NOW())
        """),
        {
            "session_id": session_id,
            "user_id": user_id,
            "user_role": user_role,
            "expires_at": expires_at
        }
    )
    db.commit()

    return session_id


def get_session_db(session_id: str, db: Session):
    """Получение сессии по ID из базы данных"""
    if not session_id:
        return None

    try:
        # Получаем сессию и проверяем не истекла ли она
        session = db.execute(
            text("""
                SELECT s.*, u.email, u.full_name 
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.id = :session_id AND s.expires_at > NOW() AND u.is_active = true
            """),
            {"session_id": session_id}
        ).fetchone()

        if session:
            # Обновляем время последней активности
            db.execute(
                text("UPDATE sessions SET last_activity = NOW() WHERE id = :session_id"),
                {"session_id": session_id}
            )
            db.commit()

            session_dict = dict(session._mapping)
            session_dict["created_at"] = session_dict["created_at"].isoformat()
            session_dict["expires_at"] = session_dict["expires_at"].isoformat()
            session_dict["last_activity"] = session_dict["last_activity"].isoformat()

            return session_dict

        return None
    except Exception as e:
        print(f"Error getting session: {e}")
        return None


def delete_session(session_id: str, db: Session):
    """Удаление сессии из базы данных"""
    try:
        db.execute(
            text("DELETE FROM sessions WHERE id = :session_id"),
            {"session_id": session_id}
        )
        db.commit()
    except Exception as e:
        print(f"Error deleting session: {e}")


def cleanup_expired_sessions(db: Session):
    """Очистка истекших сессий"""
    try:
        db.execute(
            text("DELETE FROM sessions WHERE expires_at <= NOW()")
        )
        db.commit()
    except Exception as e:
        print(f"Error cleaning up sessions: {e}")


# Для обратной совместимости (можно удалить позже)
def get_session(session_id: str):
    """Устаревшая функция - использовать get_session_db вместо этого"""
    return None


def init_auth():
    """Инициализация системы аутентификации"""
    # Создаем директории если они не существуют
    if not os.path.exists("data"):
        os.makedirs("data")

    print("🔐 Система аутентификации активирована (PostgreSQL)")


class AuthMiddleware:
    """Middleware для проверки аутентификации"""

    def __init__(self, require_auth=True, require_role=None):
        self.require_auth = require_auth
        self.require_role = require_role

    async def __call__(self, request: Request):
        # Получаем session_id из cookies
        session_id = request.cookies.get("session_id")

        # Для маршрутов, которые не требуют аутентификации сразу возвращаемся
        if not self.require_auth and not session_id:
            return None

        # Здесь должна быть логика получения сессии из БД
        # Но т.к. мы не имеем доступа к db в middleware,
        # это делается в основном auth middleware в app/main.py

        return None


def get_current_user(request: Request):
    """Получить текущего пользователя"""
    return request.state.user if hasattr(request.state, 'user') else None