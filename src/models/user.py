from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, ForeignKey, String, true
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.role import Role


class User(TimestampMixin, Base):
    __tablename__ = "users"

    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_login: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    user_f_name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_s_name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_m_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    user_email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    user_password: Mapped[str] = mapped_column(String(64), nullable=False)
    user_is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true(), default=True)
    role_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("roles.role_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    role: Mapped["Role"] = relationship(back_populates="users")
