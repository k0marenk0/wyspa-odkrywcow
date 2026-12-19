"""Common controls for the end of a scene."""

import math

from .ui import GOLD, MINT


def reward(u, title, final):
    if final:
        for i in range(7):
            u.pic("star", 136 + i * 125, 155 + 14 * math.sin(3 * u.t + i), 46)
    u.panel(512, 453, 674, 64)
    u.text(title, 512, 453, 28, width=642)
    if final:
        u.button("@port", 368, 542, 256, 70, "Mój port", "star", GOLD)
        u.button("@again", 656, 542, 256, 70, "Jeszcze raz", "play", MINT)
        u.hint("@port")
    else:
        u.button("next", 512, 542, 223, 70, "Dalej", "right", MINT)
        u.hint("next")
