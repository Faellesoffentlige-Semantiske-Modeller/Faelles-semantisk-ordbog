"""WSGI entrypoint.

Production servers import ``app`` from here (e.g. ``gunicorn wsgi:app``).
Running this file directly starts Flask's development server.

Two separate Flask apps share this one process:

- ``/``               the ordbog (``ordbogen``)
- ``/organisationer`` the organisation registry (``organisationsRegister``)

The registry is mounted inside the ordbog's ``wsgi_app`` so ``app`` stays a
Flask instance; that keeps ``flask --app wsgi run`` and ``app.run()`` working.
"""

from werkzeug.middleware.dispatcher import DispatcherMiddleware

import organisationsRegister
import ordbogen

app = ordbogen.create_app()


@app.get("/healthz")
def healthz():
    return "ok", 200, {"Content-Type": "text/plain"}


app.wsgi_app = DispatcherMiddleware(
    app.wsgi_app,
    {"/organisationer": organisationsRegister.create_app()},
)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
