"""API 1. Discovery never imports a game."""

import importlib.util
import json
import logging
import os
import re
import sys
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pygame as pg

ROOT = Path(__file__).resolve().parents[1]
NAME = "wyspa-odkrywcow"
ID = re.compile(r"[a-z][a-z0-9-]{0,62}")


def xdg(key, fallback):
    path = Path(os.getenv("XDG_" + key + "_HOME", ""))
    return (path if path.is_absolute() else Path.home() / fallback) / NAME


def inside(folder, value):
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Ścieżka poza grą")
    full = (folder / path).resolve(strict=True)
    full.relative_to(folder.resolve())
    if not full.is_file():
        raise ValueError("Brak pliku")
    return full


def discover(extra):
    catalog, errors = {}, []
    for base in (ROOT / "builtin", extra):
        for folder in sorted(base.iterdir()):
            if (
                not folder.is_dir()
                or folder.name.startswith(".")
                or folder.name == "__pycache__"
            ):
                continue
            try:
                if folder.is_symlink():
                    raise ValueError("Skrót zamiast folderu")
                m = json.loads(inside(folder, "game.json").read_text("utf8"))
                key = m["id"]
                if not ID.fullmatch(key) or key in catalog:
                    raise ValueError("Błędny lub powtórzony identyfikator")
                if type(m["api_version"]) is not int or m["api_version"] != 1:
                    raise ValueError("Potrzebna inna wersja API")
                for name in ("title", "category", "version"):
                    if (
                        not isinstance(m[name], str)
                        or not 1 <= len(m[name].strip()) <= 60
                    ):
                        raise ValueError("Niepoprawne pole " + name)
                for name in ("skills", "controls"):
                    if (
                        not isinstance(m[name], list)
                        or not m[name]
                        or not all(
                            isinstance(s, str) and 0 < len(s) < 80 for s in m[name]
                        )
                    ):
                        raise ValueError("Niepoprawne pole " + name)
                for name in ("age_min", "duration_minutes"):
                    if type(m[name]) is not int or m[name] < 1:
                        raise ValueError("Niepoprawne pole " + name)
                entry = inside(folder, m["entry"])
                if entry.suffix != ".py":
                    raise ValueError("Niepoprawny moduł")
                cover = pg.image.load(str(inside(folder, m["cover"]))).convert_alpha()
                catalog[key] = dict(
                    m, folder=folder, module=entry, image=cover, builtin=base != extra
                )
            except Exception as exc:
                logging.exception("Katalog %s", folder.name)
                errors.append(
                    folder.name[:36]
                    + " • "
                    + (
                        str(exc)
                        if type(exc) is ValueError
                        else "Sprawdź opis i okładkę"
                    )
                )
    return catalog, errors


def load_class(info):
    # A private package allows relative imports even for folders with spaces.
    name = "_wyspa_" + uuid.uuid4().hex
    source = inside(info["folder"], info["entry"])
    spec = importlib.util.spec_from_file_location(
        name, source, submodule_search_locations=[str(info["folder"])]
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        exec(compile(source.read_bytes(), str(source), "exec"), mod.__dict__)
        return mod.Game
    except BaseException:
        unload(name)
        raise


def unload(name):
    if name.startswith("_wyspa_"):
        for key in list(sys.modules):
            if key == name or key.startswith(name + "."):
                del sys.modules[key]


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def decode_state(raw):
    data = json.loads(raw)
    if data["format"] != 1 or not isinstance(data["state"], dict):
        raise ValueError("Format")
    return data["state"]


def encode_state(obj):
    if not isinstance(obj, dict):
        raise TypeError("Stan gry musi być słownikiem")
    return json.dumps(
        dict(format=1, state=obj), ensure_ascii=False, allow_nan=False
    ).encode()


class Store:
    def __init__(self):
        self.data = xdg("DATA", ".local/share")
        self.games = self.data / "games"
        self.state = xdg("STATE", ".local/state")
        self.saves = self.state / "saves"
        for folder in (self.games, self.saves, self.data / "voice"):
            folder.mkdir(parents=True, exist_ok=True)
        self.log = self.state / "wyspa.log"
        self.good = {}
        self.warning = ""
        self.profile = self.read("_port", self.validate) or {}
        for k in ("stats", "decor", "options"):
            self.profile.setdefault(k, {})
        self.options = self.profile["options"]
        self.stats = self.profile["stats"]
        self.decor = self.profile["decor"]

    @staticmethod
    def validate(d):
        for k in ("stats", "decor", "options"):
            if not isinstance(d.get(k), dict):
                raise ValueError(k)
        for obj in d["stats"].values():
            if (
                not isinstance(obj.get("done"), list)
                or type(obj.get("help")) is not int
            ):
                raise ValueError("stats")
        for pos in d["decor"].values():
            if (
                not isinstance(pos, list)
                or len(pos) != 2
                or not all(type(x) is int for x in pos)
            ):
                raise ValueError("decor")
        if not isinstance(d.get("last", ""), str) or any(
            type(v) not in (int, bool) for v in d["options"].values()
        ):
            raise ValueError("profile")
        return d

    def read(self, key, restore=lambda obj: obj):
        if key != "_port" and not ID.fullmatch(key):
            raise ValueError(key)
        for suffix in (".json", ".bak"):
            path = self.saves / (key + suffix)
            if path.exists():
                try:
                    raw = path.read_bytes()
                    result = restore(decode_state(raw))
                    self.good[key] = raw
                    return result
                except Exception:
                    logging.exception("Zapis %s", key)
                    self.warning = "Sprawdź zapis w panelu rodzica"
                    if suffix == ".json":
                        try:
                            atomic(path.with_suffix(".damaged"), path.read_bytes())
                        except OSError:
                            logging.exception("Archiwizacja")
        return None

    def write(self, key, obj):
        if key != "_port" and not ID.fullmatch(key):
            raise ValueError(key)
        raw = encode_state(obj)
        try:
            if raw != self.good.get(key):
                atomic(self.saves / (key + ".bak"), self.good.get(key, raw))
                atomic(self.saves / (key + ".json"), raw)
                self.good[key] = raw
        except OSError:
            self.warning = "Nie udało się zapisać gry"
            logging.exception("Zapis na dysku")

    def commit(self):
        self.write("_port", self.profile)


class TrialStore:
    """A disposable session. It never has a write path to the player's saves."""

    def __init__(self, source, catalog, copy_progress):
        # The catalog, parent's WAV files and technical log remain shared.
        self.games, self.data, self.log = source.games, source.data, source.log
        self.warning = ""
        self.profile = (
            deepcopy(source.profile)
            if copy_progress
            else dict(
                stats={},
                decor={},
                options={
                    k: v
                    for k, v in source.options.items()
                    if not k.startswith("intro_")
                },
            )
        )
        self.options = self.profile["options"]
        self.stats = self.profile["stats"]
        self.decor = self.profile["decor"]
        self._states = {}
        if copy_progress:
            # Snapshot bytes, including fallbacks, without importing add-ons or
            # running the recovery path that writes .damaged on the real disk.
            for key in catalog:
                if not ID.fullmatch(key):
                    raise ValueError(key)
                for suffix in (".json", ".bak"):
                    try:
                        data = (source.saves / (key + suffix)).read_bytes()
                    except FileNotFoundError:
                        continue
                    except OSError:
                        logging.exception("Kopia do testu %s", key)
                        self.warning = "Nie udało się skopiować zapisu do testu"
                    else:
                        self._states.setdefault(key, []).append(data)

    def read(self, key, restore=lambda obj: obj):
        for raw in self._states.get(key, ()):
            try:
                return restore(decode_state(raw))
            except Exception:
                logging.exception("Odczyt kopii w teście %s", key)
                self.warning = "Sprawdź zapis w panelu rodzica"
        return None

    def write(self, key, obj):
        self._states[key] = [encode_state(obj)]

    def commit(self):
        # The in-memory profile is already current. Never flush to disk.
        pass
