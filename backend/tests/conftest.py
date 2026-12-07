import tempfile
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from api.policies import init_default_policies_if_empty
from config import settings
from main import app

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_db_path = tmp_path / "test_lease_review.db"
        test_upload_dir = tmp_path / "uploads"
        test_upload_dir.mkdir(parents=True, exist_ok=True)

        orig_upload_dir = settings.UPLOAD_DIR
        settings.UPLOAD_DIR = test_upload_dir

        test_engine = create_engine(
            f"sqlite:///{test_db_path}",
            connect_args={"check_same_thread": False}
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        Base.metadata.create_all(bind=test_engine)

        db = TestingSessionLocal()
        try:
            init_default_policies_if_empty(db)
        finally:
            db.close()

        def override_get_db():
            db_sess = TestingSessionLocal()
            try:
                yield db_sess
            finally:
                db_sess.close()

        app.dependency_overrides[get_db] = override_get_db
        try:
            yield
        finally:
            app.dependency_overrides.clear()
            settings.UPLOAD_DIR = orig_upload_dir
            test_engine.dispose()
