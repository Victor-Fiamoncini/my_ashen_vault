"""The wall over a ceilinged tile's way out onto open sky.

A ceilinged tile beside one open to the sky (a cell's front on the yard, a doorway through a wall)
shows a lintel over the way out. Where the opening is cut through a wall, the masonry over it must
rise to that wall's top, or a slot of open dark runs up over the lintel between the walls either side
(and a gate raised into it shows its bars above the lintel). `wall_over` finds how high: it follows
the row of such ways out the tile stands in (a range of cell fronts, a wide doorway) to either end,
and takes the lower of the two walls found there. An opening that ends in open ground on either side
(a covered walk beside a yard, its end open) is no hole in a wall, so it gets none."""

MAX_RUN = 64  # tiles followed each way along a row of openings before giving up


def opens_out(map_, tx, tz, dx, dz):
    """Whether tile (tx, tz) is ceilinged and its side toward (dx, dz) opens onto open sky. A
    neighbour whose floor stands at the ceiling or over it (the walk along a wall's top) is no way out:
    its face closes that side."""
    tile = map_[tx, tz]
    if tile.solid or tile.ceil is None:
        return False
    nb = map_[tx + dx, tz + dz]
    return not nb.solid and nb.ceil is None and nb.floor < tile.ceil


def _row_end(map_, tx, tz, dx, dz, sx, sz):
    """The top of the wall that ends the row of openings toward (dx, dz) that (tx, tz) stands in,
    followed along (sx, sz); None when it ends in open ground instead."""
    for k in range(1, MAX_RUN):
        x, z = tx + sx * k, tz + sz * k
        tile = map_[x, z]
        if tile.solid:
            return tile.top
        beyond = map_[x + dx, z + dz]
        if beyond.solid:
            return beyond.top  # the wall runs on along the far side of the opening's line
        if not opens_out(map_, x, z, dx, dz):
            return None
    return None


def wall_over(map_, tx, tz, dx, dz):
    """How high the wall over (tx, tz)'s way out toward (dx, dz) stands: the lower top of the walls
    at the two ends of the row of openings it is in. None if it opens on no sky that way, or either
    end of its row lies open."""
    if not opens_out(map_, tx, tz, dx, dz):
        return None
    ends = [_row_end(map_, tx, tz, dx, dz, dz * s, dx * s) for s in (1, -1)]
    if any(top is None for top in ends):
        return None
    return min(ends)
