"""Vercel WSGI entrypoint for the TradeGuard web app and JSON API."""

from pathlib import Path

from flask import Flask, Response, request

from tradeguard.api import App, Config

ROOT = Path(__file__).resolve().parent
config = Config.from_env()
config.site_dir = ROOT / "site"
config.store = "supabase"
tradeguard = App(config)

app = Flask(__name__)


@app.route("/", defaults={"path": ""}, methods=["GET", "HEAD", "POST", "PUT", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "HEAD", "POST", "PUT", "OPTIONS"])
def dispatch(path: str):
    target = request.path
    if request.query_string:
        target += "?" + request.query_string.decode("latin-1")
    client = request.headers.get("x-forwarded-for", request.remote_addr or "-").split(",")[0].strip()
    status, headers, body = tradeguard.handle(
        request.method,
        target,
        dict(request.headers),
        request.get_data(),
        client,
    )
    response = Response(body, status=status)
    for key, value in headers.items():
        response.headers[key] = value
    return response
