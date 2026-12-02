"""HTTP layer: one blueprint per group of routes.

View functions read request data, delegate to the repository, and render a
template. They hold no SPARQL.
"""

from __future__ import annotations

from flask import current_app

from ..config import Config
from ..repository import AgentRepository


def current_config() -> Config:
    """The configuration the active app was created with."""
    return current_app.config["ORGREGISTER"]


def current_repository() -> AgentRepository:
    """A repository bound to the active app's configuration."""
    return AgentRepository(current_config())
