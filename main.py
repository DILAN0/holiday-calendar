import sys
import json
import hashlib
import secrets
import sqlite3
import webbrowser
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
import uvicorn
import holidays
import holidays.countries.russia
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Depends, status, APIRouter, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


def get_resource_path(relative_path: str) -> Path:
    """Путь к статическим ресурсам (frontend)"""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


def get_app_dir() -> Path:
    """Папка приложения для хранения calendar.db"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


FRONTEND_DIR = get_resource_path("frontend")
DB_PATH = get_app_dir() / "calendar.db"

JWT_SECRET = "local_secret_key_penzgtu"
JWT_ALGORITHM = "HS256"

app = FastAPI(title="Локальный Календарь")
security = HTTPBearer()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return f"{salt}${pwd_hash}"


def verify_password(password: str, stored_password: str) -> bool:
    if "$" not in stored_password:
        return False
    salt, pwd_hash = stored_password.split("$", 1)
    check_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return secrets.compare_digest(pwd_hash, check_hash)


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )""")

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS custom_holidays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            holiday_date TEXT NOT NULL,
            UNIQUE(title, holiday_date)
        )""")

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            event_date TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")

        default_hash = hash_password("password123")
        cursor.execute(
            "INSERT OR IGNORE INTO users (email, password_hash) VALUES (?, ?)",
            ("student@penzgtu.ru", default_hash),
        )
        conn.commit()


init_db()


def create_jwt_token(user_id: int, email: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=2),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    token = credentials.credentials
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или устаревший токен сессии",
        )


class AuthModel(BaseModel):
    email: str = Field(..., pattern=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    password: str = Field(..., min_length=6)


class EventModel(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    event_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


auth_router = APIRouter(prefix="/api/auth", tags=["Auth"])
events_router = APIRouter(prefix="/api/events", tags=["Events"])


@auth_router.post("/register")
def register(user_data: AuthModel):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        try:
            pwd_hash = hash_password(user_data.password)
            cursor.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (user_data.email, pwd_hash),
            )
            conn.commit()
            return {"message": "Регистрация успешно завершена!"}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Этот email уже используется.")


@auth_router.post("/login")
def login(user_data: AuthModel):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?",
            (user_data.email,),
        )
        user = cursor.fetchone()

    if not user or not verify_password(user_data.password, user[2]):
        raise HTTPException(status_code=400, detail="Неверная почта или пароль.")

    token = create_jwt_token(user_id=user[0], email=user[1])
    return {"token": token}


@events_router.get("")
def get_events(year: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    current_year = datetime.now().year
    target_years = [year] if year else list(range(current_year - 1, current_year + 4))

    ru_holidays = holidays.RU(years=target_years, language="ru")
    holiday_events = [
        {
            "id": f"holiday_{date.isoformat()}",
            "title": name,
            "event_date": date.isoformat(),
            "type": "holiday",
        }
        for date, name in sorted(ru_holidays.items())
    ]

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT id, title, holiday_date FROM custom_holidays")
        uploaded_holidays = [
            {"id": f"custom_hol_{r[0]}", "title": r[1], "event_date": r[2], "type": "holiday"}
            for r in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT id, title, event_date FROM user_events WHERE user_id = ?",
            (current_user["user_id"],),
        )
        user_events = [
            {"id": r[0], "title": r[1], "event_date": r[2], "type": "custom"}
            for r in cursor.fetchall()
        ]

    return holiday_events + uploaded_holidays + user_events

@events_router.post("/upload-holidays")
async def upload_holidays(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    content = await file.read()
    text = None
    for enc in ("utf-8-sig", "cp1251", "utf-8"):
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError:
            continue

    if text is None:
        raise HTTPException(status_code=400, detail="Неизвестная кодировка файла")

    try:
        data = json.loads(text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка синтаксиса JSON: {e}")

    items_to_add = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                title = str(item.get("title") or item.get("name") or "").strip()
                h_date = str(item.get("date") or item.get("event_date") or "").strip()
                items_to_add.append((title, h_date))
    elif isinstance(data, dict):
        for k, v in data.items():
            items_to_add.append((str(v).strip(), str(k).strip()))
    else:
        raise HTTPException(status_code=400, detail="JSON должен быть списком [...] или объектом {...}")

    valid_rows = []
    skipped_count = 0
    for title, h_date in items_to_add:
        if not title or len(h_date) != 10:
            skipped_count += 1
            continue
        try:
            datetime.strptime(h_date, "%Y-%m-%d")
        except ValueError:
            skipped_count += 1
            continue
        valid_rows.append((title, h_date))

    added_count = 0
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        for title, h_date in valid_rows:
            cursor.execute(
                "INSERT OR IGNORE INTO custom_holidays (title, holiday_date) VALUES (?, ?)",
                (title, h_date),
            )
            if cursor.rowcount > 0:
                added_count += 1
            else:
                skipped_count += 1
        conn.commit()

    return {
        "message": f"Сохранено в БД: {added_count}, пропущено: {skipped_count}",
        "added": added_count,
        "skipped": skipped_count,
    }


@events_router.post("")
def add_event(event: EventModel, current_user: dict = Depends(get_current_user)):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_events (user_id, title, event_date) VALUES (?, ?, ?)",
            (current_user["user_id"], event.title, event.event_date),
        )
        new_id = cursor.lastrowid
        conn.commit()
    return {
        "id": new_id,
        "title": event.title,
        "event_date": event.event_date,
        "type": "custom",
    }


@events_router.delete("/{event_id}")
def delete_event(event_id: int, current_user: dict = Depends(get_current_user)):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM user_events WHERE id = ? AND user_id = ?",
            (event_id, current_user["user_id"]),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Событие не найдено.")
        conn.commit()
    return {"message": "Событие удалено."}


app.include_router(auth_router)
app.include_router(events_router)


@app.get("/")
async def read_index():
    frontend_path = FRONTEND_DIR / "index.html"
    if not frontend_path.exists():
        return {"error": f"Файл index.html не найден по пути: {frontend_path}"}
    return FileResponse(frontend_path)


if __name__ == "__main__":
    webbrowser.open_new_tab("http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
