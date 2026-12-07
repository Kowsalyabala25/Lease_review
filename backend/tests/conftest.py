import pytest
from database import Base, engine, ensure_sqlite_schema, SessionLocal
from api.policies import init_default_policies_if_empty

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    db = SessionLocal()
    try:
        init_default_policies_if_empty(db)
    finally:
        db.close()
    yield
