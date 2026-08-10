"""Add crawl run and per-request audit logs.

Revision ID: 0003_crawl_runs
Revises: 0002_document_provenance
Create Date: 2026-08-09
"""

from alembic import op
from civicdata import models  # noqa: F401
from civicdata.db import Base

revision = "0003_crawl_runs"
down_revision = "0002_document_provenance"
branch_labels = None
depends_on = None

TABLES = {"crawl_runs", "crawl_logs"}


def upgrade() -> None:
    for table in Base.metadata.sorted_tables:
        if table.name in TABLES:
            table.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in TABLES:
            table.drop(bind=op.get_bind(), checkfirst=True)
