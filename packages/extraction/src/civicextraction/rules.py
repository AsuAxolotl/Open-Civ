"""Rule-first parsers for known civic document structures."""

import re

from pydantic import BaseModel, Field

from civicextraction.normalization import normalize_person_name, normalize_vote


class ParsedVote(BaseModel):
    person_name: str
    value: str
    line_number: int = Field(ge=1)


class ParsedDocument(BaseModel):
    votes: list[ParsedVote] = []
    agenda_items: list[str] = []
    ordinance_ids: list[str] = []


class RuleBasedExtractor:
    """Extract predictable civic structures without any model inference."""

    def extract(self, text: str) -> ParsedDocument:
        table_normalized = re.sub(r"</tr\s*>", "\n", text, flags=re.IGNORECASE)
        table_normalized = re.sub(r"</t[dh]\s*>", "|", table_normalized, flags=re.IGNORECASE)
        lines = [self._strip_html(line).strip().strip("|") for line in table_normalized.splitlines()]
        return ParsedDocument(
            votes=self._votes(lines),
            agenda_items=self._agenda_items(lines),
            ordinance_ids=sorted(set(re.findall(r"\b(?:ORD|Ordinance)\s*[-#]?\s*(\d{4}-\d+)\b", text))),
        )

    @staticmethod
    def _strip_html(value: str) -> str:
        return re.sub(r"<[^>]+>", "", value).replace("&nbsp;", " ")

    def _votes(self, lines: list[str]) -> list[ParsedVote]:
        votes: list[ParsedVote] = []
        for number, line in enumerate(lines, start=1):
            columns = [column.strip() for column in re.split(r"\s*\|\s*", line)]
            if len(columns) != 2 or columns[0].lower() in {"council member", "member"}:
                continue
            value = normalize_vote(columns[1])
            name = normalize_person_name(columns[0])
            if value and name:
                votes.append(ParsedVote(person_name=name, value=value, line_number=number))
        return votes

    @staticmethod
    def _agenda_items(lines: list[str]) -> list[str]:
        return [match.group(1).strip() for line in lines if (match := re.match(r"\s*\d+[.)]\s+(.+)", line))]
