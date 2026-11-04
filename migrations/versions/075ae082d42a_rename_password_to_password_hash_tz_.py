"""rename password to password_hash, tz-aware timestamps

Revision ID: 075ae082d42a
Revises: 6d8ae6273994
Create Date: 2026-11-02 21:33:04.082340

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '075ae082d42a'
down_revision: Union[str, Sequence[str], None] = '6d8ae6273994'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('users', 'password', new_column_name='password_hash')

    op.alter_column(
        'users', 'created_at',
        existing_type=sa.DateTime(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        existing_server_default=sa.text('now()'),
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )
    op.alter_column(
        'users', 'updated_at',
        existing_type=sa.DateTime(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        existing_server_default=sa.text('now()'),
        postgresql_using="updated_at AT TIME ZONE 'Asia/Kolkata'",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'users', 'updated_at',
        existing_type=sa.DateTime(timezone=True),
        type_=sa.DateTime(),
        existing_nullable=False,
        existing_server_default=sa.text('now()'),
        postgresql_using="updated_at AT TIME ZONE 'Asia/Kolkata'",
    )
    op.alter_column(
        'users', 'created_at',
        existing_type=sa.DateTime(timezone=True),
        type_=sa.DateTime(),
        existing_nullable=False,
        existing_server_default=sa.text('now()'),
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )
    op.alter_column('users', 'password_hash', new_column_name='password')