from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from src.config import settings


BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"
template_environment = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(("html", "xml")),
)

mail_config = ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=settings.USE_CREDENTIALS,
        VALIDATE_CERTS=settings.VALIDATE_CERTS,
        TEMPLATE_FOLDER= Path(BASE_DIR,  "templates")
    )

mail = FastMail(
    config = mail_config
)


def render_email(
    *,
    preheader: str,
    heading: str,
    greeting_name: str,
    body_text: str,
    footer_note: str,
    action_label: str | None = None,
    action_url: str | None = None,
) -> str:
    if (action_label is None) != (action_url is None):
        raise ValueError("action_label and action_url must be provided together.")

    template = template_environment.get_template("email.html")
    return template.render(
        preheader=preheader,
        heading=heading,
        greeting_name=greeting_name,
        body_text=body_text,
        footer_note=footer_note,
        action_label=action_label,
        action_url=action_url,
    )


def create_message(
    recipients: list[str],
    subject: str,
    body: str,
    subtype: MessageType = MessageType.plain,
) -> MessageSchema:
    
    message = MessageSchema(
        recipients=recipients,
        subject=subject,
        body=body,
        subtype=subtype,
    )
    return message


