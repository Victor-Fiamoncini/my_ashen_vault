"""The crenellated tops of the cemetery's walls (`dress=crenels` in a wall's legend): along every face
a wall turns to open, sky-lit ground, a run of parapet laid on the wall's top edge, a corbel table under
it and two merlons to a tile (`cemetery_models.crenels`), so the walls read as a closed, keep-like
enclosure rather than bare slabs cut off flat. Where two runs meet at an inner corner a square corner
merlon fills the gap between them (`cemetery_models.crenel_corner`). Laid out here from the map alone,
so no marker need be placed for them.

Pure: `World` turns each run and corner into a static `crenels` / `crenel_corner` prop."""

import math
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
DRESS = "crenels"
MIN_HEIGHT = 1.6  # metres of wall over the ground it faces, at the least, to carry a parapet
DEPTH = 0.4  # how far the parapet reaches back over the wall's top from its face
OVERHANG = 0.18  # how far it stands out past the face, on its corbels
FACES = ((1, 0), (-1, 0), (0, 1), (0, -1))  # from the wall toward the open ground


@dataclass(frozen=True)
class Run:
    tx: int  # the wall tile
    tz: int
    dx: int  # toward the open ground it faces
    dz: int
    x: float  # the middle of the face, on the wall's top
    y: float
    z: float
    yaw: float  # local +X out of the wall; local +Z runs along it, toward (-dz, dx)
    lo: float  # how far the parapet runs along local Z each way from the middle (1.0: the tile's edge)
    hi: float
    seed: int


@dataclass(frozen=True)
class Corner:
    x: float  # the middle of the square merlon filling an inner corner, on the wall's top
    y: float
    z: float
    seed: int


def _open(map_, tx, tz, clear):
    ground = map_[tx, tz]
    return not ground.solid and ground.ceil is None and (tx, tz) not in clear


def _faces(map_, clear):
    """{(tx, tz, dx, dz)} of every dressed wall face that carries a parapet."""
    taken = {(e.tx, e.tz) for e in map_.entities}
    out = set()
    for tx, tz, tile in map_.each_tile():
        if DRESS not in (tile.dress or "").split(",") or not tile.solid or (tx, tz) in taken:
            continue
        if (tx, tz) in clear:
            continue
        for dx, dz in FACES:
            if _open(map_, tx + dx, tz + dz, clear) and tile.top - map_[tx + dx, tz + dz].floor >= MIN_HEIGHT:
                out.add((tx, tz, dx, dz))
    return out


def layout(map_, clear=frozenset()):
    """(runs, corners): every parapet run along the map's crenellated walls and every corner merlon
    between two of them. `clear` holds tiles (walls or ground) whose faces stay bare: a gate's own
    masonry stands there."""
    faces = _faces(map_, clear)
    runs, corners = [], {}
    for tx, tz, dx, dz in sorted(faces):
        tile = map_[tx, tz]
        ux, uz = -dz, dx  # local +Z, along the face
        reach = {}
        for s in (-1, 1):
            nx, nz = tx + s * ux, tz + s * uz
            reach[s] = 1.0
            if (nx, nz, dx, dz) in faces:
                continue  # the run goes straight on
            if (tx, tz, s * ux, s * uz) in faces:
                # An outer corner: the face turned across the run's end covers it. The x-facing
                # face runs out over the other's overhang; the z-facing one stops short at its depth.
                reach[s] = 1.0 + OVERHANG if dx else 1.0 - DEPTH
            elif (nx + dx, nz + dz, -s * ux, -s * uz) in faces:
                # An inner corner: the wall turns toward the open ground. A square merlon fills the
                # corner on the wall tile between the two runs.
                px = (tx + 0.5) * T + dx * T / 2 + s * ux * T / 2
                pz = (tz + 0.5) * T + dz * T / 2 + s * uz * T / 2
                cx = px - dx * DEPTH / 2 + s * ux * DEPTH / 2
                cz = pz - dz * DEPTH / 2 + s * uz * DEPTH / 2
                key = (round(px, 3), round(pz, 3))
                corners.setdefault(key, Corner(x=cx, y=tile.top, z=cz, seed=tx * 7 + tz * 3))
        cx, cz = TileMap.center(tx, tz)
        runs.append(
            Run(
                tx=tx,
                tz=tz,
                dx=dx,
                dz=dz,
                x=cx + dx * T / 2,
                y=tile.top,
                z=cz + dz * T / 2,
                yaw=math.atan2(dz, dx),
                lo=reach[-1],
                hi=reach[1],
                seed=tx * 7 + tz * 3 + (dx + 2) * 13 + dz * 5,
            )
        )
    return runs, [corners[k] for k in sorted(corners)]
