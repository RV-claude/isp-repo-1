"""Vercel WSGI entrypoint for the TradeGuard web app and JSON API."""
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode
from flask import Flask, Response, request
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tradeguard.api import App, Config  # noqa: E402
from tradeguard.news import News  # noqa: E402
config = Config.from_env()
config.site_dir = ROOT / "site"
config.store = "supabase"
tradeguard = App(config, news=News())
app = Flask(__name__)
@app.route("/", defaults={"path": ""}, methods=["GET", "HEAD", "POST", "PUT", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "HEAD", "POST", "PUT", "OPTIONS"])
def dispatch(path: str):
    original_path = request.args.get("__path", request.path)
    query = [(key, value) for key, value in parse_qsl(request.query_string.decode("latin-1"), keep_blank_values=True) if key != "__path"]
    target = original_path + (("?" + urlencode(query)) if query else "")
    client = request.headers.get("x-forwarded-for", request.remote_addr or "-").split(",")[0].strip()
    status, headers, body = tradeguard.handle(request.method, target, dict(request.headers), request.get_data(), client)
    response = Response(body, status=status)
    for key, value in headers.items():
        response.headers[key] = value
    return response
