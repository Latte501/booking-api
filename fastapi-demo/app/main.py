"""FastAPI 唯讀範例：讀 booking-api 同一個 Postgres 裡的服務項目。

用途：面試時比較 Django 和 FastAPI。對照 Django 版（bookings/views.py 的 ServiceItemViewSet）：
- Django + DRF：ModelViewSet + Router 幾行就有 CRUD、權限、分頁、admin 後台
- FastAPI：每個端點自己寫；ORM（SQLAlchemy）、migration（Alembic）、登入、admin 都要自己帶
  換來的是：輕量、type hints 驅動、原生 async，適合 I/O 密集的小型服務或微服務

啟動：docker compose up fastapi → http://localhost:8002/docs（自動產生的 Swagger）
"""

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .models import ServiceItem
from .schemas import ServiceItemOut

app = FastAPI(title="Booking 唯讀服務（FastAPI 範例）", version="0.1.0")


# response_model：FastAPI 用它過濾欄位、轉 JSON，也寫進 OpenAPI 文件
# 用一般 def（不是 async def）：SQLAlchemy Session 是同步的，FastAPI 會把它丟到 threadpool 跑，
# 不會卡住 event loop。真的要全 async，要改用 AsyncSession + async driver。
@app.get("/services", response_model=list[ServiceItemOut])
def list_services(limit: int = 20, offset: int = 0, db: Session = Depends(get_db)):
    """只回上架中的服務（跟 Django 版給一般人看的一樣）。

    limit / offset 寫成函式參數，FastAPI 就自動從 query string 讀、轉成 int、
    型別錯就回 422 — 不用自己 parse。
    """
    limit = min(limit, 100)  # 上限，避免一次撈整張表
    stmt = (
        select(ServiceItem)
        .where(ServiceItem.is_active.is_(True))
        .order_by(ServiceItem.name)
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(stmt).all()


@app.get("/services/{service_id}", response_model=ServiceItemOut)
def get_service(service_id: int, db: Session = Depends(get_db)):
    service = db.get(ServiceItem, service_id)
    if service is None or not service.is_active:  # 下架的當作不存在，不洩漏
        raise HTTPException(status_code=404, detail="Service not found")
    return service


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
