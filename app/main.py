from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import os
import sqlite3
import hashlib
import json
from datetime import datetime, timedelta
import secrets
from pathlib import Path

from app.config import settings

app = FastAPI(
    title="Student Gallery",
    description="Платформа для публикации студенческих работ",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Создаем необходимые директории
os.makedirs("app/static", exist_ok=True)
os.makedirs("app/templates", exist_ok=True)
os.makedirs("uploads/artworks", exist_ok=True)

# Монтирование статических файлов
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Инициализация шаблонов
templates = Jinja2Templates(directory="app/templates")


# Функции для работы с SQLite
def get_db_connection():
    """Получить соединение с базой данных"""
    conn = sqlite3.connect('student_gallery.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Инициализация базы данных"""
    print("🔧 Инициализация базы данных SQLite...")

    conn = get_db_connection()
    cursor = conn.cursor()

    # Создаем таблицу пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login_at TIMESTAMP,
            profile_image TEXT,
            bio TEXT
        )
    ''')

    # Создаем таблицу работ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS artworks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            image_url TEXT NOT NULL,
            student_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            likes INTEGER DEFAULT 0,
            views INTEGER DEFAULT 0,
            file_size INTEGER,
            content_type TEXT,
            approved_by INTEGER,
            approved_at TIMESTAMP,
            rejection_reason TEXT,
            FOREIGN KEY (student_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (approved_by) REFERENCES users (id) ON DELETE SET NULL
        )
    ''')

    # Создаем таблицу сессий
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            user_role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL,
            last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')

    # Проверяем наличие необходимых колонок (для обновления существующей БД)
    cursor.execute("PRAGMA table_info(artworks)")
    columns = [col[1] for col in cursor.fetchall()]

    # Добавляем отсутствующие колонки
    if 'approved_by' not in columns:
        cursor.execute("ALTER TABLE artworks ADD COLUMN approved_by INTEGER")
        print("✅ Добавлена колонка approved_by")

    if 'approved_at' not in columns:
        cursor.execute("ALTER TABLE artworks ADD COLUMN approved_at TIMESTAMP")
        print("✅ Добавлена колонка approved_at")

    if 'rejection_reason' not in columns:
        cursor.execute("ALTER TABLE artworks ADD COLUMN rejection_reason TEXT")
        print("✅ Добавлена колонка rejection_reason")

    if 'updated_at' not in columns:
        cursor.execute("ALTER TABLE artworks ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        print("✅ Добавлена колонка updated_at")

    # Проверяем наличие демо пользователей
    cursor.execute(
        "SELECT COUNT(*) FROM users WHERE email IN ('student@example.com', 'teacher@example.com', 'admin@example.com', 'moderator@example.com')")
    count = cursor.fetchone()[0]

    if count < 4:
        print("👤 Создание демо пользователей...")
        # Создаем демо пользователей
        demo_data = [
            ('student@example.com', 'Иван Студентов', hashlib.sha256('password123'.encode()).hexdigest(), 'student'),
            ('teacher@example.com', 'Анна Преподаватель', hashlib.sha256('password123'.encode()).hexdigest(),
             'teacher'),
            ('admin@example.com', 'Администратор Системы', hashlib.sha256('admin123'.encode()).hexdigest(), 'admin'),
            ('moderator@example.com', 'Модератор Тестов', hashlib.sha256('moderator123'.encode()).hexdigest(),
             'teacher')
        ]

        for email, full_name, password_hash, role in demo_data:
            cursor.execute('''
                INSERT OR IGNORE INTO users (email, full_name, password_hash, role, is_active)
                VALUES (?, ?, ?, ?, 1)
            ''', (email, full_name, password_hash, role))

    conn.commit()
    conn.close()
    print("✅ База данных инициализирована")


# Middleware для проверки аутентификации
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # Пропускаем статические файлы
    if request.url.path.startswith(("/static", "/uploads")):
        return await call_next(request)

    # Получаем session_id из cookies
    session_id = request.cookies.get("session_id")

    session = None
    if session_id:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT s.*, u.email, u.full_name, u.role 
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.id = ? AND s.expires_at > datetime('now') AND u.is_active = 1
            ''', (session_id,))

            session_data = cursor.fetchone()

            if session_data:
                # Обновляем время последней активности
                cursor.execute(
                    "UPDATE sessions SET last_activity = datetime('now') WHERE id = ?",
                    (session_id,)
                )
                conn.commit()

                session = {
                    "user_id": session_data["user_id"],
                    "user_role": session_data["role"],  # Берем роль из users таблицы
                    "email": session_data["email"],
                    "full_name": session_data["full_name"]
                }

            conn.close()
        except Exception as e:
            print(f"Session error: {e}")

    # Добавляем информацию о пользователе в request.state
    if session:
        request.state.user = session
        request.state.user_id = session["user_id"]
        request.state.user_role = session["user_role"]
    else:
        request.state.user = None
        request.state.user_id = None
        request.state.user_role = None

    # Проверяем защищенные маршруты
    protected_routes = ["/upload", "/moderation", "/api/moderate"]

    if request.url.path in protected_routes and not session:
        return RedirectResponse("/login", status_code=302)

    response = await call_next(request)
    return response


# API маршруты
@app.get("/api")
async def api_root():
    return {
        "message": "🎨 Student Gallery API",
        "version": "2.0.0",
        "database": "SQLite",
        "endpoints": {
            "docs": "/api/docs",
            "health": "/api/health",
            "artworks": "/api/artworks",
            "users": "/api/users"
        }
    }


@app.get("/api/health")
async def health():
    """Проверка здоровья приложения"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Проверяем подключение к базе данных
        cursor.execute("SELECT 1")

        # Получаем статистику
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
        users_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM artworks")
        artworks_count = cursor.fetchone()[0]

        conn.close()

        return {
            "status": "healthy",
            "service": "student-gallery",
            "database": "connected",
            "timestamp": datetime.now().isoformat(),
            "stats": {
                "users": users_count,
                "artworks": artworks_count
            }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "student-gallery",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.get("/api/artworks")
async def get_all_artworks():
    """Получить все работы"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, u.full_name as student_name 
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.status = 'approved'
            ORDER BY a.created_at DESC
        ''')

        artworks = cursor.fetchall()
        conn.close()

        artworks_list = []
        for artwork in artworks:
            artwork_dict = dict(artwork)
            artworks_list.append(artwork_dict)

        return {
            "count": len(artworks_list),
            "artworks": artworks_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# Аутентификация API
@app.post("/api/auth/register")
async def register_user(
        email: str = Form(...),
        full_name: str = Form(...),
        password: str = Form(...)
):
    """Регистрация пользователя"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Проверяем, существует ли пользователь
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            conn.close()
            raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

        # Все новые пользователи - студенты
        role = "student"
        password_hash = hashlib.sha256(password.encode()).hexdigest()

        # Создаем нового пользователя
        cursor.execute('''
            INSERT INTO users (email, full_name, password_hash, role, is_active)
            VALUES (?, ?, ?, ?, 1)
        ''', (email, full_name, password_hash, role))

        user_id = cursor.lastrowid

        # Получаем данные пользователя
        cursor.execute('''
            SELECT id, email, full_name, role, created_at
            FROM users WHERE id = ?
        ''', (user_id,))

        user = cursor.fetchone()

        # Создаем сессию
        session_id = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(days=7)

        cursor.execute('''
            INSERT INTO sessions (id, user_id, user_role, expires_at)
            VALUES (?, ?, ?, ?)
        ''', (session_id, user_id, role, expires_at))

        conn.commit()
        conn.close()

        user_dict = dict(user)

        return {
            "message": "Регистрация успешна",
            "user": user_dict,
            "session_id": session_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка регистрации: {str(e)}")


@app.post("/api/auth/login")
async def login_user(
        email: str = Form(...),
        password: str = Form(...)
):
    """Вход пользователя"""
    try:
        password_hash = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        cursor = conn.cursor()

        # Ищем пользователя
        cursor.execute('''
            SELECT id, email, full_name, role, created_at
            FROM users 
            WHERE email = ? AND password_hash = ? AND is_active = 1
        ''', (email, password_hash))

        user = cursor.fetchone()

        if not user:
            conn.close()
            raise HTTPException(status_code=401, detail="Неверный email или пароль")

        # Обновляем время последнего входа
        cursor.execute(
            "UPDATE users SET last_login_at = datetime('now') WHERE id = ?",
            (user["id"],)
        )

        # Создаем сессию
        session_id = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(days=7)

        cursor.execute('''
            INSERT INTO sessions (id, user_id, user_role, expires_at)
            VALUES (?, ?, ?, ?)
        ''', (session_id, user["id"], user["role"], expires_at))

        conn.commit()
        conn.close()

        user_dict = dict(user)

        return {
            "message": "Вход выполнен",
            "user": user_dict,
            "session_id": session_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка входа: {str(e)}")


# API для профиля
@app.get("/api/user/profile")
async def get_current_user_profile(request: Request):
    """Получить профиль текущего пользователя"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, full_name, role, created_at, 
                   profile_image, bio, last_login_at
            FROM users
            WHERE id = ? AND is_active = 1
        ''', (user_id,))

        user = cursor.fetchone()
        conn.close()

        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        user_dict = dict(user)

        return {"user": user_dict}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка базы данных: {str(e)}")


@app.get("/api/user/artworks")
async def get_current_user_artworks(request: Request):
    """Получить работы текущего пользователя"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM artworks
            WHERE student_id = ?
            ORDER BY created_at DESC
        ''', (user_id,))

        artworks = cursor.fetchall()
        conn.close()

        artworks_list = []
        for artwork in artworks:
            artwork_dict = dict(artwork)
            artworks_list.append(artwork_dict)

        return {"artworks": artworks_list}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка базы данных: {str(e)}")


# HTML страницы
@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    """Главная страница"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM artworks")
        artworks_count = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
        users_count = cursor.fetchone()[0] or 0

        cursor.execute('''
            SELECT a.*, u.full_name as student_name 
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.status = 'approved'
            ORDER BY a.created_at DESC
            LIMIT 3
        ''')

        recent_artworks = cursor.fetchall()
        conn.close()

        recent_list = []
        for artwork in recent_artworks:
            artwork_dict = dict(artwork)
            recent_list.append(artwork_dict)

        # Проверяем авторизацию
        is_authenticated = hasattr(request.state, 'user') and request.state.user
        # Получаем полные данные пользователя
        current_user_data = None
        if hasattr(request.state, 'user') and request.state.user:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                    SELECT id, email, full_name, role, profile_image
                    FROM users WHERE id = ?
                ''', (request.state.user_id,))
            user = cursor.fetchone()
            conn.close()
            if user:
                current_user_data = dict(user)

        return templates.TemplateResponse("index.html", {
            "request": request,
            "artworks_count": artworks_count,
            "users_count": users_count,
            "recent_artworks": recent_list,
            "is_authenticated": is_authenticated,
            "current_user": current_user_data  # Передаем полные данные
        })
    except Exception as e:
        print(f"Home page error: {e}")
        return templates.TemplateResponse("index.html", {
            "request": request,
            "artworks_count": 0,
            "users_count": 0,
            "recent_artworks": [],
            "is_authenticated": False,
            "current_user": None
        })
    except Exception as e:
        print(f"Home page error: {e}")
        return templates.TemplateResponse("index.html", {
            "request": request,
            "artworks_count": 0,
            "users_count": 0,
            "recent_artworks": [],
            "is_authenticated": False,
            "current_user": None
        })


@app.get("/gallery", response_class=HTMLResponse)
async def gallery_page(request: Request):
    """Страница галереи"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, u.full_name as student_name 
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.status = 'approved'
            ORDER BY a.created_at DESC
        ''')

        artworks = cursor.fetchall()
        conn.close()

        artworks_list = []
        for artwork in artworks:
            artwork_dict = dict(artwork)
            artworks_list.append(artwork_dict)

        # Получаем информацию о текущем пользователе
        is_authenticated = hasattr(request.state, 'user') and request.state.user
        current_user = None

        if is_authenticated:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, email, full_name, role, profile_image
                FROM users WHERE id = ?
            ''', (request.state.user_id,))
            user = cursor.fetchone()
            conn.close()
            if user:
                current_user = dict(user)

        return templates.TemplateResponse("gallery.html", {
            "request": request,
            "artworks": artworks_list,
            "artworks_count": len(artworks_list),
            "is_authenticated": is_authenticated,
            "current_user": current_user
        })
    except Exception as e:
        return templates.TemplateResponse("gallery.html", {
            "request": request,
            "artworks": [],
            "artworks_count": 0,
            "is_authenticated": False,
            "current_user": None
        })


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Страница входа"""
    if hasattr(request.state, 'user') and request.state.user:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Страница регистрации"""
    if hasattr(request.state, 'user') and request.state.user:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse("register.html", {"request": request})


@app.post("/api/upload")
async def upload_file(
        request: Request,
        file: UploadFile = File(...),
        title: str = Form(...),
        description: str = Form("")
):
    """Загрузка файла на сервер"""
    print(f"DEBUG: Upload started for user {request.state.user_id if hasattr(request.state, 'user_id') else 'unknown'}")

    # Проверка авторизации
    if not hasattr(request.state, 'user') or not request.state.user:
        return JSONResponse({"detail": "Требуется авторизация"}, status_code=401)

    try:
        user_id = request.state.user_id

        # Проверка типа файла
        allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
        if file.content_type not in allowed_types:
            return JSONResponse({"detail": "Неподдерживаемый формат файла"}, status_code=400)

        # Проверка размера (10MB)
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)

        if file_size > 10 * 1024 * 1024:
            return JSONResponse({"detail": "Файл слишком большой (максимум 10MB)"}, status_code=400)

        # Генерируем имя файла
        import uuid
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"

        # Сохраняем файл
        upload_dir = Path("uploads/artworks")
        upload_dir.mkdir(exist_ok=True)
        file_path = upload_dir / filename

        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Сохраняем в базу данных
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
                    INSERT INTO artworks (title, description, image_url, student_id, 
                                         status, file_size, content_type, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'pending', ?, ?, datetime('now'), datetime('now'))
                ''', (
            title,
            description,
            f"/uploads/artworks/{filename}",
            user_id,
            file_size,
            file.content_type
        ))

        conn.commit()
        conn.close()

        return {
            "message": "Работа успешно загружена и отправлена на модерацию",
            "title": title,
            "filename": filename,
            "size": file_size
        }

    except Exception as e:
        print(f"Upload error: {e}")
    return JSONResponse({"detail": f"Ошибка загрузки: {str(e)}"}, status_code=500)


@app.post("/api/upload")
async def upload_artwork(
        request: Request,
        title: str = Form(...),
        description: str = Form(""),
        file: UploadFile = File(...)
):
    """Загрузка новой работы"""
    # Проверяем авторизацию
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    try:
        user_id = request.state.user_id

        # Проверяем тип файла
        allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Неподдерживаемый формат файла")

        # Проверяем размер файла (максимум 10MB)
        file.file.seek(0, 2)  # Перемещаемся в конец файла
        file_size = file.file.tell()
        file.file.seek(0)  # Возвращаемся в начало

        if file_size > 10 * 1024 * 1024:  # 10 MB
            raise HTTPException(status_code=400, detail="Файл слишком большой. Максимум 10MB")

        # Генерируем имя файла
        file_extension = os.path.splitext(file.filename)[1]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{user_id}_{timestamp}{file_extension}"

        # Сохраняем файл
        upload_folder = Path("uploads/artworks")
        upload_folder.mkdir(parents=True, exist_ok=True)
        file_path = upload_folder / safe_filename

        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Сохраняем информацию в базу данных
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO artworks (title, description, image_url, student_id, status, file_size, content_type)
            VALUES (?, ?, ?, ?, 'pending', ?, ?)
        ''', (
            title,
            description,
            f"/uploads/artworks/{safe_filename}",
            user_id,
            file_size,
            file.content_type
        ))

        artwork_id = cursor.lastrowid

        # Получаем данные о созданной работе
        cursor.execute('''
            SELECT a.*, u.full_name as student_name 
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.id = ?
        ''', (artwork_id,))

        artwork = cursor.fetchone()
        conn.commit()
        conn.close()

        return {
            "message": "Работа успешно загружена и отправлена на модерацию",
            "artwork": dict(artwork)
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка загрузки: {str(e)}")



@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """Страница профиля"""
    if not hasattr(request.state, 'user') or not request.state.user:
        return RedirectResponse("/login", status_code=302)

    # Получаем данные пользователя
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, full_name, role, created_at, 
                   profile_image, bio, last_login_at
            FROM users
            WHERE id = ? AND is_active = 1
        ''', (request.state.user_id,))

        user = cursor.fetchone()

        cursor.execute('''
            SELECT * FROM artworks
            WHERE student_id = ?
            ORDER BY created_at DESC
        ''', (request.state.user_id,))

        artworks = cursor.fetchall()
        conn.close()

        user_dict = dict(user) if user else None
        artworks_list = [dict(artwork) for artwork in artworks]

        return templates.TemplateResponse("profile.html", {
            "request": request,
            "current_user": user_dict,
            "artworks": artworks_list,
            "artworks_count": len(artworks_list)
        })
    except Exception as e:
        print(f"Profile error: {e}")
        return RedirectResponse("/", status_code=302)


@app.get("/logout")
async def logout(request: Request):
    """Выход из системы"""
    session_id = request.cookies.get("session_id")
    if session_id:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Logout error: {e}")

    response = RedirectResponse("/", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске"""
    print("🚀 Запуск Student Gallery...")
    print(f"🌐 Режим: {settings.ENVIRONMENT}")
    print(f"📁 Загрузки: {settings.UPLOAD_FOLDER}")
    print(f"🗄️  База данных: SQLite")
    init_database()
    print("✅ Приложение готово к работе!")


@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    """Страница загрузки"""
    if not hasattr(request.state, 'user') or not request.state.user:
        return RedirectResponse("/login", status_code=302)

    # Получаем данные пользователя для передачи в шаблон
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, full_name, role, created_at, 
                   profile_image, bio, last_login_at
            FROM users
            WHERE id = ? AND is_active = 1
        ''', (request.state.user_id,))

        user = cursor.fetchone()
        conn.close()

        if not user:
            return RedirectResponse("/login", status_code=302)

        user_dict = dict(user)

        return templates.TemplateResponse("upload.html", {
            "request": request,
            "current_user": user_dict,
            "is_authenticated": True
        })

    except Exception as e:
        print(f"Upload page error: {e}")
        return RedirectResponse("/", status_code=302)


@app.exception_handler(404)
async def not_found(request: Request, exc):
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)


@app.get("/moderation", response_class=HTMLResponse)
async def moderation_page(request: Request):
    """Страница модерации (только для учителей и админов)"""
    print(f"=== MODERATION PAGE ACCESS ===")
    print(f"Path: {request.url.path}")
    print(f"User in state: {request.state.user if hasattr(request.state, 'user') else 'No user'}")
    print(f"User ID: {request.state.user_id if hasattr(request.state, 'user_id') else 'No ID'}")
    print(f"User Role: {request.state.user_role if hasattr(request.state, 'user_role') else 'No role'}")

    if not hasattr(request.state, 'user') or not request.state.user:
        print("DEBUG: No user, redirecting to login")
        return RedirectResponse("/login", status_code=302)

    print(f"DEBUG: User role from state: {request.state.user_role}")

    # Проверяем роль напрямую из request.state
    if request.state.user_role not in ['teacher', 'admin']:
        print(f"DEBUG: Access denied. Role: {request.state.user_role}")
        return RedirectResponse("/", status_code=302)

    print(f"DEBUG: Access granted for role: {request.state.user_role}")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Получаем полные данные пользователя для шаблона
        cursor.execute('''
            SELECT id, email, full_name, role, profile_image
            FROM users WHERE id = ? AND is_active = 1
        ''', (request.state.user_id,))

        user = cursor.fetchone()

        if not user:
            conn.close()
            print("DEBUG: User not found in DB")
            return RedirectResponse("/login", status_code=302)

        user_dict = dict(user)
        print(f"DEBUG: User from DB: {user_dict}")

        # Получаем статистику
        cursor.execute("SELECT COUNT(*) FROM artworks WHERE status = 'pending'")
        pending_count = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM artworks WHERE status = 'approved'")
        approved_count = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM artworks WHERE status = 'rejected'")
        rejected_count = cursor.fetchone()[0] or 0

        print(f"DEBUG: Stats - pending: {pending_count}, approved: {approved_count}, rejected: {rejected_count}")

        # Работы на модерацию
        cursor.execute('''
            SELECT a.*, u.full_name as student_name, u.email as student_email
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.status = 'pending'
            ORDER BY a.created_at DESC
        ''')
        pending_artworks = cursor.fetchall()

        # Одобренные работы
        cursor.execute('''
            SELECT a.*, u.full_name as student_name, 
                   m.full_name as moderator_name
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            LEFT JOIN users m ON a.approved_by = m.id
            WHERE a.status = 'approved'
            ORDER BY a.approved_at DESC
            LIMIT 20
        ''')
        approved_artworks = cursor.fetchall()

        # Отклоненные работы
        cursor.execute('''
            SELECT a.*, u.full_name as student_name,
                   m.full_name as moderator_name
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            LEFT JOIN users m ON a.approved_by = m.id
            WHERE a.status = 'rejected'
            ORDER BY a.created_at DESC
            LIMIT 20
        ''')
        rejected_artworks = cursor.fetchall()

        conn.close()

        # Конвертируем в словари
        pending_list = [dict(artwork) for artwork in pending_artworks]
        approved_list = [dict(artwork) for artwork in approved_artworks]
        rejected_list = [dict(artwork) for artwork in rejected_artworks]

        print(f"DEBUG: Found {len(pending_list)} pending artworks")

        return templates.TemplateResponse("moderation.html", {
            "request": request,
            "current_user": user_dict,
            "pending_count": pending_count,
            "approved_count": approved_count,
            "rejected_count": rejected_count,
            "pending_artworks": pending_list,
            "approved_artworks": approved_list,
            "rejected_artworks": rejected_list
        })

    except Exception as e:
        print(f"ERROR in moderation_page: {e}")
        import traceback
        traceback.print_exc()
        return RedirectResponse("/", status_code=302)


@app.post("/api/moderate/approve/{artwork_id}")
async def approve_artwork(artwork_id: int, request: Request):
    """Одобрить работу"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    if request.state.user_role not in ['teacher', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Проверяем существование работы
        cursor.execute('''
            SELECT * FROM artworks 
            WHERE id = ? AND status = 'pending'
        ''', (artwork_id,))

        artwork = cursor.fetchone()
        if not artwork:
            conn.close()
            raise HTTPException(status_code=404, detail="Работа не найдена или уже проверена")

        # Обновляем статус
        cursor.execute('''
            UPDATE artworks 
            SET status = 'approved', 
                approved_by = ?,
                approved_at = datetime('now')
            WHERE id = ?
        ''', (request.state.user_id, artwork_id))

        conn.commit()

        # Получаем обновленные данные
        cursor.execute('''
            SELECT a.*, u.full_name as student_name, u.email
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.id = ?
        ''', (artwork_id,))

        updated_artwork = cursor.fetchone()
        conn.close()

        return {
            "message": "Работа одобрена",
            "artwork": dict(updated_artwork)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


@app.post("/api/moderate/reject/{artwork_id}")
async def reject_artwork(artwork_id: int, request: Request, data: dict = None):
    """Отклонить работу"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    if request.state.user_role not in ['teacher', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    try:
        reason = data.get('reason', '') if data else ''

        conn = get_db_connection()
        cursor = conn.cursor()

        # Проверяем существование работы
        cursor.execute('''
            SELECT * FROM artworks 
            WHERE id = ? AND status = 'pending'
        ''', (artwork_id,))

        artwork = cursor.fetchone()
        if not artwork:
            conn.close()
            raise HTTPException(status_code=404, detail="Работа не найдена или уже проверена")

        # Обновляем статус
        cursor.execute('''
            UPDATE artworks 
            SET status = 'rejected', 
                approved_by = ?,
                rejection_reason = ?,
                approved_at = datetime('now')
            WHERE id = ?
        ''', (request.state.user_id, reason, artwork_id))

        conn.commit()
        conn.close()

        return {
            "message": "Работа отклонена",
            "artwork_id": artwork_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


@app.get("/api/moderate/pending")
async def get_pending_artworks(request: Request):
    """Получить работы на модерацию (API)"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    if request.state.user_role not in ['teacher', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT a.*, u.full_name as student_name, u.email
            FROM artworks a
            JOIN users u ON a.student_id = u.id
            WHERE a.status = 'pending'
            ORDER BY a.created_at DESC
        ''')

        artworks = cursor.fetchall()
        conn.close()

        artworks_list = [dict(artwork) for artwork in artworks]

        return {
            "count": len(artworks_list),
            "artworks": artworks_list
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")
