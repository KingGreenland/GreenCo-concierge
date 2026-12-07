"""Early Render listener bootstrap.

Binds the configured port using only the Python standard library, then imports
the full Concierge application in a background thread. Requests are delegated
to app.Handler once the module is loaded. This makes port detection independent
of optional/heavy application imports.
"""
from __future__ import annotations

import importlib
import json
import os
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_APPLICATION = None
_LOAD_ERROR = None


class BootstrapHandler(BaseHTTPRequestHandler):
    server_version = "GreenCoBootstrap"
    protocol_version = "HTTP/1.1"

    def _starting_response(self):
        body = json.dumps({
            "status": "starting" if _LOAD_ERROR is None else "unavailable",
            "application_loaded": _APPLICATION is not None,
            "error_type": _LOAD_ERROR,
        }).encode("utf-8")
        self.send_response(503)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _dispatch(self):
        application = _APPLICATION
        if application is None:
            self._starting_response()
            return
        method = getattr(application.Handler, "do_" + self.command, None)
        if method is None:
            self.send_error(501, "Unsupported method")
            return
        method(self)

    def __getattr__(self, name):
        application = _APPLICATION
        handler_class = getattr(application, "Handler", None) if application else None
        target = getattr(handler_class, name, None) if handler_class else None
        if callable(target):
            return types.MethodType(target, self)
        if target is not None:
            return target
        raise AttributeError(name)

    do_GET = _dispatch
    do_POST = _dispatch
    do_PUT = _dispatch
    do_PATCH = _dispatch
    do_DELETE = _dispatch
    do_OPTIONS = _dispatch
    do_HEAD = _dispatch


def _initialize_runtime(application):
    try:
        application.initialize_runtime()
        print("GreenCo application runtime initialization completed.", flush=True)
    except Exception as exc:
        print("GreenCo application runtime initialization failed: " + type(exc).__name__, flush=True)


def _load_application():
    global _APPLICATION, _LOAD_ERROR
    try:
        application = importlib.import_module("app")
        _APPLICATION = application
        BootstrapHandler.protocol_version = getattr(
            application.Handler, "protocol_version", "HTTP/1.1"
        )
        BootstrapHandler.server_version = getattr(
            application.Handler, "server_version", "GreenCo Concierge"
        )
        print("GreenCo application module loaded; enabling request delegation.", flush=True)
        threading.Thread(
            target=_initialize_runtime,
            args=(application,),
            name="greenco-runtime-initialization",
            daemon=True,
        ).start()
    except Exception as exc:
        _LOAD_ERROR = type(exc).__name__
        print("GreenCo application import failed: " + _LOAD_ERROR, flush=True)


def run():
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), BootstrapHandler)
    server.daemon_threads = True
    print("GreenCo bootstrap listener bound on port %s before application imports." % port, flush=True)
    threading.Thread(
        target=_load_application,
        name="greenco-application-import",
        daemon=True,
    ).start()
    server.serve_forever()
