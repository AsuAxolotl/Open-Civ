"""Add immutable document archive metadata and fact provenance.

Revision ID: 0002_document_provenance
Revises: 0001_core_domain
Create Date: 2026-08-09
"""

from alembic import op
from civicdata import models  # noqa: F401
from civicdata.db import Base

revision = "0002_document_provenance"
down_revision = "0001_core_domain"
branch_labels = None
depends_on = None

PHASE_TWO_TABLES = {"document_versions", "source_locations", "evidence"}


def upgrade() -> None:
    for table in Base.metadata.sorted_tables:
        if table.name in PHASE_TWO_TABLES:
            table.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in PHASE_TWO_TABLES:
            table.drop(bind=op.get_bind(), checkfirst=True)
