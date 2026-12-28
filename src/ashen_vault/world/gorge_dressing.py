"""What grows on the walls of a gorge with a river at its bottom (`[meta] river_flow`, the Verdant
Hollow's): great cracks split up its cliffs, ledges of fern and grass, roots and vines let down from its
brinks, moss in streaks where the wet runs, and fallen boulders at the waterline. Laid out here from the
map alone, along every cliff the river runs under, round the islet too, and on past the grid's edges,
thinner the farther out: the same map always grows the same way.

Pure: `World` turns each piece into a static prop, a `wall_crack` or a `cliff_growth`."""

import math
import random
from dataclasses import dataclass

from ashen_vault.world import currents, gorge
from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
CLIFF = "gorge_rock"  # the rock that is dressed: a bridge's piers of cast stone keep their own look
CRACK_STONE = "gorge"  # the tones its cracks take (`world_view.CRACK_TONES`)
MIN_HEIGHT = 5.0  # metres of cliff over the river, at the least, to be worth dressing
FAR = 44.0  # metres past the grid's edges the dressing runs on, thinning to nothing
# (what grows, metres of cliff to each, metres it needs clear to either side of its middle)
GROWTHS = (
    ("crack", 9.0, 2.0),
    ("vines", 4.6, 0.8),
    ("ledge", 5.5, 1.0),
    ("moss", 5.0, 0.6),
    ("boulders", 5.0, 1.0),
)


@dataclass(frozen=True)
class Cliff:
    """A straight run of cliff over the river: it starts at (x, z) and runs `length` metres along (ax, az),
    facing the water (dx, dz), from the river at `low` up to its brink at `high`. Past the grid's edge
    (`far` -1 at its start, +1 at its end, 0 for a cliff on the map) it thins out that way."""

    x: float
    z: float
    ax: int
    az: int
    dx: int
    dz: int
    length: float
    low: float
    high: float
    far: int = 0


@dataclass(frozen=True)
class Growth:
    kind: str
    x: float  # its middle on the cliff's face, at the river's level
    y: float
    z: float
    yaw: float  # local +X out of the cliff
    height: float  # from the river up to the brink
    seed: int


def _face(map_, river, spans, x, z, dx, dz):
    """(low, high) of the cliff the river at (x, z) runs under toward (-dx, -dz), or None: there is no
    cliff there, it is not of rock, or a bridge comes down over it."""
    n = (x - dx, z - dz)
    if n in river or (x, z) in spans or not map_.inside(*n):
        return None
    bank = map_[n]
    if bank.thin:
        return None
    # a wall over the river is faced in the river's own lining, a bank in the bank's side
    if ((map_[x, z].lining if bank.solid else None) or bank.wall_tex) != CLIFF:
        return None
    high = bank.top if bank.solid else bank.floor
    low = river[x, z]
    return (low, high) if high - low >= MIN_HEIGHT else None


def cliffs(map_):
    """Every `Cliff` over the river: on the map, then past its edges."""
    if not currents.river_flow(map_):
        return []
    river = currents.river_tiles(map_)
    spans = {(e.tx, e.tz) for e in map_.entities if e.kind == "bridge"}
    out = []
    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ax, az = abs(dz), abs(dx)
        faces = {}
        for x, z in river:
            face = _face(map_, river, spans, x, z, dx, dz)
            if face:
                faces[x, z] = face
        for x, z in sorted(faces):
            if faces.get((x - ax, z - az)) == faces[x, z]:
                continue
            n = 1
            while faces.get((x + ax * n, z + az * n)) == faces[x, z]:
                n += 1
            # the corner of the river tile on the cliff's side, where the run starts
            cx = (x + (1 if dx < 0 else 0)) * T
            cz = (z + (1 if dz < 0 else 0)) * T
            out.append(Cliff(cx, cz, ax, az, dx, dz, n * T, *faces[x, z]))
    for r in gorge.reaches(map_):
        x = r.edge - FAR if r.side < 0 else r.edge
        out.append(Cliff(x, r.z0, 1, 0, 0, 1, FAR, r.floor, r.north, r.side))
        out.append(Cliff(x, r.z1, 1, 0, 0, -1, FAR, r.floor, r.south, r.side))
    return out


def growths(map_):
    """Everything growing on the gorge's cliffs, each kind spaced along every cliff in its own rhythm."""
    out = []
    for c in cliffs(map_):
        rng = random.Random(f"{c.x:g},{c.z:g},{c.dx},{c.dz}")
        for kind, every, clear in GROWTHS:
            if c.length < 2 * clear:
                continue
            n = max(1, round(c.length / every))
            share = c.length / n
            for k in range(n):
                along = share * (k + rng.uniform(0.15, 0.85))
                along = max(clear, min(c.length - clear, along))
                seed = rng.randrange(1 << 16)
                if c.far:
                    out_by = along if c.far > 0 else c.length - along
                    if rng.random() < out_by / FAR:
                        continue
                out.append(
                    Growth(
                        kind,
                        c.x + c.ax * along,
                        c.low,
                        c.z + c.az * along,
                        math.atan2(c.dz, c.dx),
                        c.high - c.low,
                        seed,
                    )
                )
    return out
