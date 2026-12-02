"""The relation types the "Relationer" dropdown offers.

Taken from the architect's code list ``Noter/25-11/Organizational relation.ttl``
(``orl:``), with its Danish ``skos:prefLabel`` and ``skos:definition``. They
live here rather than in the triplestore, so the dataset needs no seeding.
When the code list changes, update this list.

Two types of the code list are left out on purpose:

- ``orl:subOrganizationOf``: sub-organisation is the direct property
  ``org:subOrganizationOf`` (the PARENT section), not a relation.
- ``orl:hasSuborganization``: relations are stored in one direction only, so
  the opposite of sub-organisation is never needed either.
"""

from __future__ import annotations

from .models import RelationTypeOption
from .namespaces import ORL


def _type(local_name: str, title: str, definition: str) -> RelationTypeOption:
    return RelationTypeOption(iri=str(ORL[local_name]), title=title, definition=definition)


# sorted by Danish name, the order the dropdown shows them in
RELATION_TYPES: tuple[RelationTypeOption, ...] = (
    _type("ownerOf", "ejer af", "organisationen har ejendomsretten over objektet"),
    _type("hasOwner", "har ejer", "organisationen ejes af relationens objekt"),
    _type(
        "hasSupplier",
        "har leverandør",
        "objektorganisationen er leverandør af vare eller service til subjektorganisationen",
    ),
    _type(
        "linkedTo",
        "knyttet til",
        "Angiver et generelt forhold mellem to organisationer. Snævrere, mere "
        "specifikke relationsbeskrivelse kan fx bruges til at betegne finansiering "
        "eller forsyningskædeforhold mellem organisationer.",
    ),
    _type(
        "supplierTo",
        "leverandør til",
        "subjekt organisationen leverer varer eller tjenester til objekt organisationen",
    ),
    _type(
        "memberOfInterestOrganization",
        "medlem af interesseorganisation",
        # the code list has "Realtionen ... interesseorganisation{@da} " here
        "Relationen beskriver en organisations medlemskab af en interesseorganisation",
    ),
    _type(
        "partInCooperation",
        "part i kooperation",
        "arbejde som flere organisationer udfører i fællesskab",
    ),
)
