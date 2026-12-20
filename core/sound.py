"""Local three-channel mixer. No speech engine or network access at runtime."""

import logging

import pygame as pg

from .data import ROOT, inside

# Keep the original on/off flags in options for old saves and API 1 add-ons.
LEVELS = {"voice": 90, "music": 50, "fx": 65}


class Sound:
    def __init__(self, app):
        self.app = app
        self.ok = bool(pg.mixer.get_init())
        self.track = None
        self.pending = None
        self.current = None
        self.duck = 1.0
        if self.ok:
            self.music, self.voice, self.fx = (pg.mixer.Channel(i) for i in range(3))
            self.sync()

    def level(self, key):
        if not self.app.option(key):
            return 0
        return min(
            100, max(0, self.app.store.options.get("volume_" + key, LEVELS[key]))
        )

    def set_level(self, key, value):
        value = max(0, min(100, round(value)))
        options = self.app.store.options
        options[key] = value > 0
        # A tap on the muted speaker restores the previous non-zero value.
        if value:
            options["volume_" + key] = value
        self.sync()

    def toggle(self, key):
        previous = self.app.store.options.get("volume_" + key, LEVELS[key])
        self.set_level(key, 0 if self.level(key) else previous or LEVELS[key])

    def speaking(self, key=None):
        return (
            self.ok and self.voice.get_busy() and (key is None or self.current == key)
        )

    def stop_voice(self):
        self.pending = None
        self.current = None
        if self.ok:
            self.voice.stop()

    def close(self):
        self.stop_voice()
        if self.ok:
            self.music.stop()
            self.fx.stop()

    def sync(self):
        if not self.ok:
            return
        if not self.level("voice"):
            self.stop_voice()
        if not self.level("fx"):
            self.fx.stop()
        if not self.level("music"):
            self.music.stop()
        elif not self.music.get_busy():
            try:
                if self.track is None:
                    self.track = pg.mixer.Sound(str(ROOT / "assets/music.wav"))
                self.music.play(self.track, -1)
            except (OSError, pg.error):
                logging.exception("Muzyka")
        self.voice.set_volume(self.level("voice") / 100)
        self.fx.set_volume(self.level("fx") / 100)
        self.music.set_volume(self.level("music") * self.duck / 100)

    def update(self, dt):
        if not self.ok:
            return
        if self.pending and self.app.time >= self.pending[0] and not self.speaking():
            self.say(self.pending[1])
        # Dip the music quickly, then ease it back over a longer interval.
        speaking = self.speaking()
        target = 0.32 if speaking else 1.0
        step = dt / (0.12 if speaking else 0.65)
        if self.duck != target:
            self.duck = max(self.duck - step, min(self.duck + step, target))
            self.music.set_volume(self.level("music") * self.duck / 100)

    def say(self, key, delay=0):
        self.pending = None
        if not self.ok or not self.level("voice") or not key:
            return
        if delay:
            self.pending = (self.app.time + delay, key)
            return
        folders = [self.app.store.data / "voice"]
        if self.app.game:
            folders.append(self.app.catalog[self.app.key]["folder"] / "assets/voice")
        folders.append(ROOT / "assets/voice")
        # A parent's pre-1.1 recording e.g. pack.wav also covers pack-2.wav.
        names = [key]
        if key.endswith(("-2", "-3")):
            names.append(key[:-2])
        for folder in folders:
            for name in names:
                try:
                    try:
                        clip = inside(folder, name + ".wav")
                    except FileNotFoundError:
                        clip = inside(folder, name + ".ogg")
                    self.voice.play(pg.mixer.Sound(str(clip)))
                    self.current = key
                    self.voice.set_volume(self.level("voice") / 100)
                    return
                except FileNotFoundError:
                    continue
                except (ValueError, OSError, pg.error):
                    logging.exception("Głos %s", name)

    def effect(self, key):
        if self.ok and self.level("fx"):
            try:
                self.fx.play(pg.mixer.Sound(str(ROOT / "assets" / (key + ".wav"))))
                self.fx.set_volume(self.level("fx") / 100)
            except (OSError, pg.error):
                logging.exception("Efekty")
