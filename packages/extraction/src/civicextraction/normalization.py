"""Conservative deterministic normalization; ambiguous identities stay separate."""

import re

VOTE_VALUES = {"yes": "yes", "y": "yes", "no": "no", "n": "no", "abstain": "abstain"}


def normalize_person_name(value: str) -> str:
    value = re.sub(r"^(council(member|woman|man)|mayor|commissioner)\s+", "", value.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", value)


def normalize_vote(value: str) -> str | None:
    return VOTE_VALUES.get(value.strip().lower())
