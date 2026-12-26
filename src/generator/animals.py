"""Round things made of balls and cones that melt into each other: fox, owl,
toadstools and stones."""
from typing import NamedTuple

import numpy as np

from picture import rgb
from solid import SOLID, noise, smooth


class Ball(NamedTuple):
    """An ellipsoid."""
    middle: tuple
    radii: tuple
    colour: tuple
    tilt: float = 0.0                       # degrees, counterclockwise as we see it

    def distance(self, points):
        x, y, z = (points - np.array(self.middle)).T
        cos, sin = np.cos(np.radians(self.tilt)), np.sin(np.radians(self.tilt))
        relative = np.stack([x * cos + y * sin, y * cos - x * sin, z], -1)
        radii = np.array(self.radii, float)
        size = np.linalg.norm(relative / radii, axis=-1)
        slope = np.linalg.norm(relative / radii ** 2, axis=-1)
        return np.where(size < 1e-3, -radii.min(), size * (size - 1) / np.maximum(slope, 1e-9))

    def corners(self):
        radius = max(self.radii)
        return np.array([np.array(self.middle) - radius, np.array(self.middle) + radius])


class Cone(NamedTuple):
    """From one ball to another one, with everything in between."""
    start: tuple
    end: tuple
    start_radius: float
    end_radius: float
    colour: tuple

    def distance(self, points):
        start = np.array(self.start, float)
        axis = np.array(self.end, float) - start
        share = np.clip((points - start) @ axis / (axis @ axis), 0, 1)
        radius = self.start_radius + (self.end_radius - self.start_radius) * share
        return np.linalg.norm(points - start - share[:, None] * axis, axis=-1) - radius

    def corners(self):
        radius = max(self.start_radius, self.end_radius)
        ends = np.array([self.start, self.end], float)
        return np.array([ends.min(0) - radius, ends.max(0) + radius])


class Body:
    """Parts that melt into each other, with a coat."""
    kind = SOLID

    def __init__(self, *parts, seed=0, blend=1.2, roughness=0.25, grain=(1.0, 3.0), contrast=0.25,
                 spots=(), spot_colour=None, turn=None):
        """grain: size of the hairs across and along; turn: rotation around the height axis."""
        self.parts, self.seed, self.blend = parts, seed, blend
        self.roughness, self.grain, self.contrast = roughness, grain, contrast
        self.spots, self.spot_colour = spots, spot_colour
        corners = np.concatenate([part.corners() for part in parts])
        self.middle = (corners.min(0) + corners.max(0)) / 2
        self.reach = np.linalg.norm(corners.max(0) - self.middle) + 2

    def distance(self, points, detailed=False):
        """Distance to the surface, negative inside."""
        distances = np.array([part.distance(points) for part in self.parts])
        closest = distances.min(0)
        melted = closest - self.blend * np.log(
            np.exp(-(distances - closest) / self.blend).sum(0))
        melted = np.where(closest < 8, melted, closest - self.blend)
        if detailed:
            melted = melted - self.roughness * self._hair(points)
        return melted

    def _hair(self, points):
        across, along = self.grain
        return noise(points[:, 0] / along, points[:, 1] / across, points[:, 2] / along,
                     self.seed + 80)

    def material(self, points, _normal):
        """The colour of the closest parts; nothing here burns."""
        distances = np.array([part.distance(points) for part in self.parts])
        share = np.exp(-(distances - distances.min(0)) / 0.35)
        colours = np.array([part.colour for part in self.parts])
        colour = (share.T @ colours) / share.sum(0)[:, None]
        colour = colour * (1 + self.contrast * 1.6 * self._hair(points))[:, None].clip(0.2)
        for x, y, z, radius in self.spots:
            distance = np.linalg.norm(points - np.array([x, y, z]), axis=1)
            spot = smooth(radius + 0.35, radius - 0.35, distance)[:, None]
            colour = colour * (1 - spot) + self.spot_colour * spot
        return colour, 0, 0


ORANGE, GOLD, RUST = rgb(230, 130, 46), rgb(240, 158, 72), rgb(176, 112, 60)
CREAM, SOOT = rgb(246, 232, 210), rgb(34, 24, 22)
HEAD = (16.0, 14.5, 14.0)                   # middle of the head of the fox


def fox(x, y, z, size):
    """Asleep, curled up, its head on the brush and its face towards us.

    x, y, z: the ground below its middle. The eyes are drawn by campfire.py.
    """
    def at(dx, dy, dz):
        return x + dx * size, y + dy * size, z + dz * size

    def ball(position, radii, colour, tilt=0.0):
        return Ball(at(*position), tuple(np.array(radii) * size), colour, tilt)

    def cone(start, end, start_radius, end_radius, colour):
        return Cone(at(*start), at(*end), start_radius * size, end_radius * size, colour)

    def on_head(dx, dy, dz):
        return HEAD[0] + dx, HEAD[1] + dy, HEAD[2] + dz

    body = Body(
        ball((-9, 11.5, 0), (21, 13.0, 13), ORANGE, 4), ball((-15, 10, 6), (14, 12.0, 10), GOLD),
        ball((8, 10, 1), (13, 10, 10), ORANGE), ball((-8, 19, -3), (15, 6, 7), RUST, 4),
        seed=1, blend=1.6 * size, roughness=0.8 * size, contrast=0.35)
    brush = Body(
        cone((-31, 7, 5), (-23, 5.4, 16), 4.0, 5.6, RUST), cone((-23, 5.4, 16), (-9, 5.0, 21), 5.6, 6.2, RUST),
        cone((-9, 5.0, 21), (5, 4.6, 23), 6.2, 5.2, ORANGE), cone((5, 4.6, 23), (17, 3.0, 23), 5.2, 2.4, RUST),
        seed=2, blend=0.8 * size, roughness=1.0 * size, contrast=0.45)
    head = Body(
        ball(on_head(0, 1, 0), (10.4, 8.6, 8), ORANGE), ball(on_head(0, 4.5, 3.5), (6.5, 4.5, 4.5), GOLD),
        ball(on_head(-8.2, -2.5, 1), (5.0, 5.2, 5), ORANGE, 25), ball(on_head(8.2, -2.5, 1), (5.0, 5.2, 5), ORANGE, -25),
        ball(on_head(-7.0, -5.4, 4.0), (5.0, 3.0, 3.4), CREAM, -28), ball(on_head(7.4, -5.4, 4.0), (5.0, 3.0, 3.4), CREAM, 28),
        cone(on_head(0, 0.5, 6), on_head(0.4, -4.6, 13), 3.9, 2.2, GOLD),
        cone(on_head(-2.4, -4.2, 6.5), on_head(-0.6, -6.6, 12.6), 3.0, 1.9, CREAM),
        cone(on_head(2.8, -4.2, 6.5), on_head(1.4, -6.6, 12.6), 3.0, 1.9, CREAM),
        seed=3, blend=0.6 * size, roughness=0.45 * size, contrast=0.3)
    ears = Body(
        *(part for side in (-1, 1) for part in (
            cone(on_head(side * 6.4, 6.0, -1), on_head(side * 9.0, 12.6, -1.5), 5.0, 1.7, ORANGE),
            cone(on_head(side * 9.0, 12.6, -1.5), on_head(side * 9.9, 15.2, -1.6), 1.8, 0.6, SOOT),
            cone(on_head(side * 6.6, 7.2, 2.6), on_head(side * 8.7, 12.0, 0.0), 3.0, 0.9, rgb(104, 62, 46)))),
        seed=7, blend=0.35 * size, roughness=0.2 * size)
    details = Body(
        ball(on_head(0.4, -4.6, 15.2), (2.0, 1.5, 1.2), SOOT), seed=4, blend=0.1 * size, roughness=0.0 * size)
    paw = Body(
        cone((20, 3.4, 19), (29, 2.8, 24), 3.2, 2.8, ORANGE), ball((30.5, 2.6, 24.6), (3.0, 2.4, 2.6), rgb(110, 66, 40)),
        seed=8, blend=0.5 * size, roughness=0.3 * size)
    return body, brush, head, ears, details, paw


FEATHER, BREAST, DISC, BEAK = rgb(120, 84, 52), rgb(190, 150, 104), rgb(168, 126, 84), rgb(214, 150, 50)


def owl(x, y, z, size):
    """Sits on a branch. x, y, z: its feet. The eyes are drawn by campfire.py."""
    def at(dx, dy, dz):
        return x + dx * size, y + dy * size, z + dz * size

    def ball(position, radii, colour, tilt=0.0):
        return Ball(at(*position), tuple(np.array(radii) * size), colour, tilt)

    return (Body(
        ball((0, 11, 0), (8.2, 11.5, 7), FEATHER), ball((0, 9.5, 3.2), (5.6, 8.6, 5), BREAST),
        ball((0, 22, 1), (8.0, 6.6, 6.6), FEATHER),
        Cone(at(-5, 26, 1), at(-7.6, 32, 0.5), 2.4 * size, 0.5 * size, FEATHER),
        Cone(at(5, 26, 1), at(7.6, 32, 0.5), 2.4 * size, 0.5 * size, FEATHER),
        ball((-7.4, 11, 0.5), (2.6, 9.6, 5.5), rgb(84, 58, 38), -6), ball((7.4, 11, 0.5), (2.6, 9.6, 5.5), rgb(84, 58, 38), 6),
        ball((-3.6, 22.4, 5.4), (3.7, 3.9, 2.4), DISC), ball((3.6, 22.4, 5.4), (3.7, 3.9, 2.4), DISC),
        seed=5, blend=0.6, roughness=0.5, grain=(1.5, 1.6), contrast=0.6),
        Body(Cone(at(0, 21, 8.0), at(0, 18.4, 8.4), 1.1 * size, 0.35 * size, BEAK),
             Cone(at(-3.4, 0.2, 3), at(-3.4, 0.0, 5), 1.0 * size, 0.8 * size, BEAK),
             Cone(at(3.4, 0.2, 3), at(3.4, 0.0, 5), 1.0 * size, 0.8 * size, BEAK),
             seed=6, blend=0.1, roughness=0.0))


class Toadstool(Body):
    """A red cap with white spots on a pale stem."""

    def __init__(self, x, y, z, size, seed):
        random = np.random.default_rng(seed)
        self.rim = y + 8.6 * size
        spots = []
        for turn, height in ((20, 0.42), (62, 0.72), (100, 0.35), (142, 0.62), (175, 0.25), (85, 0.98),
                             (250, 0.6), (310, 0.7)):
            turn, height = np.radians(turn + random.uniform(-8, 8)), np.arcsin(min(height, 1))
            spots.append((x + 11.6 * size * np.cos(turn) * np.cos(height), self.rim + 9.4 * size * np.sin(height),
                          z + 11.6 * size * np.sin(turn) * np.cos(height), size * random.uniform(1.3, 2.2)))
        stem = rgb(236, 224, 200)
        super().__init__(
            Ball((x, self.rim, z), (11.6 * size, 9.4 * size, 11.6 * size), rgb(196, 26, 18)),
            seed=seed, blend=0.3, roughness=0.12, grain=(2, 2), contrast=0.1,
            spots=spots, spot_colour=rgb(250, 240, 222))
        self.stem = (Cone((x, y - 1, z), (x, self.rim + 2 * size, z), 3.7 * size, 2.5 * size, stem),
                     Ball((x, self.rim - 2.2 * size, z), (4.0 * size, 1.1 * size, 4.0 * size), stem))
        self.gills = rgb(210, 180, 150)
        self.middle = np.array([x, y + 8 * size, z])
        self.reach = 17 * size

    def _stem_distance(self, points):
        return np.minimum(*(part.distance(points) for part in self.stem))

    def distance(self, points, detailed=False):
        cap = np.maximum(super().distance(points, detailed), self.rim - points[:, 1])
        return np.minimum(cap, self._stem_distance(points))

    def material(self, points, normal):
        colour, _, _ = super().material(points, normal)
        below = smooth(0.7, 0.2, points[:, 1] - self.rim)[:, None]
        colour = colour * (1 - below) + self.gills * below
        is_stem = (self._stem_distance(points) < 0.25)[:, None]
        return np.where(is_stem, self.stem[0].colour, colour), 0, 0


def stone(x, y, z, radii, seed):
    """A grey stone, not quite round, black with soot on the side of the fire."""
    shade = np.random.default_rng(seed).uniform(0.75, 1.25)
    grey = rgb(122, 116, 112) * shade
    return Body(Ball((x, y + radii[1] * 0.55, z), radii, grey, (seed * 37 % 21) - 10.0),
                Ball((x + radii[0] * 0.3, y + radii[1] * 0.35, z + 1), np.array(radii) * 0.8, grey),
                seed=seed, blend=1.0, roughness=1.1, grain=(3.4, 4.6), contrast=0.35)
