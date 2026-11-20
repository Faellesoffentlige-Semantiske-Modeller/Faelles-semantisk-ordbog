"""Shared UI for the apps in this repository: the Danish design system (dkfds),
shared styles and the template components used by more than one app.

Register :data:`bp` in each app's ``create_app()``. It depends on neither
``ordbogen`` nor ``organisationsRegister``; anything that knows about one app's
data stays in that app.

- Templates live under ``templates/designsystem/``, so they are used as
  ``{% from "designsystem/_back.html" import back_link %}`` and cannot be
  shadowed by an app template with the same file name.
- Static files are served at ``<app root>/designsystem/static/`` and linked
  with ``url_for('designsystem.static', filename=...)``.
"""

from flask import Blueprint

bp = Blueprint(
    "designsystem",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/designsystem/static",
)
