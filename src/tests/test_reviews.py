from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import pytest

from src.auth.dependencies import get_current_user as current_user_dependency


BOOK_ID = UUID("00000000-0000-0000-0000-000000000002")
OWNER_ID = UUID("00000000-0000-0000-0000-000000000001")
OTHER_USER_ID = UUID("00000000-0000-0000-0000-000000000003")
REVIEW_ID = UUID("00000000-0000-0000-0000-000000000004")
CREATED_AT = datetime(2025, 1, 1, tzinfo=timezone.utc)


def make_review(**overrides):
    values = {
        "uid": REVIEW_ID,
        "book_id": BOOK_ID,
        "user_id": OWNER_ID,
        "review_text": "A useful read.",
        "rating": 5,
        "created_at": CREATED_AT,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def review_json(review):
    return {
        "uid": str(review.uid),
        "book_id": str(review.book_id),
        "user_id": str(review.user_id),
        "review_text": review.review_text,
        "rating": review.rating,
        "created_at": CREATED_AT.isoformat().replace("+00:00", "Z"),
    }


def assert_not_found(response):
    assert response.status_code == 404
    assert response.json()["detail"] == "Review not found"


def test_list_reviews_returns_serialized_reviews(
    review_client, fake_session, fake_review_service
):
    reviews = [make_review()]
    fake_review_service.get_all_reviews.return_value = reviews

    response = review_client.get("/api/v1/reviews/")

    assert response.status_code == 200
    assert response.json() == [review_json(review) for review in reviews]
    fake_review_service.get_all_reviews.assert_awaited_once_with(fake_session)


def test_list_book_reviews_filters_by_book(
    review_client, fake_session, fake_review_service
):
    reviews = [make_review()]
    fake_review_service.get_book_reviews.return_value = reviews

    response = review_client.get(f"/api/v1/reviews/books/{BOOK_ID}")

    assert response.status_code == 200
    assert response.json() == [review_json(review) for review in reviews]
    fake_review_service.get_book_reviews.assert_awaited_once_with(
        BOOK_ID, fake_session
    )


def test_create_review_uses_authenticated_user_and_book(
    review_client, fake_session, fake_review_service, verified_user
):
    review = make_review(user_id=verified_user.uid)
    fake_review_service.add_review_to_book.return_value = review

    response = review_client.post(
        f"/api/v1/reviews/books/{BOOK_ID}",
        json={"review_text": "A useful read.", "rating": 5},
    )

    assert response.status_code == 201
    assert response.json() == review_json(review)
    fake_review_service.add_review_to_book.assert_awaited_once()
    email, book_uid, review_data, used_session = (
        fake_review_service.add_review_to_book.await_args.args
    )
    assert email == verified_user.email
    assert book_uid == BOOK_ID
    assert review_data.model_dump() == {
        "review_text": "A useful read.",
        "rating": 5,
    }
    assert used_session is fake_session


@pytest.mark.parametrize(
    "payload",
    [
        {"review_text": "", "rating": 5},
        {"review_text": "Too low", "rating": 0},
        {"review_text": "Too high", "rating": 6},
    ],
    ids=["empty-text", "rating-below-range", "rating-above-range"],
)
def test_create_review_rejects_invalid_payload(
    review_client, fake_review_service, payload
):
    response = review_client.post(
        f"/api/v1/reviews/books/{BOOK_ID}",
        json=payload,
    )

    assert response.status_code == 422
    fake_review_service.add_review_to_book.assert_not_awaited()


def test_get_review_returns_review(review_client, fake_review_service):
    review = make_review()
    fake_review_service.get_review.return_value = review

    response = review_client.get(f"/api/v1/reviews/{REVIEW_ID}")

    assert response.status_code == 200
    assert response.json() == review_json(review)
    fake_review_service.get_review.assert_awaited_once()


@pytest.mark.parametrize(
    ("method", "payload"),
    [
        ("get", None),
        ("patch", {"rating": 4}),
        ("delete", None),
    ],
    ids=["get", "patch", "delete"],
)
def test_missing_review_returns_not_found(
    review_client, fake_review_service, method, payload
):
    fake_review_service.get_review.return_value = None

    response = getattr(review_client, method)(
        f"/api/v1/reviews/{REVIEW_ID}",
        **({"json": payload} if payload else {}),
    )

    assert_not_found(response)
    fake_review_service.update_review.assert_not_awaited()
    fake_review_service.delete_review.assert_not_awaited()


def test_owner_can_update_review(
    review_client, fake_session, fake_review_service, verified_user
):
    review = make_review(user_id=verified_user.uid)
    updated_review = make_review(user_id=verified_user.uid, rating=4)
    fake_review_service.get_review.return_value = review
    fake_review_service.update_review.return_value = updated_review

    response = review_client.patch(
        f"/api/v1/reviews/{REVIEW_ID}",
        json={"rating": 4},
    )

    assert response.status_code == 200
    assert response.json() == review_json(updated_review)
    fake_review_service.get_review.assert_awaited_once_with(REVIEW_ID, fake_session)
    fake_review_service.update_review.assert_awaited_once()
    updated_id, update_data, used_session = (
        fake_review_service.update_review.await_args.args
    )
    assert updated_id == REVIEW_ID
    assert update_data.model_dump(exclude_unset=True) == {"rating": 4}
    assert used_session is fake_session


def test_non_owner_cannot_update_or_delete_review(
    test_client, test_app, fake_review_service
):
    test_app.dependency_overrides[current_user_dependency] = lambda: SimpleNamespace(
        uid=OTHER_USER_ID,
        email="other@example.com",
        role="user",
        is_verified=True,
    )
    fake_review_service.get_review.return_value = make_review()

    update_response = test_client.patch(
        f"/api/v1/reviews/{REVIEW_ID}",
        json={"rating": 4},
    )
    delete_response = test_client.delete(f"/api/v1/reviews/{REVIEW_ID}")

    assert update_response.status_code == 403
    assert update_response.json()["detail"] == "You can only update your own reviews"
    assert delete_response.status_code == 403
    assert delete_response.json()["detail"] == "You can only delete your own reviews"
    fake_review_service.update_review.assert_not_awaited()
    fake_review_service.delete_review.assert_not_awaited()


def test_admin_can_update_and_delete_any_review(
    test_client, test_app, fake_review_service
):
    test_app.dependency_overrides[current_user_dependency] = lambda: SimpleNamespace(
        uid=OTHER_USER_ID,
        email="admin@example.com",
        role="admin",
        is_verified=True,
    )
    review = make_review()
    fake_review_service.get_review.return_value = review
    fake_review_service.update_review.return_value = review

    update_response = test_client.patch(
        f"/api/v1/reviews/{REVIEW_ID}",
        json={"rating": 4},
    )
    delete_response = test_client.delete(f"/api/v1/reviews/{REVIEW_ID}")

    assert update_response.status_code == 200
    assert delete_response.status_code == 204
    fake_review_service.update_review.assert_awaited_once()
    fake_review_service.delete_review.assert_awaited_once()


@pytest.mark.parametrize(
    "payload",
    [{"review_text": ""}, {"rating": 0}, {"rating": 6}],
    ids=["empty-text", "rating-below-range", "rating-above-range"],
)
def test_update_review_rejects_invalid_payload(
    review_client, fake_review_service, payload
):
    response = review_client.patch(
        f"/api/v1/reviews/{REVIEW_ID}",
        json=payload,
    )

    assert response.status_code == 422
    fake_review_service.get_review.assert_not_awaited()
