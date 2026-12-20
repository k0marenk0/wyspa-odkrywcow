"""Install per account. A failed pip run leaves the previous version active."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if os.geteuid() == 0:
    sys.exit("Uruchom bez sudo.")
src = Path(__file__).resolve().parents[1]
base = Path(os.environ.get("XDG_DATA_HOME", ""))
if not base.is_absolute():
    base = Path.home() / ".local/share"
name = "wyspa-odkrywcow"
root = base / name
program = root / "program"
link = program / "current"
menu = base / "applications" / (name + ".desktop")
marker = "X-Wyspa-Installer=1"


def desktop():
    if shutil.which("xdg-user-dir"):
        path = Path(
            subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip()
        )
        if path.is_absolute() and path != Path.home():
            return path
    for folder in ["Pulpit", "Desktop"]:
        if (Path.home() / folder).is_dir():
            return Path.home() / folder
    return None


def shortcut(path, content=None):
    if path.exists() and (path.is_symlink() or marker not in path.read_text("utf8")):
        print("Zachowuję obcy skrót", path)
        return
    if content is None:
        if path.is_file():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf8")
    path.chmod(0o755)
    print("Skrót", path)


def clean(path):
    if (
        path.parent == program
        and path.name.startswith("wydanie-")
        and not path.is_symlink()
        and (path / ".wyspa").is_file()
    ):
        shutil.rmtree(path)


desk = desktop()
old = link.resolve() if link.is_symlink() else None
if sys.argv[1] == "remove":
    shortcut(menu)
    if desk:
        shortcut(desk / menu.name)
    if old:
        link.unlink()
        clean(old)
    print("Usunięto program. Własne gry, nagrania i zapisy zostały zachowane.")
    sys.exit()

program.mkdir(parents=True, exist_ok=True)
for path in ("games", "voice"):
    (root / path).mkdir(exist_ok=True)
stage = Path(tempfile.mkdtemp(dir=program, prefix="wydanie-"))
(stage / ".wyspa").touch()
try:
    for folder in ("core", "assets", "builtin", "tools", "template"):
        shutil.copytree(
            src / folder,
            stage / folder,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    for f in (
        "main.py",
        "nowa_gra.py",
        "start.sh",
        "uninstall.sh",
        "diagnoza.sh",
        "requirements.txt",
        "Przepisy-Tosi.pdf",
    ):
        shutil.copy2(src / f, stage / f)
    for f in src.glob("*.md"):
        shutil.copy2(f, stage / f.name)
    subprocess.run([sys.executable, "-m", "venv", stage / "venv"], check=True)
    py = stage / "venv/bin/python"
    print(
        "Instaluję pygame-ce i Pymunk. Pobranie pakietu może wymagać internetu.",
        flush=True,
    )
    subprocess.run(
        [
            py,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--only-binary=:all:",
            "-r",
            stage / "requirements.txt",
        ],
        check=True,
    )
    subprocess.run(
        [py, "-B", "-c", "import pygame, pymunk, core.engine; print('Gotowe')"],
        cwd=stage,
        check=True,
    )
    tmp = program / ("link-" + stage.name)
    tmp.symlink_to(stage.name)
    tmp.replace(link)
except BaseException as exc:
    clean(stage)
    if isinstance(exc, subprocess.CalledProcessError):
        sys.exit(
            "Nie udało się zainstalować. Sprawdź internet i wynik bash diagnoza.sh. Brak zgodnego pakietu oznacza, że ta kombinacja Pythona i procesora wymaga innej wersji systemu lub pygame-ce."
        )
    raise
if old and str(old) != os.environ.get("WYSPA_RUNNING"):
    clean(old)


def quote(value):
    arg = str(value).replace("%", "%%")
    for ch in ("\\", '"', "`", "$"):
        arg = arg.replace(ch, "\\" + ch)
    return '"' + arg.replace("\\", "\\\\") + '"'


content = f"""[Desktop Entry]
Type=Application
Name=Wyspa Odkrywców
Comment=Przygody z wydrą Tosią
Exec=/bin/bash {quote(link / "start.sh")}
Icon={link / "assets/icon.png"}
Terminal=false
Categories=Game;Education;
{marker}
"""
shortcut(menu, content)
if "--pulpit" in sys.argv or (desk and (desk / menu.name).exists()):
    if desk:
        shortcut(desk / menu.name, content)
    else:
        print("Nie znaleziono pulpitu. Gra jest w menu Gry.")
print("Uruchom Wyspę Odkrywców z menu Gry. Własne gry umieść w", root / "games")
