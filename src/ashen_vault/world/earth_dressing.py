"""What shows in walls cut in the bare ground (`lining=earth_wall` in a floor's legend: the Verdant
Hollow's Burrow and the House's cellar): cracks where the soil has dried, stones bedded in it, the ends
of roots, and clods fallen along its foot. Laid out here from the map alone, one `Face` to every stretch
of such a wall, no two neighbours alike, so it goes round furnished rooms too and is always the same.

Pure: `World` turns each face into a static `earth_face` prop."""

import math
import random
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap

LINING = "earth_wall"
LOOKS = ("crack", "stones", "roots", "slump")
SIDES = ((1, 0), (0, 1), (-1, 0), (0, -1))


@dataclass(frozen=True)
class Face:
    tx: int  # the floor it is seen from
    tz: int
    x: float  # the middle of the wall's foot
    y: float
    z: float
    yaw: float  # local +X out of the wall
    height: float  # up to the ceiling
    look: str
    seed: int


def faces(map_):
    """A `Face` for every side of an earth-lined floor that a wall stands on."""
    out = []
    for tx, tz, tile in map_.each_tile():
        if tile.solid or tile.lining != LINING or tile.ceil is None:
            continue
        x, z = TileMap.center(tx, tz)
        for dx, dz in SIDES:
            wall = map_[tx + dx, tz + dz]
            if not wall.solid or wall.thin:
                continue
            rng = random.Random(tx * 7919 + tz * 104729 + dx * 13 + dz * 31)
            out.append(
                Face(
                    tx,
                    tz,
                    x + dx * TileMap.TILE / 2,
                    tile.floor,
                    z + dz * TileMap.TILE / 2,
                    math.atan2(-dz, -dx),
                    tile.ceil - tile.floor,
                    # stepping along a wall steps through the looks, so the next face differs
                    LOOKS[(tx + tz * 3 + (dx + 2 * dz) % 4) % len(LOOKS)],
                    rng.randrange(1 << 16),
                )
            )
    return out
