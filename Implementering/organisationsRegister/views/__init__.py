"""HTTP layer: one blueprint per group of routes."""

from __future__ import annotations

from flask import current_app

from ..config import Config


def current_config() -> Config:
    """The configuration the active app was created with."""
    return current_app.config["ORGREGISTER"]
