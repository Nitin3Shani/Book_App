from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call
from uuid import UUID

import pytest

from src.auth import routers as auth_routers
from src.auth.dependencies import get_current_user as current_user_dependency


USER_ID = UUID("00000000-0000-0000-0000-000000000001")
CREATED_AT = datetime(2025, 1, 1, tzinfo=timezone.utc)


def make_user(**overrides):
    user = {
        "uid": USER_ID,
        "username": "testuser",
        "email": "test@example.com",
        "password_hash": "hashed-password",
        "first_name": "Test",
        "last_name": "User",
        "role": "user",
        "token_version": 0,
        "is_verified": False,
        "created_at": CREATED_AT,
        "updated_at": CREATED_AT,
    }
    user.update(overrides)
    return SimpleNamespace(**user)


def signup_payload(**overrides):
    payload = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "secure-password",
        "first_name": "Test",
        "last_name": "User",
    }
    payload.update(overrides)
    return payload


def assert_problem_response(response, status_code, error_code):
    body = response.json()

    assert response.status_code == status_code
    assert response.headers["content-type"] == "application/problem+json"
    assert body["status"] == status_code
    assert body["error_code"] == error_code
    assert body["instance"] == response.request.url.path


def test_public_send_mail_endpoint_is_removed(test_client):
    response = test_client.post(
        "/api/v1/users/send_mail",
        json={"addresses": ["reader@example.com"]},
    )

    assert response.status_code == 404


def test_signup_creates_user_and_queues_verification_email(
    test_client, fake_session, fake_user_service, monkeypatch
):
    user = make_user()
    fake_user_service.user_exists.return_value = False
    fake_user_service.create_user.return_value = user
    create_token = Mock(return_value="signed-token")
    monkeypatch.setattr(auth_routers, "create_url_safe_token", create_token)
    queue_email = Mock()
    monkeypatch.setattr(auth_routers.send_mail, "delay", queue_email)

    response = test_client.post("/api/v1/users/signup", json=signup_payload())

    assert response.status_code == 201
    assert response.json() == {
        "message": (
            "Account created successfully. A verification email has been queued."
        ),
        "user": {
            "uid": str(user.uid),
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "is_verified": user.is_verified,
            "created_at": CREATED_AT.isoformat().replace("+00:00", "Z"),
            "updated_at": CREATED_AT.isoformat().replace("+00:00", "Z"),
        },
    }
    fake_user_service.user_exists.assert_awaited_once_with(
        email=user.email, session=fake_session
    )
    fake_user_service.create_user.assert_awaited_once()
    created_data, used_session = fake_user_service.create_user.await_args.args
    assert created_data.model_dump() == signup_payload()
    assert used_session is fake_session
    create_token.assert_called_once_with(
        {"email": user.email, "purpose": "email_verification"}
    )
    queue_email.assert_called_once()
    recipients, subject, html = queue_email.call_args.args
    assert recipients == [user.email]
    assert subject == "Verify your email address"
    assert 'href="http://testserver/api/v1/users/verify/signed-token"' in html
    assert "Hello Test," in html
    assert "This link expires in 60 minutes." in html


def test_signup_rejects_existing_email_without_creating_or_mailing(
    test_client, fake_session, fake_user_service, monkeypatch
):
    fake_user_service.user_exists.return_value = True
    queue_email = Mock()
    monkeypatch.setattr(auth_routers.send_mail, "delay", queue_email)

    response = test_client.post("/api/v1/users/signup", json=signup_payload())

    assert_problem_response(response, 409, "USER_ALREADY_EXISTS")
    fake_user_service.user_exists.assert_awaited_once_with(
        email="test@example.com", session=fake_session
    )
    fake_user_service.create_user.assert_not_awaited()
    queue_email.assert_not_called()


@pytest.mark.parametrize(
    "payload",
    [
        signup_payload(email="not-an-email"),
        signup_payload(password="short"),
        signup_payload(username="ab"),
    ],
    ids=["invalid-email", "short-password", "short-username"],
)
def test_signup_rejects_invalid_payload(test_client, fake_user_service, payload):
    response = test_client.post("/api/v1/users/signup", json=payload)

    assert response.status_code == 422
    fake_user_service.user_exists.assert_not_awaited()


@pytest.mark.parametrize(
    "token_data",
    [
        None,
        {"email": "test@example.com", "purpose": "password_reset"},
        {"purpose": "email_verification"},
    ],
    ids=["invalid-signature", "wrong-purpose", "missing-email"],
)
def test_verify_rejects_invalid_token(
    test_client, fake_user_service, monkeypatch, token_data
):
    monkeypatch.setattr(
        auth_routers, "decode_url_safe_token", Mock(return_value=token_data)
    )

    response = test_client.get("/api/v1/users/verify/signed-token")

    assert_problem_response(response, 401, "INVALID_TOKEN")
    fake_user_service.get_user_by_email.assert_not_awaited()


def test_verify_marks_existing_user_verified(
    test_client, fake_session, fake_user_service, monkeypatch
):
    user = make_user()
    fake_user_service.get_user_by_email.return_value = user
    decode_token = Mock(
        return_value={
            "email": user.email,
            "purpose": "email_verification",
        }
    )
    monkeypatch.setattr(auth_routers, "decode_url_safe_token", decode_token)

    response = test_client.get("/api/v1/users/verify/signed-token")

    assert response.status_code == 201
    assert response.json() == {"message": "Email address verified successfully."}
    assert user.is_verified is True
    fake_user_service.get_user_by_email.assert_awaited_once_with(
        email=user.email, session=fake_session
    )
    fake_session.commit.assert_awaited_once()


def test_verify_does_not_commit_already_verified_user(
    test_client, fake_session, fake_user_service, monkeypatch
):
    user = make_user(is_verified=True)
    fake_user_service.get_user_by_email.return_value = user
    monkeypatch.setattr(
        auth_routers,
        "decode_url_safe_token",
        Mock(return_value={"email": user.email}),
    )

    response = test_client.get("/api/v1/users/verify/signed-token")

    assert response.status_code == 201
    assert response.json() == {"message": "Email address is already verified."}
    fake_session.commit.assert_not_awaited()


def test_verify_rejects_unknown_account(
    test_client, fake_user_service, monkeypatch
):
    fake_user_service.get_user_by_email.return_value = None
    monkeypatch.setattr(
        auth_routers,
        "decode_url_safe_token",
        Mock(return_value={"email": "missing@example.com"}),
    )

    response = test_client.get("/api/v1/users/verify/signed-token")

    assert_problem_response(response, 401, "INVALID_TOKEN")


def test_login_returns_access_and_refresh_tokens(
    test_client, fake_user_service, monkeypatch
):
    user = make_user()
    fake_user_service.get_user_by_email.return_value = user
    verify_password = Mock(return_value=True)
    create_token = Mock(side_effect=["access-token", "refresh-token"])
    monkeypatch.setattr(auth_routers, "verify_password", verify_password)
    monkeypatch.setattr(auth_routers, "create_token", create_token)

    response = test_client.post(
        "/api/v1/users/login",
        json={"email": user.email, "password": "secure-password"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Login Successfull",
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "user": {"email": user.email, "uid": str(user.uid)},
    }
    consume_rate_limits = auth_routers.consume_rate_limit_buckets
    consume_rate_limits.assert_awaited_once()
    login_buckets, login_window = consume_rate_limits.await_args.args
    assert [limit for _, limit in login_buckets] == [5, 30]
    assert all(user.email not in key for key, _ in login_buckets)
    assert login_window == 15 * 60
    verify_password.assert_called_once_with("secure-password", user.password_hash)
    assert create_token.call_count == 2
    access_args, refresh_args = create_token.call_args_list
    assert access_args.kwargs["user_id"] == str(user.uid)
    assert access_args.kwargs["role"] == user.role
    assert access_args.kwargs["token_version"] == user.token_version
    assert access_args.kwargs["session_id"]
    assert refresh_args.kwargs == {
        **access_args.kwargs,
        "refresh": True,
    }


def test_login_rejects_unknown_user(
    test_client, fake_user_service, monkeypatch
):
    fake_user_service.get_user_by_email.return_value = None
    verify_password = Mock(return_value=False)
    create_token = Mock()
    monkeypatch.setattr(auth_routers, "verify_password", verify_password)
    monkeypatch.setattr(auth_routers, "create_token", create_token)

    response = test_client.post(
        "/api/v1/users/login",
        json={"email": "missing@example.com", "password": "secure-password"},
    )

    assert_problem_response(response, 401, "INVALID_CREDENTIALS")
    verify_password.assert_called_once_with(
        "secure-password", auth_routers.DUMMY_PASSWORD_HASH
    )
    create_token.assert_not_called()


def test_login_rejects_incorrect_password(
    test_client, fake_user_service, monkeypatch
):
    user = make_user()
    fake_user_service.get_user_by_email.return_value = user
    verify_password = Mock(return_value=False)
    create_token = Mock()
    monkeypatch.setattr(auth_routers, "verify_password", verify_password)
    monkeypatch.setattr(auth_routers, "create_token", create_token)

    response = test_client.post(
        "/api/v1/users/login",
        json={"email": user.email, "password": "wrong-password"},
    )

    assert_problem_response(response, 401, "INVALID_CREDENTIALS")
    verify_password.assert_called_once_with("wrong-password", user.password_hash)
    create_token.assert_not_called()


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        (
            "/api/v1/users/login",
            {"email": "test@example.com", "password": "secure-password"},
        ),
        (
            "/api/v1/users/password-reset-request",
            {"email": "test@example.com"},
        ),
    ],
)
def test_auth_endpoints_return_429_when_rate_limited(
    test_client, fake_user_service, monkeypatch, path, payload
):
    consume_rate_limits = AsyncMock(return_value=900)
    monkeypatch.setattr(
        auth_routers, "consume_rate_limit_buckets", consume_rate_limits
    )

    response = test_client.post(path, json=payload)

    assert response.status_code == 429
    assert response.headers["retry-after"] == "900"
    assert "Too many" in response.json()["detail"]
    fake_user_service.get_user_by_email.assert_not_awaited()
    consume_rate_limits.assert_awaited_once()


def test_refresh_token_issues_access_token(test_client, test_app, monkeypatch):
    token_details = {
        "sub": str(USER_ID),
        "jti": "old-refresh-jti",
        "sid": "session-id",
        "ver": 0,
        "session_exp": int(
            (datetime.now(timezone.utc) + timedelta(days=1)).timestamp()
        ),
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
    }
    test_app.dependency_overrides[auth_routers.refresh_token_bearer] = (
        lambda: token_details
    )
    user = make_user(is_verified=True)
    monkeypatch.setattr(
        auth_routers.user_service,
        "get_user_by_uid",
        AsyncMock(return_value=user),
    )
    consume_refresh_token = AsyncMock(return_value=True)
    monkeypatch.setattr(auth_routers, "consume_jti_once", consume_refresh_token)
    create_token = Mock(side_effect=["new-access-token", "new-refresh-token"])
    monkeypatch.setattr(auth_routers, "create_token", create_token)

    response = test_client.get("/api/v1/users/refresh_token")

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "new-access-token",
        "refresh_token": "new-refresh-token",
    }
    consume_refresh_token.assert_awaited_once()
    assert consume_refresh_token.await_args.args == ("old-refresh-jti",)
    assert consume_refresh_token.await_args.kwargs["expires_in"] > 0
    assert create_token.call_count == 2
    access_args, refresh_args = create_token.call_args_list
    assert access_args.kwargs == {
        "user_id": str(USER_ID),
        "role": user.role,
        "session_id": "session-id",
        "token_version": 0,
        "session_expires_at": datetime.fromtimestamp(
            token_details["session_exp"],
            tz=timezone.utc,
        ),
    }
    assert refresh_args.kwargs == {
        **access_args.kwargs,
        "refresh": True,
    }


def test_refresh_token_replay_is_rejected(
    test_client, test_app, monkeypatch
):
    token_details = {
        "sub": str(USER_ID),
        "jti": "already-used-refresh-jti",
        "sid": "session-id",
        "ver": 0,
        "session_exp": int(
            (datetime.now(timezone.utc) + timedelta(days=1)).timestamp()
        ),
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
    }
    test_app.dependency_overrides[auth_routers.refresh_token_bearer] = (
        lambda: token_details
    )
    user = make_user(is_verified=True)
    monkeypatch.setattr(
        auth_routers.user_service,
        "get_user_by_uid",
        AsyncMock(return_value=user),
    )
    monkeypatch.setattr(
        auth_routers,
        "consume_jti_once",
        AsyncMock(return_value=False),
    )
    create_token = Mock()
    monkeypatch.setattr(auth_routers, "create_token", create_token)

    response = test_client.get("/api/v1/users/refresh_token")

    assert_problem_response(response, 401, "INVALID_TOKEN")
    create_token.assert_not_called()


def test_logout_blocks_access_token(
    test_client, test_app, monkeypatch
):
    test_app.dependency_overrides[auth_routers.access_token_bearer] = lambda: {
        "sid": "session-id"
    }
    revoke_session = AsyncMock()
    monkeypatch.setattr(auth_routers, "revoke_session", revoke_session)

    response = test_client.post("/api/v1/users/logout")

    assert response.status_code == 200
    assert response.json() == {"message": "Logged out successfully"}
    revoke_session.assert_awaited_once_with("session-id")


def test_me_returns_details_for_verified_user(
    test_client, test_app, fake_session, fake_user_service
):
    user = make_user(is_verified=True)
    test_app.dependency_overrides[current_user_dependency] = lambda: user
    fake_user_service.get_user_with_details.return_value = user

    response = test_client.get("/api/v1/users/me")

    assert response.status_code == 200
    body = response.json()
    assert body["uid"] == str(user.uid)
    assert body["email"] == user.email
    assert body["books"] == []
    assert body["reviews"] == []
    fake_user_service.get_user_with_details.assert_awaited_once_with(
        user.uid, fake_session
    )


def test_me_rejects_unverified_user(
    test_client, test_app, fake_user_service
):
    user = make_user(is_verified=False)
    test_app.dependency_overrides[current_user_dependency] = lambda: user

    response = test_client.get("/api/v1/users/me")

    assert_problem_response(response, 403, "ACCOUNT_NOT_VERIFIED")
    fake_user_service.get_user_with_details.assert_not_awaited()


@pytest.mark.parametrize(
    "user_exists",
    [True, False],
    ids=["existing-account", "unknown-account"],
)
def test_password_reset_request_does_not_reveal_account_existence(
    test_client, fake_user_service, monkeypatch, user_exists
):
    user = make_user() if user_exists else None
    fake_user_service.get_user_by_email.return_value = user
    create_token = Mock(return_value="reset-token")
    queue_email = Mock()
    monkeypatch.setattr(auth_routers, "create_url_safe_token", create_token)
    monkeypatch.setattr(auth_routers.send_mail, "delay", queue_email)

    response = test_client.post(
        "/api/v1/users/password-reset-request",
        json={"email": "test@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": (
            "If an account exists for that email, password reset instructions "
            "will be sent."
        )
    }
    consume_rate_limits = auth_routers.consume_rate_limit_buckets
    consume_rate_limits.assert_awaited_once()
    reset_buckets, reset_window = consume_rate_limits.await_args.args
    assert [limit for _, limit in reset_buckets] == [3, 10]
    assert all("test@example.com" not in key for key, _ in reset_buckets)
    assert reset_window == 60 * 60
    if user_exists:
        create_token.assert_called_once_with(
            {"email": user.email, "purpose": "password_reset"}
        )
        recipients, subject, html = queue_email.call_args.args
        assert recipients == [user.email]
        assert subject == "Password reset"
        assert 'href="http://testserver/api/v1/users/password-reset-confirm/' in html
        assert "Hello Test," in html
        assert "your password will not change." in html
    else:
        create_token.assert_not_called()
        queue_email.assert_not_called()


@pytest.mark.parametrize(
    "token_data",
    [
        None,
        {"email": "test@example.com", "purpose": "email_verification"},
        {"purpose": "password_reset"},
        {"email": "missing@example.com", "purpose": "password_reset"},
    ],
    ids=["invalid-signature", "wrong-purpose", "missing-email", "unknown-user"],
)
def test_password_reset_confirmation_rejects_invalid_token_or_user(
    test_client, fake_user_service, monkeypatch, token_data
):
    if token_data and token_data.get("email") == "missing@example.com":
        fake_user_service.get_user_by_email.return_value = None
    monkeypatch.setattr(
        auth_routers, "decode_url_safe_token", Mock(return_value=token_data)
    )

    response = test_client.post(
        "/api/v1/users/password-reset-confirm/signed-token",
        json={
            "new_password": "new-password",
            "confirm_new_password": "new-password",
        },
    )

    assert_problem_response(response, 401, "INVALID_TOKEN")
    if (
        token_data
        and isinstance(token_data.get("email"), str)
        and token_data.get("purpose") == "password_reset"
    ):
        fake_user_service.get_user_by_email.assert_awaited_once()
    else:
        fake_user_service.get_user_by_email.assert_not_awaited()


def test_password_reset_confirmation_updates_password_and_commits(
    test_client, fake_session, fake_user_service, monkeypatch
):
    user = make_user()
    fake_user_service.get_user_by_email.return_value = user
    monkeypatch.setattr(
        auth_routers,
        "decode_url_safe_token",
        Mock(
            return_value={
                "email": user.email,
                "purpose": "password_reset",
            }
        ),
    )
    hash_password = Mock(return_value="new-hash")
    monkeypatch.setattr(auth_routers, "hash_password", hash_password)

    response = test_client.post(
        "/api/v1/users/password-reset-confirm/signed-token",
        json={
            "new_password": "new-password",
            "confirm_new_password": "new-password",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Password reset successfully."}
    hash_password.assert_called_once_with("new-password")
    assert user.password_hash == "new-hash"
    assert user.token_version == 1
    fake_session.commit.assert_awaited_once()


def test_password_reset_confirmation_rejects_mismatched_passwords(
    test_client, monkeypatch
):
    decode_token = Mock()
    monkeypatch.setattr(auth_routers, "decode_url_safe_token", decode_token)

    response = test_client.post(
        "/api/v1/users/password-reset-confirm/signed-token",
        json={
            "new_password": "new-password",
            "confirm_new_password": "different-password",
        },
    )

    assert response.status_code == 422
    decode_token.assert_not_called()
