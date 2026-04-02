from __future__ import annotations

from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base
from src.models.mixins import TimestampMixin


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    product_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name_product: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    desc_product: Mapped[str] = mapped_column(Text, nullable=False)
    url_img_product: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    price_product: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
