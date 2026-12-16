"""資料庫連線（SQLAlchemy）。

Django 的 ORM 是內建的、設定一行 DATABASES 就好；FastAPI 沒有 ORM，要自己帶 SQLAlchemy，
自己建 engine（連線池）和 Session（一次對話），也要自己決定何時開、何時關。
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def database_url() -> str:
    # 跟 Django 共用同一個環境變數（12-Factor：設定放環境變數）
    # Django 寫 postgres://，SQLAlchemy 要寫明 driver：postgresql+psycopg://
    url = os.environ.get("DATABASE_URL", "sqlite://")
    return url.replace("postgres://", "postgresql+psycopg://", 1)


engine = create_engine(database_url(), pool_pre_ping=True)  # pre_ping：借連線前先確認還活著
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI 的依賴注入（Depends）：每個請求借一個 Session，用完一定歸還。

    測試時可以用 app.dependency_overrides 換成測試用的資料庫。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
