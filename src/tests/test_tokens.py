from datetime import timedelta
from uuid import UUID
from unittest.mock import AsyncMock
from types import SimpleNamespace

import pytest

from src.auth import dependencies as auth_dependencies
from src.auth import utils as auth_utils
from src.errors import InvalidToken


USER_ID = UUID("00000000-0000-0000-0000-000000000001")


def test_access_token_contains_subject_role_and_expiration():
    token = auth_utils.create_token(
        user_id=str(USER_ID),
        role="user",
        session_id="shared-session-id",
        token_version=3,
    )
    claims = auth_utils.decode_token(token)

    assert claims is not None
    assert claims["sub"] == str(USER_ID)
    assert claims["role"] == "user"
    assert claims["type"] == "access"
    assert claims["jti"]
    assert claims["sid"] == "shared-session-id"
    assert claims["ver"] == 3
    assert claims["session_exp"] > claims["exp"]
    assert claims["exp"] > claims["iat"]


def test_refresh_token_has_refresh_type_and_longer_lifetime():
    access_claims = auth_utils.decode_token(auth_utils.create_token(str(USER_ID)))
    refresh_claims = auth_utils.decode_token(
        auth_utils.create_token(str(USER_ID), refresh=True)
    )

    assert access_claims is not None
    assert refresh_claims is not None
    assert refresh_claims["type"] == "refresh"
    assert refresh_claims["exp"] - refresh_claims["iat"] > (
        access_claims["exp"] - access_claims["iat"]
    )


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        auth_utils.create_token(str(USER_ID)) + "tampered",
        auth_utils.create_token(str(USER_ID), expiry=timedelta(seconds=-1)),
    ],
    ids=["malformed", "bad-signature", "expired"],
)
def test_decode_token_rejects_invalid_tokens(token):
    assert auth_utils.decode_token(token) is None


def test_url_safe_token_round_trips_payload():
    payload = {"email": "test@example.com", "purpose": "password_reset"}

    token = auth_utils.create_url_safe_token(payload)

    assert auth_utils.decode_url_safe_token(token) == payload


def test_url_safe_token_rejects_invalid_signature():
    assert auth_utils.decode_url_safe_token("not-a-signed-token") is None


def test_password_hash_verifies_only_matching_password():
    password_hash = auth_utils.hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert auth_utils.verify_password(
        "correct horse battery staple", password_hash
    )
    assert not auth_utils.verify_password("wrong password", password_hash)


def test_access_endpoint_rejects_refresh_token(
    book_client, monkeypatch
):
    monkeypatch.setattr(
        auth_dependencies, "token_in_blocklist", AsyncMock(return_value=False)
    )
    monkeypatch.setattr(
        auth_dependencies, "session_is_revoked", AsyncMock(return_value=False)
    )
    refresh_token = auth_utils.create_token(str(USER_ID), refresh=True)

    response = book_client.get(
        f"/api/v1/books/{USER_ID}",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "ACCESS_TOKEN_REQUIRED"


def test_refresh_endpoint_rejects_access_token(test_client, monkeypatch):
    monkeypatch.setattr(
        auth_dependencies, "token_in_blocklist", AsyncMock(return_value=False)
    )
    monkeypatch.setattr(
        auth_dependencies, "session_is_revoked", AsyncMock(return_value=False)
    )
    access_token = auth_utils.create_token(str(USER_ID))

    response = test_client.get(
        "/api/v1/users/refresh_token",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "REFRESH_TOKEN_REQUIRED"


def test_revoked_access_token_is_rejected(
    book_client, fake_book_service, monkeypatch
):
    token_in_blocklist = AsyncMock(return_value=True)
    monkeypatch.setattr(auth_dependencies, "token_in_blocklist", token_in_blocklist)
    access_token = auth_utils.create_token(str(USER_ID))

    response = book_client.get(
        f"/api/v1/books/{USER_ID}",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "INVALID_TOKEN"
    claims = auth_utils.decode_token(access_token)
    assert claims is not None
    token_in_blocklist.assert_awaited_once_with(claims["jti"])
    fake_book_service.get_book.assert_not_awaited()


def test_revoked_session_access_token_is_rejected(
    book_client, fake_book_service, monkeypatch
):
    monkeypatch.setattr(
        auth_dependencies, "token_in_blocklist", AsyncMock(return_value=False)
    )
    session_is_revoked = AsyncMock(return_value=True)
    monkeypatch.setattr(
        auth_dependencies, "session_is_revoked", session_is_revoked
    )
    access_token = auth_utils.create_token(str(USER_ID), session_id="revoked-session")

    response = book_client.get(
        f"/api/v1/books/{USER_ID}",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "INVALID_TOKEN"
    session_is_revoked.assert_awaited_once_with("revoked-session")
    fake_book_service.get_book.assert_not_awaited()


@pytest.mark.anyio
async def test_current_user_rejects_token_from_before_password_reset(
    anyio_backend, monkeypatch
):
    user = SimpleNamespace(uid=USER_ID, token_version=2)
    get_user = AsyncMock(return_value=user)
    monkeypatch.setattr(auth_dependencies.userservice, "get_user_by_uid", get_user)
    session = object()

    with pytest.raises(InvalidToken):
        await auth_dependencies.get_current_user(
            {"sub": str(USER_ID), "ver": 1},
            session,
        )

    get_user.assert_awaited_once_with(USER_ID, session)
