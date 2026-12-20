"""Generuj lokalne kwestie z jawnego zapisu wymowy. Wymaga Kokoro 1.0 ONNX, numpy, ffmpeg."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import onnxruntime as rt

# Fonemy Kokoro (en-US). A, I, O, W oznaczają dyftongi.
ROOT = Path("builtin/english")


def original():
    simple = "ɹˈɛd blˈu jˈɛlO ɡɹˈin blˈæk wˈIt wˈʌn tˈu θɹˈi fˈɔɹ fˈIv sˈɪks sˈɛvən ˈAt nˈIn tˈɛn kˈæt dˈɔɡ fˈɪʃ bˈɜɹd bˈʊk bˈæɡ kˈʌp bˈɔl bˈOt lˈʊk lˈɪsən fˈInd ʤˈʌmp stˈɑɹ tɹˈi ɡˈɪft snˈO".split()
    alphabet = "ˈA bˈi sˈi dˈi ˈi ˈɛf ʤˈi ˈAʧ ˈI ʤˈA kˈA ˈɛl ˈɛm ˈɛn ˈO pˈi kjˈu ˈɑɹ ˈɛs tˈi jˈu vˈi dˈʌbəlju ˈɛks wˈI zˈi".split()
    letters = ["ðə lˈɛtəɹ " + v for v in alphabet]
    phrases = [
        "həlˈO",
        "ɡʊdbˈI",
        "jˈɛs",
        "nˈO",
        "fˈInd ðə bˈOt",
        "ʃˈO mi ðə fˈɪʃ",
        "pˈɔɪnt tə ðə ɹˈɛd bˈɔl",
        "fˈInd tˈu stˈɑɹz",
        "I hæv θɹˈi ˈæpəlz",
        "fˈInd ðə ɡɹˈin bˈʊk",
    ]
    for i, word in enumerate(simple):
        prefix = (
            "ɪts "
            if i < 6 or i == 32
            else "nˈʌmbəɹ "
            if i < 16
            else "lˈɛts "
            if 25 <= i < 29
            else "ə "
        )
        simple[i] = prefix + word
    simple[27] = "fˈInd ɪt"
    return simple + letters * 2 + phrases


def voices():
    rows = json.loads((ROOT / "levels.json").read_text())
    assert len(rows) == len(original())
    for row, phones in zip(rows, original()):
        yield row[1], row[2], phones
    for topic in json.loads((ROOT / "topics.json").read_text()):
        for en, pl, image, voice, phones in topic["cards"]:
            yield voice, en, phones


def main(model, keys):
    rt.disable_telemetry_events()
    settings = rt.SessionOptions()
    settings.intra_op_num_threads = 2
    session = rt.InferenceSession(
        str(model / "model_quantized.onnx"),
        sess_options=settings,
        providers=["CPUExecutionProvider"],
    )
    style = np.fromfile(model / "af_heart.bin", dtype="<f4").reshape(-1, 256)
    vocab = json.loads((model / "kokoro.json").read_text())["vocab"]
    for key, text, phones in voices():
        if keys and key not in keys:
            continue
        output = (
            Path("assets/voice") / (key + ".wav")
            if key[2:].isdigit()
            else ROOT / "assets/voice" / (key + ".ogg")
        )
        output.parent.mkdir(exist_ok=True, parents=True)
        ids = [vocab[ch] for ch in phones + "."]
        waveform = session.run(
            None,
            {
                "input_ids": np.array([[0, *ids, 0]], dtype="int64"),
                "style": style[[len(ids)]],
                "speed": np.array([0.78 if len(ids) < 9 else 0.82], dtype="f"),
            },
        )[0].reshape(-1)
        assert np.isfinite(waveform).all() and np.abs(waveform).max() > 0.01, key
        # Zostaw ciche spółgłoski na obu końcach. Pauza przed i po słowie.
        samples = np.pad(waveform, (2800, 6400))
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            "highpass=f=60,loudnorm=I=-18:LRA=7:TP=-2.5",
            "-ar",
            "22050",
        ]
        if output.suffix == ".ogg":
            cmd += ["-c:a", "libvorbis", "-q:a", "6"]
        subprocess.run(
            cmd + [str(output)], input=samples.astype("<f4").tobytes(), check=True
        )
        print(key, round(len(samples) / 24000, 2), text, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
