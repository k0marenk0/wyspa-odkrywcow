import argparse
import json
import re
import shutil
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Tworzy osobny folder gry na podstawie szablonu."
)
parser.add_argument("id")
parser.add_argument("title")
parser.add_argument("--do", type=Path, default=Path.cwd())
args = parser.parse_args()
if not re.fullmatch("[a-z][a-z0-9-]{0,62}", args.id) or args.id in (
    "latarnia",
    "poczta",
    "targ",
):
    parser.error(
        "Wybierz nowe ID. Użyj małych liter a-z, cyfr i łączników. Zacznij od litery."
    )
if not 1 <= len(args.title.strip()) <= 60:
    parser.error("Tytuł musi mieć od 1 do 60 znaków.")
target = args.do / args.id
if target.exists():
    parser.error("Ten folder już istnieje.")
shutil.copytree(
    Path(__file__).with_name("template"),
    target,
    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
)
manifest = target / "game.json"
data = json.loads(manifest.read_text("utf8"))
data.update(id=args.id, title=args.title.strip())
manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
print(target)
