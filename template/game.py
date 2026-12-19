"""Small, self-contained example of API 1."""

import json

import pygame

from core.scenes import reward


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.targets = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.cover = pygame.image.load(
            str(ctx.folder / "assets/cover.png")
        ).convert_alpha()
        self.index = state["index"] if state else 0
        if not 0 <= self.index <= len(self.targets):
            raise ValueError("Poziom")

    def save(self):
        return {"version": 1, "index": self.index}

    def prompt(self):
        if self.index == len(self.targets):
            return "Brawo!", "again", 3
        return "Znajdź gwiazdkę", "tip", self.index + 1

    def update(self, dt):
        pass

    def action(self, key):
        if self.index >= len(self.targets):
            return
        if key == str(self.targets[self.index]):
            self.index += 1
            self.ctx.complete(self.index, self.index == len(self.targets))
        else:
            self.ctx.miss()

    def draw(self, u):
        u.bg("sea")
        if self.index == len(self.targets):
            reward(u, "Wszystkie gwiazdki znalezione!", True)
            return
        target = self.targets[self.index]
        for i in range(3):
            u.button(
                str(i),
                267 + i * 245,
                314,
                196,
                196,
                icon=self.cover if i == target else "box",
            )
        u.hint(str(target))
