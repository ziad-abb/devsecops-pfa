import os
import time
from datetime import date

import psycopg2
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
APP_VERSION = os.environ.get("APP_VERSION", "dev")[:7]

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def date_du_jour(d):
    return f"{JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]} {d.year}"


@app.template_filter("heure")
def heure(dt):
    """Short timestamp written in the margin, e.g. '24/12 14h05'."""
    return f"{dt.day:02d}/{dt.month:02d} {dt.hour}h{dt.minute:02d}"


def get_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def query(sql, params=(), fetch=False):
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None
    finally:
        conn.close()


def init_db(retries=10):
    for _ in range(retries):
        try:
            # Advisory lock: only one gunicorn worker creates the table at a time
            query(
                "SELECT pg_advisory_xact_lock(42); "
                "CREATE TABLE IF NOT EXISTS notes ("
                "id SERIAL PRIMARY KEY, "
                "content TEXT NOT NULL, "
                "created_at TIMESTAMP DEFAULT NOW())"
            )
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Database not reachable")


if os.environ.get("SKIP_DB_INIT") != "1":
    init_db()


SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


@app.after_request
def set_security_headers(response):
    for name, value in SECURITY_HEADERS.items():
        response.headers[name] = value
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", version=APP_VERSION)


@app.get("/")
def index():
    notes = query(
        "SELECT id, content, created_at FROM notes ORDER BY id DESC", fetch=True
    )
    return render_template(
        "index.html", notes=notes, version=APP_VERSION, today=date_du_jour(date.today())
    )


@app.post("/")
def add_note_form():
    content = request.form.get("content", "").strip()
    if content:
        query("INSERT INTO notes (content) VALUES (%s)", (content,))
    return redirect(url_for("index"))


@app.post("/notes/<int:note_id>/delete")
def delete_note_form(note_id):
    query("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect(url_for("index"))


@app.get("/api/notes")
def list_notes():
    rows = query(
        "SELECT id, content, created_at FROM notes ORDER BY id DESC", fetch=True
    )
    return jsonify(
        [{"id": r[0], "content": r[1], "created_at": r[2].isoformat()} for r in rows]
    )


@app.post("/api/notes")
def create_note():
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()
    if not content:
        return jsonify(error="content is required"), 400
    rows = query(
        "INSERT INTO notes (content) VALUES (%s) RETURNING id", (content,), fetch=True
    )
    return jsonify(id=rows[0][0], content=content), 201


@app.delete("/api/notes/<int:note_id>")
def delete_note(note_id):
    rows = query("DELETE FROM notes WHERE id = %s RETURNING id", (note_id,), fetch=True)
    if not rows:
        return jsonify(error="note not found"), 404
    return "", 204
