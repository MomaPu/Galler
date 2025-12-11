import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib


class JSONDatabase:
    """Простая база данных на JSON файлах"""

    def __init__(self, db_path: str = "data/"):
        self.db_path = db_path
        self.users_file = os.path.join(db_path, "users.json")
        self.artworks_file = os.path.join(db_path, "artworks.json")
        self.init_db()

    def init_db(self):
        """Инициализация базы данных"""
        os.makedirs(self.db_path, exist_ok=True)

        if not os.path.exists(self.users_file):
            self.save_users([
                {
                    "id": 1,
                    "email": "student@example.com",
                    "full_name": "Иван Студентов",
                    "role": "student",
                    "password_hash": hashlib.sha256("password123".encode()).hexdigest(),
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                },
                {
                    "id": 2,
                    "email": "teacher@example.com",
                    "full_name": "Анна Преподаватель",
                    "role": "teacher",
                    "password_hash": hashlib.sha256("password123".encode()).hexdigest(),
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                }
            ])

        if not os.path.exists(self.artworks_file):
            self.save_artworks([])

    def load_users(self) -> List[Dict]:
        """Загрузка пользователей"""
        try:
            with open(self.users_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save_users(self, users: List[Dict]):
        """Сохранение пользователей"""
        with open(self.users_file, 'w', encoding='utf-8') as f:
            json.dump(users, f, indent=2, ensure_ascii=False)

    def load_artworks(self) -> List[Dict]:
        """Загрузка работ"""
        try:
            with open(self.artworks_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save_artworks(self, artworks: List[Dict]):
        """Сохранение работ"""
        with open(self.artworks_file, 'w', encoding='utf-8') as f:
            json.dump(artworks, f, indent=2, ensure_ascii=False)

    # Методы для работы с пользователями
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        users = self.load_users()
        for user in users:
            if user.get("id") == user_id and user.get("is_active", True):
                return user
        return None

    def get_user_by_email(self, email: str) -> Optional[Dict]:
        users = self.load_users()
        for user in users:
            if user.get("email") == email and user.get("is_active", True):
                return user
        return None

    def create_user(self, user_data: Dict) -> Dict:
        users = self.load_users()
        new_id = max([u.get("id", 0) for u in users] + [0]) + 1

        user = {
            "id": new_id,
            "email": user_data["email"],
            "full_name": user_data["full_name"],
            "role": user_data.get("role", "student"),
            "password_hash": hashlib.sha256(user_data["password"].encode()).hexdigest(),
            "is_active": True,
            "created_at": datetime.now().isoformat()
        }

        users.append(user)
        self.save_users(users)
        return user

    # Методы для работы с работами
    def create_artwork(self, artwork_data: Dict) -> Dict:
        artworks = self.load_artworks()
        new_id = max([a.get("id", 0) for a in artworks] + [0]) + 1

        artwork = {
            "id": new_id,
            "title": artwork_data["title"],
            "description": artwork_data.get("description", ""),
            "image_url": artwork_data["image_url"],
            "student_id": artwork_data["student_id"],
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "likes": 0,
            "views": 0,
            "file_size": artwork_data.get("file_size"),
            "content_type": artwork_data.get("content_type")
        }

        artworks.append(artwork)
        self.save_artworks(artworks)
        return artwork

    def get_user_artworks(self, user_id: int) -> List[Dict]:
        artworks = self.load_artworks()
        return [a for a in artworks if a.get("student_id") == user_id]


# Создаем экземпляр базы данных
db = JSONDatabase()