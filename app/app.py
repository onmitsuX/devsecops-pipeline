"""Small inventory API that the pipeline scans.

It's deliberately simple, but it's written the way I'd want real code to look
so the scanners have something honest to check: parameterized SQL, strict
input validation, no debug mode and basic security headers.
"""
import os
import re
import sqlite3

from flask import Flask, abort, g, jsonify, request

DB_PATH = os.environ.get("DB_PATH", "/data/inventory.db")
SKU_PATTERN = re.compile(r"^[A-Z0-9-]{1,32}$")
MAX_NAME_LENGTH = 100
MAX_QTY = 1_000_000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # reject oversized request bodies


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS items ("
            "sku TEXT PRIMARY KEY, name TEXT NOT NULL, qty INTEGER NOT NULL)"
        )
        db.execute(
            "INSERT OR IGNORE INTO items (sku, name, qty) VALUES (?, ?, ?)",
            ("WIDGET-1", "Widget", 10),
        )


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/items/<sku>")
def get_item(sku):
    if not SKU_PATTERN.fullmatch(sku):
        abort(400)
    row = get_db().execute(
        "SELECT sku, name, qty FROM items WHERE sku = ?", (sku,)
    ).fetchone()
    if row is None:
        abort(404)
    return jsonify(dict(row))


@app.post("/items")
def create_item():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400)

    sku = body.get("sku")
    name = body.get("name")
    qty = body.get("qty")

    if not isinstance(sku, str) or not SKU_PATTERN.fullmatch(sku):
        abort(400)
    if not isinstance(name, str) or not 0 < len(name) <= MAX_NAME_LENGTH:
        abort(400)
    # bool is a subclass of int in Python, so exclude it explicitly
    if not isinstance(qty, int) or isinstance(qty, bool) or not 0 <= qty <= MAX_QTY:
        abort(400)

    db = get_db()
    try:
        db.execute(
            "INSERT INTO items (sku, name, qty) VALUES (?, ?, ?)", (sku, name, qty)
        )
        db.commit()
    except sqlite3.IntegrityError:
        abort(409)
    return jsonify(sku=sku, name=name, qty=qty), 201


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
def json_error(error):
    # Return a generic message so internals never leak to the client
    return jsonify(error=error.name), error.code


init_db()
