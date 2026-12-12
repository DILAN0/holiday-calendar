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

<img width="1230" height="622" alt="image" src="https://github.com/user-attachments/assets/885afc04-a45c-47aa-8dfc-591bcaf3362a" />

<img width="1141" height="788" alt="крпо" src="https://github.com/user-attachments/assets/b7882426-5454-4ff3-a460-8f2001782e99" />

### Требования к окружению
* **Python** 3.8 или выше
* **pip** (менеджер пакетов Python)
* **Docker** (опционально, для запуска в контейнере)

---

### Локальный запуск (Python)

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


