# Doddie Aid 2027

A small website for logging a Doddie Aid challenge (1 to 31 January 2027) and letting
people follow along. It uses Flask, gunicorn and PostgreSQL.

- `/` is public: total, plan, a day-by-day calendar and the activities.
- `/log` adds, edits and deletes activities. It needs the password.
- `/update` makes the daily WhatsApp picture and message. It needs the password.
- `/healthz` returns `ok` when the site and its database are working.

## Set up

```sh
python3 -m venv venv
venv/bin/pip install -r requirements.txt
createdb doddie
cp .env.example .env
venv/bin/flask --app app hash-password   # paste the result into PASSWORD_HASH
```

Fill in the rest of `.env`, then create the tables and start the site:

```sh
set -a; . ./.env; set +a
venv/bin/flask --app app init-db
venv/bin/gunicorn --bind 127.0.0.1:5000 wsgi:app
```

`init-db` is safe to run again and keeps existing data.

The app trusts the `CF-Connecting-IP` header to limit password guesses, so keep it bound to
`127.0.0.1` behind Cloudflare Tunnel.

## Test

The tests erase the database they use, so its name must end in `_test`.

```sh
venv/bin/pip install -r requirements-dev.txt
createdb doddie_test
venv/bin/pytest
```

Targets are set by `WEEKDAY_TARGET_KM` and `WEEKEND_TARGET_KM`. Every logged distance counts
towards the total, whatever the activity.

The name, heading and links shown on the page come from `.env`; see `.env.example`.
Facts about MND on the main page come from My Name'5 Doddie Foundation and the NHS. The daily
facts on the WhatsApp picture are in `facts.py`, each with its source.

Fonts in `static/fonts` are under the SIL Open Font Licence or the licence beside them.
