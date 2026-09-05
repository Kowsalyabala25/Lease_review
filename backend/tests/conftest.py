import pytest
from database import Base, engine
from api.policies import init_default_policies_if_empty
from database import SessionLocal

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_default_policies_if_empty(db)
    finally:
        db.close()
    yield
