from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.database import db

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    """Главная страница"""
    users = db.load_users()
    artworks = db.load_artworks()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "users_count": len([u for u in users if u.get("is_active", True)]),
            "artworks_count": len(artworks),
            "recent_artworks": artworks[-4:] if len(artworks) >= 4 else artworks
        }
    )


@router.get("/gallery", response_class=HTMLResponse)
async def gallery_page(request: Request):
    """Страница галереи"""
    artworks = db.load_artworks()
    users = db.load_users()
    user_dict = {u["id"]: u["full_name"] for u in users}

    # Добавляем имена пользователей к работам
    for artwork in artworks:
        artwork["student_name"] = user_dict.get(artwork["student_id"], "Неизвестно")

    return templates.TemplateResponse(
        "gallery.html",
        {
            "request": request,
            "artworks": artworks,
            "artworks_count": len(artworks)
        }
    )


@router.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    """Страница загрузки"""
    users = db.load_users()
    students = [u for u in users if u.get("role") == "student" and u.get("is_active", True)]

    return templates.TemplateResponse(
        "upload.html",
        {
            "request": request,
            "students": students
        }
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Страница входа"""
    return templates.TemplateResponse(
        "login.html",
        {"request": request}
    )


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Страница регистрации"""
    return templates.TemplateResponse(
        "register.html",
        {"request": request}
    )


@router.get("/profile/{user_id}", response_class=HTMLResponse)
async def profile_page(request: Request, user_id: int):
    """Страница профиля"""
    user = db.get_user_by_id(user_id)
    if not user:
        return templates.TemplateResponse(
            "404.html",
            {"request": request, "message": "Пользователь не найден"}
        )

    artworks = db.get_user_artworks(user_id)

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "user": user,
            "artworks": artworks,
            "artworks_count": len(artworks)
        }
    )