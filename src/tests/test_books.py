from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from fastapi import HTTPException

from src.Book.schemas import BookUpdate
from src.Book.service import BookService
from src.auth.dependencies import get_current_user as current_user_dependency
from src.errors import InsufficientPermission


BOOK_ID = UUID("00000000-0000-0000-0000-000000000002")
OWNER_ID = UUID("00000000-0000-0000-0000-000000000001")
CREATED_AT = datetime(2025, 1, 1, tzinfo=timezone.utc)


def make_book(**overrides):
    values = {
        "uid": BOOK_ID,
        "user_uid": OWNER_ID,
        "title": "Testing with Python",
        "author": "Alex Reader",
        "publisher": "Example Press",
        "publish_date": date(2024, 5, 15),
        "price": Decimal("19.99"),
        "language": "English",
        "created_at": CREATED_AT,
        "updated_at": CREATED_AT,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def book_payload(**overrides):
    payload = {
        "title": "Testing with Python",
        "author": "Alex Reader",
        "publisher": "Example Press",
        "publish_date": "2024-05-15",
        "price": "19.99",
        "language": "English",
    }
    payload.update(overrides)
    return payload


def book_json(book):
    return {
        "uid": str(book.uid),
        "user_uid": str(book.user_uid) if book.user_uid else None,
        "title": book.title,
        "author": book.author,
        "publisher": book.publisher,
        "publish_date": book.publish_date.isoformat(),
        "price": str(book.price),
        "language": book.language,
        "created_at": CREATED_AT.isoformat().replace("+00:00", "Z"),
        "updated_at": CREATED_AT.isoformat().replace("+00:00", "Z"),
    }


def assert_problem_response(response, status_code, error_code):
    body = response.json()

    assert response.status_code == status_code
    assert response.headers["content-type"] == "application/problem+json"
    assert body["status"] == status_code
    assert body["error_code"] == error_code
    assert body["instance"] == response.request.url.path


def test_list_books_returns_serialized_books(
    book_client, fake_session, fake_book_service
):
    books = [make_book(), make_book(uid=UUID("00000000-0000-0000-0000-000000000003"))]
    fake_book_service.get_all_books.return_value = books

    response = book_client.get("/api/v1/books/")

    assert response.status_code == 200
    assert response.json() == [book_json(book) for book in books]
    fake_book_service.get_all_books.assert_awaited_once_with(fake_session)


def test_list_my_books_uses_authenticated_user(
    book_client, fake_session, fake_book_service, verified_user
):
    books = [make_book(user_uid=verified_user.uid)]
    fake_book_service.get_user_books.return_value = books

    response = book_client.get("/api/v1/books/my-books")

    assert response.status_code == 200
    expected_book = {
        **book_json(books[0]),
        "price": float(books[0].price),
        "created_at": CREATED_AT.isoformat(),
        "updated_at": CREATED_AT.isoformat(),
    }
    assert response.json() == [expected_book]
    fake_book_service.get_user_books.assert_awaited_once_with(
        verified_user.uid, fake_session
    )


def test_create_book_assigns_authenticated_owner(
    book_client, fake_session, fake_book_service, verified_user
):
    book = make_book(user_uid=verified_user.uid)
    fake_book_service.create_book.return_value = book

    response = book_client.post("/api/v1/books/", json=book_payload())

    assert response.status_code == 201
    assert response.json() == book_json(book)
    fake_book_service.create_book.assert_awaited_once()
    create_data, used_session = fake_book_service.create_book.await_args.args
    assert create_data.model_dump() == {
        "title": "Testing with Python",
        "author": "Alex Reader",
        "publisher": "Example Press",
        "publish_date": date(2024, 5, 15),
        "price": Decimal("19.99"),
        "language": "English",
    }
    assert used_session is fake_session
    assert fake_book_service.create_book.await_args.kwargs == {
        "owner_uid": verified_user.uid
    }


@pytest.mark.parametrize(
    "payload",
    [
        book_payload(title=""),
        book_payload(price="-0.01"),
        book_payload(publish_date="not-a-date"),
    ],
    ids=["empty-title", "negative-price", "invalid-date"],
)
def test_create_book_rejects_invalid_payload(
    book_client, fake_book_service, payload
):
    response = book_client.post("/api/v1/books/", json=payload)

    assert response.status_code == 422
    fake_book_service.create_book.assert_not_awaited()


def test_get_book_returns_book(
    book_client, fake_session, fake_book_service, access_token_override
):
    book = make_book()
    fake_book_service.get_book.return_value = book

    response = book_client.get(f"/api/v1/books/{BOOK_ID}")

    assert response.status_code == 200
    assert response.json() == book_json(book)
    fake_book_service.get_book.assert_awaited_once_with(str(BOOK_ID), fake_session)


def test_get_book_requires_access_token(book_client):
    response = book_client.get(f"/api/v1/books/{BOOK_ID}")

    assert_problem_response(response, 401, "INVALID_TOKEN")


def test_get_missing_book_returns_problem_response(
    book_client, fake_book_service, access_token_override
):
    fake_book_service.get_book.return_value = None

    response = book_client.get(f"/api/v1/books/{BOOK_ID}")

    assert_problem_response(response, 404, "BOOK_NOT_FOUND")


def test_update_book_applies_only_supplied_fields(
    book_client, fake_session, fake_book_service, access_token_override
):
    updated_book = make_book(title="Updated title", price=Decimal("22.50"))
    fake_book_service.update_book.return_value = updated_book

    response = book_client.patch(
        f"/api/v1/books/{BOOK_ID}",
        json={"title": "Updated title", "price": "22.50"},
    )

    assert response.status_code == 200
    assert response.json() == book_json(updated_book)
    fake_book_service.update_book.assert_awaited_once()
    book_uid, update_data, used_session = fake_book_service.update_book.await_args.args
    assert book_uid == str(BOOK_ID)
    assert update_data.model_dump(exclude_unset=True) == {
        "title": "Updated title",
        "price": Decimal("22.50"),
    }
    assert used_session is fake_session
    assert fake_book_service.update_book.await_args.kwargs == {
        "actor_uid": OWNER_ID,
        "is_admin": False,
    }


def test_update_missing_book_returns_problem_response(
    book_client, fake_book_service, access_token_override
):
    fake_book_service.update_book.return_value = None

    response = book_client.patch(
        f"/api/v1/books/{BOOK_ID}", json={"title": "Updated title"}
    )

    assert_problem_response(response, 404, "BOOK_NOT_FOUND")


@pytest.mark.parametrize(
    "payload",
    [{"title": ""}, {"price": "-0.01"}, {"user_uid": None}],
    ids=["empty-title", "negative-price", "null-owner"],
)
def test_update_book_rejects_invalid_payload(
    book_client, fake_book_service, access_token_override, payload
):
    response = book_client.patch(f"/api/v1/books/{BOOK_ID}", json=payload)

    assert response.status_code == 422
    fake_book_service.update_book.assert_not_awaited()


def test_delete_book_returns_no_content(
    book_client, fake_session, fake_book_service, access_token_override
):
    fake_book_service.delete_book.return_value = True

    response = book_client.delete(f"/api/v1/books/{BOOK_ID}")

    assert response.status_code == 204
    assert response.content == b""
    fake_book_service.delete_book.assert_awaited_once_with(
        str(BOOK_ID),
        fake_session,
        actor_uid=OWNER_ID,
        is_admin=False,
    )


def test_delete_missing_book_returns_problem_response(
    book_client, fake_book_service, access_token_override
):
    fake_book_service.delete_book.return_value = False

    response = book_client.delete(f"/api/v1/books/{BOOK_ID}")

    assert_problem_response(response, 404, "BOOK_NOT_FOUND")


def test_book_routes_reject_unverified_user(
    test_client, test_app, fake_book_service
):
    test_app.dependency_overrides[current_user_dependency] = lambda: SimpleNamespace(
        uid=OWNER_ID,
        role="user",
        is_verified=False,
    )

    response = test_client.get("/api/v1/books/")

    assert_problem_response(response, 403, "ACCOUNT_NOT_VERIFIED")
    fake_book_service.get_all_books.assert_not_awaited()


@pytest.mark.anyio
async def test_book_service_blocks_non_owner_update():
    service = BookService()
    service.get_book = AsyncMock(return_value=make_book())
    session = Mock()
    session.commit = AsyncMock()

    with pytest.raises(InsufficientPermission):
        await service.update_book(
            str(BOOK_ID),
            BookUpdate(title="Not allowed"),
            session,
            actor_uid=UUID("00000000-0000-0000-0000-000000000003"),
        )

    session.commit.assert_not_awaited()


@pytest.mark.anyio
async def test_book_owner_can_transfer_ownership():
    new_owner = SimpleNamespace(uid=UUID("00000000-0000-0000-0000-000000000003"))
    book = make_book()
    service = BookService()
    service.get_book = AsyncMock(return_value=book)
    session = Mock()
    session.get = AsyncMock(return_value=new_owner)
    session.commit = AsyncMock()
    session.refresh = AsyncMock()

    result = await service.update_book(
        str(BOOK_ID),
        BookUpdate(user_uid=new_owner.uid),
        session,
        actor_uid=OWNER_ID,
    )

    assert result.user_uid == new_owner.uid
    session.get.assert_awaited_once()
    session.commit.assert_awaited_once()
    session.refresh.assert_awaited_once_with(book)


@pytest.mark.anyio
async def test_admin_can_delete_another_users_book():
    book = make_book()
    service = BookService()
    service.get_book = AsyncMock(return_value=book)
    session = Mock()
    session.delete = AsyncMock()
    session.commit = AsyncMock()

    deleted = await service.delete_book(
        str(BOOK_ID),
        session,
        actor_uid=UUID("00000000-0000-0000-0000-000000000003"),
        is_admin=True,
    )

    assert deleted is True
    session.delete.assert_awaited_once_with(book)
    session.commit.assert_awaited_once()


@pytest.mark.anyio
async def test_book_transfer_rejects_unknown_new_owner():
    book = make_book()
    service = BookService()
    service.get_book = AsyncMock(return_value=book)
    session = Mock()
    session.get = AsyncMock(return_value=None)
    session.commit = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await service.update_book(
            str(BOOK_ID),
            BookUpdate(user_uid=UUID("00000000-0000-0000-0000-000000000003")),
            session,
            actor_uid=OWNER_ID,
        )

    assert exc_info.value.status_code == 404
    session.commit.assert_not_awaited()
