"""Doors: which side lifts a one-way door's bar, and which way a hinged door swings.

`door from=n|s|e|w` is barred on that side and can only be opened from there. A plain wooden door
(no key, no boss, no seal, no other model) and a cell door (`model=cell`, locked or not) hang on one
jamb and swing open away from whoever opened it. North is toward row 0 (smaller z), west toward column 0 (smaller x)."""

SIDES = ("n", "s", "e", "w")
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
# Which way a plain door found already open swings, with nobody to have opened it: "x" doors (blocking
# travel along X) toward the east, "z" doors toward the south.
SWING_DEFAULT = {"x": "e", "z": "s"}
AXIS_SIDES = {"x": ("e", "w"), "z": ("n", "s")}  # the two faces of a door blocking travel along the axis


def opens_from(side, door_x, door_z, px, pz):
    """True if someone at (px, pz) stands on the barred `side` of a door at (door_x, door_z) and can
    lift the bar. A door without a side opens from anywhere."""
    if side not in SIDES:
        return True
    if side == "n":
        return pz < door_z
    if side == "s":
        return pz > door_z
    if side == "w":
        return px < door_x
    return px > door_x


def is_plain(props):
    """Whether a door's map properties make it a plain wooden door: hinged, with stone over it."""
    return not any(props.get(k) for k in ("key", "boss", "seal")) and props.get("model", "wood") == "wood"


def swings_away(props):
    """Whether a door's leaf swings open away from whoever opened it: a plain wooden door's, a cell
    door's (`model=cell`), the two leaves of Luciana's Castle's (`model=loom`) or one of its inner doors'
    (`model=chamber`)."""
    return is_plain(props) or props.get("model") in ("cell", "loom", "chamber")


def side_of(axis, door_x, door_z, px, pz):
    """The side of a door, blocking travel along `axis`, that someone at (px, pz) stands on."""
    if axis == "x":
        return "w" if px < door_x else "e"
    return "n" if pz < door_z else "s"


def opened_flag(key, side):
    """The save flag that remembers the side a door (its own flag `key`) was opened from."""
    return f"{key}:from={side}"


def remembered_side(key, props, flags):
    """The side a door found open was opened from: the one saved with it, or, for a one-way door,
    its barred side (the only one it opens from); None if nothing says."""
    side = next((s for s in SIDES if opened_flag(key, s) in flags), None)
    if side is None and props.get("from") in SIDES:
        side = props["from"]
    return side


def swings_toward(axis, opened_from):
    """The side a plain door's leaf swings into: away from the side it was opened from, or its own
    fixed way (`SWING_DEFAULT`) when nobody is known to have opened it, or the side is not one of its
    two faces."""
    if opened_from in AXIS_SIDES[axis]:
        return OPPOSITE[opened_from]
    return SWING_DEFAULT[axis]
