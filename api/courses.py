"""Vercel function. Vercel looks for a class named `handler` that extends BaseHTTPRequestHandler in this file.
All routes live in server.Handler, so this class only borrows its methods."""
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import Handler  # noqa: E402


class handler(BaseHTTPRequestHandler):
    do_GET = Handler.do_GET
    do_POST = Handler.do_POST
    reply = Handler.reply
