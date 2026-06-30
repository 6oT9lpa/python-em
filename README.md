# ProjectEM Auth API

`ProjectEM Auth API` — учебно-практический backend-проект на `FastAPI`, который демонстрирует полный цикл работы с пользователями: регистрацию, авторизацию, JWT-сессии, ролевую модель доступа и защищённые административные endpoints.

Проект можно использовать как портфолио-пример Junior Backend Python-разработчика: в нём есть разделение на `api`, `schemas`, `models`, `services`, работа с PostgreSQL, миграции Alembic, cookie-based JWT и unit-тесты сервисного слоя.

## Кратко о проекте

Основная идея — показать, как устроить API-first backend с понятной архитектурой и разграничением прав доступа.

Сервис покрывает несколько прикладных сценариев:

- регистрация пользователя с валидацией входных данных;
- вход по `login` или `email`;
- выдача `access` и `refresh` JWT;
- хранение токенов в cookie;
- получение и обновление текущего пользователя;
- мягкое удаление аккаунта через `user_is_active = false`;
- RBAC-модель `user -> role -> permissions`;
- административное управление пользователями, ролями, правами и товарами;
- демонстрация защищённого бизнес-ресурса `products`.

## Стек

| Зона | Технологии |
|---|---|
| Backend | `FastAPI`, `Uvicorn`, `Pydantic v2` |
| Database | `PostgreSQL`, `SQLAlchemy Async ORM`, `Alembic` |
| Auth | `JWT`, `PyJWT`, `bcrypt`, cookie-based auth |
| Testing | `pytest`, `pytest-asyncio` |
| Infrastructure | `Docker`, `docker compose`, `.env` configuration |

## Архитектура

```text
ProjectEM/
├── alembic/                  # миграции базы данных
├── assets/                   # статические файлы и изображения товаров
├── src/
│   ├── api/                  # FastAPI routers
│   │   ├── routes/           # auth, user, admin, products, main
│   │   └── router.py         # сборка общего API router
│   ├── models/               # SQLAlchemy-модели
│   ├── schemas/              # Pydantic-схемы и валидация
│   ├── services/             # бизнес-логика
│   ├── config.py             # настройки приложения из .env
│   ├── database.py           # engine, session, Base
│   └── main.py               # создание FastAPI-приложения
├── tests/
│   ├── conftest.py
│   └── unit/                 # unit-тесты сервисного слоя
├── docker-compose.yml
├── Dockerfile.backend
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

Главная точка входа — `src/main.py`. Приложение создаётся через `get_application()`, подключает общий `api_router`, CORS middleware и отдаёт статические файлы из `assets`.

## Возможности API

### Auth

- `POST /auth/signup` — регистрация пользователя;
- `POST /auth/signin` — вход по логину или email;
- `POST /auth/logout` — выход пользователя;
- `POST /auth/refresh` — обновление access token через refresh token;
- cookie-based хранение JWT.

### User

- получение данных текущего пользователя;
- обновление профиля;
- изменение email, имени, логина или пароля;
- мягкое удаление собственного аккаунта.

### Admin

- просмотр пользователей;
- восстановление мягко удалённых пользователей;
- управление ролями;
- управление permissions;
- управление товарами;
- защита административных маршрутов через RBAC.

### Products

- создание товара;
- просмотр списка товаров;
- обновление товара;
- удаление товара;
- загрузка изображения товара;
- проверка прав на операции с товаром.

## Модель данных

```mermaid
erDiagram
    ROLES ||--|| PERMISSIONS : "has"
    ROLES ||--o{ USERS : "assigned_to"

    USERS {
        uuid user_id PK
        string user_login UK
        string user_email UK
        string user_password
        bool user_is_active
        uuid role_id FK
        datetime create_at
        datetime update_at
    }

    ROLES {
        uuid role_id PK
        string role_name UK
        datetime create_at
        datetime update_at
    }

    PERMISSIONS {
        uuid role_id PK, FK
        bool create_new_role
        bool update_role
        bool read_permision_the_role
        bool update_permision_the_role
        bool delete_role
        bool delete_user
        bool recovery_user
        bool update_user
        bool check_user
        bool create_new_product
        bool update_product
        bool delete_product
    }

    PRODUCTS {
        uuid product_id PK
        string name_product
        text desc_product
        string url_img_product
        numeric price_product
        datetime create_at
        datetime update_at
    }
```

## RBAC-логика

В проекте используется `Role Based Access Control`.

Проверка доступа построена по цепочке:

1. Пользователь проходит аутентификацию.
2. Backend определяет пользователя по `access` token.
3. Пользователь связан с одной ролью.
4. Роль связана с набором permissions.
5. Перед выполнением защищённого действия проверяется соответствующий permission-флаг.

Типовые ответы:

- `401 Unauthorized` — пользователь не авторизован;
- `403 Forbidden` — пользователь авторизован, но прав недостаточно.

## Роли по умолчанию

| Роль | Назначение |
|---|---|
| `Пользователь` | базовая роль после регистрации |
| `Менеджер` | управление товарами |
| `Хелпер` | просмотр пользователей и восстановление аккаунтов |
| `Админ` | полный доступ к ролям, правам, пользователям и товарам |

Дополнительные ограничения:

- роль по умолчанию нельзя удалить;
- при удалении роли пользователи переводятся на базовую роль;
- административные операции защищены permission-проверками.

## Валидация данных

Примеры реализованных правил:

- `identifier` принимает `email` или `login`;
- `login` — латиница, ограничение по длине;
- `password` — минимальная длина;
- `full_name` — 2 или 3 части, отчество опционально;
- `confirm_password` должен совпадать с паролем;
- при обновлении профиля отклоняются запросы без реальных изменений;
- для товаров проверяются название, описание, изображение и цена.

## Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone https://github.com/6oT9lpa/python-em.git
cd python-em
```

### 2. Создать окружение

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Установить зависимости

```bash
pip install -r requirements.txt
```

Для запуска тестов:

```bash
pip install -r requirements-dev.txt
```

### 4. Подготовить `.env`

Создайте `.env` на основе `.env.example`, если шаблон есть в репозитории. Минимальный набор переменных:

```env
PROJECT_NAME=ProjectEM Auth API
PROJECT_VERSION=0.1.0
DEBUG=True
API_PREFIX=/api

SECRET_KEY=change_me
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=projectem
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

ASSETS_DIR=assets
```

### 5. Применить миграции

```bash
python -m alembic upgrade head
```

### 6. Запустить приложение

```bash
python -m uvicorn src.main:app --reload
```

После запуска:

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Запуск через Docker

```bash
docker compose up --build
```

Контейнер backend должен применять миграции при старте, если это настроено в Docker-скриптах проекта.

## Тесты

Запуск всех тестов:

```bash
pytest
```

Запуск с подробным выводом:

```bash
pytest -v
```

Что проверяется в тестах:

- сервисный слой;
- сценарии авторизации;
- работа с пользователями;
- обработка ошибок;
- бизнес-правила вокруг ролей и permissions.

## Что проект показывает работодателю

- Умение проектировать REST API на FastAPI.
- Понимание асинхронной работы с БД через SQLAlchemy.
- Разделение API-слоя, схем, моделей и сервисов.
- Владение JWT-аутентификацией и RBAC.
- Навык работы с миграциями Alembic.
- Умение запускать проект локально и через Docker.
- Базовое покрытие бизнес-логики unit-тестами.

## Статус проекта

Пет-проект / портфолио-проект. Не является production-ready сервисом без дополнительной настройки безопасности, секретов, логирования, мониторинга и инфраструктуры.