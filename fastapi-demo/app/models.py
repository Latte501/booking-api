"""SQLAlchemy model：唯讀地對應 Django 建好的資料表。

資料表是 Django 的 migration 建的（bookings_serviceitem），這裡只「讀」，所以不需要 Alembic。
只對應需要的欄位就好。如果 FastAPI 也要改表結構，就得自己用 Alembic 管 migration —
Django 的 makemigrations / migrate 是內建的，這是兩邊很大的差別。
"""

from decimal import Decimal

from sqlalchemy import Boolean, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class ServiceItem(Base):
    __tablename__ = "bookings_serviceitem"  # Django 的命名規則：<app>_<model 小寫>

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    duration_minutes: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
