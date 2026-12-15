"""Roots grown through the ceilings of the Verdant Hollow's houses and burrows (`dress=roots` in a
floor's legend, on a tile with a ceiling): they break in over the tops of the walls, creep along the
ceiling from tile to tile and let roots and twigs hang. They are laid out here from the map alone, so
they grow over furnished tiles too and the same map always grows the same way.

Pure: `World` turns each tuft into a static `ceiling_roots` prop."""

import random
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.wall_cracks import dressed

HALF = TileMap.TILE / 2
DRESS = "roots"
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
WANDER = 0.65  # metres a root may cross a tile's edge to either side of the edge's middle
HEADROOM = 2.1  # metres over the floor that nothing hangs below, so no root dangles in your face
MIN_HANG = 0.2  # the least a root hangs, under the lowest ceilings
MAX_HANG = 1.7  # the most, under the highest


@dataclass(frozen=True)
class Tuft:
    tx: int
    tz: int
    links: tuple  # (x, z) from the tile's middle where a root runs on to the next tile's ceiling
    walls: tuple  # (x, z) where one breaks in over a wall
    hang: float  # metres its longest root may hang
    seed: int


def _rooted(tile):
    return not tile.solid and tile.ceil is not None and dressed(tile, DRESS)


def _crossing(tx, tz, dx, dz):
    """Where a root crosses the edge toward (dx, dz), from the tile's middle: the same point of the
    edge seen from either of the two tiles it parts."""
    edge = (min(tx, tx + dx), min(tz, tz + dz), abs(dx))
    off = random.Random(edge[0] * 7919 + edge[1] * 104729 + edge[2]).uniform(-WANDER, WANDER)
    return (dx * HALF, off) if dx else (off, dz * HALF)


def tufts(map_):
    """A `Tuft` for every floor tile dressed in roots."""
    out = []
    for tx, tz, tile in map_.each_tile():
        if not _rooted(tile):
            continue
        links, walls = [], []
        for dx, dz in SIDES:
            nb = map_[tx + dx, tz + dz]
            if nb.solid:
                walls.append(_crossing(tx, tz, dx, dz))
            elif _rooted(nb) and nb.ceil == tile.ceil:
                links.append(_crossing(tx, tz, dx, dz))
        hang = min(max(tile.ceil - tile.floor - HEADROOM, MIN_HANG), MAX_HANG)
        out.append(Tuft(tx, tz, tuple(links), tuple(walls), hang, tx * 131 + tz * 17))
    return out
