from unittest.mock import AsyncMock

from fastapi_mail import MessageType

from src.celery_tasks import mail, send_mail
from src.mail import render_email


def test_render_email_includes_action_and_escapes_dynamic_content():
    html = render_email(
        preheader="Verify your account",
        heading="Verify your email address",
        greeting_name="<Reader>",
        body_text="Confirm your email address.",
        action_label="Verify email",
        action_url="https://example.com/verify/token",
        footer_note="This link expires soon.",
    )

    assert "<!doctype html>" in html
    assert "Hello &lt;Reader&gt;," in html
    assert 'aria-label="Bookly logo"' in html
    assert 'href="https://example.com/verify/token"' in html
    assert "Verify email" in html


def test_email_task_sends_html_message(monkeypatch):
    send_message = AsyncMock()
    monkeypatch.setattr(mail, "send_message", send_message)

    send_mail.run(["reader@example.com"], "Welcome to Bookly", "<html></html>")

    send_message.assert_awaited_once()
    message = send_message.await_args.args[0]
    assert message.subtype is MessageType.html
    assert message.body == "<html></html>"
