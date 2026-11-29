"""Low ground fog (`mist=<metres>` on a floor in the legend: the Cemetery of Ashes' waking hollow,
lower field and the Sexton's yard): a thin mist lying over the floor in a few stippled sheets, one over another within that
depth, each drifting slowly its own way. It is only drawn (`WorldView._draw_mist`): it hides nothing
from sight lines and stops nothing.

Where the mist reaches the edge of its floors toward open ground without mist (a path out, a step up),
it thins to fewer sheets; against a wall it lies as thick as anywhere, pooled there.

Pure: the view builds a mesh per sheet from `tiles` and slides its texture by `drift` each frame."""

import math
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
AROUND = tuple((dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz)


@dataclass(frozen=True)
class Layer:
    rise: float  # how high it lies, as a share of the mist's depth
    vx: float  # metres a second its pattern drifts along x and z
    vz: float
    sway: float  # metres it sways to and fro across its drift
    span: float  # metres one repeat of its stippled pattern spans


# The lowest sheet is the thickest and slowest; the ones over it drift faster, each another way, so
# the mist seems to roll rather than slide as one.
LAYERS = (
    Layer(0.25, 0.045, 0.02, 0.35, 6.0),
    Layer(0.5, -0.035, 0.06, 0.5, 8.0),
    Layer(0.92, 0.07, -0.04, 0.6, 10.0),
)
MAX_DRIFT = 0.12  # metres a second no sheet outruns: it must read as still air


def misted(map_, tx, tz):
    """The depth of mist lying over tile (tx, tz): 0 unless it is an open-sky floor with `mist=`."""
    tile = map_[tx, tz]
    if tile.solid or tile.ceil is not None or tile.needs_footing:
        return 0.0
    return tile.mist


def layers_at(map_, tx, tz):
    """How many of the `LAYERS` lie over tile (tx, tz): all of them in the body of the mist, fewer
    where it runs out onto open ground without any. A wall round it holds the mist in."""
    if not misted(map_, tx, tz):
        return 0
    held = sum(1 for dx, dz in AROUND if map_[tx + dx, tz + dz].solid or misted(map_, tx + dx, tz + dz))
    if held == len(AROUND):
        return len(LAYERS)
    return 2 if held >= 5 else 1


def tiles(map_):
    """(tx, tz, floor, depth, layers) of every misted tile."""
    out = []
    for tx, tz, tile in map_.each_tile():
        n = layers_at(map_, tx, tz)
        if n:
            out.append((tx, tz, tile.floor, tile.mist, n))
    return out


def sheet_y(floor, depth, layer):
    """The height of sheet `layer` over a floor at `floor` under mist `depth` deep."""
    return floor + depth * LAYERS[layer].rise


def drift(layer, t):
    """(dx, dz) metres the pattern of sheet `layer` has drifted by time `t`: a steady creep with a
    slow sway across it."""
    s = LAYERS[layer]
    speed = math.hypot(s.vx, s.vz) or 1.0
    sway = s.sway * math.sin(t * 0.11 + layer * 2.1)
    return s.vx * t - s.vz / speed * sway, s.vz * t + s.vx / speed * sway
