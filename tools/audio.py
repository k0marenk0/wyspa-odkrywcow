"""Odtwarza muzykę i efekty. Do nagrań Tosi służy tools/lektor.py."""

import array
import math
import wave

rate = 22050


def write(name, data):
    with wave.open("assets/" + name + ".wav", "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes(data)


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
