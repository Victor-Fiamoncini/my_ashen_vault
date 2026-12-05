"""The windlasses that work the chain lifts (`winch` props, hung on the wall beside a lift's landing).

A winch works the nearest lift within `REACH` (`serving`). Its chain leaves the front of the drum, rises
to a sheave on the wall over it and runs on under the ceiling, square to the walls, to the pulley beam
at the head of the lift's shaft (`cable`). Where no clear way runs under the ceilings from the winch to
the shaft head (the winch stands on the floor below the beam, under a lower ceiling), the chain rises
instead into an iron collar in the ceiling over the winch, on its way to the machinery above.

The drum turns with the lift: it winds the chain in as the lift rises and pays it out as it sinks, so
its angle (`drum_turn`), the chain wound on it (`wound`) and the links running along the cable
(`chain_links`) all follow the deck's height and stand still when it does.

Everything here is in the winch's own frame (`to_local`): origin on the floor at the prop, +X out
from the wall, the wall at -X. Pure: `render/world_view.py` draws it with `models.winch`."""

import itertools
import math
from dataclasses import dataclass

from ashen_vault.world.tile_map import TileMap

REACH = 5.0  # metres from a winch to the middle of the lift it works, at most
DRUM_X = -0.75  # the drum's axle, out from the tile's middle toward the wall
DRUM_Y = 0.95  # the axle's height over the floor
DRUM_R = 0.2  # the drum's radius: one turn winds 2 pi R of chain
SHEAVE_DROP = 0.2  # the cable runs this far under a pulley beam's middle (the beam's sheaves)
CEIL_CLEAR = 0.15  # the cable runs at least this far under any ceiling it passes beneath
LINK = 0.18  # length of one link of the winch's chain
STEP = 0.2  # metres between the samples that check a run is clear
# The floor a winch stands on, in its frame (x0, z0, x1, z1): from the wall out past the posts' feet,
# and along the wall from the ratchet to the crank's handle. You can't walk through it.
FOOTPRINT = (-1.0, -0.95, -0.5, 0.95)


@dataclass(frozen=True)
class Cable:
    """Where a winch's chain runs, in the winch's frame: from where it leaves the drum (`points[0]`),
    through each sheave (`points[1:-1]`), to the shaft head or the ceiling (`points[-1]`). `collar` is
    True when it ends in an iron collar in the ceiling rather than at the lift's pulley beam. `ceilings`
    gives the height of the ceiling over each point (None under open sky), for the sheaves' hangers."""

    points: tuple
    collar: bool = False
    ceilings: tuple = ()


def serving(platforms, x, z):
    """The lift a winch at (x, z) works: the nearest within `REACH`, or None."""
    best, best_d = None, REACH
    for pl in platforms:
        if pl.kind != "lift":
            continue
        d = math.hypot(pl.x - x, pl.z - z)
        if d <= best_d:
            best, best_d = pl, d
    return best


def pulley_height(map_, pl):
    """The height of the pulley beam at the head of a lift's shaft: under the shaft's ceiling, or 3 m
    over its top landing where it is open to the sky."""
    tile = map_[TileMap.tile_coord(pl.x), TileMap.tile_coord(pl.z)]
    return tile.ceil or pl.high + 3.0


def wound(pl):
    """How much of the chain is wound on the drum, 0 (the lift at the bottom) to 1 (at the top)."""
    span = pl.high - pl.low
    if span <= 0:
        return 0.0
    return min(max((pl.deck - pl.low) / span, 0.0), 1.0)


def fed(pl):
    """Metres of chain the winch has wound in since the lift was at the bottom of its shaft."""
    return max(pl.deck - pl.low, 0.0)


def drum_turn(pl):
    """The drum's turn about its axle (radians, about +Z): winding in as the lift rises draws the front
    of the drum, where the chain leaves it, downward."""
    return -fed(pl) / DRUM_R


def to_local(x, z, yaw, wx, wz):
    """World (wx, wz) in the frame of a prop at (x, z) facing `yaw` (`rig.entity`)."""
    dx, dz = wx - x, wz - z
    c, s = math.cos(yaw), math.sin(yaw)
    return dx * c + dz * s, -dx * s + dz * c


def to_world(x, z, yaw, lx, lz):
    """The inverse of `to_local`."""
    c, s = math.cos(yaw), math.sin(yaw)
    return x + lx * c - lz * s, z + lx * s + lz * c


def footprint(x, z, yaw):
    """The box (x0, z0, x1, z1) of floor that a winch at (x, z) facing `yaw` stands on, in the
    world: `FOOTPRINT` turned with it (winches hang square to a wall, so the box stays square)."""
    lx0, lz0, lx1, lz1 = FOOTPRINT
    corners = [to_world(x, z, yaw, lx, lz) for lx in (lx0, lx1) for lz in (lz0, lz1)]
    xs, zs = [c[0] for c in corners], [c[1] for c in corners]
    return min(xs), min(zs), max(xs), max(zs)


def _room(map_, wx, wz, y):
    """Is there room for the cable at height y over (wx, wz)?"""
    tile = map_[TileMap.tile_coord(wx), TileMap.tile_coord(wz)]
    if tile.solid or tile.floor >= y:
        return False
    return tile.ceil is None or tile.ceil - CEIL_CLEAR >= y - 1e-6


def _clear(map_, a, b, y):
    """Is the level run from a to b (world x, z) at height y clear of walls and ceilings?"""
    n = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / STEP), 1)
    return all(
        _room(map_, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, y) for i in range(n + 1)
    )


def cable(map_, x, y, z, yaw, pl):
    """How the chain of a winch at (x, y, z) facing `yaw` runs to the lift `pl` (`Cable`)."""
    lx = DRUM_X + DRUM_R  # the chain leaves the drum's front, going up
    start = to_world(x, z, yaw, lx, 0.0)
    head = (pl.x, pl.z)
    run_y = pulley_height(map_, pl) - SHEAVE_DROP
    if _room(map_, *start, run_y):
        for corner in ((head[0], start[1]), (start[0], head[1])):  # along x first, then along z first
            if _clear(map_, start, corner, run_y) and _clear(map_, corner, head, run_y):
                route = [start, corner, head]
                break
        else:
            route = None
        if route is not None:
            pts, ceils = [(lx, DRUM_Y, 0.0)], [_ceil_over(map_, *start, y)]
            for wx, wz in route:
                px, pz = to_local(x, z, yaw, wx, wz)
                p = (px, run_y - y, pz)
                if math.dist(p, pts[-1]) > 1e-3:
                    pts.append(p)
                    ceils.append(_ceil_over(map_, wx, wz, y))
            return Cable(tuple(pts), ceilings=tuple(ceils))
    top = _ceil_over(map_, *start, y)
    if top is None:
        top = run_y + SHEAVE_DROP - y
    return Cable(((lx, DRUM_Y, 0.0), (lx, top, 0.0)), collar=True, ceilings=(top, top))


def _ceil_over(map_, wx, wz, y):
    """The ceiling's height over (wx, wz), from a floor at y; None under open sky."""
    ceil = map_[TileMap.tile_coord(wx), TileMap.tile_coord(wz)].ceil
    return None if ceil is None else ceil - y


def chain_links(points, fed_m, link=LINK):
    """The links along a cable's polyline, as (a, b, i) segments, slid toward its start (the drum) by
    the `fed_m` metres of chain wound in, so the chain runs as the drum turns and stops when it does.
    `i` counts links along the chain, so alternate links can turn across each other; a link that turns
    a corner over a sheave comes as one piece either side of it."""
    shift = fed_m % (2 * link)  # by whole pairs of links, so alternate links keep their turn
    k0 = math.floor(fed_m / (2 * link)) * 2
    links = []
    s0 = 0.0  # how far along the chain this run starts
    for a, b in itertools.pairwise(points):
        n = math.dist(a, b)
        if n <= 0:
            continue
        i = max(math.floor((s0 + shift) / link), 0)
        while True:
            s = i * link - shift
            lo, hi = max(s, s0), min(s + link, s0 + n)
            if lo >= s0 + n:
                break
            if hi - lo > 1e-3:
                ka, kb = (lo - s0) / n, (hi - s0) / n
                links.append(
                    (
                        tuple(p + (q - p) * ka for p, q in zip(a, b, strict=True)),
                        tuple(p + (q - p) * kb for p, q in zip(a, b, strict=True)),
                        k0 + i,
                    )
                )
            i += 1
        s0 += n
    return links


def rig(map_, props, platforms):
    """Each winch prop's lift and cable, by the prop's key: {key: (platform, Cable)}. A winch with no
    lift in reach is left out (it stands still, its chain rising into the ceiling)."""
    out = {}
    for p in props:
        if p.kind != "winch":
            continue
        pl = serving(platforms, p.x, p.z)
        if pl is not None:
            out[p.key] = (pl, cable(map_, p.x, p.y, p.z, p.yaw, pl))
    return out
