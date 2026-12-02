"""The shapes that cross the repository/view boundary.

Dataclasses rather than dicts: Jinja renders an unknown dict key as an empty
string, so a typo in a template silently blanks the field instead of failing.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PeriodForm:
    """The period fields (``ovx:periodOfExistence`` -> ``dcterms:PeriodOfTime``).

    Dates are ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``; see
    :func:`organisationsRegister.forms.parse_period_date`.
    """

    start: str = ""  # dcat:startDate
    end: str = ""  # dcat:endDate
    description: str = ""  # dcterms:description, Danish

    def is_empty(self) -> bool:
        return not (self.start or self.end or self.description)


@dataclass
class AgentForm:
    """The values of the agent form, for creating and for editing.

    Built from ``request.form`` by :func:`organisationsRegister.forms.parse_form`,
    so the upload code never sees a Flask request object, or from the store by
    :func:`organisationsRegister.mapping.form_from_graph` when an agent is
    edited. All values are stripped strings; ``""`` means the field is empty.
    Fields of a section the agent's type does not have stay empty.
    """

    # rdfs:label, required, no language tag
    label: str = ""
    # NAMES: skos:prefLabel in Danish and English
    pref_label_da: str = ""
    pref_label_en: str = ""
    # NAMES: skos:altLabel, any number, in form order, without empty rows
    alt_labels: list[AltLabelForm] = field(default_factory=list)
    # PERSON_NAMES: foaf:givenName, foaf:familyName, foaf:name (plain strings)
    given_name: str = ""
    family_name: str = ""
    name: str = ""
    # DESCRIPTION: dcterms:description
    description_da: str = ""
    description_en: str = ""
    # PERIOD
    period: PeriodForm = field(default_factory=PeriodForm)
    # PARENT: IRIs of existing agents, in form order, without empty rows and
    # repeats. Both are stored as org:subOrganizationOf only (child ->
    # parent), never as org:hasSubOrganization.
    sub_organization_of: list[str] = field(default_factory=list)  # this agent is under these
    has_sub_organization: list[str] = field(default_factory=list)  # these are under this agent (create only)
    # PART_OF: the organisations or units this unit is under ("Hører under"),
    # each stored as an ovx:Relation of type orl:subOrganizationOf
    part_of: list[PartOfForm] = field(default_factory=list)
    # RELATIONS: the filled-in relation rows, in form order (empty rows are
    # dropped when the form is read)
    relations: list[RelationForm] = field(default_factory=list)
    # MEMBERS: IRIs of the agents chosen as members (org:hasMember), in form
    # order, without empty rows and repeats
    members: list[str] = field(default_factory=list)
    # PARENT, edit only, read-only: the agents stored as
    # "X org:subOrganizationOf this". Those triples belong to the other agent,
    # so the form shows them but never changes them.
    sub_organizations: list[str] = field(default_factory=list)

    @property
    def relation_iris(self) -> set[str]:
        """The IRIs of the stored relations this form holds ("Hører under" included)."""
        rows = [*self.relations, *self.part_of]
        return {row.iri for row in rows if row.iri}

    @property
    def title(self) -> str:
        """The name to show for the agent: Danish prefLabel, else a name, else the label."""
        return self.pref_label_da or self.pref_label_en or self.name or self.label

    # The rows the form shows for each repeatable section: the values, or one
    # empty row to fill in. "+ Tilføj" adds more rows in the browser.

    @property
    def alt_label_rows(self) -> list[AltLabelForm]:
        return self.alt_labels or [AltLabelForm()]

    @property
    def sub_organization_of_rows(self) -> list[str]:
        return self.sub_organization_of or [""]

    @property
    def has_sub_organization_rows(self) -> list[str]:
        return self.has_sub_organization or [""]

    @property
    def part_of_rows(self) -> list[PartOfForm]:
        return self.part_of or [PartOfForm()]

    @property
    def relation_rows(self) -> list[RelationForm]:
        return self.relations or [RelationForm()]

    @property
    def member_rows(self) -> list[str]:
        return self.members or [""]


@dataclass
class AltLabelForm:
    """One alternative term (``skos:altLabel``)."""

    text: str = ""
    lang: str = ""  # language tag; "" means none


@dataclass
class PartOfForm:
    """One "Hører under" row: ``unit ovx:hasRelation [ a ovx:Relation ;
    orl:organizationalRelationType orl:subOrganizationOf ; ovx:relationTo target ]``."""

    # the stored relation's IRI when editing; "" for a new one
    iri: str = ""
    target: str = ""  # IRI of the organisation or unit


@dataclass
class RelationForm:
    """One relation row: ``agent ovx:hasRelation [ a ovx:Relation ; ... ]``."""

    # the stored relation's IRI when editing; "" for a new relation, which
    # gets a new IRI when it is saved
    iri: str = ""
    type: str = ""  # IRI of an orl:OrganizationalRelationType
    target: str = ""  # IRI of the agent the relation points to (ovx:relationTo)
    description: str = ""  # dcterms:description, Danish
    period: PeriodForm = field(default_factory=PeriodForm)

    def is_empty(self) -> bool:
        return not (self.type or self.target or self.description) and self.period.is_empty()


@dataclass
class AgentOption:
    """An existing agent, as an option in a dropdown."""

    iri: str
    title: str
    type: str  # the rdf:type IRI


@dataclass
class RelationTypeOption:
    """A relation type from the orl code list, as an option in a dropdown."""

    iri: str
    title: str  # Danish skos:prefLabel
    definition: str  # Danish skos:definition, "" if there is none


@dataclass
class FormOptions:
    """Everything the form's dropdowns offer: agents read from the store, and
    the relation types from :mod:`organisationsRegister.relation_types`.

    Validation accepts only these IRIs, so nothing else typed into the request
    can end up in the store. Lists for sections the type does not have stay
    empty.
    """

    parents: list[AgentOption] = field(default_factory=list)  # PARENT
    part_of: list[AgentOption] = field(default_factory=list)  # PART_OF
    relation_types: list[RelationTypeOption] = field(default_factory=list)
    # every agent: the targets for RELATIONS and the choices for MEMBERS
    agents: list[AgentOption] = field(default_factory=list)
    # edit only: the IRIs of the relations the agent already has. A relation
    # IRI sent back by the form must be one of these.
    own_relations: set[str] = field(default_factory=set)
