"""Lokalny skład znaków obrazkowych. Do gry trafiają wyłącznie gotowe ilustracje."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def read(name):
    return json.loads(Path("builtin", name).read_text("utf8"))


icons = set("🌎🌏🎧🏆🔊🔤🎨🎁📚🌍💡⏰🥣🧁🥞💧🍓🥄🧂🌾🌻🕐👩🍳📖💌🏝⭐📅🎯")
for group in read("english/topics.json"):
    icons.add(group["icon"])
    if group["kind"] in ("animals", "weather", "plants"):
        icons.update(c[2] for c in group["cards"])
for item in read("poczta/sylaby.json"):
    icons.add(item["icon"])
for item in read("kuchnia/levels.json"):
    icons.add(item["icon"])
    icons.update(c[2] for c in item["items"])
dest = Path("assets/stamps")
dest.mkdir(exist_ok=True)
font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
for icon in sorted(icons):
    pic = Image.new("RGBA", (140, 140))
    ImageDraw.Draw(pic).text((2, 6), icon, font=font, embedded_color=True)
    if not pic.getbbox():
        raise ValueError(icon)
    pic.save(dest / f"{ord(icon):x}.png", optimize=True)
Path("builtin/kuchnia/assets/cover.png").write_bytes((dest / "1f95e.png").read_bytes())
