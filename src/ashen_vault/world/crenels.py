"""The crenellated tops of the cemetery's walls (`dress=crenels` in a wall's legend): along every face
a wall turns to open, sky-lit ground, a run of parapet laid on the wall's top edge, a corbel table under
it and two merlons to a tile (`cemetery_models.crenels`), so the walls read as a closed, keep-like
enclosure rather than bare slabs cut off flat. A face standing clear over a lower wall beside it (a
tall wall over a lower one, or over the cliffs' lower rock) carries one too, so the crown follows the
wall's own top wherever its height changes. A run goes straight on only into a run of the same height;
where two of a height meet at an inner corner a square corner merlon fills the gap between them
(`cemetery_models.crenel_corner`); a run ending against a taller wall butts into its face, and one
ending anywhere else (at a doorway, at a wall with no parapet of its own) is closed by a square end
merlon (`Run.caps`), so no parapet stops cut off in the air. A doorway cut through such a wall, its
masonry walled up over the lintel to the wall's top (`[meta] walled_lintels`, `bridges`), carries the
parapet on across it, so the crown runs unbroken over the door. Laid out here from the map alone, so no
marker need be placed for them.

A `corner_turret` placed on the wall tile at an inner corner of such a wall (the Sexton's yard) raises
a round turret there (`cemetery_models.corner_turret`): a shaft engaged in the corner, corbelled out
over the walls' top into a drum crowned with the same parapet and merlons. Its seat is worked out from
the map (`turret_seat`); the corner merlon it stands on is left out and the runs either side stop
inside its drum (`layout`), so no parapet pokes through it.

Pure: `World` turns each run, corner and turret into a static `crenels` / `crenel_corner` /
`corner_turret` prop."""

import math
from dataclasses import dataclass, replace

from ashen_vault.world import lintels
from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
DRESS = "crenels"
MIN_HEIGHT = 1.6  # metres of wall over the ground it faces, at the least, to carry a parapet
DEPTH = 0.4  # how far the parapet reaches back over the wall's top from its face
OVERHANG = 0.18  # how far it stands out past the face, on its corbels
FACES = ((1, 0), (-1, 0), (0, 1), (0, -1))  # from the wall toward the open ground
COPING_TOP = 0.58  # the top of a run's coping over the wall's top, where its merlons stand
MERLON_TOP = 1.2  # the top of a whole merlon's cap over the wall's top
MERLON_X = (OVERHANG - DEPTH) / 2  # a merlon's middle, out from the face (into the wall's top: < 0)
TURRET = "corner_turret"
TURRET_SHIFT = 0.5  # metres a turret stands off its wall tile's middle toward the corner, on each axis
TURRET_RADIUS = 1.5  # its drum's radius, over the walls' top
TURRET_SHAFT = 0.85  # the shaft it rises on below the walls' top, engaged in the corner
TURRET_RISE = 4.0  # how high its drum stands over the walls' top, to the foot of its parapet
TURRET_LAP = 0.05  # how far a run reaches on into a turret's drum past where its parapet meets it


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
    caps: tuple = (False, False)  # (lo, hi): an end that stops free, closed by a square end merlon


@dataclass(frozen=True)
class Corner:
    x: float  # the middle of the square merlon filling an inner corner, on the wall's top
    y: float
    z: float
    seed: int


@dataclass(frozen=True)
class Turret:
    tx: int  # the corner's wall tile
    tz: int
    sx: int  # toward the corner of open ground it stands over
    sz: int
    x: float  # its drum's middle
    z: float
    y: float  # the walls' top
    floor: float  # the ground in the corner, where its shaft rises from


def turret_seat(map_, tx, tz):
    """(sx, sz): the diagonal from wall tile (tx, tz) to the one corner of open ground it closes, with a
    crenellated wall along both sides of that corner. A turret anywhere else is a map error."""
    seats = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            ground, side_x, side_z = map_[tx + sx, tz + sz], map_[tx + sx, tz], map_[tx, tz + sz]
            walls = all(t.solid and DRESS in (t.dress or "").split(",") for t in (side_x, side_z))
            if walls and not ground.solid:
                seats.append((sx, sz))
    if len(seats) != 1:
        raise ValueError(
            f"a {TURRET} at {tx},{tz} must close one corner of crenellated wall, not {len(seats)}"
        )
    return seats[0]


def turrets(map_):
    """Every `corner_turret` placed on the map, seated in its corner."""
    out = []
    for e in map_.entities:
        if e.kind != TURRET:
            continue
        sx, sz = turret_seat(map_, e.tx, e.tz)
        cx, cz = TileMap.center(e.tx, e.tz)
        out.append(
            Turret(
                tx=e.tx,
                tz=e.tz,
                sx=sx,
                sz=sz,
                x=cx + sx * TURRET_SHIFT,
                z=cz + sz * TURRET_SHIFT,
                y=map_[e.tx, e.tz].top,
                floor=map_[e.tx + sx, e.tz + sz].floor,
            )
        )
    return out


def _into_turret(run, s, turret):
    """How far along local Z (toward side `s`) run `run` must reach to end inside `turret`'s drum,
    front and back of its parapet; None if it doesn't run into it within the tile."""
    ux, uz = -run.dz * s, run.dx * s
    ends = []
    for off in (-DEPTH, OVERHANG):
        px, pz = run.x + run.dx * off - turret.x, run.z + run.dz * off - turret.z
        along = px * ux + pz * uz
        disc = along * along - (px * px + pz * pz) + TURRET_RADIUS * TURRET_RADIUS
        if disc < 0:
            return None
        enter = -along - math.sqrt(disc)
        if enter < 0 or enter > 1.0:
            return None
        ends.append(enter)
    return max(ends) + TURRET_LAP


END_MERLON = DEPTH + OVERHANG  # a square end merlon's side, the parapet's whole depth


def merlons(run):
    """(x, y, z) of the top of each whole merlon standing on `run`, in the world: two to a run, unless
    one is crumbled to a stump or its end stops short of the tile's edge (`cemetery_models.crenels`).
    A capped end's square merlon (never crumbled) stands flush with the end."""
    out = []
    for i, s in enumerate((-1, 1)):
        reach = run.lo if s < 0 else run.hi
        if run.caps[i]:
            along = s * (reach - END_MERLON / 2)
        elif reach != 1.0 or (run.seed + i) % 7 == 3:
            continue
        else:
            along = s * 0.5
        out.append(
            (
                run.x + run.dx * MERLON_X - run.dz * along,
                run.y + MERLON_TOP,
                run.z + run.dz * MERLON_X + run.dx * along,
            )
        )
    return out


def bridges(map_):
    """{(tx, tz, dx, dz): top} of every doorway face walled up to the top of the crenellated walls
    either side of it (`[meta] walled_lintels`, `lintels.wall_over`): the parapet runs on over it."""
    if map_.meta.get("walled_lintels") != "true":
        return {}
    found = {}
    for tx, tz, tile in map_.each_tile():
        if tile.solid or tile.ceil is None:
            continue
        for dx, dz in FACES:
            top = lintels.wall_over(map_, tx, tz, dx, dz)
            if top is not None:
                found[(tx, tz, dx, dz)] = top

    def flanked(tx, tz, dx, dz, top):
        for s in (-1, 1):
            x, z = tx - dz * s, tz + dx * s
            side = map_[x, z]
            dressed = side.solid and side.top == top and DRESS in (side.dress or "").split(",")
            if not dressed and found.get((x, z, dx, dz)) != top:
                return False
        return True

    return {k: top for k, top in found.items() if flanked(*k, top)}


def _tops(map_, bridged):
    """The top of what stands at (tx, tz) for the parapets' sake: a wall's, or a walled-up doorway's;
    None for open ground."""
    over = {}
    for (tx, tz, _dx, _dz), top in bridged.items():
        over[(tx, tz)] = max(over.get((tx, tz), top), top)

    def top_at(tx, tz):
        tile = map_[tx, tz]
        return tile.top if tile.solid else over.get((tx, tz))

    return top_at


def _below(map_, tx, tz, clear):
    """The height a wall face looks out over at (tx, tz): the floor of open, sky-lit ground, or the top
    of a lower wall standing there; None for roofed ground or a tile kept `clear`."""
    ground = map_[tx, tz]
    if (tx, tz) in clear:
        return None
    if ground.solid:
        return ground.top
    return ground.floor if ground.ceil is None else None


def _faces(map_, clear, bridged=None):
    """{(tx, tz, dx, dz)} of every dressed wall face that carries a parapet: turned to open ground or
    to a lower wall, at least `MIN_HEIGHT` under its top; and every walled-up doorway's (`bridges`)."""
    taken = {(e.tx, e.tz) for e in map_.entities}
    out = set()
    for (tx, tz, dx, dz), top in (bridged or {}).items():
        below = _below(map_, tx + dx, tz + dz, clear)
        if (tx, tz) not in clear and below is not None and top - below >= MIN_HEIGHT:
            out.add((tx, tz, dx, dz))
    for tx, tz, tile in map_.each_tile():
        if DRESS not in (tile.dress or "").split(",") or not tile.solid or (tx, tz) in taken:
            continue
        if (tx, tz) in clear:
            continue
        for dx, dz in FACES:
            below = _below(map_, tx + dx, tz + dz, clear)
            if below is not None and tile.top - below >= MIN_HEIGHT:
                out.add((tx, tz, dx, dz))
    return out


def layout(map_, clear=frozenset(), towers=()):
    """(runs, corners): every parapet run along the map's crenellated walls and every corner merlon
    between two of them. `clear` holds tiles (walls or ground) whose faces stay bare: a gate's own
    masonry stands there. `towers` (`turrets`) take the place of the corner merlons on their tiles,
    and the runs either side stop inside their drums."""
    bridged = bridges(map_)
    faces = _faces(map_, clear, bridged)
    top_at = _tops(map_, bridged)
    runs, corners = [], {}
    for tx, tz, dx, dz in sorted(faces):
        top = top_at(tx, tz)
        ux, uz = -dz, dx  # local +Z, along the face
        reach, caps = {}, {}
        for s in (-1, 1):
            nx, nz = tx + s * ux, tz + s * uz
            beside = top_at(nx, nz)
            level = beside == top  # a wall (or a walled-up doorway) of the run's own height
            reach[s], caps[s] = 1.0, False
            if (nx, nz, dx, dz) in faces and level:
                continue  # the run goes straight on
            if (tx, tz, s * ux, s * uz) in faces:
                # An outer corner: the face turned across the run's end covers it. The x-facing
                # face runs out over the other's overhang; the z-facing one stops short at its depth.
                reach[s] = 1.0 + OVERHANG if dx else 1.0 - DEPTH
            elif (nx + dx, nz + dz, -s * ux, -s * uz) in faces and level and top_at(nx + dx, nz + dz) == top:
                # An inner corner: the wall turns toward the open ground. A square merlon fills the
                # corner on the wall tile between the two runs.
                px = (tx + 0.5) * T + dx * T / 2 + s * ux * T / 2
                pz = (tz + 0.5) * T + dz * T / 2 + s * uz * T / 2
                cx = px - dx * DEPTH / 2 + s * ux * DEPTH / 2
                cz = pz - dz * DEPTH / 2 + s * uz * DEPTH / 2
                key = (round(px, 3), round(pz, 3))
                corners.setdefault(key, Corner(x=cx, y=top, z=cz, seed=tx * 7 + tz * 3))
            elif not (beside is not None and beside >= top + MERLON_TOP):
                # Nothing takes the run on and no wall standing over its merlons covers its end (a
                # doorway, a wall of its height with no parapet of its own, a lower one): a square
                # merlon caps it.
                caps[s] = True
        cx, cz = TileMap.center(tx, tz)
        runs.append(
            Run(
                tx=tx,
                tz=tz,
                dx=dx,
                dz=dz,
                x=cx + dx * T / 2,
                y=top,
                z=cz + dz * T / 2,
                yaw=math.atan2(dz, dx),
                lo=reach[-1],
                hi=reach[1],
                seed=tx * 7 + tz * 3 + (dx + 2) * 13 + dz * 5,
                caps=(caps[-1], caps[1]),
            )
        )
    seats = {(t.tx, t.tz) for t in towers}
    kept = [corners[k] for k in sorted(corners)]
    kept = [c for c in kept if (TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)) not in seats]
    for i, run in enumerate(runs):
        for s in (-1, 1):
            for tower in towers:
                stop = _into_turret(run, s, tower)
                if stop is not None:
                    side = "lo" if s < 0 else "hi"
                    caps = (False, run.caps[1]) if s < 0 else (run.caps[0], False)  # the drum closes it
                    run = replace(run, caps=caps, **{side: min(getattr(run, side), stop)})
        runs[i] = run
    return runs, kept
