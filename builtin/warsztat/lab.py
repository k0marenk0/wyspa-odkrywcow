"""Small gravity playground. Store only starting positions, never physics objects."""

from copy import deepcopy
from math import cos, dist, pi, sin

import pygame as pg
import pymunk as pm

from core.ui import BLUE, CORAL, GOLD, INK, MILK, MINT

from . import drawing as art
from .model import PARTS

BONUS = ("spring", "lever", "rope", "cart", "magnet", "cog", "fan")
BASE = ("ramp", "ball", "box", "wheel", "switch", "lamp")
W, H = 700, 350
X, Y = 32, 120
R = 35
DESCRIPTIONS = {
    "ramp": "Podpiera i prowadzi.",
    "ball": "Toczy się i odbija.",
    "box": "Spada i przesuwa się.",
    "wheel": "Toczy się po desce.",
    "switch": "Włącza lampki.",
    "lamp": "Czeka na przycisk.",
    "spring": "Odbija piłkę!",
    "lever": "Przechyla się.",
    "rope": "Kołysze piłką.",
    "cart": "Jedzie na kołach.",
    "magnet": "Przyciąga koła.",
    "cog": "Połącz dwa koła.",
    "fan": "Dmuchnie w górę.",
}


def pin(space, body):
    joint = pm.PivotJoint(space.static_body, body, body.position)
    space.add(joint)


class World:
    def __init__(self, parts):
        self.parts = parts
        self.space = s = pm.Space()
        s.gravity = (0, 690)
        s.damping = 0.94
        self.on = False
        self.bodies = []
        self.t = 0
        self.extra = {}
        self.fields = []
        self.mobile = []
        self.gears = []
        border = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
        for p, q in zip(border, border[1:]):
            line = pm.Segment(s.static_body, p, q, 2)
            line.friction = 0.8
            line.elasticity = 0.55
            s.add(line)
        s.add_collision_handler(1, 2).begin = self.light
        for i, (k, x, y, a) in enumerate(parts):
            if k in ("ball", "wheel", "cog", "rope"):
                r = {"ball": 30, "wheel": 32, "cog": R, "rope": 30}[k]
                b = self.round_body(x, y, r)
                if k == "rope":
                    b.position = x - 96 * sin(a), y + 96 * cos(a)
                    s.add(pm.PinJoint(s.static_body, b, (x, y), (0, 0)))
                if k == "cog":
                    pin(s, b)
                    for other in self.gears:
                        if abs(other.position.get_distance(b.position) - 2 * R) < 6:
                            s.add(pm.GearJoint(other, b, pi / 8, -1))
                    if not self.gears:
                        motor = pm.SimpleMotor(s.static_body, b, -2.1)
                        motor.max_force = 100000
                        s.add(motor)
                    self.gears.append(b)
            elif k in ("ramp", "spring", "switch", "lever"):
                move = k == "lever"
                b = (
                    pm.Body(2, pm.moment_for_box(2, (164, 18)))
                    if move
                    else pm.Body(body_type=pm.Body.STATIC)
                )
                b.position = x, y
                b.angle = a
                half = 82 if k in ("lever", "ramp") else 38
                shape = pm.Segment(b, (-half, 0), (half, 0), 12)
                shape.friction = 0.8
                shape.elasticity = 1.5 if k == "spring" else 0.18
                shape.collision_type = 2 if k == "switch" else 0
                s.add(b, shape)
                if move:
                    pin(s, b)
            elif k in ("box", "cart"):
                size = (80, 67) if k == "box" else (104, 24)
                b = pm.Body(1.7, pm.moment_for_box(1.7, size))
                b.position = x, y
                b.angle = a
                shape = pm.Poly.create_box(b, size, 2)
                shape.collision_type = 1
                shape.friction = 0.63
                s.add(b, shape)
                if k == "cart":
                    self.extra[i] = []
                    for dx in (-31, 31):
                        wheel = self.round_body(*b.local_to_world((dx, 18)), 18)
                        joint = pm.PivotJoint(b, wheel, wheel.position)
                        joint.collide_bodies = False
                        s.add(joint)
                        self.extra[i].append(wheel)
            else:
                b = None
                if k in ("fan", "magnet"):
                    self.fields.append((k, x, y, a))
            if b and b.body_type == pm.Body.DYNAMIC:
                self.mobile.append((k, b))
            self.bodies.append(b)

    def round_body(self, x, y, r):
        b = pm.Body(1, pm.moment_for_circle(1, 0, r))
        b.position = x, y
        shape = pm.Circle(b, r)
        shape.friction = 0.81
        shape.elasticity = 0.85
        shape.collision_type = 1
        self.space.add(b, shape)
        return b

    def light(self, *args):
        self.on = True
        return True

    def tap(self, p):
        for k, b in reversed(self.mobile):
            if dist(p, b.position) < 54:
                b.apply_impulse_at_local_point((120, -315))
                return
        if any(k == "switch" and dist(p, (x, y)) < 54 for k, x, y, _ in self.parts):
            self.on = not self.on

    def step(self, dt):
        self.t += min(dt, 0.1)
        while self.t >= 1 / 120:
            for k, b in self.mobile:
                for field, x, y, a in self.fields:
                    v = pm.Vec2d(x, y) - b.position
                    if field == "magnet" and k == "wheel" and 2 < v.length < 210:
                        b.apply_force_at_world_point(v.normalized() * 1850, b.position)
                    if field == "fan" and 0 < v.y < 265 and abs(v.x) < 64:
                        b.apply_force_at_world_point((0, -1300), b.position)
                if b.velocity.length > 780:
                    b.velocity = b.velocity.normalized() * 780
                b.angular_velocity = max(-22, min(22, b.angular_velocity))
            self.space.step(1 / 120)
            self.t -= 1 / 120


def picture(parts, world=None, selected=None, t=0):
    s = art.back("land").copy()
    if not world:
        for x in range(18, W, 35):
            for y in range(18, H, 35):
                art.circ(s, (x, y), 2, "#f1ffff", None)
    for i, (k, x, y, a) in enumerate(parts):
        b = world.bodies[i] if world else None
        p = pg.Vector2(x, y)
        if b and k != "rope":
            p = pg.Vector2(*b.position)
            a = b.angle
        if selected == i and not world:
            art.circ(s, p, 44, GOLD, None)
            pg.draw.circle(s, INK, p, 45, 2)
        if k in ("ramp", "lever", "spring", "switch"):
            d = art.polar(82 if k in ("ramp", "lever") else 38, a)
            if k == "switch":
                art.seg(s, p - d, p + d, 22, MINT if world and world.on else art.R)
            elif k == "spring":
                art.item(s, k, p)
                art.seg(s, p - d, p + d, 19, art.T)
            else:
                art.board(s, p - d, p + d)
                if k == "lever":
                    art.circ(s, p, 12, art.T)
        elif k == "cart":
            d = art.polar(48, a)
            art.board(s, p - d, p + d)
            if world:
                for wheel in world.extra[i]:
                    art.wheel(s, wheel.position, 18, wheel.angle)
            else:
                for dx in (-31, 31):
                    art.wheel(s, p + pg.Vector2(dx, 18).rotate_rad(a), 18)
        elif k == "box":
            image = pg.transform.rotate(art.icon(k), -a * 180 / pi)
            s.blit(image, image.get_rect(center=p))
        elif k == "rope":
            q = pg.Vector2(*b.position) if b else p + art.polar(96, a + pi / 2)
            art.rope(s, p, q)
            art.circ(s, p, 12, art.Y)
            art.item(s, "ball", q)
        elif k == "cog":
            art.gear(s, p, R, a)
        elif k == "lamp":
            art.item(s, k, p, 1 if world and world.on else 0)
        elif k == "fan":
            art.item(s, k, p, t * 9 if world else 0)
            for dx in (-28, 0, 28):
                h = p + pg.Vector2(dx, -74)
                art.seg(s, h, h - (0, 22), 4, art.W, BLUE, 1)
                for n in (-1, 1):
                    art.seg(s, h - (0, 22), h - (n * 6, 16), 4, art.W, BLUE, 1)
        else:
            art.item(s, k, p, a)
    return s


class Lab:
    @staticmethod
    def example():
        return [
            ["ramp", 155, 145, 0.31],
            ["ball", 100, 59, 0],
            ["ramp", 340, 205, 0.31],
            ["switch", 529, 319, 0],
            ["lamp", 573, 111, 0],
        ]

    @staticmethod
    def preview(u, parts, x, y):
        u.screen.blit(
            pg.transform.smoothscale(picture(parts), (270, 135)), (x - 135, y - 67)
        )

    def __init__(self, ctx, parts, bonus):
        self.ctx = ctx
        self.parts = parts
        self.palette = list(BASE) + bonus
        self.page = 0
        self.selected = self.pick = self.world = None
        self.cursor = (350, 175)
        self.undo = []
        self.offset = None

    def remember(self):
        self.undo.append(deepcopy(self.parts))
        self.undo = self.undo[-32:]

    def clamp(self, k, x, y, a):
        w, h = 44, 42
        if k in ("ramp", "lever", "switch", "spring"):
            r = 82 if k in ("ramp", "lever") else 38
            w, h = round(abs(cos(a)) * r + 14), round(abs(sin(a)) * r + 14)
        if k == "cart":
            w, h = 61, 59
        if k == "rope":
            x = max(32 + 96 * sin(a), min(W - 32 + 96 * sin(a), x))
            y = max(32 - 96 * cos(a), min(H - 32 - 96 * cos(a), y))
        if k == "cog":
            for j, (token, px, py, _) in enumerate(self.parts):
                if j == self.selected or token != "cog":
                    continue
                v = pg.Vector2(x - px, y - py)
                if 48 < v.length() < 97:
                    v.scale_to_length(2 * R)
                    x, y = px + v.x, py + v.y
                    break
        return round(max(w, min(W - w, x))), round(max(h, min(H - h, y)))

    def add(self, k, pos):
        if self.world or len(self.parts) >= 32 or k not in self.palette:
            return
        self.remember()
        self.selected = len(self.parts)
        a = 0.26 if k == "ramp" else 0.62 if k == "rope" else 0
        x, y = self.clamp(k, pos[0] - X, pos[1] - Y, a)
        self.parts.append([k, x, y, a])
        self.pick = None
        self.ctx.checkpoint()

    def gesture(self, pos, phase):
        x, y = pos[0] - X, pos[1] - Y
        if phase == "start":
            self.offset = None
            if self.world:
                self.world.tap((x, y))
                return
            if self.pick:
                self.add(self.pick, pos)
                return
            self.selected = None
            for i in reversed(range(len(self.parts))):
                k, px, py, a = self.parts[i]
                local = pg.Vector2(x - px, y - py).rotate_rad(-a)
                if (
                    dist((x, y), (px, py)) < 46
                    or k in ("ramp", "lever")
                    and abs(local.x) < 96
                    and abs(local.y) < 29
                ):
                    self.selected = i
                    self.offset = (px - x, py - y)
                    self.remember()
                    break
        elif self.offset and self.selected is not None and not self.world:
            part = self.parts[self.selected]
            part[1:3] = self.clamp(
                part[0], x + self.offset[0], y + self.offset[1], part[3]
            )
            if phase == "end":
                self.offset = None
                if self.undo and self.parts == self.undo[-1]:
                    self.undo.pop()
                self.ctx.checkpoint()

    def direction(self, dx, dy):
        x, y = self.cursor
        self.cursor = (
            max(12, min(W - 12, x + 24 * dx)),
            max(12, min(H - 12, y + 24 * dy)),
        )
        if self.selected is not None and not self.pick and not self.world:
            part = self.parts[self.selected]
            self.remember()
            part[1:3] = self.clamp(
                part[0], part[1] + 24 * dx, part[2] + 24 * dy, part[3]
            )
            self.cursor = tuple(part[1:3])
            self.ctx.checkpoint()

    def action(self, k):
        if k == "bench":
            pos = self.cursor[0] + X, self.cursor[1] + Y
            self.gesture(pos, "start")
            self.gesture(pos, "end")
        elif k == "test":
            self.world = None if self.world else World(self.parts)
            self.pick = self.selected = None
        elif self.world:
            return
        elif k.startswith("take:"):
            self.selected = None
            item = k.split(":")[1]
            self.pick = item if self.pick != item else None
        elif k == "more":
            self.page = (self.page + 1) % ((len(self.palette) + 5) // 6)
            self.pick = None
        elif k == "undo" and self.undo:
            self.parts[:] = self.undo.pop()
            self.selected = self.pick = None
            self.ctx.checkpoint()
        elif k == "delete" and self.selected is not None:
            self.remember()
            del self.parts[self.selected]
            self.selected = None
            self.ctx.checkpoint()
        elif k == "rotate" and self.selected is not None:
            self.remember()
            p = self.parts[self.selected]
            p[3] = (p[3] + pi / 12) % (2 * pi)
            p[1:3] = self.clamp(p[0], p[1], p[2], p[3])
            self.ctx.checkpoint()

    def update(self, dt):
        if self.world:
            self.world.step(dt)

    def draw(self, u, token_button):
        u.panel(382, 295, 722, 372, MILK, 15)
        u.screen.blit(picture(self.parts, self.world, self.selected, u.t), (X, Y))
        if u.focus == "bench":
            u.pic("hand", self.cursor[0] + X, self.cursor[1] + Y, 49)
        u.hit("bench", 382, 295, 700, 350)
        u.panel(879, 295, 246, 371, MILK)
        u.button("gallery", 879, 159, 211, 70, "Budowle", "grid", GOLD, 21)
        if self.world:
            u.pic("hand", 877, 264, 83)
            u.text("Dotknij piłki,", 879, 337, 23)
            u.text("aby ją popchnąć.", 879, 372, 22)
            u.button("test", 511, 538, 417, 82, "Wróć do budowy", "pause", CORAL, 27)
            return
        item = self.pick or (
            self.parts[self.selected][0] if self.selected is not None else None
        )
        u.text(
            "Zębatka" if item == "cog" else PARTS[item] if item else "Wybierz część",
            879,
            229,
            24,
            BLUE,
            210,
        )
        u.text(
            "Pełna plansza!"
            if len(self.parts) >= 32
            else DESCRIPTIONS[item]
            if item
            else "i połóż na planszy.",
            879,
            261,
            19,
            INK,
            220,
        )
        u.button(
            "rotate", 879, 320, 211, 66, "Obróć", "undo", MINT if item else MILK, 22
        )
        u.button(
            "delete", 879, 418, 211, 66, "Zdejmij", "close", CORAL if item else MILK, 22
        )
        for i, k in enumerate(self.palette[self.page * 6 : self.page * 6 + 6]):
            token_button(u, k, 66 + 108 * i, 100, self.pick == k)
        if len(self.palette) > 6:
            u.button("more", 704, 540, 72, 78, icon="right", fill=GOLD)
        u.button("undo", 794, 540, 72, 78, icon="undo")
        u.button("test", 925, 540, 164, 78, "Start", "play", MINT, 26)
