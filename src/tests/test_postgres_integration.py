import os
import re
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from src import app as application
from src.auth import dependencies as auth_dependencies
from src.auth import routers as auth_routers
from src.auth.utils import create_token
from src.db.main import get_session
from src.db.models import Book, User


@pytest.fixture
def postgres_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests.")

    parsed_url = make_url(url)
    if parsed_url.drivername != "postgresql+asyncpg":
        pytest.fail("TEST_DATABASE_URL must use the postgresql+asyncpg driver.")
    if not parsed_url.database or not parsed_url.database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must target a dedicated database ending in _test.")
    return url


@pytest.fixture
async def postgres_engine(anyio_backend, postgres_url):
    assert anyio_backend == "asyncio"
    engine = create_async_engine(postgres_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def postgres_session(postgres_engine):
    async def clear_database():
        async with postgres_engine.begin() as connection:
            await connection.execute(
                text("TRUNCATE TABLE reviews, books, users RESTART IDENTITY CASCADE")
            )

    await clear_database()
    async with AsyncSession(postgres_engine, expire_on_commit=False) as session:
        try:
            yield session
        finally:
            await session.close()
            await clear_database()


@pytest.fixture
async def postgres_client(postgres_session, monkeypatch):
    async def override_session():
        yield postgres_session

    monkeypatch.setitem(
        application.dependency_overrides,
        get_session,
        override_session,
    )
    monkeypatch.setattr(
        auth_dependencies,
        "token_in_blocklist",
        AsyncMock(return_value=False),
    )
    monkeypatch.setattr(
        auth_dependencies,
        "session_is_revoked",
        AsyncMock(return_value=False),
    )
    async with AsyncClient(
        transport=ASGITransport(app=application),
        base_url="http://localhost",
    ) as client:
        yield client


def access_headers(user):
    token = create_token(user_id=str(user.uid), role=user.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.integration
@pytest.mark.anyio
async def test_auth_book_and_review_lifecycle_with_postgres(
    postgres_client, monkeypatch
):
    queue_email = Mock()
    monkeypatch.setattr(auth_routers.send_mail, "delay", queue_email)

    signup_response = await postgres_client.post(
        "/api/v1/users/signup",
        json={
            "username": "integration-user",
            "email": "integration@example.com",
            "password": "secure-integration-password",
            "first_name": "Integration",
            "last_name": "User",
        },
    )
    assert signup_response.status_code == 201
    queue_email.assert_called_once()

    verification_html = queue_email.call_args.args[2]
    match = re.search(r'href="[^"]+/verify/([^"]+)"', verification_html)
    assert match is not None
    verification_response = await postgres_client.get(f"/api/v1/users/verify/{match.group(1)}")
    assert verification_response.status_code == 201
    assert verification_response.json() == {
        "message": "Email address verified successfully."
    }

    reset_request_response = await postgres_client.post(
        "/api/v1/users/password-reset-request",
        json={"email": "integration@example.com"},
    )
    assert reset_request_response.status_code == 200
    reset_html = queue_email.call_args.args[2]
    reset_match = re.search(
        r'href="[^"]+/reset-password/([^"]+)"',
        reset_html,
    )
    assert reset_match is not None
    reset_response = await postgres_client.post(
        f"/api/v1/users/password-reset-confirm/{reset_match.group(1)}",
        json={
            "new_password": "updated-integration-password",
            "confirm_new_password": "updated-integration-password",
        },
    )
    assert reset_response.status_code == 200

    old_password_response = await postgres_client.post(
        "/api/v1/users/login",
        json={
            "email": "integration@example.com",
            "password": "secure-integration-password",
        },
    )
    assert old_password_response.status_code == 401

    login_response = await postgres_client.post(
        "/api/v1/users/login",
        json={
            "email": "integration@example.com",
            "password": "updated-integration-password",
        },
    )
    assert login_response.status_code == 200
    headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    book_response = await postgres_client.post(
        "/api/v1/books/",
        headers=headers,
        json={
            "title": "Integration Testing",
            "author": "Test Writer",
            "publisher": "Example Press",
            "publish_date": "2025-01-01",
            "price": "12.50",
            "language": "English",
        },
    )
    assert book_response.status_code == 201
    book_uid = book_response.json()["uid"]
    assert book_response.json()["user_uid"] == signup_response.json()["user"]["uid"]

    listed_books_response = await postgres_client.get(
        "/api/v1/books/",
        headers=headers,
    )
    assert listed_books_response.status_code == 200
    assert [book["uid"] for book in listed_books_response.json()] == [book_uid]

    get_book_response = await postgres_client.get(
        f"/api/v1/books/{book_uid}",
        headers=headers,
    )
    assert get_book_response.status_code == 200
    assert get_book_response.json()["uid"] == book_uid

    my_books_response = await postgres_client.get(
        "/api/v1/books/my-books",
        headers=headers,
    )
    assert my_books_response.status_code == 200
    assert [book["uid"] for book in my_books_response.json()] == [book_uid]

    review_response = await postgres_client.post(
        f"/api/v1/reviews/books/{book_uid}",
        headers=headers,
        json={"review_text": "The integration flow works.", "rating": 5},
    )
    assert review_response.status_code == 201
    review_uid = review_response.json()["uid"]

    review_list_response = await postgres_client.get(
        "/api/v1/reviews/",
        headers=headers,
    )
    book_review_list_response = await postgres_client.get(
        f"/api/v1/reviews/books/{book_uid}",
        headers=headers,
    )
    review_get_response = await postgres_client.get(
        f"/api/v1/reviews/{review_uid}",
        headers=headers,
    )
    assert [review["uid"] for review in review_list_response.json()] == [review_uid]
    assert [review["uid"] for review in book_review_list_response.json()] == [
        review_uid
    ]
    assert review_get_response.json()["uid"] == review_uid

    me_response = await postgres_client.get("/api/v1/users/me", headers=headers)
    assert me_response.status_code == 200
    assert [book["uid"] for book in me_response.json()["books"]] == [book_uid]
    assert [review["uid"] for review in me_response.json()["reviews"]] == [review_uid]

    review_update_response = await postgres_client.patch(
        f"/api/v1/reviews/{review_uid}",
        headers=headers,
        json={"rating": 4},
    )
    assert review_update_response.status_code == 200
    assert review_update_response.json()["rating"] == 4

    review_delete_response = await postgres_client.delete(
        f"/api/v1/reviews/{review_uid}",
        headers=headers,
    )
    assert review_delete_response.status_code == 204

    book_update_response = await postgres_client.patch(
        f"/api/v1/books/{book_uid}",
        headers=headers,
        json={"title": "Updated integration book"},
    )
    assert book_update_response.status_code == 200
    assert book_update_response.json()["title"] == "Updated integration book"

    book_delete_response = await postgres_client.delete(
        f"/api/v1/books/{book_uid}",
        headers=headers,
    )
    assert book_delete_response.status_code == 204

    remaining_books = await postgres_client.get(
        "/api/v1/books/my-books",
        headers=headers,
    )
    assert remaining_books.json() == []


@pytest.mark.integration
@pytest.mark.anyio
async def test_book_write_access_is_limited_to_owner_or_admin(
    postgres_client, postgres_session
):
    owner = User(
        username="book-owner",
        email="owner@example.com",
        password_hash="unused",
        first_name="Book",
        last_name="Owner",
        role="user",
        is_verified=True,
    )
    new_owner = User(
        username="new-owner",
        email="new-owner@example.com",
        password_hash="unused",
        first_name="New",
        last_name="Owner",
        role="user",
        is_verified=True,
    )
    other_user = User(
        username="other-user",
        email="other@example.com",
        password_hash="unused",
        first_name="Other",
        last_name="User",
        role="user",
        is_verified=True,
    )
    admin = User(
        username="admin-user",
        email="admin@example.com",
        password_hash="unused",
        first_name="Admin",
        last_name="User",
        role="admin",
        is_verified=True,
    )
    postgres_session.add_all([owner, new_owner, other_user, admin])
    await postgres_session.flush()

    book = Book(
        uid=UUID("00000000-0000-0000-0000-000000000022"),
        user_uid=owner.uid,
        title="Owned book",
        author="Test Writer",
        publisher="Example Press",
        publish_date=date(2025, 1, 1),
        price=Decimal("10.00"),
        language="English",
    )
    postgres_session.add(book)
    await postgres_session.commit()

    book_path = f"/api/v1/books/{book.uid}"
    forbidden_update = await postgres_client.patch(
        book_path,
        headers=access_headers(other_user),
        json={"title": "Not allowed"},
    )
    forbidden_delete = await postgres_client.delete(
        book_path,
        headers=access_headers(other_user),
    )
    assert forbidden_update.status_code == 403
    assert forbidden_update.json()["error_code"] == "INSUFFICIENT_PERMISSION"
    assert forbidden_delete.status_code == 403
    assert forbidden_delete.json()["error_code"] == "INSUFFICIENT_PERMISSION"

    transfer_response = await postgres_client.patch(
        book_path,
        headers=access_headers(owner),
        json={"user_uid": str(new_owner.uid)},
    )
    assert transfer_response.status_code == 200
    assert transfer_response.json()["user_uid"] == str(new_owner.uid)

    former_owner_response = await postgres_client.patch(
        book_path,
        headers=access_headers(owner),
        json={"title": "Former owner"},
    )
    assert former_owner_response.status_code == 403

    new_owner_response = await postgres_client.patch(
        book_path,
        headers=access_headers(new_owner),
        json={"title": "New owner title"},
    )
    assert new_owner_response.status_code == 200

    admin_response = await postgres_client.patch(
        book_path,
        headers=access_headers(admin),
        json={"title": "Admin title"},
    )
    assert admin_response.status_code == 200

    admin_delete_response = await postgres_client.delete(
        book_path,
        headers=access_headers(admin),
    )
    assert admin_delete_response.status_code == 204
