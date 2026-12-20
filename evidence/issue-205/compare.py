"""Compose unmodified installed viewport captures at a common scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

shots = Path(__file__).parent / "installed-screens"
font = ImageFont.truetype("segoeui.ttf", 14)
title = ImageFont.truetype("seguisb.ttf", 20)
pairs = [
    ("setup", "First setup", "setup", "First setup"),
    ("confirm", "Permanent choice confirmation", "confirm", "Setup confirmation"),
    ("ready", "Ready Settings", "ready", "Ready Settings with replacement"),
    ("repair", "Protected repair", "replacement", "Replacement"),
    ("compact", "Compact setup", "compact", "Compact setup"),
    (None, None, "rollback", "Rollback confirmation"),
]


def compare(rows, heading, filename, width):
    scale = width / 1440
    sizes = [round((900 if row[0] == "compact" else 1000) * scale) for row in rows]
    canvas = Image.new("RGB", (104 + 2 * width, 104 + sum(h + 56 for h in sizes)), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((40, 40), heading, "black", font=title)
    y = 88
    for (left, ltext, right, rtext), height in zip(rows, sizes):
        for column, (edition, name, label) in enumerate([("edge", left, ltext), ("flex", right, rtext)]):
            if not name:
                continue
            image = Image.open(shots / f"{edition}-{name}.png").convert("RGB")
            image = image.resize((round(image.width * scale), height), Image.Resampling.LANCZOS)
            x = 40 + column * (width + 24)
            product = "Edge Flex" if column else "Edge"
            draw.text((x, y), f"{product} · {label}", "black", font=font)
            draw.rectangle((x-1, y+31, x+image.width, y+32+height), outline="#e0e0e0")
            canvas.paste(image, (x, y+32))
        y += height + 56
    canvas.save(shots / filename)


compare([pairs[2]], "Face recognition in Settings", "settings.png", 1440)
compare(pairs, "SentriFace Edge and Edge Flex · Installed Windows applications", "contact.png", 648)
