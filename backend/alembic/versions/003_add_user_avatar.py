"""Add avatar_url column to users for Telegram profile photos.

Revision ID: 003_add_user_avatar
Revises: 002_add_user_city
Create Date: 2026-12-24
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003_add_user_avatar"
down_revision: Union[str, None] = "002_add_user_city"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_url", sa.String(512), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "avatar_url")
