"""How a gibbet `cage` hangs. Under a ceiling it hangs on a chain from it; under open sky (the prison's
yards, whose only roof is the vault 22 m up) it hangs from a short iron beam jutting from the nearest
wall behind it, so it stays 6-8 m up instead of dangling on a 20 m chain."""

from dataclasses import dataclass

from .tile_map import TileMap

HOOK = 8.6  # metres over the cage's floor that a beam carries its hook: the cage hangs about 6-8 m up
REACH = 3  # how many tiles back from the cage the wall carrying its beam may stand
POST_ABOVE = 0.3  # a wall must top the hook by this much for the beam to be set in its face, not a post


@dataclass(frozen=True)
class Beam:
    yaw: float  # facing out of the wall the beam is set in, toward the cage (the wall is at local -X)
    reach: float  # metres from the wall's face out to the hook, over the middle of the cage's tile
    hook: float  # the hook's height over the cage's floor
    parapet: float | None  # height of the parapet whose post carries the beam, None if set in a wall


def beam(tile_map, tx, tz):
    """The beam a cage on (tx, tz) hangs from: out of the nearest wall behind it within `REACH` tiles (a
    low parapet before a tall wall at the same distance). None under a ceiling, or with no wall near."""
    floor = tile_map[tx, tz]
    if floor.ceil:
        return None
    walls = []  # (tiles back, wall's height over the floor, yaw, reach) of the first wall each way
    for (dx, dz), yaw in TileMap.WALL_CHECK:
        k = next((k for k in range(1, REACH + 1) if tile_map[tx + dx * k, tz + dz * k].solid), None)
        if k is None:
            continue
        height = tile_map[tx + dx * k, tz + dz * k].top - floor.floor
        inset = tile_map.wall_inset(tx + dx * (k - 1), tz + dz * (k - 1), dx, dz)
        walls.append((k, height, yaw, (k - 0.5) * TileMap.TILE + inset))
    if not walls:
        return None
    _k, height, yaw, reach = min(walls)
    return Beam(yaw, reach, HOOK, height if height < HOOK + POST_ABOVE else None)
