# ProjectEM

`ProjectEM` — backend-приложение на `FastAPI` с собственной системой аутентификации, авторизации и разграничения прав доступа.

Проект сделан как `API-first` решение. Основной акцент — на:
- регистрации, логине и логауте пользователя;
- идентификации пользователя после входа;
- мягком удалении аккаунта;
- ролевой модели доступа;
- управлении ролями и правами через административный API;
- демонстрации доступа к бизнес-ресурсу `products`.

## Что реализовано

- регистрация пользователя с валидацией ФИО, email, login и пароля;
- вход по `login` или `email`;
- `access` и `refresh` JWT в cookie;
- получение текущего пользователя;
- обновление профиля;
- мягкое удаление собственного аккаунта через `user_is_active = false`;
- RBAC-модель `user -> role -> permissions`;
- административный API для управления товарами, пользователями, ролями и правами;
- хранение и выдача списка товаров как бизнес-ресурса;
- unit tests для сервисного слоя.

## Технологии

- `FastAPI`
- `SQLAlchemy` Async ORM
- `PostgreSQL`
- `Alembic`
- `Pydantic v2`
- `PyJWT`
- `bcrypt`
- `pytest`
- `pytest-asyncio`

## Структура проекта

```text
ProjectEM/
├── alembic/                  # миграции БД
├── assets/                   # статические файлы и изображения товаров
├── src/
│   ├── api/                  # роутеры FastAPI
│   ├── models/               # SQLAlchemy-модели
│   ├── schemas/              # Pydantic-схемы и валидация
│   ├── services/             # бизнес-логика
│   ├── config.py             # настройки из .env
│   ├── database.py           # engine, session, Base
│   └── main.py               # точка входа приложения
├── tests/
│   ├── conftest.py           # общие фикстуры для unit tests
│   └── unit/
│       └── services/         # unit tests сервисов
├── docker-compose.yml
├── Dockerfile.backend
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Быстрый старт

### 1. Подготовить конфиг

```powershell
Copy-Item .env.example .env
```

После этого при необходимости измените:
- `SECRET_KEY`
- параметры подключения к PostgreSQL
- cookie/security-настройки

### 2. Установить зависимости

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Для запуска тестов:

```powershell
pip install -r requirements-dev.txt
```

### 3. Применить миграции

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
```

### 4. Запустить приложение

```powershell
.\venv\Scripts\python.exe -m uvicorn src.main:app --reload
```

После запуска API доступно по адресу:
- [http://localhost:8000](http://localhost:8000)

Документация:
- [http://localhost:8000/docs](http://localhost:8000/docs)
- [http://localhost:8000/redoc](http://localhost:8000/redoc)

Служебные маршруты:
- `GET /` — краткая информация о сервисе
- `GET /health` — healthcheck

## Запуск через Docker

```powershell
docker compose up --build
```

Контейнер backend при старте применяет миграции автоматически.

## Переменные окружения

Настройки загружаются через `Settings(BaseSettings)` из [src/config.py](/E:/ProjectEM/src/config.py).

Основные переменные:
- `PROJECT_NAME`
- `PROJECT_VERSION`
- `DEBUG`
- `API_PREFIX`
- `SECRET_KEY`
- `ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `REFRESH_TOKEN_EXPIRE_DAYS`
- `ACCESS_COOKIE_NAME`
- `REFRESH_COOKIE_NAME`
- `AUTH_COOKIE_SECURE`
- `AUTH_COOKIE_SAMESITE`
- `ASSETS_DIR`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

## Схема базы данных

В проекте используются 4 ключевые сущности:
- `users`
- `roles`
- `permissions`
- `products`

### ER-схема

```mermaid
erDiagram
    ROLES ||--|| PERMISSIONS : "имеет набор прав"
    ROLES ||--o{ USERS : "назначается пользователям"

    USERS {
        uuid user_id PK
        string user_login UK
        string user_f_name
        string user_s_name
        string user_m_name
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

### Назначение таблиц

#### `users`

Хранит:
- login пользователя;
- email пользователя;
- хэш пароля;
- ФИО по частям;
- признак активности `user_is_active`;
- ссылку на роль.

Мягкое удаление пользователя реализовано через `user_is_active = false`.

#### `roles`

Хранит роли пользователей. У пользователя одна роль, у роли может быть много пользователей.

#### `permissions`

Хранит набор permission-флагов для роли. Именно эта таблица определяет, к каким ресурсам и действиям роль имеет доступ.

#### `products`

Хранит бизнес-объекты, которые используются для демонстрации работы системы доступа.  
Изображение хранится в файловой системе, а в БД записывается только путь.

## Модель разграничения доступа

В проекте используется `RBAC` (`Role Based Access Control`).

Цепочка проверки доступа:
1. Пользователь проходит аутентификацию.
2. Сервер создает `access` и `refresh` токены.
3. По `access` token сервер определяет пользователя.
4. Пользователь связан с одной ролью.
5. Роль связана с одной записью `permissions`.
6. Перед выполнением защищенной операции проверяется соответствующий permission-флаг.

Если пользователь не определён:
- возвращается `401 Unauthorized`.

Если пользователь определён, но прав недостаточно:
- возвращается `403 Forbidden`.

### Ресурсы

Система управляет доступом к следующим ресурсам:
- `products`
- `users`
- `roles`
- `permissions`
- `own profile`

### Действия

Поддерживаемые действия:
- `create`
- `read/list`
- `update`
- `delete`
- `restore`

### Соответствие прав и ресурсов

| Поле permissions | Ресурс | Действие |
|---|---|---|
| `create_new_product` | products | создание |
| `update_product` | products | изменение |
| `delete_product` | products | удаление |
| `check_user` | users | просмотр списка |
| `update_user` | users | изменение |
| `delete_user` | users | мягкое удаление |
| `recovery_user` | users | восстановление |
| `create_new_role` | roles | создание |
| `update_role` | roles | переименование |
| `read_permision_the_role` | permissions | просмотр |
| `update_permision_the_role` | permissions | изменение |
| `delete_role` | roles | удаление |

## Роли по умолчанию

### `Пользователь`

Может:
- зарегистрироваться;
- войти в систему;
- получить свои данные;
- изменить свой профиль;
- деактивировать свой аккаунт.

Не может:
- обращаться к административным маршрутам;
- управлять товарами, ролями, правами и другими пользователями.

### `Менеджер`

Может:
- создавать товары;
- изменять товары;
- удалять товары.

### `Хелпер`

Может:
- просматривать список пользователей;
- восстанавливать мягко удалённых пользователей.

### `Админ`

Имеет полный доступ:
- к товарам;
- к пользователям;
- к ролям;
- к правам ролей.

Дополнительные правила:
- роль `Пользователь` нельзя удалять или переименовывать;
- при удалении роли её пользователи переводятся на роль по умолчанию.

## Валидация входных данных

### Вход

- `identifier` принимает `email` или `login`;
- `login`: только латиница, до 50 символов;
- `password`: минимум 8 символов.

### Регистрация

- `full_name`: 2 или 3 части;
- допускаются кириллица и латиница;
- имя и фамилия обязательны;
- отчество опционально;
- `user_login`: только латиница, до 50 символов;
- `user_email`: корректный email;
- `user_password`: минимум 8 символов;
- `confirm_password` должен совпадать с паролем.

### Обновление профиля

- принимаются только реально изменённые поля;
- новый email должен отличаться от текущего;
- новый пароль должен отличаться от текущего;
- пароль и подтверждение должны передаваться вместе.

### Валидация товаров

- `name_product`: от 2 до 255 символов;
- `desc_product`: от 5 до 4000 символов;
- изображение: `png`, `jpg`, `jpeg`;
- размер изображения: до 5 МБ;
- при создании товара изображение обязательно;
- обновление без изменений отклоняется.

## API

### Аутентификация

- `POST /auth/signup`
- `POST /auth/signin`
- `POST /auth/refresh`
- `GET /auth/me`
- `POST /auth/logout`

### Личный кабинет

- `POST /user/update-user-data`
- `DELETE /user/delete-account`

### Бизнес-объекты

- `GET /products`

### Административный API

- `GET /admin/access`
- `POST /admin/products`
- `PATCH /admin/products/{product_id}`
- `DELETE /admin/products/{product_id}`
- `GET /admin/users`
- `PATCH /admin/users/{user_id}`
- `DELETE /admin/users/{user_id}`
- `POST /admin/users/{user_id}/restore`
- `GET /admin/roles`
- `POST /admin/roles`
- `PATCH /admin/roles/{role_id}`
- `PATCH /admin/roles/{role_id}/permissions`
- `DELETE /admin/roles/{role_id}`

## Изображения товаров

Файлы товаров хранятся в:
- `assets/products`

Пример имени файла:
- `20260402_coffee-starter-kit.jpg`

В БД сохраняется только путь, например:
- `/assets/products/20260402_coffee-starter-kit.jpg`

## Unit tests

В проекте добавлены unit tests для сервисного слоя:
- [tests/unit/services/test_auth_service.py](/E:/ProjectEM/tests/unit/services/test_auth_service.py)
- [tests/unit/services/test_user_service.py](/E:/ProjectEM/tests/unit/services/test_user_service.py)
- [tests/unit/services/test_admin_service.py](/E:/ProjectEM/tests/unit/services/test_admin_service.py)

Общие фикстуры находятся в [tests/conftest.py](/E:/ProjectEM/tests/conftest.py).

Запуск:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Текущий набор тестов покрывает:
- успешный и неуспешный логин;
- регистрацию;
- refresh токенов;
- обновление профиля;
- мягкое удаление аккаунта;
- проверки прав администратора.

## Полезные команды

Миграции:

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
.\venv\Scripts\python.exe -m alembic current
.\venv\Scripts\python.exe -m alembic check
```

Проверка импорта приложения:

```powershell
.\venv\Scripts\python.exe -c "import src.main; print('ok')"
```
