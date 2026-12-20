#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp="$(mktemp -d "$PWD/profil-test-XXXXXX")"
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/Zosia Łąka"
export XDG_DATA_HOME="$HOME/Moje dane" XDG_STATE_HOME="$HOME/Stan gry"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
mkdir -p "$HOME/Pulpit"
bash install.sh --pulpit
root="$XDG_DATA_HOME/wyspa-odkrywcow"
file="$XDG_DATA_HOME/applications/wyspa-odkrywcow.desktop"
test -x "$file" && cmp "$file" "$HOME/Pulpit/wyspa-odkrywcow.desktop"
grep -F "Exec=/bin/bash \"$root/program/current/start.sh\"" "$file"
python3 nowa_gra.py testowa "Czwarta gra" --do "$root/games"
# Start the real loop with SDL dummy and exit via QUIT.
(
  cd "$root/program/current"
  ./venv/bin/python -B - <<'PY'
from core.engine import App,pg
a=App()
assert len(a.catalog)==9
a.start("testowa")
a.action("1")
pg.event.post(pg.event.Event(pg.QUIT))
a.run()
PY
)
save="$XDG_STATE_HOME/wyspa-odkrywcow/saves/testowa.json"
cp "$save" "$temp/kopia"
bash install.sh
cmp "$temp/kopia" "$save"
test -s "$root/games/testowa/game.py"
bash uninstall.sh
test ! -e "$file"
test ! -e "$HOME/Pulpit/wyspa-odkrywcow.desktop"
test ! -e "$root/program/current"
cmp "$temp/kopia" "$save"
test -s "$root/games/testowa/game.py"
echo 'OK • instalacja, aktualizacja, deinstalacja i zachowanie danych'
