"""Generuj polskie kwestie do nauki czytania, kart i gotowania. Piper 1.9.2, głos Gosia."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import lektor


def read(name):
    return json.loads(Path("builtin", name).read_text("utf8"))


def lines():
    recipes = read("kuchnia/levels.json")
    yield (
        "kuchnia",
        {
            "waga-mix": "Teraz zakręć łyżką trzy razy, żeby wymieszać składniki.",
            "waga-start": "Ahoj! Dziś gotujemy razem. Najpierw poznamy wagę elektroniczną. Postaw pustą miskę na wadze.",
            "waga-miska": "Postaw miskę na wadze.",
            "waga-tara": "Widzisz wagę miski? Naciśnij przycisk tara. Waga pokaże zero, choć miska zostanie na miejscu.",
            "waga-zero": "Teraz naciśnij tara. Wyzeruj wagę przed kolejnym składnikiem.",
            "waga-nauka0": "Odważ sto gramów mąki. Dotknij porcji z plusem i obserwuj cyfry.",
            "waga-nauka1": "Teraz odważ pięćdziesiąt pięć gramów wody. Jeśli wlejesz za dużo, użyj minusa.",
            "waga-nauka2": "Dodaj pięć gramów oleju. Mierzymy tylko to, co dodajemy po wyzerowaniu wagi.",
            "waga-gotowe": "Udało się! Przepisy są już otwarte. Wybierz, co przygotujemy.",
            "waga-book": "Wybierz przepis. W prawdziwej kuchni gotuj tylko razem z dorosłym.",
            "waga-ok": "Tyle trzeba! Dotknij zielonego znaczka, żeby zatwierdzić.",
            "waga-plus": "Brakuje jeszcze odrobiny. Wybierz porcję z plusem.",
            "waga-minus": "Troszeczkę za dużo. Naciśnij minus, aby odjąć część porcji.",
            "waga-finish": "Składniki odważone! Na ekranie dokończyliśmy przepis. W prawdziwej kuchni poproś o pomoc dorosłego.",
            **{
                f"waga-przepis{i}": r["title"]
                + ". Przygotujmy składniki. Naciśnij start."
                for i, r in enumerate(recipes)
            },
            **{
                f"waga-{i}-{j}": f"{item.capitalize()}. {grams} "
                + ("gram." if grams == 1 else "gramów.")
                for i, r in enumerate(recipes)
                for j, (item, grams, _) in enumerate(r["items"])
            },
        },
    )
    words = read("poczta/sylaby.json")
    yield (
        "poczta",
        {
            "syl-brawo": "Brawo! Wszystkie listy w tym zestawie gotowe!",
            "syl-wybor": "Wybierz zabawę. Ułóż całe słowo albo poszukaj brakującej sylaby.",
            "syl-cale": "Posłuchaj słowa. Dotykaj sylab po kolei, od lewej do prawej.",
            "syl-luka": "Posłuchaj słowa i znajdź sylabę, której brakuje.",
            "syl-pomoc": "Naciśnij przycisk z nutką i posłuchaj słowa sylabami.",
            **{
                f"czytaj{i}": "".join(r["parts"]).lower() + "."
                for i, r in enumerate(words)
            },
            **{
                f"dziel{i}": [s.lower() + "." for s in r["parts"]]
                for i, r in enumerate(words)
            },
        },
    )
    yield (
        "english",
        {
            "atlas-mapa": "Wybierz kontynent i zobacz, jakie zwierzęta tam mieszkają.",
            "atlas-gratulacje": "Świetnie! Wybierz następną lekcję albo zagraj jeszcze raz.",
            "wybor-jezyka": "Wybierz lekcję. Najpierw obejrzyj karty, potem spróbuj rozpoznać słowa ze słuchu.",
            "atlas-karty": "Dotknij głośnika, żeby powtórzyć. Przeglądaj karty strzałkami. Gdy zechcesz, zacznij zabawę.",
            "atlas-quiz": "Posłuchaj i wskaż pasującą kartę.",
        },
    )


def run():
    voice = lektor.PiperVoice.load(Path(sys.argv[1]))
    with tempfile.TemporaryDirectory() as work:
        lektor.DEST = Path(work)
        for folder, script in lines():
            dest = Path("builtin", folder, "assets/voice")
            dest.mkdir(exist_ok=True, parents=True)
            (dest / "teksty.json").write_text(
                json.dumps(script, ensure_ascii=False, indent=2) + "\n"
            )
            for name, text in script.items():
                if len(sys.argv) > 2 and name not in sys.argv[2:]:
                    continue
                parts = text if isinstance(text, list) else [text]
                pcm = b""
                for i, line in enumerate(parts):
                    if i:
                        pcm += bytes(round(lektor.RATE * 0.18) * 2)
                    tmp = lektor.DEST / (line + ".wav")
                    if not tmp.exists():
                        lektor.render(voice, "sample", line)
                        (lektor.DEST / "sample.wav").rename(tmp)
                    with lektor.wave.open(str(tmp)) as f:
                        pcm += f.readframes(f.getnframes())
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-y",
                        "-ar",
                        str(lektor.RATE),
                        "-ac",
                        "1",
                        "-f",
                        "s16le",
                        "-i",
                        "pipe:0",
                        "-c:a",
                        "libvorbis",
                        "-q:a",
                        "5",
                        str(dest / (name + ".ogg")),
                    ],
                    input=pcm,
                    check=True,
                )


if __name__ == "__main__":
    run()
