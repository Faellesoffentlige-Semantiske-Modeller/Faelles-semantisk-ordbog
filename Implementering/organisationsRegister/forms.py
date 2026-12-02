"""Reading and checking the agent form (used for both creating and editing).

Every input's ``name`` and ``id`` are the same string, and errors are keyed by
it, so the template can attach a message to its input and the error summary can
link to it. The names are the constants below.

Repeatable sections (alternative terms, parents, "Hører under", relations,
members) have numbered rows: ``member-0``, ``member-1``, ...; a row with more
than one input adds a part: ``relation-0-type``. See :func:`row_field`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Mapping

from rdflib import URIRef
from rdflib.namespace import XSD

from .agent_types import (
    DESCRIPTION,
    MEMBERS,
    NAMES,
    PARENT,
    PART_OF,
    PERIOD,
    PERSON_NAMES,
    RELATIONS,
    AgentType,
)
from .models import AgentForm, AltLabelForm, FormOptions, PartOfForm, PeriodForm, RelationForm

# input names (= ids = error keys)
LABEL = "label"
PREF_LABEL_DA = "pref_label_da"
PREF_LABEL_EN = "pref_label_en"
GIVEN_NAME = "given_name"
FAMILY_NAME = "family_name"
NAME = "name"
DESCRIPTION_DA = "description_da"
DESCRIPTION_EN = "description_en"
PERIOD_START = "period_start"
PERIOD_END = "period_end"
PERIOD_DESCRIPTION = "period_description"

# the repeatable sections: the start of each row's input names
ALT_LABEL = "alt_label"  # alt_label-0, alt_label-0-lang
SUB_ORGANIZATION_OF = "sub_organization_of"  # sub_organization_of-0
HAS_SUB_ORGANIZATION = "has_sub_organization"  # has_sub_organization-0
PART_OF_FIELD = "part_of"  # part_of-0, part_of-0-iri
RELATION = "relation"  # relation-0-type, relation-0-target, ...
MEMBER = "member"  # member-0

# the parts of a row with more than one input
ALT_LABEL_LANG = "lang"
RELATION_TYPE = "type"
RELATION_TARGET = "target"
RELATION_DESCRIPTION = "description"
# hidden, edit only: the IRI of a stored relation ("Hører under" or a
# relation row), so it keeps its IRI when saved again
ROW_IRI = "iri"

# The row number in the blank row that "+ Tilføj" copies in the browser; the
# script (static/repeat.js) replaces it with the next free number.
NEW_ROW = "__i__"
# Where the blank rows' values come from: each *_rows property of an empty
# form is one empty row. Only read, never changed.
BLANK_FORM = AgentForm()


def row_field(name: str, index: int | str, part: str = "") -> str:
    """The input name of row ``index`` in a repeatable section:
    ``row_field("member", 0)`` is member-0, ``row_field("relation", 0, "type")``
    is relation-0-type."""
    return f"{name}-{index}-{part}" if part else f"{name}-{index}"


def _row_indexes(name: str, values: Mapping[str, str]) -> list[int]:
    """The row numbers posted for a repeatable section, in order.

    Rows can have gaps (a row removed in the browser), so the numbers are
    read from the posted names rather than counted.
    """
    pattern = re.compile(re.escape(name) + r"-(\d+)(?:-[a-z_]+)?")
    return sorted(
        {int(match.group(1)) for key in values if (match := pattern.fullmatch(key))}
    )


def relation_field(index: int | str, part: str) -> str:
    """The input name of one field in relation row ``index``."""
    return row_field(RELATION, index, part)


@dataclass(frozen=True)
class PeriodFields:
    """The input names of one period's fields, so every period on the page
    (the agent's and each relation's) is read and checked by the same code."""

    start: str
    end: str
    description: str

    @property
    def hint(self) -> str:
        """The id of the period's hint text."""
        return self.start + "-hint"


AGENT_PERIOD = PeriodFields(PERIOD_START, PERIOD_END, PERIOD_DESCRIPTION)


def relation_period_fields(index: int | str) -> PeriodFields:
    """The period inputs of relation row ``index``."""
    return PeriodFields(
        *(relation_field(index, name) for name in (PERIOD_START, PERIOD_END, PERIOD_DESCRIPTION))
    )


# The languages the alternative term's dropdown offers; "" first: an
# alternative term has no language unless one is chosen. A stored term with
# another language tag keeps it (the dropdown then offers that one too).
ALT_LABEL_LANGUAGES = {"": "Ingen sprog", "da": "Dansk (da)", "en": "English (en)"}
_LANGUAGE_TAG = re.compile(r"[a-zA-Z]{1,8}(?:-[a-zA-Z0-9]{1,8})*")


def language_tag(text: str) -> str:
    """``text`` if it is a language tag such as da or en-GB, else ""."""
    return text if _LANGUAGE_TAG.fullmatch(text) else ""


MISSING_LABEL = "Angiv en betegnelse."
MISSING_PREF_LABEL_DA = "Angiv en foretrukken term på dansk."
NOT_A_PERIOD_DATE = "Angiv datoen som ÅÅÅÅ, ÅÅÅÅ-MM eller ÅÅÅÅ-MM-DD."
END_BEFORE_START = "Slutdatoen må ikke ligge før startdatoen."
UNKNOWN_AGENT = "Vælg en organisation fra listen."
SAME_AGENT = (
    "Den samme organisation kan ikke både være over og under denne organisation."
)
MISSING_RELATION_TYPE = "Vælg hvilken type relation det er."
UNKNOWN_RELATION_TYPE = "Vælg en relationstype fra listen."
MISSING_RELATION_TARGET = "Vælg hvilken agent relationen går til."
UNKNOWN_RELATION_TARGET = "Vælg en agent fra listen."
UNKNOWN_PART_OF = "Vælg en organisation eller enhed fra listen."
UNKNOWN_MEMBER = "Vælg en agent fra listen."
FOREIGN_RELATION = "Relationen hører ikke til denne agent. Genindlæs siden og prøv igen."


def parse_form(agent_type: AgentType, values: Mapping[str, str]) -> AgentForm:
    """The submitted values as an :class:`AgentForm`, stripped.

    Only the sections ``agent_type`` has are read, so a field posted for a
    section the type does not have never reaches the store.
    """

    def text(name: str) -> str:
        return (values.get(name) or "").strip()

    form = AgentForm(label=text(LABEL))
    if agent_type.has(NAMES):
        form.pref_label_da = text(PREF_LABEL_DA)
        form.pref_label_en = text(PREF_LABEL_EN)
        form.alt_labels = _parse_alt_labels(text, values)
    if agent_type.has(PERSON_NAMES):
        form.given_name = text(GIVEN_NAME)
        form.family_name = text(FAMILY_NAME)
        form.name = text(NAME)
    if agent_type.has(DESCRIPTION):
        form.description_da = text(DESCRIPTION_DA)
        form.description_en = text(DESCRIPTION_EN)
    if agent_type.has(PERIOD):
        form.period = _parse_period(text, AGENT_PERIOD)
    if agent_type.has(PARENT):
        form.sub_organization_of = _parse_iri_rows(text, values, SUB_ORGANIZATION_OF)
        form.has_sub_organization = _parse_iri_rows(text, values, HAS_SUB_ORGANIZATION)
    if agent_type.has(PART_OF):
        form.part_of = _parse_part_of(text, values)
    if agent_type.has(RELATIONS):
        form.relations = _parse_relations(text, values)
    if agent_type.has(MEMBERS):
        form.members = _parse_iri_rows(text, values, MEMBER)
    return form


# In every repeatable section, rows left empty are dropped and repeats are
# removed, so the remaining rows are renumbered from 0. Errors use the new
# numbers, and the form is shown again with the same numbering, so each
# message stays next to its row.


def _parse_iri_rows(text, values: Mapping[str, str], name: str) -> list[str]:
    """The IRIs chosen in a section of one dropdown per row (members, parents)."""
    iris: list[str] = []
    for index in _row_indexes(name, values):
        iri = text(row_field(name, index))
        if iri and iri not in iris:
            iris.append(iri)
    return iris


def _parse_alt_labels(text, values: Mapping[str, str]) -> list[AltLabelForm]:
    alt_labels: list[AltLabelForm] = []
    for index in _row_indexes(ALT_LABEL, values):
        alt_label = AltLabelForm(
            text=text(row_field(ALT_LABEL, index)),
            lang=language_tag(text(row_field(ALT_LABEL, index, ALT_LABEL_LANG))),
        )
        if alt_label.text and alt_label not in alt_labels:
            alt_labels.append(alt_label)
    return alt_labels


def _parse_part_of(text, values: Mapping[str, str]) -> list[PartOfForm]:
    """The "Hører under" rows. A stored row set to "Ingen" is dropped, so its
    relation is removed when the form is saved."""
    rows: list[PartOfForm] = []
    for index in _row_indexes(PART_OF_FIELD, values):
        row = PartOfForm(
            iri=text(row_field(PART_OF_FIELD, index, ROW_IRI)),
            target=text(row_field(PART_OF_FIELD, index)),
        )
        if row.target and row.target not in {seen.target for seen in rows}:
            rows.append(row)
    return rows


def _parse_period(text, fields: PeriodFields) -> PeriodForm:
    return PeriodForm(
        start=text(fields.start),
        end=text(fields.end),
        description=text(fields.description),
    )


def _parse_relations(text, values: Mapping[str, str]) -> list[RelationForm]:
    """The relation rows that were filled in, in row order. Only rows left
    completely empty are dropped; a half-filled row is kept, so validation
    can say what is missing."""
    relations = []
    for index in _row_indexes(RELATION, values):
        relation = RelationForm(
            iri=text(relation_field(index, ROW_IRI)),
            type=text(relation_field(index, RELATION_TYPE)),
            target=text(relation_field(index, RELATION_TARGET)),
            description=text(relation_field(index, RELATION_DESCRIPTION)),
            period=_parse_period(text, relation_period_fields(index)),
        )
        if not relation.is_empty():
            relations.append(relation)
    return relations


def validate(agent_type: AgentType, form: AgentForm, options: FormOptions) -> dict[str, str]:
    """Input name -> message for every problem, in form order.

    Only IRIs offered in the dropdowns (``options``) are accepted, so nothing
    else typed into the request can end up in the store.
    """
    errors: dict[str, str] = {}
    if not form.label:
        errors[LABEL] = MISSING_LABEL
    if agent_type.has(NAMES) and agent_type.pref_label_required and not form.pref_label_da:
        errors[PREF_LABEL_DA] = MISSING_PREF_LABEL_DA

    errors.update(_validate_period(form.period, AGENT_PERIOD))

    if agent_type.has(PARENT):
        known = {option.iri for option in options.parents}
        for index, parent in enumerate(form.sub_organization_of):
            if parent not in known:
                errors[row_field(SUB_ORGANIZATION_OF, index)] = UNKNOWN_AGENT
        for index, child in enumerate(form.has_sub_organization):
            if child not in known:
                errors[row_field(HAS_SUB_ORGANIZATION, index)] = UNKNOWN_AGENT
            elif child in form.sub_organization_of:
                errors[row_field(HAS_SUB_ORGANIZATION, index)] = SAME_AGENT

    # The hidden relation IRIs (edit only) must belong to the agent being
    # edited, and each may be used once, so a form cannot take over or
    # rewrite another agent's relation.
    seen_iris: set[str] = set()

    def foreign(iri: str) -> bool:
        is_foreign = bool(iri) and (iri not in options.own_relations or iri in seen_iris)
        seen_iris.add(iri)
        return is_foreign

    if agent_type.has(PART_OF):
        known_part_of = {option.iri for option in options.part_of}
        for index, row in enumerate(form.part_of):
            name = row_field(PART_OF_FIELD, index)
            if foreign(row.iri):
                errors[name] = FOREIGN_RELATION
            elif row.target not in known_part_of:
                errors[name] = UNKNOWN_PART_OF

    known_agents = {option.iri for option in options.agents}

    if agent_type.has(RELATIONS):
        known_types = {option.iri for option in options.relation_types}
        for index, relation in enumerate(form.relations):
            # a row that is not empty needs both a type and a target
            type_field = relation_field(index, RELATION_TYPE)
            target_field = relation_field(index, RELATION_TARGET)
            if foreign(relation.iri):
                errors[type_field] = FOREIGN_RELATION
            elif not relation.type:
                errors[type_field] = MISSING_RELATION_TYPE
            elif relation.type not in known_types:
                errors[type_field] = UNKNOWN_RELATION_TYPE
            if not relation.target:
                errors[target_field] = MISSING_RELATION_TARGET
            elif relation.target not in known_agents:
                errors[target_field] = UNKNOWN_RELATION_TARGET
            errors.update(_validate_period(relation.period, relation_period_fields(index)))

    if agent_type.has(MEMBERS):
        for index, member in enumerate(form.members):
            if member not in known_agents:
                errors[row_field(MEMBER, index)] = UNKNOWN_MEMBER
    return errors


def _validate_period(period: PeriodForm, fields: PeriodFields) -> dict[str, str]:
    errors: dict[str, str] = {}
    start = parse_period_date(period.start)
    end = parse_period_date(period.end)
    if period.start and start is None:
        errors[fields.start] = NOT_A_PERIOD_DATE
    if period.end and end is None:
        errors[fields.end] = NOT_A_PERIOD_DATE
    elif start and end and end.is_before(start):
        errors[fields.end] = END_BEFORE_START
    return errors


# --- period dates -------------------------------------------------------

_PERIOD_DATE = re.compile(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?")
_DATATYPES = {1: XSD.gYear, 2: XSD.gYearMonth, 3: XSD.date}


@dataclass(frozen=True)
class PeriodDate:
    """A start or end date, as precise as it was typed."""

    text: str  # the lexical form, as typed: "2011", "2011-05" or "2011-05-01"
    parts: tuple[int, ...]  # (year,), (year, month) or (year, month, day)

    @property
    def datatype(self) -> URIRef:
        """``xsd:gYear``, ``xsd:gYearMonth`` or ``xsd:date``, by precision."""
        return _DATATYPES[len(self.parts)]

    def is_before(self, other: PeriodDate) -> bool:
        """Whether this date is before ``other`` at the precision both have.

        "2011" is not before "2011-05": they agree on the year, which is all
        the first one says.
        """
        precision = min(len(self.parts), len(other.parts))
        return self.parts[:precision] < other.parts[:precision]


def parse_period_date(text: str) -> PeriodDate | None:
    """The date for ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``; None otherwise.

    These are three of the four datatypes in the model's
    ``dcterms:PeriodOfTime``; ``xsd:dateTime`` is not offered.
    """
    match = _PERIOD_DATE.fullmatch(text)
    if match is None:
        return None
    year, month, day = match.groups()
    try:
        # date() checks the month and the day (including leap years); year 0
        # is rejected as well, which xsd:gYear 1.0 also disallows.
        date(int(year), int(month or 1), int(day or 1))
    except ValueError:
        return None
    return PeriodDate(
        text=text, parts=tuple(int(part) for part in (year, month, day) if part)
    )
