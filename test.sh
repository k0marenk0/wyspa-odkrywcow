#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy PYGAME_HIDE_SUPPORT_PROMPT=1
python3 -B -m unittest -v tests.test_app builtin.{poczta,targ,latarnia,english,paint,sklep,warsztat}.test_game template.test_game
