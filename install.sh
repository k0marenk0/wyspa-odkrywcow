#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
bash diagnoza.sh
exec python3 -B tools/setup_local.py install "$@"
