"""Application configuration, resolved from the environment.

Kept separate from ``ordbogen.config`` so the registry can be configured (and
later deployed) on its own. Empty for now: the Fuseki endpoint settings for
the ``Organisationsregister`` dataset are added when the app starts reading
from the triplestore.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass
class Config:
    """Everything the organisation registry needs to run."""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Config:
        """Build a config from environment variables."""
        env = os.environ if env is None else env
        return cls()
