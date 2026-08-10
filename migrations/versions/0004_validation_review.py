"""Add aliases and human review queue.

Revision ID: 0004_validation_review
Revises: 0003_crawl_runs
Create Date: 2026-08-09
"""

from alembic import op
from civicdata import models  # noqa: F401
from civicdata.db import Base

revision = "0004_validation_review"
down_revision = "0003_crawl_runs"
branch_labels = None
depends_on = None

TABLES = {"person_aliases", "review_items"}


def upgrade() -> None:
    for table in Base.metadata.sorted_tables:
        if table.name in TABLES:
            table.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in TABLES:
            table.drop(bind=op.get_bind(), checkfirst=True)
