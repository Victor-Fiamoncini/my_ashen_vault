"""The inner doors of Luciana's Castle (`door model=chamber`): one wooden leaf under a low arch to each of
its rooms, with a carving on it for what the room is (`CHAMBERS`, the door's `style=`).

A door blocks movement along X and spans its tile along Z. It is drawn every frame, so it stays lean."""

import math
from collections.abc import Callable
from typing import NamedTuple

from ashen_vault.render.loom_dressing import DOOR_GILT, DOOR_GILT_WORN, DRESSED, LACQUER, WALNUT, _crown
from ashen_vault.render.loom_models import IRON, OAK, SILK_OLD, SPINNER_BODY, STONE_TEX, web_card
from ashen_vault.render.parts import WHITE, _bar, _dim, _ease

HALF = 0.78  # half the width of its opening, jamb to jamb
SPRING = 1.95  # where its arch springs from the jambs
CROWN = 2.45  # the underside of the arch at its middle
HEAD = 2.62  # the top of its dressed stone, the wall's own over it
SWING = 1.58  # how far its leaf swings open (radians), back along the passage's wall
BOARDS = 6  # the boards of its leaf, each cut to the arch over it
FACE = 0.05  # how far a board's face stands from the leaf's middle

SILVER = (168, 172, 178)
COPPER = (164, 100, 66)
BRASS = (170, 138, 74)
ASH_WOOD = (186, 168, 138)
LIMED = (190, 184, 166)  # boards under old limewash


def _arch(z):
    """The height of the arch's underside `z` metres off its middle."""
    return SPRING + (CROWN - SPRING) * math.sqrt(max(0.0, 1 - (z / HALF) ** 2))


def _board(k):
    """(middle along Z, height) of the `k`th strip across the opening, for a board and the stone over it."""
    z = -HALF + 2 * HALF * (k + 0.5) / BOARDS
    return z, _arch(z)


# --- what is carved on them: each facing +X on the plane x = 0, its middle at the origin ----------------


def _ring(r, size, rgb, n=12, x=0.02, thick=0.035):
    for k in range(n):
        a = k * math.tau / n
        r.part("cube", x, math.sin(a) * size, math.cos(a) * size, 0.03, thick, math.tau * size / n + 0.01, rgb,
               rx=math.pi / 2 - a)  # fmt: skip


def _hand(r):
    """Lyra's open hand under a halo."""
    _ring(r, 0.27, SILVER, n=14)
    r.part("cube", 0.03, -0.06, 0, 0.04, 0.17, 0.17, SILVER)
    for k in range(4):
        r.part("cube", 0.03, 0.1 - abs(k - 1.5) * 0.015, (k - 1.5) * 0.045, 0.035, 0.17, 0.034, SILVER)
    _bar(r, (0.03, -0.1, 0.07), (0.03, 0.03, 0.15), 0.035, SILVER)


def _spool(r):
    """A spool of her thread over two crossed needles."""
    for s in (-1, 1):
        _bar(r, (0.02, -0.28, s * -0.24), (0.02, 0.28, s * 0.24), 0.022, SILVER)
    r.part("cyl", 0.05, 0, 0, 0.17, 0.2, 0.17, _dim(LACQUER, 1.3))
    for y in (-0.13, 0.13):
        r.part("cyl", 0.05, y, 0, 0.26, 0.05, 0.26, DOOR_GILT_WORN)
    for y in (-0.05, 0.05):
        r.part("cyl", 0.05, y, 0, 0.18, 0.014, 0.18, SILK_OLD)


def _pot(r):
    """A copper pot, a ladle crossed behind it."""
    _bar(r, (0.0, -0.22, -0.2), (0.0, 0.27, 0.17), 0.026, IRON)
    r.part("sphere", 0.02, -0.05, 0, 0.14, 0.28, 0.36, COPPER)
    r.part("cube", 0.05, 0.07, 0, 0.09, 0.04, 0.4, _dim(COPPER, 1.2))
    for s in (-1, 1):
        _bar(r, (0.05, 0.07, s * 0.17), (0.05, 0.24, s * 0.07), 0.02, IRON)
    _bar(r, (0.05, 0.24, -0.07), (0.05, 0.24, 0.07), 0.02, IRON)


def _peephole(r):
    """A barred hole to look through, and Herran's brass plate under it."""
    r.part("cube", 0.0, 0.08, 0, 0.04, 0.3, 0.38, IRON)
    r.part("cube", 0.022, 0.08, 0, 0.01, 0.22, 0.3, (12, 14, 12))
    for k in range(3):
        r.part("cube", 0.035, 0.08, (k - 1) * 0.09, 0.02, 0.24, 0.022, IRON)
    r.part("cube", 0.01, -0.2, 0, 0.03, 0.12, 0.32, BRASS)
    for k in range(2):
        r.part("cube", 0.028, -0.18 - k * 0.04, 0, 0.006, 0.012, 0.22, _dim(BRASS, 0.45))


def _spider(r):
    """A spider carved on its thread, silk spun over the boards round it."""
    web_card(r, 0.012, 0, 0, 0.82, 0.82, tex="web_orb")
    r.part("cube", 0.02, 0.28, 0, 0.012, 0.4, 0.012, SILK_OLD)
    r.part("sphere", 0.04, -0.03, 0, 0.1, 0.2, 0.16, SPINNER_BODY)
    r.part("sphere", 0.05, 0.1, 0, 0.08, 0.1, 0.1, SPINNER_BODY)
    for s in (-1, 1):
        for k in range(4):
            y = 0.1 - k * 0.04
            knee = (0.07, y + 0.12 - k * 0.07, s * 0.17)
            _bar(r, (0.04, y, s * 0.04), knee, 0.018, SPINNER_BODY)
            _bar(r, knee, (0.02, y + 0.06 - k * 0.12, s * 0.28), 0.014, SPINNER_BODY)


def _crowned_rose(r):
    """Her crown over her rose, gilt."""
    _crown(r, 0.02, 0.22, 0.34)
    for size, x, rgb in ((0.3, 0.05, DOOR_GILT), (0.2, 0.08, LACQUER), (0.09, 0.11, DOOR_GILT)):
        r.part("cyl", x / 2, -0.1, 0, size, x, size, rgb, rz=math.pi / 2)
    for s in (-1, 1):
        _bar(r, (0.02, -0.12, s * 0.13), (0.02, -0.02, s * 0.27), 0.03, DOOR_GILT_WORN)


def _bell(r):
    """A servants' bell on its spring."""
    _bar(r, (0.02, 0.24, -0.12), (0.02, 0.2, 0.0), 0.022, IRON)
    r.part("cone", 0.05, 0.06, 0, 0.14, 0.24, 0.2, BRASS)
    r.part("cyl", 0.05, -0.06, 0, 0.18, 0.03, 0.24, _dim(BRASS, 1.15))
    r.part("sphere", 0.05, -0.1, 0, 0.05, 0.06, 0.05, IRON)


def _moon(r):
    """A crescent moon and a star, for the sleepers."""
    for k in range(8):
        a = math.pi * (0.3 + 1.4 * k / 7)
        wide = 0.035 + 0.06 * math.sin(math.pi * k / 7)
        r.part("cube", 0.015, math.sin(a) * 0.17, math.cos(a) * 0.17, 0.03, wide, 0.11, SILVER,
               rx=math.pi / 2 - a)  # fmt: skip
    r.part("cube", 0.015, 0.04, 0.1, 0.03, 0.07, 0.07, SILVER, rx=math.pi / 4)


def _keys(r):
    """The housekeeper's two keys on their ring."""
    with r.at(0, 0.14, 0):
        _ring(r, 0.09, IRON, n=8, thick=0.025)
    for s, long in ((-1, 0.3), (1, 0.22)):
        with r.at(0.02, 0.06, s * 0.05, rx=-s * 0.5):
            r.part("cube", 0, -0.04, 0, 0.03, 0.09, 0.1, BRASS)  # its bow
            r.part("cube", 0, -0.06 - long / 2, 0, 0.03, long, 0.034, BRASS)
            for y in (0.0, 0.07):
                r.part("cube", 0, -0.04 - long + y, s * 0.05, 0.025, 0.035, 0.08, BRASS)


class Chamber(NamedTuple):
    """How one room's door is made: its boards' wood, the `metal` of its straps and ring, its carving,
    how it is built: "braced" (ledges and a brace), "panelled" (a moulded frame round a field of `field`)
    or "banded" (iron straps right across); and the texture of its boards."""

    wood: tuple
    metal: tuple
    carving: Callable
    build: str = "braced"
    field: tuple = WALNUT
    tex: str = "door_wood"


CHAMBERS = {
    "chapel": Chamber(ASH_WOOD, SILVER, _hand, "panelled", _dim(ASH_WOOD, 0.8), "wood_plank"),
    "sewing": Chamber(WALNUT, DOOR_GILT_WORN, _spool, "panelled", LACQUER),
    "kitchen": Chamber(_dim(OAK, 1.35), COPPER, _pot, tex="wood_plank"),
    "laboratory": Chamber(_dim(OAK, 0.95), IRON, _peephole, "banded"),
    "thread": Chamber(_dim(WALNUT, 0.8), IRON, _spider, "banded"),
    "bedchamber": Chamber(LACQUER, DOOR_GILT, _crowned_rose, "panelled", _dim(LACQUER, 0.7)),
    "servants": Chamber(LIMED, IRON, _bell, tex="limewash"),
    "dormitory": Chamber(LIMED, IRON, _moon, tex="limewash"),
    "housekeeper": Chamber(LIMED, IRON, _keys, tex="limewash"),
}


def chamber_door(r, open_t, frame, swing=1, style="kitchen", wall_tex=STONE_TEX):
    """An inner door of Luciana's Castle: a leaf of upright boards cut to a low arch of her dressed stone,
    carved for its room (`style`, a key of `CHAMBERS`). It hangs on one jamb and swings open toward
    `swing` (+1 or -1 along X: away from whoever opened it). Over the arch the passage's own wall
    (`wall_tex`) closes the opening up to `frame`, the ceiling."""
    made = CHAMBERS[style]
    for s in (-1, 1):
        r.part("cube", 0, HEAD / 2, s * (HALF + 1.0) / 2, 0.5, HEAD, 1.0 - HALF, DRESSED, tex=STONE_TEX)
    for k in range(BOARDS):  # the stone over each board, up from the arch
        z, under = _board(k)
        r.part("cube", 0, (under + HEAD) / 2, z, 0.5, HEAD - under, 2 * HALF / BOARDS, _dim(DRESSED, 0.92),
               tex=STONE_TEX)  # fmt: skip
    for face in (-1, 1):  # the arch's ring, standing proud of either face, its keystone deepest
        for k in range(7):
            a = math.pi * (k + 0.5) / 7
            z, y = math.cos(a) * (HALF + 0.07), SPRING + math.sin(a) * (CROWN - SPRING + 0.07)
            tilt = math.atan2(math.cos(a) * HALF, math.sin(a) * (CROWN - SPRING))
            r.part("cube", face * 0.26, y, z, 0.08, 0.26 if k == 3 else 0.17, 0.35, DRESSED, tex=STONE_TEX,
                   rx=tilt * 0.75)  # fmt: skip
        for s in (-1, 1):  # the block each end of it springs from
            r.part(
                "cube", face * 0.26, SPRING - 0.08, s * (HALF + 0.1), 0.1, 0.14, 0.24, DRESSED, tex=STONE_TEX
            )
    if frame > HEAD:
        r.part("cube", 0, (HEAD + frame) / 2, 0, 0.44, frame - HEAD, 2.0, WHITE, tex=wall_tex)
    r.part("cube", 0, 0.02, 0, 0.5, 0.04, 2 * HALF, _dim(DRESSED, 0.75), tex=STONE_TEX)  # the sill, worn
    turn = _ease(min(max(open_t, 0.0), 1.0)) * SWING
    with r.at(swing * 0.06, 0, -HALF + 0.02, ry=swing * turn), r.at(-swing * 0.06, 0, HALF - 0.02):
        _chamber_leaf(r, made)


def _chamber_leaf(r, made):
    """A chamber door's leaf, its middle at z = 0, hung at -Z: the same on both faces."""
    wide = 2 * HALF / BOARDS
    for k in range(BOARDS):
        z, top = _board(k)
        shade = _dim(made.wood, (1.0, 0.9, 0.96, 0.88, 1.0, 0.92)[k])
        r.part("cube", 0, (0.05 + top - 0.03) / 2, z * 0.975, 2 * FACE, top - 0.08, wide - 0.012, shade,
               tex=made.tex)  # fmt: skip
    r.part("cube", 0, 1.1, 0, FACE, 1.9, 2 * HALF - 0.1, _dim(made.wood, 0.35))  # the dark in its joints
    across = 2 * HALF - 0.14
    for face in (-1, 1):
        with r.at(face * FACE, 0, 0, ry=0 if face > 0 else math.pi):
            hinge = -1 if face > 0 else 1  # which way the hinges lie, seen from this face
            if made.build == "panelled":
                r.part("cube", 0.012, 1.42, 0, 0.03, 0.92, 1.12, made.metal)
                r.part("cube", 0.02, 1.42, 0, 0.03, 0.84, 1.04, made.field, tex=made.tex)
                r.part("cube", 0.012, 0.5, 0, 0.03, 0.62, 1.12, made.metal)
                r.part("cube", 0.02, 0.5, 0, 0.03, 0.54, 1.04, made.field, tex=made.tex)
            elif made.build == "banded":
                for y in (0.3, 0.85, 1.9):
                    r.part("cube", 0.012, y, 0, 0.025, 0.11, across, made.metal, tex="iron_plate")
                    for k in range(5):
                        r.part("sphere", 0.03, y, (k - 2) * 0.3, 0.03, 0.045, 0.045, _dim(made.metal, 1.3))
            else:
                for y in (0.3, 0.98, 1.84):
                    r.part("cube", 0.015, y, 0, 0.035, 0.15, across, _dim(made.wood, 0.78), tex=made.tex)
                length = math.hypot(across - 0.2, 0.5)
                r.part("cube", 0.012, 0.64, 0, 0.03, 0.12, length, _dim(made.wood, 0.72), tex=made.tex,
                       rx=hinge * math.atan2(0.5, across - 0.2))  # fmt: skip
            for y in (0.3, 1.9 if made.build != "braced" else 1.84):  # strap hinges
                r.part("cube", 0.042, y, hinge * 0.42, 0.015, 0.06, 0.6, made.metal)
                r.part("cube", 0.042, y, hinge * 0.14, 0.015, 0.12, 0.05, made.metal)
            with r.at(0.035, 1.4, 0):
                made.carving(r)
            with r.at(0.05, 0.98, -hinge * 0.62):  # its ring pull, on a plate
                r.part("cube", -0.01, 0, 0, 0.02, 0.2, 0.1, made.metal)
                for s in (-1, 1):
                    r.part("cube", 0.02, -0.07, s * 0.045, 0.02, 0.11, 0.02, _dim(made.metal, 1.2))
                r.part("cube", 0.02, -0.12, 0, 0.02, 0.02, 0.1, _dim(made.metal, 1.2))
