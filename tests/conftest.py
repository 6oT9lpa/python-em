from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from src.models.permission import Permission
from src.models.product import Product
from src.models.role import Role
from src.models.user import User


class FakeScalarSequence:
    def __init__(self, values: list[Any]):
        self._values = values

    def all(self) -> list[Any]:
        return list(self._values)

    def first(self) -> Any | None:
        if not self._values:
            return None
        return self._values[0]


class FakeResult:
    def __init__(self, *, scalar: Any | None = None, scalars: list[Any] | None = None):
        self._scalar = scalar
        self._scalars = scalars

    def scalar_one_or_none(self) -> Any | None:
        return self._scalar

    def scalars(self) -> FakeScalarSequence:
        if self._scalars is not None:
            return FakeScalarSequence(self._scalars)
        if self._scalar is None:
            return FakeScalarSequence([])
        if isinstance(self._scalar, list):
            return FakeScalarSequence(self._scalar)
        return FakeScalarSequence([self._scalar])


def _now() -> datetime:
    return datetime.now(timezone.utc)


@pytest.fixture
def session() -> AsyncMock:
    mocked_session = AsyncMock()
    mocked_session.add = Mock()
    mocked_session.flush = AsyncMock()
    mocked_session.execute = AsyncMock()
    mocked_session.delete = AsyncMock()
    return mocked_session


@pytest.fixture
def result_factory():
    def factory(*, scalar: Any | None = None, scalars: list[Any] | None = None) -> FakeResult:
        return FakeResult(scalar=scalar, scalars=scalars)

    return factory


@pytest.fixture
def make_permission():
    def factory(**overrides: Any) -> Permission:
        role_id = overrides.pop("role_id", uuid4())
        defaults = {
            "role_id": role_id,
            "create_new_role": False,
            "update_role": False,
            "read_permision_the_role": False,
            "update_permision_the_role": False,
            "delete_role": False,
            "delete_user": False,
            "recovery_user": False,
            "update_user": False,
            "check_user": False,
            "create_new_product": False,
            "update_product": False,
            "delete_product": False,
        }
        defaults.update(overrides)
        return Permission(**defaults)

    return factory


@pytest.fixture
def make_role(make_permission):
    def factory(**overrides: Any) -> Role:
        role_id = overrides.pop("role_id", uuid4())
        permission = overrides.pop("permission", None) or make_permission(role_id=role_id)
        users = overrides.pop("users", [])
        timestamp = overrides.pop("timestamp", _now())

        role = Role(
            role_id=role_id,
            role_name=overrides.pop("role_name", f"Role-{str(role_id)[:8]}"),
            create_at=timestamp,
            update_at=timestamp,
            **overrides,
        )
        permission.role_id = role_id
        role.permission = permission
        role.users = list(users)
        return role

    return factory


@pytest.fixture
def make_user(make_role):
    def factory(**overrides: Any) -> User:
        role = overrides.pop("role", None) or make_role()
        timestamp = overrides.pop("timestamp", _now())
        user_id = overrides.pop("user_id", uuid4())
        suffix = str(user_id).split("-")[0]
        login_suffix = "".join(char for char in suffix if char.isalpha())[:6] or "tester"

        user = User(
            user_id=user_id,
            user_login=overrides.pop("user_login", f"user{login_suffix}"),
            user_f_name=overrides.pop("user_f_name", "Ivan"),
            user_s_name=overrides.pop("user_s_name", "Ivanov"),
            user_m_name=overrides.pop("user_m_name", "Ivanovich"),
            user_email=overrides.pop("user_email", f"user-{suffix}@example.com"),
            user_password=overrides.pop("user_password", "hashed-password"),
            user_is_active=overrides.pop("user_is_active", True),
            role_id=overrides.pop("role_id", role.role_id),
            create_at=timestamp,
            update_at=timestamp,
            **overrides,
        )
        user.role = role
        if user not in role.users:
            role.users.append(user)
        return user

    return factory


@pytest.fixture
def make_product():
    def factory(**overrides: Any) -> Product:
        timestamp = overrides.pop("timestamp", _now())
        product_id = overrides.pop("product_id", uuid4())
        suffix = str(product_id).split("-")[0]
        return Product(
            product_id=product_id,
            name_product=overrides.pop("name_product", f"Product {suffix}"),
            desc_product=overrides.pop("desc_product", "Product description for unit testing."),
            url_img_product=overrides.pop("url_img_product", f"/assets/products/{suffix}.jpg"),
            price_product=overrides.pop("price_product", Decimal("10.00")),
            create_at=timestamp,
            update_at=timestamp,
            **overrides,
        )

    return factory