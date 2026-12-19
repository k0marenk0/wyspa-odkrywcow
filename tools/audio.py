"""Rebuild WAV assets with espeakng-loader 0.2.4. No generator needed to play."""

import array
import ctypes as C
import json
import math
import wave
from pathlib import Path

import espeakng_loader as loader

voice = json.loads(Path("assets/voice/teksty.json").read_text("utf8"))
lib = loader.load_library()
rate = lib.espeak_Initialize(2, 0, str(Path(loader.get_data_path()).parent).encode(), 0)
assert rate > 0 and lib.espeak_SetVoiceByName(b"pl+f3") == 0
lib.espeak_SetParameter(1, 144, 0)
lib.espeak_SetParameter(2, 89, 0)
lib.espeak_SetParameter(3, 53, 0)


@C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_void_p)
def samples(ptr, count, events):
    if ptr and count:
        buf.extend(C.string_at(ptr, count * 2))
    return 0


lib.espeak_SetSynthCallback(samples)


def write(name, data):
    with wave.open("assets/" + name + ".wav", "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes(data)


for name, phrase in voice.items():
    buf = bytearray()
    b = phrase.encode("utf8")
    assert not lib.espeak_Synth(b, len(b) + 1, 0, 1, 0, 1, None, None)
    assert len(buf) > rate
    write("voice/" + name, buf)


def tune(name, notes, duration, vol):
    data = array.array("h")
    for note in notes:
        freq = 440 * 2 ** ((note - 69) / 12)
        for i in range(round(duration * rate)):
            t = i / rate
            a = 2 * math.pi * freq * t
            env = min(1, t * 120, (duration - t) * 55) * math.exp(-3.7 * t / duration)
            data.append(
                int(
                    vol
                    * env
                    * (math.sin(a) + 0.21 * math.sin(2 * a) + 0.14 * math.sin(a / 2))
                )
            )
    write(name, data.tobytes())


tune(
    "music",
    [
        60,
        67,
        72,
        76,
        74,
        67,
        64,
        67,
        57,
        64,
        69,
        72,
        76,
        72,
        69,
        64,
        53,
        60,
        65,
        69,
        72,
        69,
        65,
        60,
        55,
        62,
        67,
        71,
        74,
        71,
        67,
        62,
    ],
    0.54,
    3200,
)
tune("pop", [74], 0.12, 5600)
tune("win", [72, 76, 79, 84], 0.17, 6300)
