# Лабораторная работа №4: OpenAPI / Swagger

## Описание проекта

Проект представляет собой REST API на Flask для лабораторных работ №2–№4.
В текущей версии реализованы:

- регистрация и вход пользователей;
- JWT/cookie-аутентификация;
- OAuth-авторизация через Yandex;
- CRUD для `items`;
- CRUD для `holidays`;
- soft delete для удаляемых сущностей;
- хеширование паролей;
- миграции базы данных через Flask-Migrate/Alembic;
- запуск через Docker Compose;
- автоматическая OpenAPI/Swagger-документация в code-first подходе.

OpenAPI-спецификация не хранится вручную в `openapi.yaml` или `openapi.json`.
Она генерируется из Python-кода, Marshmallow DTO-схем и описаний маршрутов.

## Технологический стек

- Python 3.11
- Flask 3
- Flask-SQLAlchemy
- Flask-Migrate / Alembic
- PostgreSQL 16
- Marshmallow
- PyJWT
- bcrypt
- apispec
- flask-swagger-ui
- Docker / Docker Compose

## Структура проекта

```text
app/
  auth/
  models/
  routes/
  schemas/
  services/
  config.py
  errors.py
  extensions.py
  openapi.py
  __init__.py
migrations/
docker-compose.yml
Dockerfile
requirements.txt
run.py
.env.example
```

## Переменные окружения

Создайте `.env` на основе `.env.example`.

Пример:

```env
DB_USER=student
DB_PASSWORD=student_secure_password
DB_NAME=wp_labs
DB_HOST=localhost
DB_PORT=5432
SECRET_KEY=super-secret-key-change-me-in-production
APP_ENV=development
FLASK_ENV=development
SWAGGER_ENABLED=true

JWT_ACCESS_SECRET=super_secret_access_key_change_in_prod
JWT_REFRESH_SECRET=super_secret_refresh_key_change_in_prod
JWT_ACCESS_EXPIRATION=15m
JWT_REFRESH_EXPIRATION=7d
JWT_COOKIE_SECURE=false
JWT_COOKIE_SAMESITE=Lax

CLIENT_ID=your_client_id
CLIENT_SECRET=your_client_secret
CALLBACK_URL=http://localhost:4200/auth/oauth/yandex/callback
FRONTEND_URL=http://localhost:3000
```

## Запуск через Docker Compose

```bash
docker compose up --build -d
```

Адрес приложения:

```text
http://127.0.0.1:4200
```

Остановка:

```bash
docker compose down
```

Миграции применяются автоматически при старте контейнера командой:

```bash
flask db upgrade
```

## Swagger / OpenAPI

Swagger UI доступен только в development/local окружении:

```text
http://127.0.0.1:4200/api/docs/
```

OpenAPI JSON:

```text
http://127.0.0.1:4200/api/openapi.json
```

Для включения документации:

```env
APP_ENV=development
SWAGGER_ENABLED=true
```

Для отключения в production:

```env
APP_ENV=production
SWAGGER_ENABLED=true
```

В production маршруты `/api/docs/` и `/api/openapi.json` возвращают `404`,
при этом основные API-маршруты продолжают работать.

## Авторизация в Swagger UI

В OpenAPI описаны security schemes:

- `CookieAuth`: HttpOnly cookie `access_token`;
- `BearerAuth`: JWT Bearer token в заголовке `Authorization`;
- `YandexOAuth`: OAuth2 Authorization Code Flow для Yandex.

Основной сценарий:

1. Откройте `http://127.0.0.1:4200/api/docs/`.
2. Выполните `POST /auth/login`.
3. Браузер сохранит HttpOnly cookies `access_token` и `refresh_token`.
4. Выполните защищённый запрос, например `GET /auth/whoami`.

Также можно нажать `Authorize` и передать JWT access token через Bearer-схему.

## Основные эндпоинты

### System

- `GET /`
- `GET /health`

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `POST /auth/logout-all`
- `POST /auth/forgot-password`
- `POST /auth/reset-password`
- `GET /auth/oauth/yandex`
- `GET /auth/oauth/yandex/callback`

### Users

- `GET /auth/whoami`

### Items

- `GET /items`
- `GET /items/{item_id}`
- `POST /items`
- `PUT /items/{item_id}`
- `PATCH /items/{item_id}`
- `DELETE /items/{item_id}`

### Holidays

- `GET /holidays`
- `GET /holidays/{holiday_id}`
- `POST /holidays`
- `PUT /holidays/{holiday_id}`
- `PATCH /holidays/{holiday_id}`
- `DELETE /holidays/{holiday_id}`

## Примеры запросов

Регистрация:

```bash
curl -X POST http://127.0.0.1:4200/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"student@example.com\",\"password\":\"StrongPass1\"}"
```

Вход:

```bash
curl -X POST http://127.0.0.1:4200/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"student@example.com\",\"password\":\"StrongPass1\"}"
```

Получение текущего пользователя:

```bash
curl http://127.0.0.1:4200/auth/whoami
```

Создание item:

```bash
curl -X POST http://127.0.0.1:4200/items \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Notebook\",\"description\":\"Paper notes\",\"status\":\"active\"}"
```

Создание holiday:

```bash
curl -X POST http://127.0.0.1:4200/holidays \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Knowledge Day\",\"description\":\"University event\",\"holiday_date\":\"2026-09-01\",\"is_active\":true}"
```

## Поведение API

- Защищённые маршруты без авторизации возвращают `401 Unauthorized`.
- Ошибки валидации возвращают `400 Bad Request`.
- Если запись не найдена, возвращается `404 Not Found`.
- Удаление `items` и `holidays` выполняется через soft delete.
- Удалённые записи не возвращаются в списках и по id.
- Пагинация работает через query-параметры `page` и `limit`.
- Чувствительные поля не попадают в публичные DTO и OpenAPI response-схемы.

Пример ошибки:

```json
{
  "error": "Unauthorized",
  "message": "Authentication required",
  "statusCode": 401
}
```

Пример пагинации:

```json
{
  "data": [],
  "meta": {
    "total": 0,
    "page": 1,
    "limit": 10,
    "totalPages": 0
  }
}
```
