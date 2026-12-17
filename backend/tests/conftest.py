import os
os.environ.setdefault('SECRET_KEY', 'unit-test-key-that-is-long-enough-123456')
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database.connection import get_db
from app.main import app
from app.models import Base

@pytest.fixture
def client():
    engine = create_engine('sqlite://', connect_args={'check_same_thread':False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_db():
        db=Session()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db]=override_db
    with TestClient(app) as test_client: yield test_client
    app.dependency_overrides.clear(); Base.metadata.drop_all(engine); engine.dispose()

@pytest.fixture
def user_headers(client):
    response=client.post('/api/v1/auth/register',json={'full_name':'Test Analyst','email':'analyst@example.com','password':'secure-password-123'})
    assert response.status_code==201
    login=client.post('/api/v1/auth/login',json={'email':'analyst@example.com','password':'secure-password-123'})
    assert login.status_code==200
    return {'Authorization':f"Bearer {login.json()['access_token']}"}
