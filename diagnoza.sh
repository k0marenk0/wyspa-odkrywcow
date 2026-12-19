#!/usr/bin/env bash
# Bez zapytań do sieci i bez nazwy komputera / konta.
set -u
if [[ -r /etc/os-release ]]; then . /etc/os-release; fi
printf 'System • %s\nProcesor • %s\n' "${PRETTY_NAME:-Linux}" "$(uname -m)"
if [[ $EUID -eq 0 ]]; then echo "Użyj zwykłego konta bez sudo."; exit 1; fi
status=0
if ! command -v python3 >/dev/null; then
    echo "Brak Pythona."
    status=1
else
    python3 --version
    if ! python3 -c 'import sys; sys.exit(sys.version_info<(3,9))'; then
        echo "Ta wersja systemu ma zbyt stary Python. Potrzeba 3.9 lub nowszego. Na Zorin OS 16 lub starszym zaktualizuj system do wspieranej wersji Zorin OS Lite (17 lub 18)."
        exit 1
    fi
    if python3 -c 'import venv,ensurepip' 2>/dev/null; then echo "venv i ensurepip • są"; else status=1; fi
fi
if [[ $status -ne 0 ]]; then
    echo "Na Zorin OS 17/18 lub Ubuntu 22.04/24.04 rodzic z prawami administratora może wykonać"
    echo "sudo apt update && sudo apt install python3 python3-venv xdg-utils xdg-user-dirs"
fi
if ! command -v xdg-open >/dev/null || ! command -v xdg-user-dir >/dev/null; then
    echo "Dla obsługi folderu i pulpitu na Zorin OS przyda się sudo apt install xdg-utils xdg-user-dirs"
fi
case "$(uname -m)" in x86_64|aarch64) ;; *) echo "Może brakować paczki pygame-ce dla tej architektury. Instalator sprawdzi dostępność."; esac
venv="${XDG_DATA_HOME:-$HOME/.local/share}/wyspa-odkrywcow/program/current/venv"
if [[ -x "$venv/bin/python" ]]; then
    PYGAME_HIDE_SUPPORT_PROMPT=1 "$venv/bin/python" -c 'import pygame; print("pygame-ce •", pygame.version.ver, " SDL •", pygame.get_sdl_version())' || echo "Uruchom ponownie instalator."
else
    echo "Środowisko gry zostanie utworzone przy instalacji."
fi
exit "$status"
