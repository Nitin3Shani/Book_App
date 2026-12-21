from unittest.mock import AsyncMock, Mock
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.Book import book as book_routes
from src.auth import routers as auth_routers
from src.auth.dependencies import (
    access_token_bearer,
    get_current_user as current_user_dependency,
)
from src.db.main import get_session
from src.errors import register_all_errors
from src.reviews import routes as review_routes


@pytest.fixture
def fake_session():
    session = Mock()
    session.commit = AsyncMock()
    return session


@pytest.fixture(autouse=True)
def allow_auth_rate_limit_requests(monkeypatch):
    monkeypatch.setattr(
        auth_routers,
        "consume_rate_limit_buckets",
        AsyncMock(return_value=0),
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def fake_user_service(monkeypatch):
    service = Mock()
    service.user_exists = AsyncMock()
    service.create_user = AsyncMock()
    service.get_user_by_email = AsyncMock()
    service.get_user_with_details = AsyncMock()
    monkeypatch.setattr(auth_routers, "user_service", service)
    return service


@pytest.fixture
def fake_book_service(monkeypatch):
    service = Mock()
    service.get_all_books = AsyncMock()
    service.get_user_books = AsyncMock()
    service.create_book = AsyncMock()
    service.get_book = AsyncMock()
    service.update_book = AsyncMock()
    service.delete_book = AsyncMock()
    monkeypatch.setattr(book_routes, "book_service", service)
    return service


@pytest.fixture
def fake_review_service(monkeypatch):
    service = Mock()
    service.get_all_reviews = AsyncMock()
    service.get_book_reviews = AsyncMock()
    service.add_review_to_book = AsyncMock()
    service.get_review = AsyncMock()
    service.update_review = AsyncMock()
    service.delete_review = AsyncMock()
    monkeypatch.setattr(review_routes, "review_service", service)
    return service


@pytest.fixture
def verified_user():
    return SimpleNamespace(
        uid=UUID("00000000-0000-0000-0000-000000000001"),
        email="test@example.com",
        role="user",
        is_verified=True,
    )


@pytest.fixture
def test_app(fake_session):
    app = FastAPI()
    register_all_errors(app)
    app.include_router(auth_routers.auth_router, prefix="/api/v1/users")
    app.include_router(book_routes.book_router, prefix="/api/v1/books")
    app.include_router(review_routes.review_router, prefix="/api/v1/reviews")

    def override_get_session():
        yield fake_session

    app.dependency_overrides[get_session] = override_get_session
    return app


@pytest.fixture
def test_client(test_app):
    with TestClient(test_app) as client:
        yield client


@pytest.fixture
def book_client(test_app, verified_user):
    test_app.dependency_overrides[current_user_dependency] = lambda: verified_user
    with TestClient(test_app) as client:
        yield client


@pytest.fixture
def review_client(book_client):
    return book_client


@pytest.fixture
def access_token_override(test_app, verified_user):
    test_app.dependency_overrides[access_token_bearer] = lambda: {
        "sub": str(verified_user.uid),
        "type": "access",
        "jti": "test-token-id",
    }
