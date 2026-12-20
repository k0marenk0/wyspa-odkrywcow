"""Pack only sources and release assets, never a user's installed games."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
out = root.parent / "Wyspa-Odkrywcow-1.4.1.zip"
files = [
    root / name
    for name in (
        "install.sh",
        "start.sh",
        "uninstall.sh",
        "diagnoza.sh",
        "main.py",
        "nowa_gra.py",
        "requirements.txt",
        "test.sh",
        "README.md",
        "LICENCJE.md",
        "Przepisy-Tosi.pdf",
        "DODAWANIE_GIER.md",
        "AGENTS.md",
        "POMYSLY_NA_GRY.md",
    )
]
for part in (
    "assets",
    "tools",
    "template",
    "tests",
    "core",
    "builtin/warsztat",
    "builtin/kuchnia",
    "builtin/targ",
    "builtin/sklep",
    "builtin/paint",
    "builtin/english",
    "builtin/poczta",
    "builtin/latarnia",
):
    files.extend(
        f
        for f in (root / part).rglob("*")
        if f.is_file()
        and not f.is_symlink()
        and not any(
            p.startswith(".") or p == "__pycache__" for p in f.relative_to(root).parts
        )
        and f.suffix not in {".pyc", ".log"}
    )
files.append(root / "builtin/__init__.py")
with ZipFile(out, "w", compression=ZIP_DEFLATED, compresslevel=8) as archive:
    for f in sorted(files):
        archive.write(f, "Wyspa/" + str(f.relative_to(root)))
with ZipFile(out) as archive:
    assert archive.testzip() is None
    assert (
        sum(
            p.endswith("/game.json") and p.startswith("Wyspa/builtin/")
            for p in archive.namelist()
        )
        == 8
    )
print(out)
