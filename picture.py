"""Draws the daily share picture as a PNG. No Flask or database here."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import facts
import progress

WIDTH, HEIGHT, MARGIN = 1080, 1350, 64
NAVY, GOLD, MIST, PAPER, SLATE = "#0b2545", "#ffc72c", "#dfe9f2", "#f7fafc", "#4a5f78"
FONTS = Path(__file__).parent / "static" / "fonts"
SLAB = "alfa-slab-one-latin-400-normal.woff2"
REGULAR = "atkinson-hyperlegible-latin-400-normal.woff2"
BOLD = "atkinson-hyperlegible-latin-700-normal.woff2"


@lru_cache
def font(name, size):
    return ImageFont.truetype(FONTS / name, size)


def tartan(width, height, tile):
    """The same sett as the pattern in index.html, `tile` pixels to a repeat."""
    image = Image.new("RGB", (width, height), "#1d5fa8")
    bands = [(14, 30, "#0b2545", .55), (62, 12, "#0b2545", .55),
             (27, 4, "#ffc72c", .9), (86, 3, "#ffffff", .75)]
    for start, size, colour, opacity in bands:
        for vertical in (True, False):
            mask = Image.new("L", (width, height), 0)
            draw = ImageDraw.Draw(mask)
            for origin in range(0, width if vertical else height, tile):
                a = origin + round(start * tile / 100)
                b = a + max(round(size * tile / 100), 1) - 1
                draw.rectangle((a, 0, b, height) if vertical else (0, a, width, b),
                               fill=round(opacity * 255))
            image.paste(colour, (0, 0), mask)
    return image


def fitted(text, name, size, width):
    """The font at `size`, or smaller if `text` would not fit on one line."""
    while size > 20 and font(name, size).getlength(text) > width:
        size -= 2
    return font(name, size)


def wrap(text, face, width):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if face.getlength(longer) <= width or not lines[-1]:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def paragraph(draw, text, box, name, size, fill):
    """Writes `text` in `box` (left, top, right, bottom), shrinking it until it fits."""
    left, top, right, bottom = box
    while True:
        face, leading = font(name, size), round(size * 1.28)
        lines = wrap(text, face, right - left)
        if len(lines) * leading <= bottom - top or size <= 24:
            break
        size -= 2
    for n, line in enumerate(lines):
        draw.text((left, top + n * leading), line, font=face, fill=fill)


def render(activities, targets, day, name="", dedicated_to="Doddie", site_url=""):
    """PNG bytes showing progress up to the end of `day`."""
    seen = [a for a in activities if a["activity_date"] <= day]
    done = progress.total_km(seen)
    inner = WIDTH - 2 * MARGIN
    image = Image.new("RGB", (WIDTH, HEIGHT), MIST)
    draw = ImageDraw.Draw(image)

    # Heading and the total
    draw.rectangle((0, 0, WIDTH, 560), fill=NAVY)
    image.paste(tartan(WIDTH, 84, 84), (0, 0))
    draw.rectangle((0, 84, WIDTH, 91), fill=GOLD)
    title = f"{name}’s Doddie Aid 2027" if name else "Doddie Aid 2027"
    draw.text((MARGIN, 168), title, font=fitted(title, SLAB, 54, inner), fill="white", anchor="ls")
    dedication = f"{progress.fmt(targets.total)} km in January, for {dedicated_to}"
    draw.text((MARGIN, 226), dedication, font=fitted(dedication, REGULAR, 40, inner),
              fill="white", anchor="ls")
    total = f"{progress.fmt(done)} km"
    draw.text((MARGIN, 404), total, font=fitted(total, SLAB, 168, inner), fill=GOLD, anchor="ls")
    left = targets.total - done
    status = (f"so far, {progress.fmt(left)} km to go" if left > 0
              else f"so far. {progress.fmt(targets.total)} km target reached!")
    draw.text((MARGIN, 464), status, font=fitted(status, BOLD, 44, inner), fill="white",
              anchor="ls")
    draw.rectangle((MARGIN, 494, WIDTH - MARGIN, 525), fill="#29415f")
    share = min(float(done / targets.total), 1) if targets.total else 1
    if share:
        draw.rectangle((MARGIN, 494, MARGIN + max(round(inner * share), 8) - 1, 525), fill=GOLD)

    # January so far, one square a day
    size, gap, top = 62, 6, 596
    for row, week in enumerate(progress.calendar(seen, targets, day)):
        for column, cell in enumerate(week):
            if not cell:
                continue
            x, y = MARGIN + column * (size + gap), top + row * (size + gap)
            draw.rectangle((x, y, x + size - 1, y + size - 1), fill=PAPER)
            filled = round(size * cell["fill"] / 100)
            if filled:
                cloth = tartan(size, size, size).crop((0, size - filled, size, size))
                image.paste(cloth, (x, y + size - filled))
            else:
                draw.text((x + size / 2, y + size / 2), str(cell["date"].day),
                          font=font(REGULAR, 28), fill=SLATE, anchor="mm")
            if cell["is_today"]:
                draw.rectangle((x - 4, y - 4, x + size + 3, y + size + 3), outline=NAVY, width=4)

    # The day itself
    x = MARGIN + 7 * (size + gap) + 44
    width = WIDTH - MARGIN - x
    amount = progress.day_amount(seen, day)
    plan = progress.describe_difference(progress.difference(seen, targets, day)).capitalize()
    day_target = f"Target for the day: {progress.fmt(targets.on(day))} km"
    for y, text, face, start in [
            (640, f"Day {day.day} of {len(progress.DAYS)}", SLAB, 46),
            (690, progress.day_name(day), REGULAR, 36),
            (784, amount, SLAB, 68),
            (838, day_target, REGULAR, 36),
            (912, plan, BOLD, 38)]:
        draw.text((x, y), text, font=fitted(text, face, start, width), fill=NAVY, anchor="ls")

    # Fact
    draw.rectangle((0, 966, WIDTH, 1230), fill=PAPER)
    draw.rectangle((0, 966, 13, 1230), fill=GOLD)
    draw.text((MARGIN, 1018), "Did you know?", font=font(SLAB, 38), fill=NAVY, anchor="ls")
    paragraph(draw, facts.for_day(day), (MARGIN, 1038, WIDTH - MARGIN, 1222), REGULAR, 44, NAVY)

    # Where to go
    draw.rectangle((0, 1230, WIDTH, HEIGHT), fill=GOLD)
    address = site_url.split("://")[-1]
    call = f"Follow and donate: {address}" if address else "Please donate if you can"
    draw.text((WIDTH / 2, 1290), call, font=fitted(call, BOLD, 50, inner), fill=NAVY, anchor="mm")

    out = BytesIO()
    image.save(out, "PNG", optimize=True)
    return out.getvalue()
