"""Data access for the Organisationsregister dataset.

Every SPARQL query and update lives behind this class, so view functions deal
only in the dataclasses from :mod:`organisationsRegister.models`.
"""

from __future__ import annotations

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, RDF, RDFS, SKOS, XSD

from .config import Config
from .models import OrganisationForm, OrganisationOption
from .namespaces import ORG, SCHEMA
from .store import load_sparql, query_store, update_store


class OrganisationRepository:
    """Reads and writes organisations via Fuseki's SPARQL endpoints.

    One instance is created per request; the underlying stores are built
    lazily so a read-only request never opens the update endpoint.
    """

    def __init__(self, config: Config) -> None:
        self.config = config
        self._query_store = None
        self._update_store = None

    @property
    def reader(self):
        if self._query_store is None:
            self._query_store = query_store(self.config)
        return self._query_store

    @property
    def writer(self):
        if self._update_store is None:
            self._update_store = update_store(self.config)
        return self._update_store

    # --- reads ---------------------------------------------------------

    def list_organisations(self) -> list[OrganisationOption]:
        """Every formal organisation, by name, for the dropdowns."""
        options = []
        for row in self.reader.query(load_sparql("list_organisations.rq")):
            name = row.labelDa or row.labelEn or row.labelAny or row.label
            options.append(
                OrganisationOption(
                    iri=str(row.organisation),
                    title=str(name) if name is not None else str(row.organisation),
                )
            )
        return sorted(options, key=lambda option: option.title.casefold())

    # --- writes --------------------------------------------------------

    def create_organisation(self, form: OrganisationForm) -> str:
        """Store a new formal organisation and return its IRI.

        The IRI is the agent base followed by a UUID that Fuseki generates
        (``STRUUID()``). All triples, including both directions of the
        sub-organisation links, go in one ``INSERT DATA``, so either all of
        them are stored or none.
        """
        iri = URIRef(self.config.agent_base + self._new_uuid())
        graph = _organisation_graph(iri, form)
        self.writer.update(
            load_sparql("insert_data.rq", triples=graph.serialize(format="nt"))
        )
        return str(iri)

    def _new_uuid(self) -> str:
        """A fresh random UUID from Fuseki."""
        for row in self.reader.query(load_sparql("new_uuid.rq")):
            return str(row.uuid)
        raise RuntimeError("Fuseki returned no UUID")


def _organisation_graph(iri: URIRef, form: OrganisationForm) -> Graph:
    """The triples describing a new organisation, built from the form.

    Built with rdflib rather than by pasting text into a query, so quotes and
    other special characters in what was typed are escaped correctly.
    """
    graph = Graph()
    graph.add((iri, RDF.type, ORG.FormalOrganization))
    graph.add((iri, RDFS.label, Literal(form.label)))
    graph.add((iri, SKOS.prefLabel, Literal(form.pref_label_da, lang="da")))
    if form.pref_label_en:
        graph.add((iri, SKOS.prefLabel, Literal(form.pref_label_en, lang="en")))
    if form.alt_label:
        graph.add(
            (iri, SKOS.altLabel, Literal(form.alt_label, lang=form.alt_label_lang))
        )
    if form.description_da:
        graph.add((iri, DCTERMS.description, Literal(form.description_da, lang="da")))
    if form.description_en:
        graph.add((iri, DCTERMS.description, Literal(form.description_en, lang="en")))
    if form.founding_date:
        graph.add(
            (iri, SCHEMA.foundingDate, Literal(form.founding_date, datatype=XSD.date))
        )
    if form.dissolution_date:
        graph.add(
            (
                iri,
                SCHEMA.dissolutionDate,
                Literal(form.dissolution_date, datatype=XSD.date),
            )
        )

    # Fuseki does not infer inverse properties, so both directions are stored.
    if form.sub_organization_of:
        parent = URIRef(form.sub_organization_of)
        graph.add((iri, ORG.subOrganizationOf, parent))
        graph.add((parent, ORG.hasSubOrganization, iri))
    if form.has_sub_organization:
        child = URIRef(form.has_sub_organization)
        graph.add((iri, ORG.hasSubOrganization, child))
        graph.add((child, ORG.subOrganizationOf, iri))
    return graph
