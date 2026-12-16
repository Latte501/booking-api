"""FastAPI 範例的測試：用記憶體 SQLite + 依賴覆寫，不需要 Postgres。只用假資料。

對照 Django：pytest-django 幫你建測試 DB、每個測試自動 rollback；
FastAPI 沒有這些，要自己建 engine、自己用 dependency_overrides 換掉 get_db。
"""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import ServiceItem


@pytest.fixture
def db_session():
    # StaticPool：讓所有連線共用同一個記憶體 SQLite（不然每條連線都是一個空資料庫）
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)  # 測試時自己建表（正式環境的表是 Django migration 建的）
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session  # 依賴注入的好處：測試時一行換掉
    yield TestClient(app)
    app.dependency_overrides.clear()


def add(db, **kwargs):
    fields = {"description": "", "price": Decimal("1000"), "duration_minutes": 60, **kwargs}
    item = ServiceItem(**fields)
    db.add(item)
    db.commit()
    return item


def test_list_only_active_services(client, db_session):
    add(db_session, name="上架中")
    add(db_session, name="已下架", is_active=False)

    response = client.get("/services")

    assert response.status_code == 200
    assert [s["name"] for s in response.json()] == ["上架中"]


def test_list_respects_limit_and_offset(client, db_session):
    for name in ["A", "B", "C"]:
        add(db_session, name=name)

    response = client.get("/services", params={"limit": 1, "offset": 1})

    assert [s["name"] for s in response.json()] == ["B"]


def test_invalid_query_type_returns_422(client):
    """type hints 自動驗證：limit 不是整數 → 422，不用自己寫檢查"""
    assert client.get("/services", params={"limit": "abc"}).status_code == 422


def test_retrieve_inactive_service_returns_404(client, db_session):
    hidden = add(db_session, name="已下架", is_active=False)
    assert client.get(f"/services/{hidden.id}").status_code == 404


def test_openapi_docs_generated_automatically(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/services" in paths and "/services/{service_id}" in paths
