"""make deleting a user cascade to their books

Revision ID: cascade_book_owner
Revises: 462a0022d996
Create Date: 2026-11-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "cascade_book_owner"
down_revision: Union[str, Sequence[str], None] = "462a0022d996"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DELETE FROM books WHERE user_uid IS NULL")

    with op.batch_alter_table("books") as batch_op:
        batch_op.drop_constraint(
            "fk_books_user_uid_users",
            type_="foreignkey",
        )
        batch_op.alter_column(
            "user_uid",
            existing_type=sa.Uuid(),
            nullable=False,
        )
        batch_op.create_foreign_key(
            "fk_books_user_uid_users",
            "users",
            ["user_uid"],
            ["uid"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    with op.batch_alter_table("books") as batch_op:
        batch_op.drop_constraint(
            "fk_books_user_uid_users",
            type_="foreignkey",
        )
        batch_op.alter_column(
            "user_uid",
            existing_type=sa.Uuid(),
            nullable=True,
        )
        batch_op.create_foreign_key(
            "fk_books_user_uid_users",
            "users",
            ["user_uid"],
            ["uid"],
            ondelete="SET NULL",
        )
