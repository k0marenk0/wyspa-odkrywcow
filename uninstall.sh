#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -B tools/setup_local.py remove
