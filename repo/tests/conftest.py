import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

# Override connection explicitly for automated tests to an isolated offline state
os.environ["DATABASE_URL"] = "sqlite:////tmp/test_api.db"

from app.main import app
from app.database import Base, get_db

# Create synchronous un-polled test engine
engine = create_engine(
    "sqlite:////tmp/test_api.db",
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def session():
    # Construct schemas cleanly out of nothing
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture()
def client(session):
    def override_get_db():
        try:
            yield session
        finally:
            pass
            
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
