"""What people built on the far shore of the lake: a pagoda and a town. So far away that every pixel counts."""
import numpy as np

# #: dark, -: roof in the light of the moon, r: red wall, o: window
PAGODA = """
.........#.........
.........#.........
........###........
.........#.........
........###........
.........#.........
........###........
.........#.........
.......--###.......
....#.--#####.#....
....-##########....
.......r#r#r.......
......--#####......
...#.--#######.#...
...-############...
......r#r#r#r......
.....---######.....
..#.---########.#..
..-##############..
.....r##r#r##r.....
....---########....
.#.---##########.#.
.-################.
....r#r#r#r#r#r....
...----#########...
#.----###########.#
-##################
...r#oo#r#r#oo#r...
...r#oo#r#r#oo#r...
..###############..
""".split()


def paint_pagoda(light, column, ground, colours):
    """Column of its middle, row of the ground below it, and the light of every kind of pixel."""
    top, left = ground - len(PAGODA) + 1, column - len(PAGODA[0]) // 2
    for row, line in enumerate(PAGODA):
        for place, kind in enumerate(line):
            if kind != '.':
                light[top + row, left + place] = colours[kind]


def _paint_house(light, left, base, width, height, gable, walls, roof, edge):
    """Gable: we see its triangle, otherwise the long side of the roof. The moon is on the left."""
    rows, slope = ((width + 3) // 2, 1) if gable else (3, 1.5)
    top = base - height - rows
    for row in range(rows):                             # the eaves are wider than the walls
        inset = round((rows - 1 - row) * slope)
        first, last = left - 1 + inset, left + width + 1 - inset
        light[top + row, first:last] = roof
        light[top + row, first] = edge
        if not row:
            light[top, first:last] = edge
    light[base - height:base + 1, left:left + width] = walls


def paint_town(light, first, last, ground, layers, window):
    """Low houses between two columns, those in the back first. Ground: the row of the shore for every column.

    Layers: how many rows higher they stand, and the light of their walls, roofs and the edges of the roofs.
    """
    random = np.random.default_rng(14)
    for up, walls, roof, edge in layers:
        column = first + 2 * up
        while column < last - 2 * up - 10:
            gable = random.random() < 0.35
            width, height = int(random.choice((3, 5)) if gable else random.integers(8, 14)), int(random.integers(2, 4))
            base = int(ground[column:column + width].min()) - up
            _paint_house(light, column, base, width, height, gable, walls, roof, edge)
            light[base:base + up + 1, column - 2:column + width + 2] = walls
            for place in range(column + 1, column + width - 1, 3):
                if random.random() < 0.55:
                    row = base - int(random.integers(1, height + 1)) + 1
                    light[row, place:place + 1 + int(random.integers(2))] = window * random.uniform(0.3, 0.9)
            column += width + int(random.choice((0, 1, 2, 2, 4)))
