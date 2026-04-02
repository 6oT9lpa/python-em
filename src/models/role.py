from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.models.permission import Permission
    from src.models.user import User


class Role(TimestampMixin, Base):
    __tablename__ = "roles"

    role_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    role_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    permission: Mapped["Permission"] = relationship(
        back_populates="role",
        cascade="all, delete-orphan",
        uselist=False,
    )
    users: Mapped[list["User"]] = relationship(back_populates="role")
