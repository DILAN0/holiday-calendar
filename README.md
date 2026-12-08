# holiday-calendar

Технологии:
Python 3.8
FastAPI
Uvicorn
Pydantic v2
БД:
SQLite
Bcrypt
PyJWT

<img width="1218" height="574" alt="image" src="https://github.com/user-attachments/assets/dc251a6f-77e9-48ba-a02b-2fd753ad8573" />
<img width="1920" height="919" alt="image" src="https://github.com/user-attachments/assets/14c3d230-6c7e-464f-92fb-e337ad3e9cfc" />

### Требования к окружению
* **Python** 3.8 или выше
* **pip** (менеджер пакетов Python)
* **Docker** (опционально, для запуска в контейнере)

---

### Вариант 1. Локальный запуск (Python)

1. **Клонируйте репозиторий и перейдите в директорию проекта:**
   ```bash
   git clone https://github.com
   cd holiday-calendar
   ```

2. **Создайте и активируйте виртуальное окружение:**
   * **Windows:**
     ```bash
     python -m venv venv
     venv\Scripts\activate
     ```
   * **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Установите необходимые зависимости:**
   ```bash
   pip install fastapi uvicorn pydantic pyjwt bcrypt pytest httpx
   ```

4. **Запустите сервер:**
   ```bash
   python main.py
   ```
   После запуска база данных `calendar.db` инициализируется автоматически (создаются таблицы и заполняются государственные праздники РФ на 2026 год), а в браузере откроется интерфейс приложения по адресу:
   * **Веб-интерфейс:** `http://127.0.0.1:8000`
   * **Документация API (Swagger UI):** `http://127.0.0`


