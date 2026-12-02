"""Access to the Fuseki SPARQL endpoints and to the .rq query templates.

A copy of ``ordbogen/store.py`` rather than an import, so the registry does
not depend on the ordbog.
"""

from __future__ import annotations

import re
from importlib import resources
from string import Template
from typing import Mapping, Sequence

from rdflib.plugins.stores.sparqlstore import SPARQLStore, SPARQLUpdateStore
from rdflib.term import Node

from .config import Config


def load_sparql(name: str, **params: str) -> str:
    """Load a .rq template from ``organisationsRegister/sparql/`` and substitute $params.

    SPARQL uses ``?vars``, so ``$placeholder`` names cannot collide with the
    query's own variables.
    """
    return Template(_read_sparql(name)).substitute(**params)


# VALUES (?a ?b ...) { $values } in a template
_VALUES_BLOCK = re.compile(r"VALUES\s*\(([^)]*)\)\s*\{\s*\$values\s*\}")


def fill_values(name: str, rows: Sequence[Mapping[str, Node | None]]) -> str:
    """Load a template with a ``VALUES (?a ?b ...) { $values }`` block and
    fill in one line per row.

    A row maps variable names (without ``?``) to RDF terms. The column order
    is read from the template, so a value cannot end up in the wrong column,
    and a row with a missing or an extra variable is an error. ``None``
    becomes ``UNDEF``: the variable has no value, and every triple in the
    template that uses it is skipped.

    The terms are written with rdflib's ``n3()``, which escapes quotes and
    line breaks in typed text, so form input is never pasted in raw.
    """
    source = _read_sparql(name)
    match = _VALUES_BLOCK.search(source)
    if match is None:
        raise ValueError(f"{name} has no VALUES (...) {{ $values }} block")
    columns = [variable.lstrip("?") for variable in match.group(1).split()]

    lines = []
    for row in rows:
        if set(row) != set(columns):
            raise ValueError(f"{name}: a row has {sorted(row)}, the template wants {columns}")
        terms = ("UNDEF" if row[column] is None else row[column].n3() for column in columns)
        lines.append("(" + " ".join(terms) + ")")
    return Template(source).substitute(values="\n    ".join(lines))


def _read_sparql(name: str) -> str:
    return (
        resources.files(__package__)
        .joinpath("sparql", name)
        .read_text(encoding="utf-8")
    )


def query_store(config: Config) -> SPARQLStore:
    """Return a read-only store connected to the Fuseki query endpoint."""
    kwargs = {"query_endpoint": config.query_endpoint, "returnFormat": "json"}
    if config.auth:
        kwargs["auth"] = config.auth
    return SPARQLStore(**kwargs)


def update_store(config: Config) -> SPARQLUpdateStore:
    """Return a store that can write to the Fuseki update endpoint."""
    kwargs = {
        "query_endpoint": config.query_endpoint,
        "update_endpoint": config.update_endpoint,
        "autocommit": True,
    }
    if config.auth:
        kwargs["auth"] = config.auth
    return SPARQLUpdateStore(**kwargs)
