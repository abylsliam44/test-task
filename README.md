# Тестовое задание

## Запуск программыы
- Скопируйте `env.example` в `.env` и заполните значения.
- Соберите и поднимите контейнер: `docker compose up --build`.
- API будет на `http://localhost:8081`, документация — `/docs`.

## Аутентификация
- Регистрация: `POST /auth/register` (создает staff).
- Логин: `POST /auth/login` возвращает JWT (Bearer).
- Профиль: `GET /auth/me` по токену.
- При старте опционально создается админ из `ADMIN_USERNAME`/`ADMIN_PASSWORD`.

## Репорты
- `POST /reports` — создаёт отчет, хранит `user_id` и время.
- `GET /reports` — admin видит все, staff видит свои.

## Эндпоинты
- `app/config.py` — настройки из `.env`.
- `app/database.py` — подключение к БД.
- `app/models.py` — таблицы users/reports.
- `app/schemas.py` — Pydantic-схемы.
- `app/auth.py` — хеши, JWT, зависимости.
- `app/main.py` — маршруты и запуск.
- `docker-compose.yml`, `Dockerfile`, `requirements.txt` — окружение.


