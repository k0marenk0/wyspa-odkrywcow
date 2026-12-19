"""Mechanisms on the workbench, in local coordinates (700 x 350).
Forces are ratios in an ideal, frictionless model. The lab runs separately.
"""

from functools import lru_cache
from itertools import product

NAMES = (
    "Pochylnie",
    "Dźwignie",
    "Kołowroty",
    "Koła i osie",
    "Dźwigi",
    "Zębatki",
    "Energia",
)
REWARDS = ("Rampa", "Huśtawka", "Studnia", "Wózek", "Dźwig", "Młyn", "Elektrownia")
LENGTHS = (6, 6, 8, 7, 7, 7, 8)
CHAPTERS = [list(range(sum(LENGTHS[:i]), sum(LENGTHS[: i + 1]))) for i in range(7)]
ORDER = [(c, n) for c, count in enumerate(LENGTHS) for n in range(count)]
PARTS = {
    "short": "Krótka",
    "long": "Długa",
    "box": "Skrzynia",
    "ball": "Piłka",
    "barrel": "Beczka",
    "beam": "Deska",
    "pivot": "Podpora",
    "rock": "Kamień",
    "bear": "Miś",
    "big": "Duży miś",
    "gate": "Brama",
    "frame": "Stojak",
    "shaft": "Wałek",
    "cord": "Lina",
    "bucket": "Wiadro",
    "handle": "Korba",
    "arm": "Długa korba",
    "hook": "Hak",
    "axle": "Osie",
    "wheel": "Małe koło",
    "tire": "Duże koło",
    "base": "Platforma",
    "mast": "Maszt",
    "pulley": "Stały",
    "double": "Ruchomy",
    "weight": "Balast",
    "pinion": "Mała zębatka",
    "cog": "Duża zębatka",
    "wind": "Wiatrak",
    "water": "Turbina",
    "sun": "Panel",
    "battery": "Bateria",
    "wire": "Przewód",
    "motor": "Silnik",
    "lamp": "Lampka",
    "ramp": "Pochylnia",
    "bridge": "Most",
    "fan": "Wentylator",
    "boat": "Łódka",
    "car": "Auto",
    "switch": "Przycisk",
    "magnet": "Magnes",
    "lever": "Huśtawka",
    "link": "Bez bloczka",
    "rope": "Sznur",
    "spring": "Odbijak",
    "bar": "Belka",
    "cart": "Wózek",
}


# Full specification for each chapter. Fixed pieces are already on the bench.
class Plan:
    def __init__(self, index):
        c, n = ORDER[index]
        self.c, self.n = c, n
        self.fixed = {}
        self.slots = {}
        self.points = {}

        def add(key, x, y, options, fixed=False):
            if fixed:
                self.fixed[key] = options.split()[0]
            else:
                self.slots[key] = options.split()
                self.points[key] = [(x, y)]

        if c == 0:
            two = n in (4, 5)
            add(
                "slope",
                226 if two else 344,
                243 if two else 201,
                "long" if n < 2 or n == 4 else "short long",
            )
            if two:
                add("slope2", 465, 146, "long" if n == 4 else "short long")
            add(
                "cargo",
                547 if n in (1, 4) else 88,
                61 if n in (1, 4) else 245,
                ("box", "barrel", "box", "barrel", "ball", "box")[n],
                n == 0,
            )
        elif c == 1:
            add("beam", 350, 191, "beam", n == 1)
            add("support", 350, 251, "pivot", n == 0)
            if n > 0:
                self.points["support"] = [(270, 251), (350, 251), (430, 251)]
            if n in (2, 3):
                add("left", 110, 136, "bear")
            add(
                "right",
                590,
                136,
                ("rock", "rock", "bear", "big", "gate", "rock")[n],
                n in (0, 1),
            )
        elif c == 2:
            add("frame", 239, 190, "frame", n not in (2, 4, 7))
            add("shaft", 328, 91, "shaft", n in (0, 1, 3, 5))
            add("handle", 500, 91, "handle arm" if n >= 5 else "handle", n in (1, 3))
            add("cord", 350, 187, "cord", n in (0, 2, 5))
            add("cargo", 350, 267, "hook" if n == 6 else "bucket", n in (0, 2, 5))
        elif c == 3:
            add("base", 330, 179, "base", n != 6)
            add("axle", 330, 247, "axle", n not in (1, 5, 6))
            for i, k in enumerate(("rear", "front")):
                add(
                    k,
                    203 + i * 254,
                    244,
                    "wheel" if n in (1, 4) else "wheel tire",
                    i == 0 and n == 0,
                )
            add("cargo", 330, 122, "box", n < 4)
            if n >= 4:
                self.points["cargo"] = [(180, 122), (330, 122), (480, 122)]
        elif c == 4:
            add("mast", 275, 184, "mast", n != 6)
            add("block", 445, 67, "pulley", n in (1, 2, 3))
            add("cord", 449, 152, "cord", n in (2, 3))
            add("hook", 520, 267, "hook", n in (0, 2, 4))
            add("weight", 119, 117, "weight", n not in (3, 5, 6))
            if n in (2, 4, 5, 6):
                add("lower", 530, 191, "link double")
        elif c == 5:
            self.gears = 3 if n in (1, 4, 5, 6) else 2
            for i in range(self.gears):
                add(
                    "g" + str(i),
                    350 + 135 * (i - (self.gears - 1) / 2),
                    185,
                    "pinion" if n < 2 else "cog pinion",
                    n < 2 and i != 1,
                )
        else:
            add("source", 141, 183, "wind water sun battery")
            add("wire", 351, 204, "wire")
            add("consumer", 541, 213, "lamp motor")
            self.device = (
                "lamp",
                "lamp",
                "boat",
                "lamp",
                "fan",
                "car",
                "bridge",
                "lamp",
            )[n]
            self.weather = (
                "Wiatr",
                "Nurt rzeki",
                "Słońce",
                "Spokojna noc",
                "Słońce",
                "Jaskinia",
                "Nurt rzeki",
                "Noc i wiatr",
            )[n]
        self.tray = list(
            dict.fromkeys(t for options in self.slots.values() for t in options)
        )
        self.solutions = []
        for items in product(
            *[
                [(t, j) for t in tokens for j in range(len(self.points[k]))]
                for k, tokens in self.slots.items()
            ]
        ):
            arrangement = dict(zip(self.slots, items))
            if self.assess(arrangement)[0]:
                self.solutions.append(arrangement)
        if not self.solutions:
            raise ValueError(index)

    def merged(self, placed):
        return {**self.fixed, **{k: v[0] for k, v in placed.items()}}

    def hint(self, placed):
        solution = min(
            self.solutions,
            key=lambda row: sum(placed.get(k) != v for k, v in row.items()),
        )
        return next(((k, *v) for k, v in solution.items() if placed.get(k) != v), None)

    def assess(self, placed):
        """Result, observation and relative effort (None if not a force task)."""
        m = self.merged(placed)
        n = self.n
        effort = None
        ok = True
        if self.c == 0:
            heights = (152, 152, 152, 205, 96, 96)
            minimum = heights[n]
            length = min(
                (260 if n >= 4 else 488) if t == "long" else (155 if n >= 4 else 185)
                for k, t in m.items()
                if k.startswith("slope")
            )
            effort = min(1, minimum / length)
            ok = length >= minimum and (n not in (2, 5) or effort < 0.5)
            msg = (
                "Dłuższa droga, mniej siły."
                if ok
                else "Deska nie sięga. Użyj dłuższej."
                if length < minimum
                else "Za stromo. Zmień na długą deskę."
            )
        elif self.c == 1:
            j = placed.get("support", ("", 1))[1]
            weight = (1, 2, 1, 2, 2, 2)[n]
            effort = weight * (3 - (j - 1)) / (3 + (j - 1))
            ok = effort == 1 if n in (2, 3) else effort <= 1
            msg = (
                ("Równowaga!" if n in (2, 3) else "Ciężar w górze!")
                if ok
                else (
                    "Przesuń podporę w prawo."
                    if effort > 1
                    else "Przesuń podporę w lewo."
                )
            )
            effort = min(1, effort * 0.45)
        elif self.c == 2:
            effort = (1 if n >= 5 else 0.5) * (0.5 if m["handle"] == "arm" else 1)
            ok = effort <= 0.5
            msg = (
                "Wałek obraca się z korbą." if ok else "Za ciężko. Wybierz długą korbę."
            )
        elif self.c == 3:
            big = m["front"] == "tire"
            if m["rear"] != m["front"]:
                ok = False
                msg = "Koła mają różne rozmiary."
            elif big and n in (3, 6):
                ok = False
                msg = "Za wysoko! Użyj małych kół."
            elif not big and n in (2, 5):
                ok = False
                msg = "Na wyboje weź duże koła."
            elif placed.get("cargo", ("", 1))[1] != 1:
                ok = False
                msg = "Ustaw skrzynię pośrodku."
            else:
                msg = "Wózek jedzie równo!"
        elif self.c == 4:
            double = m.get("lower") == "double"
            effort = (1 if n in (2, 5, 6) else 0.5) / (2 if double else 1)
            ok = effort <= 0.5 and not (n == 4 and double)
            msg = (
                (
                    "Dwa odcinki liny dzielą ciężar."
                    if double
                    else "Ciągniesz w dół, hak idzie w górę."
                )
                if ok
                else (
                    "Lina za krótka. Zostaw sam hak."
                    if double
                    else "Za ciężko. Dodaj ruchomy bloczek."
                )
            )
        elif self.c == 5:
            ratio = radius(m["g0"]) / radius(m["g" + str(self.gears - 1)])
            desired = (1, 1, 2, 0.5, 1, 2, 0.5)[n]
            ok = ratio == desired
            msg = (
                (
                    "Ta sama prędkość."
                    if ratio == 1
                    else "Prawe jest dwa razy szybsze."
                    if ratio > 1
                    else "Prawe jest dwa razy wolniejsze."
                )
                if ok
                else (
                    "Takie same koła na końcach."
                    if desired == 1
                    else "Duże po lewej, małe po prawej."
                    if desired > 1
                    else "Małe po lewej, duże po prawej."
                )
            )
        else:
            source = (
                "wind",
                "water",
                "sun",
                "battery",
                "sun",
                "battery",
                "water",
                "wind",
            )[n]
            ok = m["source"] == source and m["consumer"] == (
                "lamp" if self.device == "lamp" else "motor"
            )
            msg = (
                "Energia dociera do celu!"
                if ok
                else (
                    "Potrzebne źródło • " + PARTS[source]
                    if m["source"] != source
                    else "Wymień urządzenie po prawej."
                )
            )
        return ok, msg, effort


def radius(t):
    return 64 if t == "cog" else 32


@lru_cache(maxsize=49)
def plan(index):
    return Plan(index)
