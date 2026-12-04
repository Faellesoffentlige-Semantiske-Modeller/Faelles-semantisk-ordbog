"""The agent types the register can create, and what each type's form shows.

All knowledge about the types lives in this table. The views, the form
parsing, the templates and the RDF mapping ask an :class:`AgentType` which
sections it has instead of checking the type themselves, so adding a type
is a new entry here (plus any new section it needs).

The sections follow the architect's diagram (Noter/25-11/OrganisationsRegister.png).
``foaf:Agent`` and ``org:Organization`` are abstract in the model and cannot
be created.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdflib import URIRef

from .namespaces import FOAF, ORG, PROV

# The form sections. Each one is a macro in templates/_sections.html.
# rdfs:label is not a section: every type has it.
NAMES = "names"  # skos:prefLabel, skos:altLabel
PERSON_NAMES = "person_names"  # foaf:givenName, foaf:familyName, foaf:name
DESCRIPTION = "description"  # dcterms:description
PERIOD = "period"  # ovx:periodOfExistence -> dcterms:PeriodOfTime
PARENT = "parent"  # org:subOrganizationOf, in both dropdowns
PART_OF = "part_of"  # "Hører under": an ovx:Relation of type orl:subOrganizationOf
RELATIONS = "relations"  # ovx:hasRelation -> ovx:Relation, one direction only
MEMBERS = "members"  # org:hasMember, one direction only


@dataclass()
class AgentType:
    key: str  # in the URL: /opret/<key>
    cls: URIRef  # the rdf:type the agent gets
    curie: str  # cls written short, for display: "org:FormalOrganization"
    name: str  # Danish, lower case, for running text: "Opret formel organisation"
    title: str  # Danish, capitalised, for cards and headings
    summary: str  # one sentence for the type picker
    sections: tuple[str, ...]
    # skos:prefLabel in Danish is required (multiplicity 1..* in the diagram)
    pref_label_required: bool = False
    # the types the PARENT dropdowns offer
    parent_types: tuple[URIRef, ...] = ()
    # the types the PART_OF dropdown offers
    part_of_types: tuple[URIRef, ...] = ()

    def has(self, section: str) -> bool:
        return section in self.sections


FORMAL_ORGANIZATION = AgentType(
    key="formel-organisation",
    cls=ORG.FormalOrganization,
    curie="org:FormalOrganization",
    name="formel organisation",
    title="Formel organisation",
    summary="En organisation, der er anerkendt som juridisk enhed, fx en styrelse.",
    sections=(NAMES, DESCRIPTION, PERIOD, PARENT, RELATIONS, MEMBERS),
    pref_label_required=True,
    # the diagram draws org:subOrganizationOf as a loop on org:FormalOrganization
    parent_types=(ORG.FormalOrganization,),
)

ORGANIZATIONAL_UNIT = AgentType(
    key="organisatorisk-enhed",
    cls=ORG.OrganizationalUnit,
    curie="org:OrganizationalUnit",
    name="organisatorisk enhed",
    title="Organisatorisk enhed",
    summary="En del af en organisation, fx et kontor eller en afdeling, uden at være en selvstændig juridisk enhed.",
    sections=(NAMES, DESCRIPTION, PERIOD, PART_OF, RELATIONS, MEMBERS),
    pref_label_required=True,
    part_of_types=(ORG.FormalOrganization, ORG.OrganizationalUnit),
)

ORGANIZATIONAL_COLLABORATION = AgentType(
    key="organisatorisk-samarbejde",
    cls=ORG.OrganizationalCollaboration,
    curie="org:OrganizationalCollaboration",
    name="organisatorisk samarbejde",
    title="Organisatorisk samarbejde",
    summary="Et samarbejde mellem flere organisationer, fx et partnerskab eller et konsortium.",
    sections=(NAMES, DESCRIPTION, PERIOD, RELATIONS, MEMBERS),
    # the diagram shows no multiplicity here (question for the architect)
    pref_label_required=False,
)

GROUP = AgentType(
    key="gruppe",
    cls=FOAF.Group,
    curie="foaf:Group",
    name="gruppe",
    title="Gruppe",
    summary="En samling af agenter, fx en arbejdsgruppe eller et udvalg.",
    sections=(DESCRIPTION, PERIOD, MEMBERS),
)

PERSON = AgentType(
    key="person",
    cls=FOAF.Person,
    curie="foaf:Person",
    name="person",
    title="Person",
    summary="En person.",
    sections=(PERSON_NAMES, DESCRIPTION, PERIOD),
)

SOFTWARE_AGENT = AgentType(
    key="softwareagent",
    cls=PROV.SoftwareAgent,
    curie="prov:SoftwareAgent",
    name="software agent",
    title="Software agent",
    summary="Software, der handler som agent, fx et system eller en tjeneste.",
    sections=(DESCRIPTION, PERIOD),
)

# In the order the type picker shows them.
AGENT_TYPES: dict[str, AgentType] = {
    agent_type.key: agent_type
    for agent_type in (
        FORMAL_ORGANIZATION,
        ORGANIZATIONAL_UNIT,
        ORGANIZATIONAL_COLLABORATION,
        GROUP,
        PERSON,
        SOFTWARE_AGENT,
    )
}

# Every class the register creates. Relations and members may point to any of
# them. Fuseki does no inference, so lists of agents ask for these classes.
AGENT_CLASSES: tuple[URIRef, ...] = tuple(
    agent_type.cls for agent_type in AGENT_TYPES.values()
)


def agent_type_for_key(key: str) -> AgentType | None:
    """The type for a URL key, or None if there is no such type."""
    return AGENT_TYPES.get(key)


def agent_type_for_class(cls: str) -> AgentType | None:
    """The type for an rdf:type IRI, or None if the register does not create it."""
    for agent_type in AGENT_TYPES.values():
        if str(agent_type.cls) == str(cls):
            return agent_type
    return None
