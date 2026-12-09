"""The open gorge: on a map with `[meta] open_gorge = true` (the Verdant Hollow) every chasm that reaches
the grid's west or east edge runs on past it out of sight: the river at its bottom, the cliffs either side
up to its banks, and the forest closing each bank, rows of trees before a dense undergrowth, so the gorge
seems to run on for ever into the fog instead of ending at the map's rim.

Pure: this lays it out; `render/mesh_builder.py` builds the river, cliffs, banks and undergrowth into the
static mesh, drawn under the land's own fog, and `World` plants the trees as `far_tree` props."""

import math
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
REACH = 260.0  # metres the gorge runs on past the edge: the Hollow's fog (160 m) closes long before
FIRST_CELL = 2.0  # the river's cells by the edge: as fine as a tile's, so the seam doesn't warp
LAST_CELL = 32.0
BANDS = 6  # bands of cells of each size, each size twice the last
FOREST_DEPTH = 60.0  # metres each stand of undergrowth runs back from the brink
SET_BACK_MIN, SET_BACK_MAX = 3.5, 7.0  # metres of bank between the brink and a stand, the front trees on it
STAND_MIN, STAND_MAX = 6.0, 16.0  # metres a stand runs along the bank
THICKET_MIN, THICKET_MAX = 2.5, 5.0  # metres a stand rises over its bank: undergrowth, under the crowns
FOREST_SIDE = "vine_wall"
FOREST_TOP = "canopy"
TREE_ROWS = (1.6, 6.0)  # metres back from the brink of the forest's two front rows of trees
TREE_GAP = 5.0  # metres between the trees along a row
TREE_SWAY = 1.2  # metres a tree stands off its place in the row, either way along it
TREES_OUT = 180.0  # metres out from the edge the trees run: the fog has hidden them all by then


@dataclass(frozen=True)
class Reach:
    """The gorge running on past one edge: `side` -1 (west) or 1 (east), from x = `edge` outward;
    between its north and south brinks at `z0` and `z1`; its river at `floor` (`tex`) under cliffs of
    `wall_tex`; its banks at `north` and `south` (floored in `north_tex` and `south_tex`)."""

    side: int
    edge: float
    z0: float
    z1: float
    floor: float
    tex: str
    wall_tex: str
    north: float
    south: float
    north_tex: str
    south_tex: str


@dataclass(frozen=True)
class Cliff:
    """A stretch of cliff along a brink at `z`, from x0 to x1, the river (`low`) up to the bank
    (`high`), facing the river (`facing` +1 toward +z, -1 toward -z)."""

    x0: float
    x1: float
    z: float
    low: float
    high: float
    facing: int


@dataclass(frozen=True)
class Stand:
    """A stand of forest on a bank (`bank` -1 north, 1 south): a block from `base` up to `top`."""

    bank: int
    x0: float
    z0: float
    x1: float
    z1: float
    base: float
    top: float


@dataclass(frozen=True)
class Tree:
    """A tree on a bank at (x, z), its foot at `y`; `seed` picks its kind and shape."""

    x: float
    z: float
    y: float
    seed: int


@dataclass(frozen=True)
class Strip:
    """Bare bank between the brink and a stand, at height `y`."""

    x0: float
    z0: float
    x1: float
    z1: float
    y: float
    tex: str


def is_open(map_):
    return str(map_.meta.get("open_gorge", "")).strip() == "true"


def _bank(map_, x, z, inward):
    """The first ground inward along row `z` from column `x`: (height, texture), or None."""
    while map_.inside(x, z):
        tile = map_[x, z]
        if tile.walkable and not tile.needs_footing:
            return tile.floor, tile.floor_tex
        x += inward
    return None


def reaches(map_):
    """Every run of chasm rows at the grid's west and east edges, as a `Reach`. Empty unless the
    map's gorge is open."""
    if not is_open(map_):
        return []
    out = []
    for side, x in ((-1, 0), (1, map_.width - 1)):
        rows = [z for z in range(map_.depth) if map_[x, z].chasm]
        runs = []
        for z in rows:
            if runs and runs[-1][-1] == z - 1:
                runs[-1].append(z)
            else:
                runs.append([z])
        for run in runs:
            tile = map_[x, run[0]]
            north = _bank(map_, x, run[0] - 1, -side) or (tile.floor, tile.floor_tex)
            south = _bank(map_, x, run[-1] + 1, -side) or (tile.floor, tile.floor_tex)
            out.append(
                Reach(
                    side=side,
                    edge=0.0 if side < 0 else map_.width * T,
                    z0=run[0] * T,
                    z1=(run[-1] + 1) * T,
                    floor=tile.floor,
                    tex=tile.floor_tex,
                    wall_tex=tile.lining or tile.wall_tex,
                    north=north[0],
                    south=south[0],
                    north_tex=north[1],
                    south_tex=south[1],
                )
            )
    return out


BRINK_ROWS = 2  # rows of open ground either side of the gorge that run on past the edge with it


def open_rim(map_):
    """The edge tiles that stand open to what lies past the grid: the gorge's own, and open ground
    within BRINK_ROWS of it (its banks run on too), on the west and east edges. No rim wall is drawn
    beside them; plant something that blocks (a tree) on the bank tiles, so none is walked past."""
    out = set()
    for reach in reaches(map_):
        x = 0 if reach.side < 0 else map_.width - 1
        z0, z1 = round(reach.z0 / T), round(reach.z1 / T)
        for z in range(z0 - BRINK_ROWS, z1 + BRINK_ROWS):
            if map_.inside(x, z) and not map_[x, z].solid:
                out.add((x, z))
    return out


def _bands(reach):
    """[(x0, x1)] from the edge outward to REACH, BANDS of each cell size, doubling up to LAST_CELL."""
    out = []
    d, size = 0.0, FIRST_CELL
    while d < REACH - 1e-6:
        n = BANDS if size < LAST_CELL else math.ceil((REACH - d) / size)
        for _ in range(n):
            a, b = reach.edge + reach.side * d, reach.edge + reach.side * (d + size)
            out.append((min(a, b), max(a, b)))
            d += size
        size = min(size * 2, LAST_CELL)
    return out


def river_cells(reach):
    """[(x0, z0, x1, z1)] of the river past the edge: bands growing with distance, each cut across
    the gorge into cells about as deep as they are long."""
    width = reach.z1 - reach.z0
    cells = []
    for x0, x1 in _bands(reach):
        n = max(1, round(width / (x1 - x0)))
        for j in range(n):
            cells.append((x0, reach.z0 + width * j / n, x1, reach.z0 + width * (j + 1) / n))
    return cells


def cliffs(reach):
    """The cliffs either side of the river, band by band."""
    out = []
    for x0, x1 in _bands(reach):
        out.append(Cliff(x0, x1, reach.z0, reach.floor, reach.north, 1))
        out.append(Cliff(x0, x1, reach.z1, reach.floor, reach.south, -1))
    return out


def _hash(*keys):
    """A steady pseudo-random number in [0, 1)."""
    n = 0x9E3779B9
    for k in keys:
        n = ((n ^ (k & 0xFFFFFFFF)) * 0x01000193) & 0xFFFFFFFF
        n ^= n >> 15
    n = (n * 0x2C1B3C6D) & 0xFFFFFFFF
    return ((n ^ (n >> 12)) & 0xFFFF) / 65536.0


def stands(reach):
    """The undergrowth along both banks: stands one after another from the edge out past REACH, each
    its own width, height and distance back from the brink."""
    out = []
    for bank, brink, ground in ((-1, reach.z0, reach.north), (1, reach.z1, reach.south)):
        d, k = 0.0, 0
        while d < REACH:
            key = (reach.side + 2, bank + 2, k)
            width = STAND_MIN + (STAND_MAX - STAND_MIN) * _hash(*key, 1)
            back = SET_BACK_MIN + (SET_BACK_MAX - SET_BACK_MIN) * _hash(*key, 2)
            top = ground + THICKET_MIN + (THICKET_MAX - THICKET_MIN) * _hash(*key, 3)
            a, b = reach.edge + reach.side * d, reach.edge + reach.side * (d + width)
            near = brink + bank * back
            z0, z1 = sorted((near, near + bank * FOREST_DEPTH))
            out.append(Stand(bank, min(a, b), z0, max(a, b), z1, ground, top))
            d += width
            k += 1
    return out


def bank_strips(reach, stands_):
    """The open ground between the brink and each stand set back from it."""
    out = []
    for s in stands_:
        brink = reach.z0 if s.bank < 0 else reach.z1
        face = s.z1 if s.bank < 0 else s.z0
        tex = reach.north_tex if s.bank < 0 else reach.south_tex
        out.append(Strip(s.x0, min(brink, face), s.x1, max(brink, face), s.base, tex))
    return out


def trees(reach):
    """The forest's front rows along both banks, from the edge out to TREES_OUT: a tree every TREE_GAP
    metres or so, each a little off its place, the second row staggered behind the first."""
    out = []
    for bank, brink, ground in ((-1, reach.z0, reach.north), (1, reach.z1, reach.south)):
        for row, back in enumerate(TREE_ROWS):
            k = 0
            while (d := TREE_GAP * (k + 0.5 * (row + 1))) < TREES_OUT:
                key = (reach.side + 2, bank + 2, row, k)
                d += TREE_SWAY * (2 * _hash(*key, 4) - 1)
                x = reach.edge + reach.side * max(d, 0.5)
                out.append(Tree(x, brink + bank * back, ground, int(_hash(*key, 5) * 997)))
                k += 1
    return out
