import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session
from app.db import models as db_models  # noqa: F401
from app.main import app
from app.db.models import UserRow
from app.security import create_access_token, hash_password


@pytest.fixture
def test_engine(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def test_session_factory(test_engine):
    return sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def client(test_session_factory, monkeypatch):
    def override_get_session():
        session = test_session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    monkeypatch.setenv("NETPULSE_SKIP_CREATE_ALL", "1")
    with test_session_factory() as session:
        session.add(UserRow(username="test-admin", role="admin", is_active=True,
                            hashed_password=hash_password("test-admin-password")))
        session.commit()
    try:
        with TestClient(app, headers={"Authorization": f"Bearer {create_access_token('test-admin')}"}) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
