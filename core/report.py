"""Private per-profile learning journal. Store task labels, never voice or images."""

import hashlib
import hmac
import secrets
from datetime import date

from .ui import GOLD, MILK, MINT


def task(a):
    g = a.game
    k = a.key
    if k == "paint" or not g:
        return None
    if hasattr(g,"report_task"):
        return g.report_task()
    if k == "latarnia":
        return (
            ("Obwody" if g.level < 9 else "Bezpieczny test", f"Plansza {g.level + 1}")
            if not g.lit
            else None
        )
    if k == "targ":
        return (
            (
                ["Liczenie", "Ważenie", "Monety"][g.step],
                f"Zamówienie {g.order + 1} • cel {g.goal}",
            )
            if g.step < 3
            else None
        )
    if k == "poczta":
        return (
            ("Sylaby" if g.phase == "word" else "Trasa", f"{g.level + 1} • {g.name}")
            if g.phase != "end"
            else None
        )
    if k == "english":
        return (g.skill, g.text) if not g.echo else None
    if k == "sklep" and g.phase not in ("correct", "choose"):
        return (
            g.skill,
            f"Zadanie {g.i + 1} • {g.total if g.phase == 'sum' else g.target} zł",
        )


def note(a, event, detail=""):
    if a.testing:
        return
    pair = task(a)
    if not pair:
        return
    skill, label = pair
    name = a.catalog[a.key]["title"] + " • " + skill
    row = a.store.profile.setdefault("journal", {}).setdefault(
        name,
        dict(
            history=[], errors={}, help=0, assisted=False, attempts=0, wrong=0, solo=0
        ),
    )
    if event == "help":
        row["help"] += 1
        row["assisted"] = True
    else:
        row["attempts"] += 1
        if not event:
            row["wrong"] += 1
            reason = label + (" • " + detail if detail else "")
            row["errors"][reason] = row["errors"].get(reason, 0) + 1
        independent = bool(event and not row["assisted"])
        row["solo"] += int(independent)
        row["history"].append(
            [
                date.today().isoformat(),
                int(independent),
                label if event else reason,
                "samodzielnie" if independent else "z pomocą" if event else "błąd",
            ]
        )
        row["history"] = row["history"][-100:]
        if event:
            row["assisted"] = False


def rating(row):
    h = row["history"][-10:]
    if len(h) < 5:
        return "Za mało danych"
    score = sum(v[1] for v in h) / len(h)
    return str(1 + sum(score >= x for x in (0.2, 0.4, 0.6, 0.8, 0.95))) + " / 6"


def digest(pin, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", pin.encode(), bytes.fromhex(salt), 250000
    ).hex()


class Journal:
    def __init__(self):
        self.pin = self.first = self.notice = ""
        self.until = self.wait = 0
        self.fail = 0

    def action(self, a, k):
        if a.screen == "journal":
            if k == "prev":
                a.page = max(0, a.page - 1)
            if k == "next":
                a.page += 1
            self.until = a.time + 60
            return
        if a.time < self.wait:
            return
        if k == "erase":
            self.pin = self.pin[:-1]
        if k.isdigit() and len(self.pin) < 4:
            self.pin += k
        if k != "enter" or len(self.pin) != 4:
            return
        entered = self.pin
        self.pin = ""
        data = a.store.profile
        if "parent_pin" not in data:
            if not self.first:
                self.first = entered
                return
            if entered != self.first:
                self.notice = "Kody są różne. Zacznij jeszcze raz."
                self.first = ""
                return
            salt = secrets.token_hex(16)
            data["parent_pin"] = [salt, digest(entered, salt)]
            a.store.commit()
        salt, key = data["parent_pin"]
        if hmac.compare_digest(key, digest(entered, salt)):
            self.until = a.time + 60
            self.fail = 0
            self.first = ""
            a.go("journal")
        else:
            self.notice = "Nieprawidłowy PIN"
            self.fail += 1
            if self.fail >= 3:
                self.wait = a.time + 30
                self.fail = 0

    def draw(self, a, u):
        u.bg("sea")
        u.button("@back", 108, 49, 175, 68, "Wróć", "left")
        u.text("Raport rodzica", 512, 49, 40, MILK, 565, 4)
        if a.screen == "pin":
            u.panel(512, 333, 630, 488)
            u.text(
                "Wpisz PIN"
                if "parent_pin" in a.store.profile
                else "Powtórz PIN"
                if self.first
                else "Rodzicu, ustaw czterocyfrowy PIN",
                512,
                133,
                29,
            )
            u.text("● " * len(self.pin) + "○ " * (4 - len(self.pin)), 512, 185, 29)
            for i, k in enumerate("123456789" + "X0V"):
                u.button(
                    {"X": "erase", "V": "enter"}.get(k, k),
                    512 + (i % 3 - 1) * 142,
                    246 + i // 3 * 79,
                    126,
                    69,
                    {"X": "Usuń", "V": "OK"}.get(k, k),
                    fill=MINT if k == "V" else GOLD,
                )
            u.text(
                "Poczekaj 30 sekund" if self.wait > a.time else self.notice,
                512,
                544,
                22,
            )
            return
        rows = list(a.store.profile.get("journal", {}).items())
        u.panel(512, 295, 965, 405)
        if not rows:
            u.text("Po pierwszych ćwiczeniach pojawią się tu wyniki.", 512, 280, 29)
            return
        a.page = min(a.page, len(rows) - 1)
        name, r = rows[a.page]
        h = r["history"]
        u.text(name, 365, 136, 30, width=639)
        u.text(rating(r), 843, 136, 29, "#246b82", 273)
        u.text(
            f"Próby {r['attempts']}    •    Błędy {r['wrong']}    •    Samodzielnie {r['solo']}    •    Podpowiedzi {r['help']}",
            512,
            198,
            23,
            width=902,
        )
        recent = h[-5:]
        prior = h[-10:-5]

        def count(items):
            return (
                str(sum(x[1] for x in items)) + "/" + str(len(items)) if items else "—"
            )

        u.text(
            f"Samodzielnie • ostatnie próby {count(recent)}    |    poprzednie {count(prior)}",
            512,
            248,
            23,
        )
        worst = sorted(r["errors"].items(), key=lambda x: -x[1])
        u.text(
            "Do ćwiczeń • "
            + (
                "   /   ".join(f"{key} ({n}×)" for key, n in worst[:2]) or "Brak błędów"
            ),
            512,
            297,
            23,
            "#8c392b",
            890,
        )
        for i, (day, _, taskname, state) in enumerate(reversed(h[-3:])):
            u.text(
                f"{day}     {taskname}     •     {state}",
                512,
                355 + i * 43,
                22,
                width=869,
            )
        if a.page:
            u.button("prev", 245, 546, 223, 70, "Poprzednia", "left")
        if a.page + 1 < len(rows):
            u.button("next", 779, 546, 223, 70, "Następna", "right")
        u.text(f"{a.page + 1} / {len(rows)}", 512, 546, 26, MILK, 163, 3)
