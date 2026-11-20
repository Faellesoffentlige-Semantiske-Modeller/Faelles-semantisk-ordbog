"""Application configuration, resolved from the environment.

Kept separate from ``ordbogen.config`` so the registry can be configured (and
later deployed) on its own. The variables are prefixed ``ORGREG_`` so they do
not clash with the ordbog's ``FUSEKI_*`` variables in the shared container.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# Base IRI for new agents: an agent's IRI is this followed by a UUID from
# Fuseki, e.g. agent-db:123e4567-e89b-12d3-a456-426614174000.
AGENT_BASE = "https://data.gov.dk/model/profile/agent-db#"

DEFAULT_QUERY_ENDPOINT = "http://fuseki2:3030/Organisationsregister/sparql"


def _sibling_update_endpoint(query_endpoint: str) -> str:
    """Return the /update path sitting next to a Fuseki query endpoint."""
    if query_endpoint.endswith("/sparql"):
        return query_endpoint[: -len("/sparql")] + "/update"
    return query_endpoint + "/update"


def _read_secret_file(path: str | None) -> str | None:
    """Read a Docker secret file, or return None if it is absent."""
    if path and os.path.exists(path):
        return Path(path).read_text(encoding="utf-8").strip()
    return None


@dataclass
class Config:
    """Everything the organisation registry needs to talk to Fuseki."""

    query_endpoint: str = DEFAULT_QUERY_ENDPOINT
    update_endpoint: str | None = None
    user: str | None = None
    password: str | None = None
    agent_base: str = AGENT_BASE

    def __post_init__(self) -> None:
        if not self.update_endpoint:
            self.update_endpoint = _sibling_update_endpoint(self.query_endpoint)

    @property
    def auth(self) -> tuple[str, str] | None:
        """Credentials tuple for rdflib's store, or None if unauthenticated."""
        if self.user and self.password:
            return (self.user, self.password)
        return None

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Config:
        """Build a config from environment variables.

        A password supplied via ``ORGREG_FUSEKI_PASSWORD_FILE`` (a Docker
        secret) takes precedence over ``ORGREG_FUSEKI_PASSWORD``.
        """
        env = os.environ if env is None else env
        password = _read_secret_file(
            env.get("ORGREG_FUSEKI_PASSWORD_FILE")
        ) or env.get("ORGREG_FUSEKI_PASSWORD")
        return cls(
            query_endpoint=env.get("ORGREG_FUSEKI_ENDPOINT", DEFAULT_QUERY_ENDPOINT),
            update_endpoint=env.get("ORGREG_FUSEKI_UPDATE_ENDPOINT"),
            user=env.get("ORGREG_FUSEKI_USER"),
            password=password,
        )
