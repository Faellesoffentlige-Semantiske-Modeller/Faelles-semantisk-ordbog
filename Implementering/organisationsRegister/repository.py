"""Data access for the Organisationsregister dataset.

Every SPARQL query and update lives behind this class, so view functions deal
only in the dataclasses from :mod:`organisationsRegister.models`.
"""

from __future__ import annotations

import re
import uuid
from typing import Iterable

from rdflib import Graph, URIRef

from .agent_types import AgentType
from .config import Config
from .mapping import form_from_graph, insert_agent_update
from .models import AgentForm, AgentOption
from .store import load_sparql, query_store, update_store

# Characters that may not appear in an IRI written as <...> in SPARQL. An IRI
# with any of them is refused before it is put into a query.
_UNSAFE_IRI = re.compile(r'[\s<>"{}|\\^`]')


class AgentRepository:
    """Reads and writes agents via Fuseki's SPARQL endpoints.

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

    def list_agents(self, types: Iterable[URIRef]) -> list[AgentOption]:
        """Every agent of one of ``types``, sorted by name, for the dropdowns.

        Fuseki does no inference, so asking for ``org:Organization`` does not
        return formal organisations: list every class wanted.
        """
        values = " ".join(URIRef(t).n3() for t in types)
        if not values:
            return []
        options: dict[str, AgentOption] = {}
        for row in self.reader.query(load_sparql("list_agents.rq", types=values)):
            iri = str(row.agent)
            if iri in options:
                continue  # an agent with two of the types is listed once
            name = row.labelDa or row.labelEn or row.labelAny or row.label
            options[iri] = AgentOption(
                iri=iri,
                title=str(name) if name is not None else iri,
                type=str(row.type),
            )
        return sorted(options.values(), key=lambda option: option.title.casefold())

    def get_agent(self, iri: str, agent_type: AgentType) -> AgentForm:
        """The stored agent ``iri`` as a filled-in form, for editing.

        ``iri`` must be an agent from :meth:`list_agents`; the view checks that.
        """
        rows = self.reader.query(load_sparql("get_agent.rq", agent=_iri_term(iri)))
        graph = Graph()
        for row in rows:
            graph.add((row.s, row.p, row.o))
        return form_from_graph(graph, URIRef(iri), agent_type)

    # --- writes --------------------------------------------------------

    def create_agent(self, agent_type: AgentType, form: AgentForm) -> str:
        """Store a new agent of ``agent_type`` and return its IRI.

        The agent and each of its relations get the agent base followed by a
        random (version 4) UUID. The agent, its relations and their periods
        go in one update request (see :mod:`organisationsRegister.mapping`),
        so either all of them are stored or none.
        """
        iri = self._new_iri()
        self.writer.update(insert_agent_update(iri, agent_type, form, self._new_iri))
        return str(iri)

    def update_agent(self, iri: str, agent_type: AgentType, form: AgentForm) -> None:
        """Store an edited agent: remove what the form owns
        (``delete_agent.rq``), then insert the form again.

        Both go in one request, so either the whole edit is saved or nothing
        changes. Relations still in the form keep their IRIs; new ones get a
        new IRI.
        """
        delete = load_sparql("delete_agent.rq", agent=_iri_term(iri))
        insert = insert_agent_update(URIRef(iri), agent_type, form, self._new_iri)
        self.writer.update(delete + " ;\n" + insert)

    def _new_iri(self) -> URIRef:
        """A fresh ``agent-db:<uuid>`` IRI, for an agent or a relation."""
        return URIRef(self.config.agent_base + str(uuid.uuid4()))


def _iri_term(iri: str) -> str:
    """``iri`` as ``<...>`` for a query, refusing one that could break out of it."""
    if not iri or _UNSAFE_IRI.search(iri):
        raise ValueError(f"Not a usable IRI: {iri!r}")
    return URIRef(iri).n3()
