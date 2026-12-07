import os
import sys
import tempfile
from pathlib import Path

TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="interviewgpt_test_"))
os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_TMP_DIR / 'bootstrap.db'}"

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.core.database as db_module
from app.core.database import Base, get_db
from app.main import create_app


@pytest.fixture(scope="function")
def test_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_interviewgpt.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(db_module, "engine", test_engine)
    os.environ["UPLOAD_DIR"] = str(tmp_path / "uploads")
    from app.core.config import get_settings
    get_settings.cache_clear()

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
