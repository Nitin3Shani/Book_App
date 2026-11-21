"""add nullable book owner UUID

Revision ID: 4d2e8f1a7c3b
Revises: c9e1b4a7d2f6
Create Date: 2026-11-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d2e8f1a7c3b"
down_revision: Union[str, Sequence[str], None] = "c9e1b4a7d2f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "books",
        sa.Column("user_uid", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_books_user_uid_users",
        "books",
        "users",
        ["user_uid"],
        ["uid"],
        ondelete="SET NULL",
    )
    op.create_index(op.f("ix_books_user_uid"), "books", ["user_uid"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_books_user_uid"), table_name="books")
    op.drop_constraint("fk_books_user_uid_users", "books", type_="foreignkey")
    op.drop_column("books", "user_uid")
