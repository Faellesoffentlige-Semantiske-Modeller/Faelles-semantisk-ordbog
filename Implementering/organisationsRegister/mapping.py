"""Between the agent form and the store, in both directions.

Writing: from a validated :class:`~organisationsRegister.models.AgentForm` to
the SPARQL update that stores it. Which triples are written is in the
templates ``sparql/insert_*.rq`` (and ``delete_agent.rq`` for an edit), so
the model can be read without reading Python. This module only decides:

- which templates and rows to send: one row per value (no relations: no
  relations template; a period with nothing filled in: no period row), and
- how each typed value becomes an RDF term: its language tag or datatype.
  Empty fields become ``None``, which the template sees as UNDEF.

Reading: :func:`form_from_graph` turns the triples ``get_agent.rq`` returns
back into an :class:`AgentForm`, so an agent is edited in the same form it was
created with.

The IRIs come from the repository, which knows the base.
"""

from __future__ import annotations

from typing import Callable

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDFS, SKOS

from .agent_types import PART_OF, AgentType
from .forms import parse_period_date
from .models import AgentForm, AltLabelForm, PartOfForm, PeriodForm, RelationForm
from .namespaces import FOAF, ORG, ORL, OVX
from .store import fill_values


def insert_agent_update(
    iri: URIRef,
    agent_type: AgentType,
    form: AgentForm,
    new_iri: Callable[[], URIRef],
) -> str:
    """The update request that stores an agent with its relations, members
    and periods: a new agent, or an edited one after ``delete_agent.rq``.

    A relation that came from the store keeps its IRI; ``new_iri`` makes one
    for each new relation. The operations are joined with ``;`` into one
    request, which Fuseki runs as one transaction: either everything is
    stored or none.

    Sections the type does not have need no check here: ``parse_form`` left
    their fields empty, so they end up as UNDEF or as no row.
    """
    operations = [fill_values("insert_agent.rq", [_agent_row(iri, agent_type, form)])]

    if form.alt_labels:
        operations.append(
            fill_values(
                "insert_alt_labels.rq",
                [
                    # no language tag unless one was chosen
                    {"agent": iri, "altLabel": _text(alt_label.text, alt_label.lang or None)}
                    for alt_label in form.alt_labels
                ],
            )
        )

    # both directions are stored as child org:subOrganizationOf parent
    hierarchy = [{"child": iri, "parent": URIRef(parent)} for parent in form.sub_organization_of]
    hierarchy += [{"child": URIRef(child), "parent": iri} for child in form.has_sub_organization]
    if hierarchy:
        operations.append(fill_values("insert_sub_organizations.rq", hierarchy))

    # "Hører under" (units) is stored as a relation like the others, of the
    # type that the relations dropdown leaves out
    stored_relations = [
        RelationForm(iri=row.iri, type=str(ORL.subOrganizationOf), target=row.target)
        for row in form.part_of
    ] + form.relations
    relations = [
        (URIRef(relation.iri) if relation.iri else new_iri(), relation)
        for relation in stored_relations
    ]
    if relations:
        operations.append(
            fill_values(
                "insert_relations.rq",
                [_relation_row(iri, relation_iri, relation) for relation_iri, relation in relations],
            )
        )

    if form.members:
        operations.append(
            fill_values(
                "insert_members.rq",
                [{"agent": iri, "member": URIRef(member)} for member in form.members],
            )
        )

    periods = [(iri, form.period)] + [
        (relation_iri, relation.period) for relation_iri, relation in relations
    ]
    period_rows = [_period_row(subject, period) for subject, period in periods if not period.is_empty()]
    if period_rows:
        operations.append(fill_values("insert_periods.rq", period_rows))

    return " ;\n".join(operations)


def _agent_row(iri: URIRef, agent_type: AgentType, form: AgentForm) -> dict:
    return {
        "agent": iri,
        "type": agent_type.cls,
        "label": Literal(form.label),
        "prefLabelDa": _text(form.pref_label_da, "da"),
        "prefLabelEn": _text(form.pref_label_en, "en"),
        # xsd:string in the diagram: plain text, no language tag
        "givenName": _text(form.given_name, None),
        "familyName": _text(form.family_name, None),
        "name": _text(form.name, None),
        "descriptionDa": _text(form.description_da, "da"),
        "descriptionEn": _text(form.description_en, "en"),
    }


def _relation_row(agent: URIRef, iri: URIRef, relation: RelationForm) -> dict:
    return {
        "agent": agent,
        "relation": iri,
        "relationType": _iri(relation.type),
        "relationTo": _iri(relation.target),
        "description": _text(relation.description, "da"),
    }


def _period_row(subject: URIRef, period: PeriodForm) -> dict:
    return {
        "subject": subject,
        "start": _period_date(period.start),
        "end": _period_date(period.end),
        "description": _text(period.description, "da"),
    }


def _text(value: str, lang: str | None) -> Literal | None:
    """Typed text with its language tag (None: no tag), or None if empty."""
    return Literal(value, lang=lang) if value else None


def _iri(value: str) -> URIRef | None:
    """The IRI chosen in a dropdown, or None if none was chosen."""
    return URIRef(value) if value else None


def _period_date(text: str) -> Literal | None:
    """``xsd:gYear``, ``xsd:gYearMonth`` or ``xsd:date``, by how precise the
    date was typed; None if it was left empty."""
    parsed = parse_period_date(text)
    return Literal(parsed.text, datatype=parsed.datatype) if parsed else None


# --- reading ---------------------------------------------------------------


def form_from_graph(graph: Graph, iri: URIRef, agent_type: AgentType) -> AgentForm:
    """The stored agent as an :class:`AgentForm`, the reverse of the inserts.

    Every value of a repeatable section becomes a row, sorted. Where the form
    has one field (a label, a description in one language), the model allows
    one value; if the store has more anyway, the first one in sorted order is
    shown and the others are lost when the form is saved.
    """
    form = AgentForm(
        label=_first_text(graph, iri, RDFS.label),
        pref_label_da=_first_text(graph, iri, SKOS.prefLabel, lang="da"),
        pref_label_en=_first_text(graph, iri, SKOS.prefLabel, lang="en"),
        alt_labels=[
            AltLabelForm(text=str(value), lang=getattr(value, "language", None) or "")
            for value in sorted(graph.objects(iri, SKOS.altLabel), key=_text_and_lang)
        ],
        given_name=_first_text(graph, iri, FOAF.givenName),
        family_name=_first_text(graph, iri, FOAF.familyName),
        name=_first_text(graph, iri, FOAF.name),
        description_da=_first_text(graph, iri, DCTERMS.description, lang="da"),
        description_en=_first_text(graph, iri, DCTERMS.description, lang="en"),
        sub_organization_of=_iris(graph.objects(iri, ORG.subOrganizationOf)),
        members=_iris(graph.objects(iri, ORG.hasMember)),
        sub_organizations=_iris(graph.subjects(ORG.subOrganizationOf, iri)),
    )

    period = graph.value(iri, OVX.periodOfExistence)
    if period is not None:
        form.period = _period_from_graph(graph, period)

    relations = []
    for relation_iri in sorted(graph.objects(iri, OVX.hasRelation), key=str):
        relation = RelationForm(
            iri=str(relation_iri),
            type=_first_iri(graph, relation_iri, ORL.organizationalRelationType),
            target=_first_iri(graph, relation_iri, OVX.relationTo),
            description=_first_text(graph, relation_iri, DCTERMS.description, lang="da"),
        )
        relation_period = graph.value(relation_iri, OVX.periodOfExistence)
        if relation_period is not None:
            relation.period = _period_from_graph(graph, relation_period)

        # a unit's "Hører under" is shown in its own section, not as a relation row
        if agent_type.has(PART_OF) and relation.type == str(ORL.subOrganizationOf):
            form.part_of.append(PartOfForm(iri=relation.iri, target=relation.target))
        else:
            relations.append(relation)
    form.relations = relations
    return form


def _iris(values) -> list[str]:
    return sorted(str(value) for value in values)


def _text_and_lang(value) -> tuple[str, str]:
    return str(value), getattr(value, "language", None) or ""


def _period_from_graph(graph: Graph, node) -> PeriodForm:
    return PeriodForm(
        start=_first_text(graph, node, DCAT.startDate),
        end=_first_text(graph, node, DCAT.endDate),
        description=_first_text(graph, node, DCTERMS.description, lang="da"),
    )


def _first_text(graph: Graph, subject, predicate, lang: str | None = None) -> str:
    """The first value of ``predicate`` as text, "" if there is none.

    With ``lang``, only values with that language tag count. Without it, any
    value counts (a typed date, plain text, ...), and its lexical form is
    returned, so "2011"^^xsd:gYear becomes "2011" again.
    """
    values = [
        value
        for value in graph.objects(subject, predicate)
        if lang is None or getattr(value, "language", None) == lang
    ]
    # sorted by text: rdflib cannot always order literals of different datatypes
    return str(sorted(values, key=str)[0]) if values else ""


def _first_iri(graph: Graph, subject, predicate) -> str:
    values = sorted(str(value) for value in graph.objects(subject, predicate))
    return values[0] if values else ""
