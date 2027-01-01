import os
import sys
from wsgiref.simple_server import make_server, WSGIRequestHandler
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")
application = get_wsgi_application()

callback_only = len(sys.argv) > 1 and sys.argv[1] == "callback"
port = 8382 if callback_only else 8381


def restricted_app(environ, start_response):
    if callback_only and (
        environ["REQUEST_METHOD"] != "POST"
        or not environ["PATH_INFO"].startswith("/hooks/")
    ):
        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"Not found"]

    return application(environ, start_response)


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


print(f"Listening on http://127.0.0.1:{port}", flush=True)

with make_server(
    "127.0.0.1", port, restricted_app, handler_class=QuietHandler
) as server:
    server.serve_forever()
