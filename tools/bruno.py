"""Generate Polish clips for the workshop. Run from repository root with Piper and FFmpeg."""

import json
import sys
from pathlib import Path

import lektor

folder = Path("builtin/warsztat")
lektor.DEST = folder / "assets/voice"
voice = lektor.PiperVoice.load(Path(sys.argv[1]))
script = json.loads((folder / "lines.json").read_text("utf8"))
for i, item in enumerate(json.loads((folder / "levels.json").read_text("utf8"))):
    script[f"bruno-task{i}"] = item["story"] + " " + item["instruction"]
for key in sys.argv[2:] or script:
    lektor.render(voice, key, script[key])
