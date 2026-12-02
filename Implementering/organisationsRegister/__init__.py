"""Organisationsregister — a Flask UI for administering agents (organisations).

A separate Flask app from ``ordbogen``. ``wsgi.py`` mounts it under
``/organisationer`` in the same process, so it adds no deployable.
"""

from __future__ import annotations

from flask import Flask

from .config import Config

__all__ = ["Config", "create_app"]


def create_app(config: Config | None = None) -> Flask:
    """Build the application.

    Passing a :class:`~organisationsRegister.config.Config` bypasses the
    environment.
    """
    app = Flask(__name__)
    app.config["ORGREGISTER"] = config or Config.from_env()

    import designsystem

    from .views import agents, main

    app.register_blueprint(designsystem.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(agents.bp)

    return app
