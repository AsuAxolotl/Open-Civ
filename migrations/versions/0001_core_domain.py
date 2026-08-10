"""Create the Phase 1 civic domain schema.

Revision ID: 0001_core_domain
Revises:
Create Date: 2026-08-09
"""

from alembic import op
from civicdata import models  # noqa: F401
from civicdata.db import Base

revision = "0001_core_domain"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the schema defined by the Phase 1 domain model."""
    phase_one_tables = {
        "civic_entities", "people", "organizations", "offices", "committees", "boards",
        "meetings", "meeting_occurrences", "agendas", "agenda_items", "legislation",
        "ordinances", "resolutions", "appointments", "elections", "motions", "votes",
        "services", "sources", "documents", "civic_entity_sources",
    }
    for table in Base.metadata.sorted_tables:
        if table.name in phase_one_tables:
            table.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    """Remove the Phase 1 schema."""
    phase_one_tables = {
        "civic_entities", "people", "organizations", "offices", "committees", "boards",
        "meetings", "meeting_occurrences", "agendas", "agenda_items", "legislation",
        "ordinances", "resolutions", "appointments", "elections", "motions", "votes",
        "services", "sources", "documents", "civic_entity_sources",
    }
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in phase_one_tables:
            table.drop(bind=op.get_bind(), checkfirst=True)
