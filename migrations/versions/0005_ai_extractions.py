"""Add auditable AI candidate extraction records.

Revision ID: 0005_ai_extractions
Revises: 0004_validation_review
Create Date: 2026-08-10
"""

from alembic import op
from civicdata import models  # noqa: F401
from civicdata.db import Base

revision = "0005_ai_extractions"
down_revision = "0004_validation_review"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.tables["ai_extractions"].create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    Base.metadata.tables["ai_extractions"].drop(bind=op.get_bind(), checkfirst=True)
