"""Challenge dates, targets, totals and the WhatsApp update. No Flask or database here."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

START = date(2027, 1, 1)
END = date(2027, 1, 31)
DAYS = [START + timedelta(days=n) for n in range((END - START).days + 1)]
KM_PER_MILE = Decimal("1.609344")

# Running and walking first; the rest are the examples Doddie Aid gives, plus a catch-all.
KINDS = ["Running", "Walking", "Cycling", "Swimming", "Dancing", "Other"]


def fmt(value):
    """12.50 -> 12.5, 5.00 -> 5"""
    text = f"{Decimal(value):.2f}"
    return text.rstrip("0").rstrip(".")


def miles(km):
    return Decimal(km) / KM_PER_MILE


def day_name(day):
    return f"{day:%A} {day.day} {day:%B}"


@dataclass(frozen=True)
class Targets:
    weekday: Decimal
    weekend: Decimal

    def on(self, day):
        return self.weekend if day.weekday() >= 5 else self.weekday

    def through(self, day):
        """Total planned distance from the start up to and including `day`."""
        return sum((self.on(d) for d in DAYS if d <= day), Decimal(0))

    @property
    def total(self):
        return self.through(END)


def total_km(activities):
    return sum((a["distance_km"] for a in activities), Decimal(0))


def day_amount(activities, day):
    """What was done on `day`: its distance, or its minutes if no distance was logged."""
    same = [a for a in activities if a["activity_date"] == day]
    km, minutes = total_km(same), sum(a["minutes"] for a in same)
    return f"{fmt(km)} km" if km or not minutes else f"{minutes} min"


def km_by_day(activities):
    totals = {d: Decimal(0) for d in DAYS}
    for a in activities:
        totals[a["activity_date"]] += a["distance_km"]
    return totals


def difference(activities, targets, day):
    """Distance ahead of (positive) or behind (negative) plan at the end of `day`."""
    done = sum((a["distance_km"] for a in activities if a["activity_date"] <= day), Decimal(0))
    return done - targets.through(day)


def describe_difference(diff):
    if diff > 0:
        return f"{fmt(diff)} km ahead of plan"
    if diff < 0:
        return f"{fmt(-diff)} km behind plan"
    return "right on plan"


def calendar(activities, targets, today):
    """Weeks of Monday-to-Sunday cells; None pads days outside the challenge."""
    totals = km_by_day(activities)
    cells = [None] * START.weekday()
    for d in DAYS:
        goal = targets.on(d)
        fraction = min(totals[d] / goal, Decimal(1)) if goal else Decimal(1)
        cells.append({
            "date": d,
            "km": totals[d],
            "goal": goal,
            "fill": round(float(fraction) * 100, 1),
            "met": totals[d] >= goal,
            "is_today": d == today,
            "future": d > today,
        })
    cells += [None] * (-len(cells) % 7)
    return [cells[i:i + 7] for i in range(0, len(cells), 7)]


def reporting_day(today):
    """The day an update covers by default: yesterday, kept inside the challenge."""
    return min(max(today - timedelta(days=1), START), END)


def whatsapp_update(activities, targets, day, site_url="", justgiving_url=""):
    todays = [a for a in activities if a["activity_date"] == day]
    done = sum((a["distance_km"] for a in activities if a["activity_date"] <= day), Decimal(0))
    day_km = sum((a["distance_km"] for a in todays), Decimal(0))
    goal = targets.on(day)

    lines = [f"*Doddie Aid: day {(day - START).days + 1} of {len(DAYS)}*", day_name(day), ""]
    for kind in KINDS:
        same = [a for a in todays if a["kind"] == kind]
        if not same:
            continue
        km = sum((a["distance_km"] for a in same), Decimal(0))
        mins = sum(a["minutes"] for a in same)
        parts = ([f"{fmt(km)} km"] if km else []) + ([f"{mins} min"] if mins else [])
        lines.append(f"{kind}: {', '.join(parts)}")
    if not todays:
        lines.append("Nothing logged for this day.")
    else:
        tick = " ✅" if day_km >= goal else ""
        lines.append(f"Day total: {fmt(day_km)} km (target {fmt(goal)} km){tick}")

    percent = int(done * 100 / targets.total) if targets.total else 100
    lines += [
        "",
        f"*Total so far: {fmt(done)} km of {fmt(targets.total)} km ({percent}%)*",
        describe_difference(done - targets.through(day)).capitalize(),
    ]
    links = []
    if site_url:
        links.append(f"Follow along: {site_url}")
    if justgiving_url:
        links.append(f"Sponsor: {justgiving_url}")
    if links:
        lines += [""] + links
    return "\n".join(lines)


def caption(activities, targets, day, dedicated_to, site_url="", justgiving_url=""):
    """The message that goes with the picture. Links in a picture can't be tapped, so they go here."""
    done = total_km(a for a in activities if a["activity_date"] <= day)
    today = [a for a in activities if a["activity_date"] == day]
    progress = f"{fmt(done)} km so far"
    if today and total_km(today) != done:
        progress = f"{day_amount(activities, day)}, making {progress}"
    lines = [
        f"*Day {day.day} of {len(DAYS)}: {progress}.*",
        "",
        f"I’m aiming for {fmt(targets.total)} km in January for {dedicated_to}, to raise money for"
        " research into motor neurone disease (MND). Every pound helps.",
    ]
    if justgiving_url:
        lines += ["", f"Donate: {justgiving_url}"]
    if site_url:
        lines += ["", f"See how I’m getting on: {site_url}"]
    return "\n".join(lines)
