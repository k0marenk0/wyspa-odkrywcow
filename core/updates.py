"""Only the explicit parent action makes an HTTPS connection."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

from .data import ROOT

BASE = "https://raw.githubusercontent.com/k0marenk0/wyspa-odkrywcow/pobierz/"
BUILD = 6
VERSION = "1.4.1"


def fetch(name, limit):
    with urlopen(BASE + name, timeout=15) as response:
        if response.geturl() != BASE + name:
            raise ValueError("Adres")
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Rozmiar")
        return data


def check():
    info = json.loads(fetch("latest.json", 4096))
    if type(info["build"]) is not int:
        raise ValueError("Numer")
    if info["build"] <= BUILD:
        return None
    if not isinstance(info["version"], str) or not re.fullmatch(
        r"[0-9]{1,4}(?:[.][0-9]{1,4}){1,2}", info["version"]
    ):
        raise ValueError("Wersja")
    return info


def install(info):
    blob = fetch(f"Wyspa-Odkrywcow-{info['version']}.zip", 64 * 1024**2)
    if hashlib.sha256(blob).hexdigest() != info["sha256"]:
        raise ValueError("Niepełna paczka")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "gra.zip"
        path.write_bytes(blob)
        with zipfile.ZipFile(path) as archive:
            if sum(f.file_size for f in archive.infolist()) > 180 * 1024**2:
                raise ValueError("Rozmiar")
            for name in archive.namelist():
                if not name.startswith("Wyspa/") or ".." in Path(name).parts:
                    raise ValueError("Ścieżka")
            archive.extractall(work)
        # Keep the running application's files until the new process starts.
        subprocess.run(
            [sys.executable, "-B", "tools/setup_local.py", "install"],
            cwd=Path(work) / "Wyspa",
            check=True,
            timeout=240,
            env=dict(os.environ, WYSPA_RUNNING=str(ROOT)),
        )


class Panel:
    def __init__(self):
        self.state = "idle"
        self.info = None
        self.job = None

    def work(self, action):
        import threading
        from concurrent.futures import Future

        if self.job or (action == "install" and self.state != "found"):
            return
        self.state = "installing" if action == "install" else "checking"
        self.job = Future()

        def execute():
            try:
                result = install(self.info) if action == "install" else check()
            except Exception as error:
                self.job.set_exception(error)
            else:
                self.job.set_result(result)

        threading.Thread(target=execute, daemon=action != "install").start()

    def poll(self):
        if self.job and self.job.done():
            try:
                self.info = self.job.result()
                self.state = (
                    "ready"
                    if self.state == "installing"
                    else "found"
                    if self.info
                    else "latest"
                )
            except Exception:
                import logging

                logging.exception("Aktualizacja")
                self.state = "failed"
            self.job = None

    def draw(self, u):
        from .ui import GOLD, MILK, MINT

        self.poll()
        u.bg("sea")
        u.text("Aktualizacje", 512, 50, 43, MILK, 620, 4)
        if self.state not in ("installing", "ready"):
            u.button("@back", 108, 49, 175, 68, "Wróć", "left")
        u.panel(512, 308, 904, 400)
        u.pic("boat", 512, 203, 159)
        version = (self.info or {}).get("version", "")
        title, body = {
            "idle": (
                "Wyspa Odkrywców " + VERSION,
                "Sprawdź na GitHubie, czy czeka nowa wersja.",
            ),
            "checking": ("Sprawdzam dostępne wersje…", "Możesz wrócić do gry."),
            "found": (
                "Jest nowa wersja " + version + "!",
                "Pobranie wymaga internetu. Zachowasz swoje zapisy.",
            ),
            "installing": (
                "Instaluję aktualizację…",
                "Zostaw grę otwartą. To może potrwać kilka minut.",
            ),
            "ready": ("Gotowe!", "Uruchom grę ponownie, aby zobaczyć zmiany."),
            "latest": ("Masz najnowszą wersję!", "Możesz wrócić do zabawy."),
            "failed": (
                "Nie udało się dokończyć aktualizacji.",
                "Sprawdź internet i wolne miejsce. Zapisy są bezpieczne.",
            ),
        }[self.state]
        u.text(title, 512, 305, 34, width=850)
        u.text(body, 512, 360, 24, width=850)
        if self.state == "ready":
            u.button("restart", 512, 441, 400, 74, "Uruchom ponownie", "play", MINT)
        elif self.state == "found":
            u.button("install", 512, 441, 400, 74, "Pobierz i zainstaluj", "down", MINT)
        elif not self.job:
            u.button("check", 512, 441, 400, 74, "Sprawdź aktualizacje", "right", GOLD)
