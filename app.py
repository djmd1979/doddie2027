import hmac
import os
import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import click
import psycopg
from flask import (Flask, Response, abort, current_app, flash, g, redirect, render_template, request,
                   session, url_for)
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash, generate_password_hash

import picture
import progress

LONDON = ZoneInfo("Europe/London")
MAX_FAILURES = 10
FAILURE_WINDOW = timedelta(minutes=15)


def create_app(config=None):
    app = Flask(__name__)
    env = os.environ.get
    app.config.update(
        DATABASE_URL=env("DATABASE_URL", ""),
        SECRET_KEY=env("SECRET_KEY", ""),
        PASSWORD_HASH=env("PASSWORD_HASH", ""),
        SITE_URL=env("SITE_URL", "").rstrip("/"),
        PERSON_NAME=env("PERSON_NAME", ""),
        DEDICATED_TO=env("DEDICATED_TO", "Doddie"),
        JUSTGIVING_URL=env("JUSTGIVING_URL", ""),
        TARGETS=progress.Targets(Decimal(env("WEEKDAY_TARGET_KM", "5")),
                                 Decimal(env("WEEKEND_TARGET_KM", "2.5"))),
        TODAY=None,  # tests set this to a fixed date
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        SESSION_COOKIE_NAME="doddie_session",
        SESSION_COOKIE_SECURE=env("INSECURE_COOKIES", "0") != "1",
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    app.config.update(config or {})

    app.jinja_env.filters.update(km=progress.fmt, miles=lambda v: progress.fmt(progress.miles(v)),
                                 day_name=progress.day_name)
    app.context_processor(lambda: {"csrf_token": csrf_token, "logged_in": bool(session.get("ok"))})
    app.teardown_appcontext(close_db)
    app.before_request(check_csrf)
    app.after_request(security_headers)
    register_routes(app)
    register_commands(app)
    return app


# --- database -----------------------------------------------------------------

def db():
    if "db" not in g:
        g.db = psycopg.connect(current_app.config["DATABASE_URL"], row_factory=dict_row,
                               autocommit=True, connect_timeout=5)
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def all_activities():
    return db().execute(
        "SELECT * FROM activities WHERE activity_date BETWEEN %s AND %s"
        " ORDER BY activity_date DESC, id DESC", (progress.START, progress.END)).fetchall()


# --- security -----------------------------------------------------------------

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    if request.method == "POST":
        sent, expected = request.form.get("csrf", ""), session.get("csrf", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            abort(400, "This form has expired. Go back, reload the page and try again.")


def security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("ok"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def client_ip():
    # The app only listens on localhost behind Cloudflare Tunnel, which sets this header.
    return request.headers.get("CF-Connecting-IP") or request.remote_addr or "unknown"


# --- helpers ------------------------------------------------------------------

def today():
    return current_app.config["TODAY"] or datetime.now(LONDON).date()


def chosen_day():
    """The day asked for in ?day=, or the usual reporting day if it is missing or out of range."""
    try:
        day = date.fromisoformat(request.args.get("day", ""))
        if progress.START <= day <= min(today(), progress.END):
            return day
    except ValueError:
        pass
    return progress.reporting_day(today())


def read_activity_form(form):
    """Returns (values, errors). `values` is safe to redisplay even when there are errors."""
    errors = []
    values = {k: form.get(k, "").strip() for k in ("activity_date", "kind", "distance_km",
                                                 "minutes", "note")}
    clean = dict(values)
    try:
        clean["activity_date"] = date.fromisoformat(values["activity_date"])
        if not progress.START <= clean["activity_date"] <= progress.END:
            errors.append("Choose a date from 1 to 31 January 2027.")
        elif clean["activity_date"] > today():
            errors.append("Choose today or an earlier date.")
    except ValueError:
        errors.append("Enter a valid date.")
    if values["kind"] not in progress.KINDS:
        errors.append("Choose an activity.")
    try:
        km = Decimal(values["distance_km"] or "0")
        if not km.is_finite() or not 0 <= km <= 500:
            raise InvalidOperation
        clean["distance_km"] = km.quantize(Decimal("0.01"))
    except InvalidOperation:
        errors.append("Enter the distance as a number of kilometres, up to 500.")
    try:
        clean["minutes"] = int(values["minutes"] or 0)
        if not 0 <= clean["minutes"] <= 1440:
            raise ValueError
    except ValueError:
        errors.append("Enter the time in whole minutes, up to 1440.")
    if not errors and not clean["distance_km"] and not clean["minutes"]:
        errors.append("Enter a distance, a time or both.")
    if len(values["note"]) > 200:
        errors.append("Keep the note to 200 characters.")
    return (values if errors else clean), errors


def get_activity(activity_id):
    row = db().execute("SELECT * FROM activities WHERE id = %s", (activity_id,)).fetchone()
    return row or abort(404)


# --- routes -------------------------------------------------------------------

def register_routes(app):
    @app.get("/")
    def index():
        now, targets, activities = today(), app.config["TARGETS"], all_activities()
        done = sum((a["distance_km"] for a in activities), Decimal(0))
        # Compare up to the end of yesterday, so a day still in progress never counts as behind.
        compared = min(now - timedelta(days=1), progress.END)
        status = None
        if compared >= progress.START:
            status = progress.describe_difference(progress.difference(activities, targets, compared))
        return render_template(
            "index.html", activities=activities, done=done, target=targets.total,
            minutes=sum(a["minutes"] for a in activities), status=status, targets=targets,
            weeks=progress.calendar(activities, targets, now),
            days_to_go=(progress.START - now).days, finished=now > progress.END,
            name=app.config["PERSON_NAME"], dedicated_to=app.config["DEDICATED_TO"],
            justgiving=app.config["JUSTGIVING_URL"],
            site_url=app.config["SITE_URL"])

    @app.get("/healthz")
    def healthz():
        db().execute("SELECT 1 FROM activities LIMIT 1")
        return "ok"

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("ok"):
            return redirect(url_for("log"))
        error, status = None, 200
        if request.method == "POST":
            ip = client_ip()
            db().execute("DELETE FROM login_failures WHERE failed_at < now() - %s",
                         (FAILURE_WINDOW,))
            failures = db().execute("SELECT count(*) AS n FROM login_failures WHERE ip = %s",
                                    (ip,)).fetchone()["n"]
            stored = app.config["PASSWORD_HASH"]
            if failures >= MAX_FAILURES:
                error, status = "Too many wrong passwords. Wait 15 minutes and try again.", 429
            elif stored and check_password_hash(stored, request.form.get("password", "")):
                db().execute("DELETE FROM login_failures WHERE ip = %s", (ip,))
                session.clear()
                session["ok"] = True
                session.permanent = True
                return redirect(url_for("log"))
            else:
                db().execute("INSERT INTO login_failures (ip) VALUES (%s)", (ip,))
                error, status = "That password isn't right.", 401
        return render_template("login.html", error=error), status

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    def form_page(activity, errors, editing=None):
        return render_template(
            "log.html", activity=activity, errors=errors, editing=editing,
            activities=[] if editing else all_activities(), kinds=progress.KINDS,
            first=progress.START, last=min(today(), progress.END),
            open=today() >= progress.START), (400 if errors else 200)

    @app.route("/log", methods=["GET", "POST"])
    @login_required
    def log():
        blank = {"activity_date": min(max(today(), progress.START), progress.END),
                 "kind": progress.KINDS[0], "distance_km": "", "minutes": "", "note": ""}
        if request.method == "GET":
            return form_page(blank, [])
        values, errors = read_activity_form(request.form)
        if errors:
            return form_page(values, errors)
        db().execute(
            "INSERT INTO activities (activity_date, kind, distance_km, minutes, note)"
            " VALUES (%(activity_date)s, %(kind)s, %(distance_km)s, %(minutes)s, %(note)s)", values)
        flash("Activity saved.")
        return redirect(url_for("log"))

    @app.route("/log/<int:activity_id>", methods=["GET", "POST"])
    @login_required
    def edit(activity_id):
        row = get_activity(activity_id)
        if request.method == "GET":
            return form_page(row, [], editing=activity_id)
        values, errors = read_activity_form(request.form)
        if errors:
            return form_page(values, errors, editing=activity_id)
        db().execute(
            "UPDATE activities SET activity_date = %(activity_date)s, kind = %(kind)s,"
            " distance_km = %(distance_km)s, minutes = %(minutes)s, note = %(note)s"
            " WHERE id = %(id)s", {**values, "id": activity_id})
        flash("Changes saved.")
        return redirect(url_for("log"))

    @app.post("/log/<int:activity_id>/delete")
    @login_required
    def delete(activity_id):
        db().execute("DELETE FROM activities WHERE id = %s", (activity_id,))
        flash("Activity deleted.")
        return redirect(url_for("log"))

    @app.get("/update")
    @login_required
    def update():
        now, day = today(), chosen_day()
        text = caption = None
        if now >= progress.START:
            activities, targets = all_activities(), app.config["TARGETS"]
            links = app.config["SITE_URL"], app.config["JUSTGIVING_URL"]
            text = progress.whatsapp_update(activities, targets, day, *links)
            caption = progress.caption(activities, targets, day, app.config["DEDICATED_TO"], *links)
        return render_template("update.html", text=text, caption=caption, day=day,
                               first=progress.START, last=min(now, progress.END),
                               share_url="https://wa.me/?text=" + quote(text or "", safe=""))

    @app.get("/update/picture")
    @login_required
    def update_picture():
        if today() < progress.START:
            abort(404)
        day = chosen_day()
        png = picture.render(all_activities(), app.config["TARGETS"], day,
                             app.config["PERSON_NAME"], app.config["DEDICATED_TO"],
                             app.config["SITE_URL"])
        return Response(png, mimetype="image/png", headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'inline; filename="doddie-aid-day-{day.day:02}.png"'})


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Create the tables. Safe to run again; existing data is kept."""
        db().execute((Path(app.root_path) / "schema.sql").read_text())
        click.echo("Database ready.")

    @app.cli.command("hash-password")
    @click.password_option()
    def hash_password(password):
        """Print the PASSWORD_HASH value for .env."""
        click.echo(generate_password_hash(password))
