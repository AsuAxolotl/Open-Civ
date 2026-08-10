from civicdata import models  # noqa: F401
from civicdata.db import Base


def test_canonical_civic_tables_exist():
    expected = {"people", "organizations", "offices", "committees", "boards", "meetings", "meeting_occurrences", "agendas", "agenda_items", "motions", "votes", "legislation", "ordinances", "resolutions", "appointments", "elections"}
    assert expected <= set(Base.metadata.tables)

def test_vote_relationships_exist():
    votes = Base.metadata.tables["votes"]
    assert {"motion_id", "person_id", "value"} <= set(votes.c.keys())
