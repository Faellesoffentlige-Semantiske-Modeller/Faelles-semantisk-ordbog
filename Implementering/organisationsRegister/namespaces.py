"""Namespaces of the agent model that the Python code needs.

``SKOS``, ``DCTERMS``, ``RDF`` and ``RDFS`` come from ``rdflib.namespace``.
"""

from rdflib import Namespace

from .config import AGENT_BASE

AGENT_DB = Namespace(AGENT_BASE)
ORG = Namespace("http://www.w3.org/ns/org#")
SCHEMA = Namespace("https://schema.org/")
