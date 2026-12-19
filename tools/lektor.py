"""Lokalny generator głosu Tosi, wyłącznie do przygotowania wydania.

Wymaga piper-tts 1.9.2, lokalnego modelu pl_PL-gosia-medium z JSON oraz FFmpeg.
Uruchom z katalogu projektu np. python3 tools/lektor.py ../pl_PL-gosia-medium.onnx
Dodaj po ścieżce nazwy kwestii bez .wav, aby odtworzyć tylko wybrane nagrania.
"""

import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import onnxruntime
from piper_tts import PiperVoice, SynthesisConfig

onnxruntime.disable_telemetry_events()

DEST = Path("assets/voice")
RATE = 22050


def render(voice, key, text):
    # Slightly brighter, livelier on discoveries, slower on instructions.
    mood = key.split("-")[0]
    bright = mood in {"map", "back", "light", "letter", "packed", "ready", "list"}
    calm = mood in {"preview", "story", "break", "shine", "empty"}
    pitch = 1.025 if calm else 1.065 if bright else 1.045
    params = SynthesisConfig(
        length_scale=pitch * (1.055 if calm else 1 if bright else 1.04),
        noise_scale=0.52,
        noise_w_scale=0.39,
        normalize_audio=False,
    )
    parts = []
    for chunk in voice.synthesize(text, params):
        if chunk.sample_rate != RATE:
            raise ValueError("Oczekiwano modelu 22050 Hz")
        signal = chunk.audio_float_array
        active = np.flatnonzero(abs(signal) > 0.003)
        if not len(active):
            raise ValueError(f"Brak mowy w {key}")
        # Keep soft initial consonants and natural breaths between sentences.
        if parts:
            parts.append(np.zeros(int(RATE * (0.25 if calm else 0.15))))
        parts.append(signal[max(0, active[0] - 1550) : active[-1] + 2200])
    raw = np.concatenate(parts).astype("<f4").tobytes()
    # Restrict peaks and match perceived loudness between different scenes.
    filters = (
        f"asetrate={round(RATE * pitch)},aresample={RATE},highpass=f=65,"
        "loudnorm=I=-19:LRA=8:TP=-2.5"
    )
    pcm = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            filters,
            "-ar",
            str(RATE),
            "-f",
            "s16le",
            "pipe:1",
        ],
        input=raw,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    if key.startswith("en") and key[2:].isdigit():
        pcm = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "s16le",
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-i",
                "pipe:0",
                "-af",
                "atempo=0.90,apad=pad_dur=0.30",
                "-f",
                "s16le",
                "pipe:1",
            ],
            input=pcm,
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
    with wave.open(str(DEST / (key + ".wav")), "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes(pcm)
    print(f"{key:14} {len(pcm) / (2 * RATE):4.1f} s   {text}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("lines", nargs="*")
    args = parser.parse_args()
    lines = json.loads((DEST / "teksty.json").read_text("utf8"))
    model = PiperVoice.load(args.model)
    english = args.model.name.startswith("en_")
    for key in args.lines or lines:
        if english != (key.startswith("en") and key[2:].isdigit()):
            continue
        render(model, key, lines[key])
