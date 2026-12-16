"""Pydantic schema：決定回傳哪些欄位、什麼型別 — 角色等同 DRF 的 serializer。

差別：DRF serializer 綁著 Django model；Pydantic 是獨立的型別宣告，
FastAPI 直接用 Python 的 type hints 做驗證、轉 JSON、產生 OpenAPI 文件。
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ServiceItemOut(BaseModel):
    # from_attributes：可以直接從 SQLAlchemy 物件讀屬性（像 serializer 讀 model instance）
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    price: Decimal
    duration_minutes: int
