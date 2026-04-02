from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, false
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.role import Role


class Permission(Base):
    __tablename__ = "permissions"

    role_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("roles.role_id", ondelete="CASCADE"),
        primary_key=True,
    )
    create_new_role: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    update_role: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    read_permision_the_role: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    update_permision_the_role: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    delete_role: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    delete_user: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    recovery_user: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    update_user: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    check_user: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    create_new_product: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    update_product: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)
    delete_product: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false(), default=False)

    role: Mapped["Role"] = relationship(back_populates="permission")
