#!/usr/bin/env bash
set -eu
if [[ $EUID -eq 0 ]]; then echo "Użyj konta dziecka bez sudo."; exit 1; fi
base="${XDG_DATA_HOME:-$HOME/.local/share}"
[[ $base = /* ]] || base="$HOME/.local/share"
dir="$base/wyspa-odkrywcow/program/current"
if [[ ! -x "$dir/venv/bin/python" ]]; then echo "Najpierw wykonaj bash install.sh"; exit 1; fi
cd -- "$dir"
exec ./venv/bin/python -B main.py "$@"
