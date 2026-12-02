"""Namespaces of the agent model that the Python code needs.

``SKOS``, ``DCTERMS``, ``DCAT``, ``RDF``, ``RDFS`` and ``XSD`` come from
``rdflib.namespace``.
"""

from rdflib import Namespace

from .config import AGENT_BASE

AGENT_DB = Namespace(AGENT_BASE)
ORG = Namespace("http://www.w3.org/ns/org#")
FOAF = Namespace("http://xmlns.com/foaf/0.1/")
PROV = Namespace("http://www.w3.org/ns/prov#")
# The organisation extension (ovx:Relation, ovx:periodOfExistence, ...)
OVX = Namespace("https://data.gov.dk/model/core/orgextension/")
# The organisational relation types code list
ORL = Namespace("https://data.gov.dk/concept/core/orgrelation/")
