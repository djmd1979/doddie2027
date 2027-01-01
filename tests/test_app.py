import os
import re
from datetime import date
from decimal import Decimal
from io import BytesIO

import psycopg
import pytest
from PIL import Image
from werkzeug.security import generate_password_hash

import facts
import picture
import progress
from app import create_app

URL = os.environ.get("TEST_DATABASE_URL", "postgresql:///doddie_test")
if not psycopg.conninfo.conninfo_to_dict(URL).get("dbname", "").endswith("_test"):
    raise RuntimeError("Tests erase data, so TEST_DATABASE_URL must name a database ending in _test.")
TARGETS = progress.Targets(Decimal("5"), Decimal("2.5"))


@pytest.fixture
def app():
    app = create_app({"DATABASE_URL": URL, "SECRET_KEY": "test", "TODAY": date(2027, 1, 5),
                      "PASSWORD_HASH": generate_password_hash("correct"), "TARGETS": TARGETS,
                      "SITE_URL": "https://example.test", "PERSON_NAME": "Sam",
                      "JUSTGIVING_URL": "https://example.test/give",
                      "SESSION_COOKIE_SECURE": False})
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    with psycopg.connect(URL) as conn:
        conn.execute("TRUNCATE activities, login_failures RESTART IDENTITY")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, path, page="/login", **data):
    token = re.search(r'name="csrf" value="([^"]+)"', client.get(page).text).group(1)
    return client.post(path, data={"csrf": token, **data})


@pytest.fixture
def don(client):
    assert post(client, "/login", password="correct").status_code == 302
    return client


def add(client, **changes):
    data = {"activity_date": "2027-01-04", "kind": "Running", "distance_km": "5.2",
            "minutes": "31", "note": "Cold & wet", **changes}
    return post(client, "/log", page="/log", **data)


def test_target_is_130_km():
    assert TARGETS.total == 130
    assert TARGETS.through(date(2027, 1, 3)) == 10  # Friday, Saturday, Sunday


def test_public_page_shows_logged_activity(don, app):
    assert add(don).status_code == 302
    page = app.test_client().get("/").text
    assert "5.2 km so far, 124.8 to go" in page
    assert "Cold &amp; wet" in page
    assert "9.8 km behind plan" in page  # 15 km planned by the end of 4 January
    assert "Edit" not in page


def test_before_and_after_the_challenge(app):
    app.config["TODAY"] = date(2026, 12, 30)
    assert "2 days to go" in app.test_client().get("/").text
    app.config["TODAY"] = date(2027, 2, 2)
    page = app.test_client().get("/").text
    assert "0 km covered" in page and "Finished 130 km behind plan" in page


def test_dedication_and_official_link(app):
    page = app.test_client().get("/").text
    assert "130 km in January, for Doddie</h1>" in page
    app.config["DEDICATED_TO"] = "Doddie & Gran"
    page = app.test_client().get("/").text
    assert "130 km in January, for Doddie &amp; Gran</h1>" in page
    assert "Join in with Doddie Aid 2027" in page


@pytest.mark.parametrize("path", ["/log", "/log/1", "/update", "/update/picture"])
def test_private_pages_need_login(client, path):
    assert client.get(path).headers["Location"] == "/login"


def test_writes_need_login_and_csrf(client, don):
    assert client.post("/log", data={"distance_km": "5"}).status_code == 400
    other = don.application.test_client()
    assert post(other, "/log/1/delete").headers["Location"] == "/login"


def test_login_is_throttled_per_address(client):
    for _ in range(10):
        assert post(client, "/login", password="nope").status_code == 401
    assert post(client, "/login", password="correct").status_code == 429
    client.environ_base["HTTP_CF_CONNECTING_IP"] = "192.0.2.7"
    assert post(client, "/login", password="correct").status_code == 302


@pytest.mark.parametrize("changes, message", [
    ({"activity_date": "2027-01-06"}, "today or an earlier date"),
    ({"activity_date": "2026-12-31"}, "1 to 31 January"),
    ({"activity_date": "soon"}, "valid date"),
    ({"kind": "Napping"}, "Choose an activity"),
    ({"distance_km": "NaN"}, "number of kilometres"),
    ({"distance_km": "-1"}, "number of kilometres"),
    ({"distance_km": "0.001", "minutes": ""}, "a distance, a time or both"),
    ({"minutes": "1.5"}, "whole minutes"),
])
def test_bad_entries_are_refused(don, changes, message):
    response = add(don, **changes)
    assert response.status_code == 400 and message in response.text
    assert "Nothing logged yet" in don.get("/").text


def test_edit_and_delete(don):
    add(don)
    post(don, "/log/1", page="/log/1", activity_date="2027-01-05", kind="Walking",
         distance_km="3", minutes="", note="")
    assert "3 km so far" in don.get("/").text
    post(don, "/log/1/delete", page="/log/1")
    assert "Nothing logged yet" in don.get("/").text
    assert don.get("/log/1").status_code == 404


def test_update_covers_yesterday_and_total(don):
    add(don)
    add(don, kind="Walking", distance_km="1", minutes="")
    add(don, activity_date="2027-01-01", distance_km="10", minutes="")
    add(don, activity_date="2027-01-05", distance_km="7", minutes="")  # today: not in the update
    text = don.get("/update").text
    for part in ["day 4 of 31", "Monday 4 January", "Running: 5.2 km, 31 min", "Walking: 1 km",
                 "Day total: 6.2 km (target 5 km) ✅", "Total so far: 16.2 km of 130 km (12%)",
                 "1.2 km ahead of plan", "For more info: https://example.test", "https://wa.me/?text=%2A"]:
        assert part in text
    assert "day 1 of 31" in don.get("/update?day=2027-01-01").text


def test_log_page_leads_to_picture_for_latest_day(don):
    assert "Make a picture" not in don.get("/log").text
    add(don, activity_date="2027-01-05")
    assert 'href="/update?day=2027-01-05"' in don.get("/log").text
    assert 'src="/update/picture?day=2027-01-05"' in don.get("/update?day=2027-01-05").text


def test_picture_is_a_private_png_that_changes_with_the_day(don):
    add(don)
    first, second = (don.get(f"/update/picture?day=2027-01-0{d}") for d in (3, 4))
    assert first.mimetype == "image/png" and "no-store" in first.headers["Cache-Control"]
    assert "doddie-aid-day-04.png" in second.headers["Content-Disposition"]
    assert Image.open(BytesIO(second.data)).size == (1080, 1350)
    assert first.data != second.data
    assert don.get("/update/picture?day=2027-01-20").data == second.data  # future: usual day


def test_no_picture_before_the_start(don):
    don.application.config["TODAY"] = date(2026, 12, 31)
    assert don.get("/update/picture").status_code == 404


def test_messages_link_only_to_the_site(don):
    add(don, activity_date="2027-01-01", distance_km="5.02")
    page = don.get("/update?day=2027-01-01").text
    for part in ["*Day 1 of 31: 5.02 km so far.*", "For more info: https://example.test<"]:
        assert part in page
    assert "https://example.test/give" not in page
    add(don)
    assert "Day 4 of 31: 5.2 km, making 10.22 km so far." in don.get("/update").text
    add(don, activity_date="2027-01-05", distance_km="", minutes="30")
    assert "Day 5 of 31: 30 min, making" in don.get("/update?day=2027-01-05").text


def test_every_day_has_its_own_fact_that_fits():
    assert len({facts.for_day(d) for d in progress.DAYS}) == len(facts.FACTS) == 31
    face = picture.font(picture.REGULAR, 36)  # the smallest size that reads well on a phone
    for day in progress.DAYS:
        lines = picture.wrap(facts.for_day(day), face, picture.WIDTH - 2 * picture.MARGIN)
        assert len(lines) * 36 * 1.28 <= 184, day


@pytest.mark.parametrize("km", ["0", "130", "500"])
def test_picture_copes_with_extremes(km):
    done = [{"activity_date": progress.START, "kind": "Running", "distance_km": Decimal(km),
             "minutes": 30}]
    assert picture.render(done, TARGETS, progress.END, "A" * 60, "B" * 90).startswith(b"\x89PNG")


def test_health_check(client):
    assert client.get("/healthz").text == "ok"
