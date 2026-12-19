import math

import pygame as pg

from .ui import GOLD, INK, MILK, MINT

STORIES = {
    "targ": (
        "Zapasy na wielki rejs",
        "day",
        "shop",
        "W porcie pachnie jabłkami. Tosia szykuje zapasy!",
        "Sprawdź listę i włóż owoce do koszyka.",
        "Potem zważ paczkę i zapłać monetami.",
    ),
    "poczta": (
        "Listy na wietrze",
        "sea",
        "letter",
        "Wiatr porwał listy i pomieszał sylaby!",
        "Połącz sylaby w imię zwierzątka.",
        "Poprowadź łódkę rzeką do adresata.",
    ),
    "latarnia": (
        "Światełko w ciemności",
        "night",
        "tower",
        "Prąd potrzebuje drogi od baterii przez żarówkę i z powrotem.",
        "Dotknij niebieskich pól i połącz przewody.",
        "Baw się na ekranie. Nie dotykaj prawdziwych przewodów.",
    ),
}
TOTAL = {"targ": 6, "poczta": 6, "latarnia": 5}
PRIZES = {"targ": "Perła", "poczta": "Konik morski", "latarnia": "Korona"}


def intro(a, u):
    title, bg, icon, line, first, last = STORIES[a.key]
    u.bg(bg)
    u.button("@home", 51, 49, icon="home")
    if a.sound.ok and a.sound.level("voice"):
        u.button("repeat", 969, 49, icon="sound")
    u.text(title, 512, 50, 43, MILK, 790, 4)
    if a.key == "latarnia":
        pg.draw.polygon(u.screen, "#ffdf84", [(759, 168), (0, 128), (0, 225)])
    for i in range(9):
        u.pic("star", 300 + i * 54, 157 + 29 * math.sin(i + u.t), 22 + i % 3 * 9)
    u.pic("otter", 230, 210, 210)
    u.pic(icon, 763, 203 + 6 * math.sin(u.t * 2), 212)
    u.pic("boat", 503, 229 + 7 * math.sin(u.t * 2), 155)
    u.panel(512, 397, 892, 170)
    u.text(line, 512, 350, 29, INK, 846)
    u.text(first, 512, 401, 26, "#246b82", 846)
    u.text(last, 512, 444, 26, "#246b82", 846)
    u.button("begin", 512, 539, 301, 75, "Zaczynamy!", "play", GOLD, 28)


def port(a, u):
    u.bg("harbour")
    u.text("Zatoka skarbów", 512, 49, 43, MILK, 620, 4)
    u.button("@home", 51, 49, icon="home")
    for key, info in a.catalog.items():
        if info["builtin"] and info.get("prize_book") and key in a.store.decor:
            u.button(
                "@start:" + key + "#prizes",
                887,
                47,
                237,
                68,
                info["prize_book"],
                info["image"],
                GOLD,
                22,
            )
            break
    u.hit("place", 512, 288, 1000, 330)
    earned = 0
    for i, key in enumerate(STORIES):
        if key not in a.catalog:
            continue
        x = 185 + i * 327
        n = len(a.store.stats.get(key, {}).get("done", []))
        goal = TOTAL[key]
        prize = key + "-prize" if n >= goal else a.catalog[key]["image"]
        u.panel(x, 156, 306, 124, MINT if n >= goal else MILK)
        u.hit("@start:" + key, x, 156, 306, 124)
        u.pic(prize, x - 102, 144, 76)
        u.text(a.catalog[key]["title"], x + 39, 121, 22, width=211)
        u.text(
            PRIZES[key] + "!"
            if n >= goal
            else (f"Ozdoba • {n}/3" if n < 3 else f"{PRIZES[key]} • {n}/{goal}"),
            x + 39,
            154,
            20,
            "#246b82",
            190,
        )
        for j in range(goal):
            u.pic(
                "star" if j < n else "coin",
                x + (j - (goal - 1) / 2) * 41,
                194,
                35 if j < n else 17,
            )
        if n >= goal:
            earned += 1
    if not a.store.decor:
        u.pic("boat", 350, 345 + 5 * math.sin(2 * u.t), 173)
        u.pic("otter", 646, 327, 154)
        for i, k in enumerate(STORIES):
            u.pic(k + "-prize", 447 + 60 * i, 304 + 8 * math.sin(u.t + i), 56)
    elif earned == 3:
        for i in range(15):
            u.pic("star", 100 + i * 59, 247 + 15 * math.sin(u.t * 2 + i), 24)
    for key, pos in a.store.decor.items():
        if key in a.catalog:
            x, y = pos
            y = max(264, min(393, y))
            pg.draw.ellipse(u.screen, "#67d0dc", (x - 54, y + 31, 108, 19))
            u.pic(a.catalog[key]["image"], x, y + 3 * math.sin(u.t * 2 + x), 98)
    keys = [key for key in a.store.decor if key in a.catalog]
    start = a.pages(u, len(keys), 4, 453)
    for i, key in enumerate(keys[start : start + 4]):
        u.button(
            "decor:" + key,
            73 + i * 106,
            539,
            94,
            89,
            icon=a.catalog[key]["image"],
            fill=GOLD if a.selected == key else MILK,
        )
    if a.selected:
        u.button("done", 514, 536, icon="check", fill=MINT)
    if len(keys) <= 4:
        u.text(
            "Dotknij wody, aby ustawić ozdobę"
            if a.selected
            else "Wybierz kartę • 3 gwiazdki dają ozdobę i trudniejsze zadania"
            if any(len(a.store.stats.get(k, {}).get("done", [])) < 3 for k in STORIES)
            else "Cała kolekcja jest twoja! Brawo!"
            if earned == 3
            else "Zapełnij każdą kartę, aby zdobyć trzy skarby!",
            512,
            456,
            23,
            MILK,
            970,
            3,
        )
    u.button("@list", 682, 536, 228, 72, "Wszystkie gry", "grid")
    if a.extra():
        u.button("@new", 910, 536, 200, 72, "Nowe przygody", "star", GOLD)
