"""Solid things: a small 3D scene, rendered by walking along the line of sight.

Coordinates: x to the right, y up, z towards us. In the plane z = 0 a unit is a
C64 pixel, and the origin is the vanishing point. Things can also be modelled in
units of their own, see World.

A piece of the scene needs: middle and reach (nothing of it is further away from
the middle), distance(points, detailed), material(points, normal), and kind.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from noise import noise3
from screen import HEIGHT, ORIGIN_X, ORIGIN_Y, SCALE, WIDTH

OVERSAMPLING = 2
WOOD, COAL, SOLID = range(3)                # kinds of pieces: solid ones never glow


class Rendering(NamedTuple):
    """Everything has the size of the screen; coverage goes from 0 to 1."""
    coverage: np.ndarray
    lit: np.ndarray                         # by the fire
    embers: np.ndarray                      # where it can glow
    solid: np.ndarray                       # where it is neither wood nor coal
    in_front: np.ndarray                    # 1: hides the flames, less: is behind them
    moonlit: np.ndarray


def noise(x, y, z, seed):
    """Noise that does not repeat within the scene."""
    # Always the same table, which is slow to make, but another part of it for every seed
    return noise3(x + 32 + seed * 7.31, y + 32 + seed * 3.77, z + 32 + seed * 5.13,
                  64, 64, 64, 1)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def scatter(number, seed):
    """A value from 0 to 1 that looks random but is always the same for a number."""
    return np.abs(np.sin(number * 12.9898 + seed * 78.233) * 43758.5453) % 1


@dataclass
class World:
    """All pieces of a scene, the light, and where we look from.

    A model with its own units is made smaller by size, so that its ground gets
    to the height base.
    """
    pieces: tuple
    lights: tuple                           # of the fire: position, strength, colour
    vanishing: tuple                        # C64 pixel
    eye: tuple
    ground: float
    rows: tuple                             # part of the screen that can contain something
    columns: tuple
    nearest: float                          # from the eye
    farthest: float
    embers: tuple                           # height of the hottest place, extent in x and y
    front: tuple                            # z where flames are in front of things, and behind them
    size: float = 1.0
    base: float = None
    moon: tuple = ()                        # direction, its colour, colour of the sky
    parts: int = 24                         # tasks for the processors

    def __post_init__(self):
        base = self.ground if self.base is None else self.base
        self._eye = np.array([0.0, (self.eye[1] - base) / self.size + self.ground,
                              self.eye[2] / self.size])
        self._nearest, self._farthest = self.nearest / self.size, self.farthest / self.size

    def render(self):
        """Returns a Rendering."""
        rows = np.arange(self.rows[0] * OVERSAMPLING, self.rows[1] * OVERSAMPLING)
        columns = np.arange(self.columns[0] * OVERSAMPLING, self.columns[1] * OVERSAMPLING)
        row, column = np.meshgrid(rows, columns, indexing='ij')
        x = ((column + 0.5) / OVERSAMPLING - ORIGIN_X) / SCALE + 160 - self.vanishing[0]
        y = self.vanishing[1] - ((row + 0.5) / OVERSAMPLING - ORIGIN_Y) / SCALE
        direction = np.stack([x, y, 0 * x], -1).reshape(-1, 3) - np.array(self.eye)
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)

        with ProcessPoolExecutor() as executor:
            values = np.concatenate(list(executor.map(self._trace, np.array_split(direction, self.parts))))

        n = OVERSAMPLING
        values = values.reshape(len(rows) // n, n, len(columns) // n, n, 10).mean((1, 3))
        full = np.zeros((HEIGHT, WIDTH, 10))
        full[self.rows[0]:self.rows[1], self.columns[0]:self.columns[1]] = values
        coverage = full[..., 0]
        full[..., 1:] /= np.maximum(coverage, 1e-6)[..., None]
        return Rendering(coverage, full[..., 1:4], full[..., 4], full[..., 5] * coverage,
                         full[..., 6], full[..., 7:10])

    def _trace(self, direction):
        """Coverage, colour, embers, solid, in_front and moonlight for a number of lines of sight."""
        travelled, hit = self._march(direction)
        points = self._eye + direction[hit] * travelled[hit, None]
        values = np.zeros((len(direction), 10))
        if hit.any():
            values[hit, 0] = 1
            values[hit, 1:4], values[hit, 4], values[hit, 5], values[hit, 7:10] = (
                self._shade(points))
            values[hit, 6] = 0.25 + 0.75 * smooth(*self.front, points[:, 2])
        return values

    def _scene_distance(self, points, detailed=False):
        """Distance to the closest piece. Pieces that are too far away to matter are skipped."""
        return self._closest(points, detailed)[0]

    def _closest(self, points, detailed=False):
        best = np.full(len(points), 1e9)
        owner = np.zeros(len(points), int)
        for number, piece in enumerate(self.pieces):
            at_least = np.linalg.norm(points - piece.middle, axis=1) - piece.reach
            near = np.where(at_least < best)[0]
            if len(near):
                distance = piece.distance(points[near], detailed)
                closer = distance < best[near]
                best[near[closer]] = distance[closer]
                owner[near[closer]] = number
        return best, owner

    def _march(self, direction):
        travelled = np.full(len(direction), self._nearest)
        active = np.arange(len(direction))
        hit = np.zeros(len(direction), bool)
        for _ in range(70):
            points = self._eye + direction[active] * travelled[active, None]
            distance = self._scene_distance(points) - 1.4            # leaves room for the bark
            travelled[active] += np.maximum(distance, 0.02) * 0.92
            active = active[(distance > 0.05) & (travelled[active] < self._farthest)]
        # Close to the surface: small steps, with all details
        near = np.where(travelled < self._farthest)[0]
        for _ in range(26):
            points = self._eye + direction[near] * travelled[near, None]
            distance = self._scene_distance(points, True)
            hit[near] |= distance < 0.12
            travelled[near] += np.where(hit[near], 0, np.maximum(distance, 0.05) * 0.7)
            near = near[~hit[near] & (travelled[near] < self._farthest)]
        return travelled, hit

    def _shade(self, points):
        """The colour in the light of the fire, embers, solid, and the colour in the moonlight."""
        owner = self._closest(points, True)[1]
        normal, albedo = np.zeros_like(points), np.zeros_like(points)
        cracks, char = np.zeros(len(points)), np.zeros(len(points))
        for number, piece in enumerate(self.pieces):
            own = owner == number
            if own.any():
                normal[own] = _normal(piece, points[own])
                albedo[own], cracks[own], char[own] = piece.material(points[own], normal[own])

        open_space = np.ones(len(points))                       # corners are darker
        for distance in (2.0, 5.0, 10.0):
            room = self._scene_distance(points + normal * distance)
            open_space *= np.clip(0.25 + 0.75 * room / distance, 0.15, 1)

        colour = albedo * self.firelight(points, normal)
        colour *= (0.25 + 0.75 * open_space)[:, None]
        moonlit = albedo * self.moonlight(points, normal, open_space)

        # Embers: in the cracks of charred wood, and on the side towards the coals
        x, y = points[:, 0], points[:, 1]
        centre, width, height = self.embers
        near_heat = np.exp(-(np.hypot(x / width, (y - centre) / height)) ** 4)
        below = smooth(0.25, -0.7, normal[:, 1]) * smooth(self.ground + 37, self.ground + 11, y)
        hidden = 1 - smooth(0.35, 0.95, open_space)
        kind = np.array([piece.kind for piece in self.pieces])[owner]
        embers = np.where(kind == COAL, 0.35 + 0.75 * cracks + 0.5 * hidden,
                          cracks * char * (0.25 + 0.9 * smooth(self.ground + 63, self.ground + 15, y)) + 0.6 * below * char)
        embers = np.where(kind == SOLID, 0, np.clip(embers, 0, 1.15) * near_heat)
        return colour, embers, kind == SOLID, moonlit

    def firelight(self, points, normal):
        """The light that arrives from the fire."""
        result = np.zeros_like(points)
        for position, strength, tint in self.lights:
            to_light = np.array(position, float) - points
            distance = np.linalg.norm(to_light, axis=1)
            to_light /= distance[:, None]
            facing = np.clip((normal * to_light).sum(1) * 0.85 + 0.15, 0, 1)
            visible = self._visible(points + normal * 1.5, to_light, distance)
            amount = strength / (distance ** 2 + 500) * facing * (0.12 + 0.88 * visible)
            result += amount[:, None] * np.array(tint)
        return result

    def moonlight(self, points, normal, open_space):
        """The light of the moon, and a little from the whole sky."""
        if not self.moon:
            return np.zeros_like(points)
        direction, moon, sky = (np.array(value, float) for value in self.moon)
        direction = direction / np.linalg.norm(direction)
        facing = np.clip(normal @ direction, 0, 1)
        visible = self._visible(points + normal * 1.5, direction[None], 300.0)
        from_sky = open_space * (0.5 + 0.5 * normal[:, 1])
        return (facing * visible)[:, None] * moon + from_sky[:, None] * sky

    def _visible(self, points, direction, distance):
        """Soft shadows: 0 where something is in the way."""
        result = np.ones(len(points))
        travelled = np.full(len(points), 1.0)
        for _ in range(18):
            room = self._scene_distance(points + direction * travelled[:, None])
            inside = travelled < distance
            result = np.where(inside, np.minimum(result, 5 * room / travelled + 0.2), result)
            travelled += np.clip(room, 1.2, 14)
        return np.clip(result, 0, 1)


def _normal(piece, points):
    step = 0.35
    gradient = np.stack([piece.distance(points + step * axis, True)
                         - piece.distance(points - step * axis, True) for axis in np.eye(3)], 1)
    return gradient / np.maximum(np.linalg.norm(gradient, axis=1, keepdims=True), 1e-9)
