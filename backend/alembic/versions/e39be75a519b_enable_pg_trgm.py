"""enable_pg_trgm

Revision ID: e39be75a519b
Revises: d22e3a5ec384
Create Date: 2026-12-30 16:37:15.140009

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e39be75a519b'
down_revision: Union[str, None] = 'd22e3a5ec384'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS pg_trgm;")
