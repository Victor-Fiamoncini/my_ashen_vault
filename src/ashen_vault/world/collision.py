"""Grid collision for circles moving over tiles with floor heights."""

import math

from ashen_vault.world.tile_map import TileMap

STEP_HEIGHT = 0.6
STEP_SLACK = 1e-6  # float slack, so a flight rising exactly STEP_HEIGHT a tile still climbs
BODY_HEIGHT = 1.7


def passable(map_, tx, tz, from_floor, blocked=None, floating=None):
    """Can a body standing at `from_floor` occupy tile (tx, tz)?
    `blocked` is an optional callable for dynamic blockers such as closed doors; `floating` says
    whether something you can stand on (a raft, a plank, a ledge) spans a water or chasm tile."""
    tile = map_[tx, tz]
    if tile.needs_footing:
        if not (floating and floating(tx, tz)):
            return False
    elif not tile.walkable:
        return False
    if tile.floor - from_floor > STEP_HEIGHT + STEP_SLACK:
        return False
    if tile.ceil is not None and tile.ceil - tile.floor < BODY_HEIGHT:
        return False
    if tile.ceil is not None and tile.ceil <= from_floor:
        return False  # rock between you and the room under it (a culvert beside a lift's top)
    return not (blocked and blocked(tx, tz))


def move(map_, x, z, dx, dz, radius, blocked=None, floating=None, ground=None):
    """Moves a circle by (dx, dz), sliding along blocked tiles axis by axis. Returns (x, z).
    `ground(x, z)` gives the height you stand at when it is not the tile's floor (a ledge's deck)."""
    from_floor = ground(x, z) if ground else map_.floor_at(x, z)
    x = _slide(map_, x, z, dx, 0, radius, from_floor, blocked, floating)[0]
    z = _slide(map_, x, z, 0, dz, radius, from_floor, blocked, floating)[1]
    return x, z


def _slide(map_, x, z, dx, dz, radius, from_floor, blocked, floating=None):
    nx = x + dx
    nz = z + dz
    home = (TileMap.tile_coord(x), TileMap.tile_coord(z))
    held = _overlapped(map_, x, z, radius)
    if circle_clear(map_, nx, nz, radius, from_floor, blocked, home, floating, held):
        return nx, nz

    t = TileMap.TILE
    eps = 0.001
    tc = TileMap.tile_coord
    if dx != 0:
        nx = ((tc(x + radius) + 1) * t - radius - eps) if dx > 0 else (tc(x - radius) * t + radius + eps)
        if not circle_clear(map_, nx, nz, radius, from_floor, blocked, home, floating, held):
            nx = _closest(map_, x, z, dx, 0, radius, from_floor, blocked, home, floating, held)[0]
    else:
        nz = ((tc(z + radius) + 1) * t - radius - eps) if dz > 0 else (tc(z - radius) * t + radius + eps)
        if not circle_clear(map_, nx, nz, radius, from_floor, blocked, home, floating, held):
            nz = _closest(map_, x, z, 0, dz, radius, from_floor, blocked, home, floating, held)[1]
    return nx, nz


def _closest(map_, x, z, dx, dz, radius, from_floor, blocked, home, floating, held, steps=6):
    """How far along (dx, dz) the circle gets before it touches something that does not lie on a tile
    edge (a thin wall's slab): halves the step until it fits."""
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if circle_clear(map_, x + dx * mid, z + dz * mid, radius, from_floor, blocked, home, floating, held):
            lo = mid
        else:
            hi = mid
    return x + dx * lo, z + dz * lo


def circle_clear(map_, x, z, radius, from_floor, blocked, home=None, floating=None, held=frozenset()):
    """Treats the circle as its bounding box against the tile grid.
    The tile we started in never counts as blocking, so a body can't get trapped. Nor does a tile in
    `held`, one the body already overlaps (its edge over a drop, say), unless the centre moves onto it:
    you can always step away from a ledge you came down from, never back up onto it."""
    tc = TileMap.tile_coord
    if held:
        held = held - {_ground_tile(map_, x, z)}
    for tx in range(tc(x - radius), tc(x + radius) + 1):
        for tz in range(tc(z - radius), tc(z + radius) + 1):
            if map_[tx, tz].thin:
                if not _thin_clear(map_, tx, tz, x, z, radius, from_floor, blocked, home, floating, held):
                    return False
            elif (
                (tx, tz) != home
                and (tx, tz) not in held
                and not passable(map_, tx, tz, from_floor, blocked, floating)
            ):
                return False
    return True


def _ground_tile(map_, x, z):
    """The tile whose floor lies at world point (x, z): a thin wall's margin is its owner's, and inside
    the slab there is none."""
    tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
    if map_[tx, tz].thin:
        return map_.layout(tx, tz).owner_at(x - tx * TileMap.TILE, z - tz * TileMap.TILE)
    return tx, tz


def _overlapped(map_, x, z, radius):
    """The tiles whose ground a circle at (x, z) overlaps: whole tiles under its bounding box, and the
    owners of the thin walls' margins it reaches into."""
    tc = TileMap.tile_coord
    tiles = set()
    for tx in range(tc(x - radius), tc(x + radius) + 1):
        for tz in range(tc(z - radius), tc(z + radius) + 1):
            if map_[tx, tz].thin:
                tiles.update(o for o in _cells_touched(map_.layout(tx, tz), x, z, radius) if o is not None)
            else:
                tiles.add((tx, tz))
    return frozenset(tiles)


def _cells_touched(lay, x, z, radius):
    """The owners of a thin wall's cells (None for the slab) that a circle at (x, z) reaches into."""
    for (i, j), owner in lay.cells.items():
        x0, z0, x1, z1 = lay.rect(i, j)
        if x + radius > x0 and x - radius < x1 and z + radius > z0 and z - radius < z1:
            yield owner


def _thin_clear(map_, tx, tz, x, z, radius, from_floor, blocked, home, floating, held):
    """A circle over a thin wall's tile: clear of the slab, and every margin it touches is ground it
    could stand on (the tile lending that margin is) or already overlapped. The slab always blocks,
    even for a body that started on this tile, since you can stand in its margins."""
    for owner in _cells_touched(map_.layout(tx, tz), x, z, radius):
        if owner is None:
            return False
        if owner == home or (tx, tz) == home or owner in held:
            continue
        if not passable(map_, owner[0], owner[1], from_floor, blocked, floating):
            return False
    return True


def line_of_sight(map_, ax, az, bx, bz, eye=1.4, blocked=None):
    """True if nothing solid lies between two points (eye-level sight line)."""
    dist = math.hypot(bx - ax, bz - az)
    steps = math.ceil(dist / 0.25)
    eye_y = map_.floor_at(ax, az) + eye
    for i in range(1, steps):
        t = i / steps
        px = ax + (bx - ax) * t
        pz = az + (bz - az) * t
        tx = TileMap.tile_coord(px)
        tz = TileMap.tile_coord(pz)
        tile = map_.tile_at(px, pz)
        if tile.solid:
            return False
        if tile.floor > eye_y or (tile.ceil is not None and tile.ceil < eye_y - 0.5):
            return False
        if blocked and blocked(tx, tz):
            return False
    return True


def separate(ax, az, ar, bx, bz, br):
    """Pushes circle a out of circle b; returns the corrected (x, z) for a."""
    dx = ax - bx
    dz = az - bz
    d = math.hypot(dx, dz)
    mn = ar + br
    if d >= mn:
        return ax, az
    if d < 1e-5:
        return ax + mn, az
    push = (mn - d) / d
    return ax + dx * push, az + dz * push


def out_of_box(x, z, radius, box):
    """The ways a circle overlapping the box (x0, z0, x1, z1) can be pushed out of it, nearest first:
    the (x, z) it would end at off each of the box's four sides. Empty when they don't overlap."""
    x0, z0, x1, z1 = box
    if x + radius <= x0 or x - radius >= x1 or z + radius <= z0 or z - radius >= z1:
        return []
    ways = ((x0 - radius, z), (x1 + radius, z), (x, z0 - radius), (x, z1 + radius))
    return sorted(ways, key=lambda w: abs(w[0] - x) + abs(w[1] - z))


def runs_into(x, z, nx, nz, radius, bodies):
    """Whether a circle of `radius` stepping from (x, z) to (nx, nz) would press into one of `bodies`
    ((bx, bz, br) circles): the step overlaps it and comes nearer than it was. A body you already
    touch doesn't stop a step away from it."""
    for bx, bz, br in bodies:
        near = math.hypot(nx - bx, nz - bz)
        if near < radius + br and near < math.hypot(x - bx, z - bz):
            return True
    return False
