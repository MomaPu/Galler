from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional

from starlette.responses import FileResponse

# Импортируем нашу систему аутентификации
from app.auth import init_auth, create_session, delete_session, get_current_user, login_required, role_required

app = FastAPI(
    title="Student Gallery",
    description="Платформа для публикации студенческих работ",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Создаем необходимые директории
os.makedirs("app/static", exist_ok=True)
os.makedirs("app/templates", exist_ok=True)
os.makedirs("uploads/artworks", exist_ok=True)
os.makedirs("data", exist_ok=True)

# Монтирование статических файлов
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount("/react-static", StaticFiles(directory="client-profile"), name="react-static")

# Инициализация шаблонов
templates = Jinja2Templates(directory="app/templates")

# Пути к файлам базы данных
USERS_FILE = "data/users.json"
ARTWORKS_FILE = "data/artworks.json"


# Middleware для проверки аутентификации
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # Пропускаем статические файлы и API эндпоинты
    if request.url.path.startswith("/static") or request.url.path.startswith("/api"):
        return await call_next(request)

    # Получаем session_id из cookies
    session_id = request.cookies.get("session_id")

    # Импортируем здесь, чтобы избежать циклического импорта
    from app.auth import get_session

    session = get_session(session_id) if session_id else None

    # Добавляем информацию о пользователе в request.state
    request.state.user = session
    request.state.user_id = session["user_id"] if session else None
    request.state.user_role = session["user_role"] if session else None

    # Проверяем защищенные маршруты
    protected_routes = ["/upload", "/profile", "/my-works"]

    if request.url.path in protected_routes and not session:
        return RedirectResponse("/login", status_code=302)

    response = await call_next(request)
    return response


def init_database():
    """Инициализация базы данных"""
    # Создаем файлы если они не существуют
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump([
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
                },
                {
                    "id": 3,
                    "email": "admin@example.com",
                    "full_name": "Администратор Системы",
                    "role": "admin",
                    "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
                    "is_active": True,
                    "created_at": datetime.now().isoformat()
                }
            ], f, indent=2, ensure_ascii=False)

    if not os.path.exists(ARTWORKS_FILE):
        with open(ARTWORKS_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, indent=2, ensure_ascii=False)


def get_users():
    """Получить всех пользователей"""
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []


def save_users(users):
    """Сохранить пользователей"""
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=2, ensure_ascii=False)


def get_artworks():
    """Получить все работы"""
    try:
        with open(ARTWORKS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []


def save_artworks(artworks):
    """Сохранить работы"""
    with open(ARTWORKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(artworks, f, indent=2, ensure_ascii=False)


# API маршруты
@app.get("/api")
async def api_root():
    return {
        "message": "🎨 Student Gallery API",
        "endpoints": {
            "docs": "/api/docs",
            "redoc": "/api/redoc",
            "health": "/api/health",
            "artworks": "/api/artworks",
            "users": "/api/users"
        }
    }


@app.get("/api/health")
async def health():
    return {"status": "healthy", "service": "student-gallery"}


@app.get("/api/artworks")
async def get_all_artworks():
    artworks = get_artworks()
    users = get_users()

    # Добавляем имена пользователей
    user_dict = {u["id"]: u["full_name"] for u in users}
    for artwork in artworks:
        artwork["student_name"] = user_dict.get(artwork["student_id"], "Неизвестно")

    return {
        "count": len(artworks),
        "artworks": artworks
    }


@app.get("/api/users")
async def get_all_users():
    users = get_users()
    # Убираем пароли
    safe_users = []
    for user in users:
        if user.get("is_active", True):
            safe_user = user.copy()
            safe_user.pop("password_hash", None)
            safe_users.append(safe_user)

    return {
        "count": len(safe_users),
        "users": safe_users
    }


# Аутентификация API
@app.post("/api/auth/register")
async def register_user(
        email: str = Form(...),
        full_name: str = Form(...),
        password: str = Form(...)
):
    """Регистрация пользователя - только студенты"""
    print(f"Получен запрос на регистрацию студента: {email}, {full_name}")

    users = get_users()

    # Проверяем, существует ли пользователь
    for user in users:
        if user["email"] == email:
            print(f"Пользователь {email} уже существует")
            raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

    # Все новые пользователи - студенты
    role = "student"

    # Создаем нового пользователя
    new_id = max([u.get("id", 0) for u in users] + [0]) + 1
    password_hash = hashlib.sha256(password.encode()).hexdigest()

    print(f"Создание студента с ID: {new_id}")

    new_user = {
        "id": new_id,
        "email": email,
        "full_name": full_name,
        "role": role,
        "password_hash": password_hash,
        "is_active": True,
        "created_at": datetime.now().isoformat()
    }

    users.append(new_user)
    save_users(users)

    print(f"Студент {email} успешно создан")

    # Создаем сессию
    session_id = create_session(new_id, role)

    # Убираем пароль из ответа
    safe_user = new_user.copy()
    safe_user.pop("password_hash", None)

    response_data = {
        "message": "Регистрация студента успешна",
        "user": safe_user,
        "session_id": session_id
    }

    return response_data


@app.post("/api/auth/login")
async def login_user(
        email: str = Form(...),
        password: str = Form(...)
):
    """Вход пользователя"""
    users = get_users()

    password_hash = hashlib.sha256(password.encode()).hexdigest()

    for user in users:
        if user["email"] == email and user.get("is_active", True):
            if password_hash == user["password_hash"]:
                # Создаем сессию
                session_id = create_session(user["id"], user["role"])

                # Убираем пароль из ответа
                safe_user = user.copy()
                safe_user.pop("password_hash", None)

                return {
                    "message": "Вход выполнен",
                    "user": safe_user,
                    "session_id": session_id
                }

    raise HTTPException(status_code=401, detail="Неверный email или пароль")


@app.post("/api/auth/logout")
async def logout_user(request: Request):
    """Выход пользователя"""
    session_id = request.cookies.get("session_id")
    if session_id:
        delete_session(session_id)

    return {"message": "Выход выполнен"}


# Загрузка файлов (только для авторизованных пользователей)
@app.post("/api/upload")
async def upload_artwork(
        request: Request,
        title: str = Form(...),
        description: str = Form(""),
        file: UploadFile = File(...)
):
    """Загрузить новую работу (только авторизованные пользователи)"""

    # Проверяем авторизацию
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id
    user_role = request.state.user_role

    # Проверяем, что пользователь - студент
    if user_role != "student":
        raise HTTPException(status_code=403, detail="Только студенты могут загружать работы")

    # Проверяем пользователя в базе
    users = get_users()
    user_exists = any(u["id"] == user_id and u.get("is_active", True) for u in users)
    if not user_exists:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    # Проверяем расширение файла
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    filename = file.filename.lower()
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(status_code=400, detail="Неподдерживаемый формат файла")

    # Проверяем размер файла (10MB)
    if file.size > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Файл слишком большой (макс. 10MB)")

    # Сохраняем файл
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ext = os.path.splitext(filename)[1]
    new_filename = f"artwork_{user_id}_{timestamp}{ext}"
    file_path = f"uploads/artworks/{new_filename}"

    os.makedirs("uploads/artworks", exist_ok=True)
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    # Создаем запись в базе данных
    artworks = get_artworks()
    new_id = max([a.get("id", 0) for a in artworks] + [0]) + 1

    new_artwork = {
        "id": new_id,
        "title": title,
        "description": description,
        "image_url": f"/{file_path.replace(os.sep, '/')}",
        "student_id": user_id,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "likes": 0,
        "views": 0,
        "file_size": file.size,
        "content_type": file.content_type
    }

    artworks.append(new_artwork)
    save_artworks(artworks)

    return {
        "message": "Работа успешно загружена",
        "artwork": new_artwork
    }


# HTML страницы
@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    """Главная страница"""
    artworks = get_artworks()
    users = get_users()

    # Проверяем авторизацию
    is_authenticated = hasattr(request.state, 'user') and request.state.user
    current_user = request.state.user if is_authenticated else None

    return templates.TemplateResponse("index.html", {
        "request": request,
        "artworks_count": len(artworks),
        "users_count": len([u for u in users if u.get("is_active", True)]),
        "recent_artworks": artworks[-3:] if len(artworks) >= 3 else artworks,
        "is_authenticated": is_authenticated,
        "current_user": current_user
    })


@app.get("/gallery", response_class=HTMLResponse)
async def gallery_page(request: Request):
    """Страница галереи"""
    artworks = get_artworks()
    users = get_users()

    # Проверяем авторизацию
    is_authenticated = hasattr(request.state, 'user') and request.state.user

    # Добавляем имена пользователей
    user_dict = {u["id"]: u["full_name"] for u in users}
    for artwork in artworks:
        artwork["student_name"] = user_dict.get(artwork["student_id"], "Неизвестно")

    return templates.TemplateResponse("gallery.html", {
        "request": request,
        "artworks": artworks,
        "artworks_count": len(artworks),
        "is_authenticated": is_authenticated
    })


@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    """Страница загрузки (только для авторизованных)"""
    # Проверяем авторизацию через middleware

    users = get_users()

    return templates.TemplateResponse("upload.html", {
        "request": request,
        "current_user": request.state.user if hasattr(request.state, 'user') else None
    })


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Страница входа"""
    # Если уже авторизован - перенаправляем на главную
    if hasattr(request.state, 'user') and request.state.user:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Страница регистрации"""
    # Если уже авторизован - перенаправляем на главную
    if hasattr(request.state, 'user') and request.state.user:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/logout")
async def logout_page(request: Request):
    """Выход из системы"""
    session_id = request.cookies.get("session_id")
    if session_id:
        delete_session(session_id)

    response = RedirectResponse("/", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """Страница профиля (только для авторизованных)"""
    if not hasattr(request.state, 'user') or not request.state.user:
        return RedirectResponse("/login", status_code=302)

    user_id = request.state.user_id
    users = get_users()
    artworks = get_artworks()

    # Находим текущего пользователя
    current_user = None
    for user in users:
        if user["id"] == user_id:
            current_user = user.copy()
            current_user.pop("password_hash", None)
            break

    if not current_user:
        return RedirectResponse("/login", status_code=302)

    # Находим работы пользователя
    user_artworks = [a for a in artworks if a["student_id"] == user_id]

    return templates.TemplateResponse("profile.html", {
        "request": request,
        "current_user": current_user,
        "artworks": user_artworks,
        "artworks_count": len(user_artworks)
    })


@app.get("/my-works", response_class=HTMLResponse)
async def my_works_page(request: Request):
    """Мои работы (только для авторизованных)"""
    if not hasattr(request.state, 'user') or not request.state.user:
        return RedirectResponse("/login", status_code=302)

    user_id = request.state.user_id
    artworks = get_artworks()

    # Находим работы пользователя
    user_artworks = [a for a in artworks if a["student_id"] == user_id]

    return templates.TemplateResponse("my_works.html", {
        "request": request,
        "artworks": user_artworks,
        "artworks_count": len(user_artworks)
    })


# Обработка 404
@app.exception_handler(404)
async def not_found(request: Request, exc):
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)


# ... существующий код ...

# Новые API для React профиля
@app.get("/api/user/profile")
async def get_current_user_profile(request: Request):
    """Получить профиль текущего пользователя для React"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id
    users = get_users()

    # Находим пользователя
    user = None
    for u in users:
        if u["id"] == user_id and u.get("is_active", True):
            user = u.copy()
            user.pop("password_hash", None)
            break

    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    return {"user": user}


@app.get("/api/user/artworks")
async def get_current_user_artworks(request: Request):
    """Получить работы текущего пользователя для React"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id
    artworks = get_artworks()

    # Фильтруем работы пользователя
    user_artworks = [a for a in artworks if a["student_id"] == user_id]

    return {"artworks": user_artworks}


@app.put("/api/user/profile")
async def update_user_profile(
        request: Request,
        full_name: Optional[str] = None,
        email: Optional[str] = None
):
    """Обновить профиль пользователя"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id
    users = get_users()

    # Находим и обновляем пользователя
    updated = False
    for user in users:
        if user["id"] == user_id:
            if full_name:
                user["full_name"] = full_name
            if email:
                # Проверяем, что email не занят другим пользователем
                if email != user["email"]:
                    for other_user in users:
                        if other_user["id"] != user_id and other_user["email"] == email:
                            raise HTTPException(status_code=400, detail="Email уже занят")
                    user["email"] = email
            updated = True
            break

    if not updated:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    save_users(users)

    # Возвращаем обновленного пользователя
    for user in users:
        if user["id"] == user_id:
            safe_user = user.copy()
            safe_user.pop("password_hash", None)
            return {"user": safe_user}


@app.delete("/api/artworks/{artwork_id}")
async def delete_artwork(request: Request, artwork_id: int):
    """Удалить работу"""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    user_id = request.state.user_id
    user_role = request.state.user_role

    artworks = get_artworks()

    # Находим работу
    artwork_to_delete = None
    for artwork in artworks:
        if artwork["id"] == artwork_id:
            artwork_to_delete = artwork
            break

    if not artwork_to_delete:
        raise HTTPException(status_code=404, detail="Работа не найдена")

    # Проверяем права
    if artwork_to_delete["student_id"] != user_id and user_role != "admin":
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    # Удаляем файл
    try:
        if artwork_to_delete["image_url"].startswith("/uploads/"):
            file_path = artwork_to_delete["image_url"][1:]  # Убираем первый /
            if os.path.exists(file_path):
                os.remove(file_path)
    except:
        pass

    # Удаляем из базы
    artworks = [a for a in artworks if a["id"] != artwork_id]
    save_artworks(artworks)

    return {"message": "Работа удалена"}


# Маршрут для React профиля
@app.get("/react-profile")
async def react_profile_page(request: Request):
    """Страница с React профилем"""
    return FileResponse("client-profile/index.html")


# ... остальной код ...
@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске"""
    init_database()
    init_auth()
    print("🚀 Student Gallery запущен!")
    print("🔐 Система аутентификации активирована")
    print("📁 База данных инициализирована")
    print("📁 Файлы загрузок: uploads/artworks")
    print("📁 Данные: data/")