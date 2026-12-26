"""Firewood: logs that are split, sawn, bent and burnt, and lumps of charcoal."""
from dataclasses import dataclass

import numpy as np

from picture import rgb
from solid import COAL, WOOD, noise, scatter, smooth

BLOCK_LENGTH, BLOCK_WIDTH = 7.4, 10.5        # of charcoal


@dataclass
class Piece:
    """A piece of wood from start to end. The wedge cuts split it lengthwise."""
    start: tuple
    end: tuple
    radius: float
    seed: int
    cuts: tuple = ()                        # (angle in degrees, distance from the pith)
    bend: float = 0.0                       # how far the middle is off the straight line
    chip: tuple = ()                        # (angle, distance, slope): split off at the start only
    char: float = 0.35                      # 0: fresh, 1: burnt black
    fire: tuple = (-62, 74, 60)             # height of the hottest place, extent in x and y
    block: tuple = (BLOCK_LENGTH, BLOCK_WIDTH)      # of charcoal
    swelling: float = 1.5                   # how much the blocks stand out
    ash: float = 0.0                        # white ash on top of burnt wood
    kind: int = WOOD

    def __post_init__(self):
        start, end = np.array(self.start, float), np.array(self.end, float)
        self.middle, self.length = (start + end) / 2, np.linalg.norm(end - start)
        self.axis = (end - start) / self.length
        side = np.cross(self.axis, (0.0, 1.0, 0.02))
        self.side = side / np.linalg.norm(side)
        self.up = np.cross(self.side, self.axis)
        self.normals = [(np.cos(np.radians(angle)), np.sin(np.radians(angle)), distance)
                        for angle, distance in self.cuts]

        self.reach = self.length / 2 + self.radius + abs(self.bend) + 3

    def cut_distances(self, along, side, up):
        """For every split face the distance to it, positive where wood is missing."""
        result = [side * x + up * y - limit for x, y, limit in self.normals]
        if self.chip:
            angle, limit, slope = self.chip
            angle = np.radians(angle)
            result.append(side * np.cos(angle) + up * np.sin(angle) - limit
                          - slope * (along + self.length / 2))
        return result

    def local(self, points):
        """Position along the wood, and across it to the side and upwards."""
        relative = points - self.middle
        along = relative @ self.axis
        bend = self.bend * (1 - (2 * along / self.length) ** 2)
        return along, relative @ self.side, relative @ self.up - bend

    def distance(self, points, detailed=False):
        """Distance to the surface, negative inside."""
        along, side, up = self.local(points)
        from_pith = np.sqrt(side ** 2 + up ** 2)
        radius = self.radius * (1 + 0.05 * np.sin(along / 13 + self.seed)
                                + 0.05 * np.sin(2 * np.arctan2(up, side) + self.seed * 2))
        across = from_pith - radius
        if detailed:
            across = across - self.relief(points, along, side, up)[0]
        for cut in self.cut_distances(along, side, up):
            if detailed:                    # torn fibres
                cut = cut - 0.55 * noise(side / 2.2, up / 2.2, along / 30, self.seed + 40)
            across = np.maximum(across, cut)
        ends = np.abs(along) - self.length / 2
        if detailed:
            ends = ends + 0.35 * noise(side / 2, up / 2, 0 * up, self.seed + 41)
        return (np.minimum(np.maximum(across, ends), 0)
                + np.hypot(np.maximum(across, 0), np.maximum(ends, 0)))

    def relief(self, points, along, side, up):
        """Height of the bark, cracks (0 to 1), how burnt it is, and a number for every block.

        Fresh bark has long ridges. Burnt wood shrinks and breaks into blocks,
        in rows around the log like bricks.
        """
        size = min(1.0, self.radius / 13)
        burnt = self.burnt(points)
        ridges = 1 - np.abs(noise(side / 3.4, up / 3.4, along / 17, self.seed + 43)) * 2.4
        plates = noise(side / 5, up / 5, along / 7, self.seed + 44)
        bark = 0.9 * ridges + 0.7 * plates - 0.4

        wander = noise(side / 9, up / 9, along / 12, self.seed + 45)
        row = along / self.block[0] + 0.75 * wander
        number = np.floor(row)
        around = np.arctan2(up, side) * self.radius / self.block[1]
        around = around + scatter(number, self.seed) * 7 + 0.35 * noise(
            side / 5, up / 5, along / 5, self.seed + 46)
        column = np.floor(around)
        to_row = 0.5 - np.abs(row - number - 0.5)
        to_column = 0.5 - np.abs(around - column - 0.5)
        width = 0.75 + 0.5 * scatter(number + 3 * column, self.seed + 5)
        edge = np.minimum(to_row * self.block[0], to_column * self.block[1] + 0.25) / width
        cracks = 1 - smooth(0.25, 1.15, edge)
        block = scatter(number * 7 + column * 13, self.seed + 9)
        blocks = 1.1 * smooth(0.0, 2.2, edge) + 0.7 * block - 0.7
        return size * (bark * (1 - burnt) + self.swelling * blocks * burnt), cracks, burnt, block

    def burnt(self, points):
        """0: fresh wood, 1: charcoal. The middle of the pile burns first."""
        centre, width, height = self.fire
        heat = np.exp(-(np.hypot(points[..., 0] / width, (points[..., 1] - centre) / height)) ** 2)
        uneven = noise(points[..., 0] / 15, points[..., 1] / 12, points[..., 2] / 15,
                       self.seed + 7)
        return smooth(0.40, 0.72, self.char * 0.62 + heat * 0.42 + uneven * 0.34)

    def material(self, points, normal):
        """Colour of the surface, cracks that can glow, and how burnt it is."""
        along, side, up = self.local(points)
        from_pith = np.hypot(side, up)
        seed = self.seed * 10
        height, cracks, burnt, block = self.relief(points, along, side, up)
        height = height / min(1.0, self.radius / 13)
        bark = mix(rgb(44, 30, 22), rgb(142, 104, 76), smooth(-0.9, 1.1, height))

        # Split faces: pale wood with fibres
        fibres = noise(side / 0.9, up / 0.9, along / 26, seed + 3)
        streaks = noise(side / 3, up / 3, along / 40, seed + 4)
        split = (rgb(224, 168, 108) * (0.80 + 0.35 * fibres + 0.40 * streaks)[:, None]).clip(0.02)
        is_split = np.zeros(len(points))
        for cut in self.cut_distances(along, side, up):
            is_split = np.maximum(is_split, smooth(-1.3, -0.7, cut))

        # Sawn ends: rings around the pith, and cracks from the middle outwards
        wobbly = from_pith + 0.7 * noise(side / 5, up / 5, 0 * up, seed + 5)
        rings = 0.80 + 0.22 * np.cos(wobbly * 2 * np.pi / 2.3)
        angle = np.arctan2(up, side)
        ray = np.abs(noise(np.cos(angle) * 2.2, np.sin(angle) * 2.2, 0 * up, seed + 6))
        end_crack = np.exp(-ray / 0.035) * smooth(0.05, 0.5, from_pith / self.radius)
        end = rgb(204, 140, 88) * (rings * (1 - 0.8 * end_crack))[:, None]
        end = mix(end, rgb(78, 50, 34), smooth(0.86, 0.93, wobbly / self.radius))
        is_end = smooth(-0.9, -0.4, np.abs(along) - self.length / 2)

        colour = mix(mix(bark, split, is_split), end, is_end)

        # Charcoal: black, with a grey bloom of ash on top of the blocks
        char = burnt * (1 - 0.45 * is_end) * (1 - 0.72 * is_split)
        coal = rgb(50, 44, 43) * (0.55 + 0.9 * block)[:, None]
        bloom = smooth(0.35, 0.9, block + 0.45 * fibres) * (1 - cracks)
        coal = mix(coal, rgb(176, 164, 158), 0.55 * bloom)
        if self.ash:                        # a little blue, or the firelight makes it brown
            lies = smooth(0.30, 0.95, normal[:, 1] + 0.9 * streaks + 0.6 * fibres + 0.3 * block)
            coal = mix(coal * 0.30, 1.25 * rgb(190, 222, 255), self.ash * lies * (1 - cracks))
        coal = coal * (1 - 0.88 * cracks)[:, None]
        colour = mix(colour, coal, char * 0.95)
        return colour, cracks * (1 - is_end) * (1 - is_split), char


def coal(random, middle, size, seed):
    """A lump of charcoal."""
    turn = random.uniform(0, np.pi)
    half = np.array([np.cos(turn), random.uniform(-0.25, 0.25), np.sin(turn)]) * size
    cuts = tuple((random.uniform(0, 360), size * random.uniform(0.35, 0.8)) for _ in range(3))
    return Piece(tuple(middle - half), tuple(middle + half), size, seed, cuts, char=1.5, kind=COAL)


def mix(first, second, share):
    """Blends two colours for every point."""
    share = np.asarray(share)[:, None]
    return first * (1 - share) + second * share
