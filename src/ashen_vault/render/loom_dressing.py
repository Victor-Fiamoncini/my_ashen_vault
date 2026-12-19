"""The fabric of Luciana's Castle: the pictures of its hall and gallery, its doors, the webs up its walls, its
curtain walls, the long table of its feast and the chandelier over it.
(Its foes, furniture, puzzles and gardens are in `loom_models`.)

Models face +X. A wall prop is drawn with its wall at local -X (the tile's edge at x = -1). The pictures
and webs are static, baked once; the doors are drawn every frame, so they stay lean."""

import itertools
import math

from ashen_vault.render.loom_models import (
    GILT,
    GOWN,
    IRON,
    OAK,
    SILK,
    SILK_DARK,
    SILK_OLD,
    SPINNER_BODY,
    STONE_TEX,
    TALLOW,
    web_card,
)
from ashen_vault.render.parts import WHITE, _bar, _dim, _ease, _flame
from ashen_vault.render.texture_gen import (
    CANVASES,
    MONARCHS,
    PAINTING_HALF,
    PAINTING_HIGH,
)

DRESSED = (214, 214, 196)  # a tint over loom_stone for what was carved: paler, cleaner than the walls
GILT_WORN = (148, 118, 62)

# --- the great pictures -------------------------------------------------------------------------------

FRAME_GILT = (150, 136, 100)  # tarnished, or the candles beside it would turn it orange
FRAME_GILT_WORN = (112, 100, 72)
FRAME_WOOD = (50, 40, 32)
FRAME = 0.26  # how wide a great picture's frame is
SCONCE = PAINTING_HALF + FRAME + 0.24  # how far out from its middle a candle stands on either side
SCONCE_HIGH = 0.7


def canvas(r, x, design, wide, high):
    """The picture `design` (`texture_gen.CANVASES`) in the plane `x`, its middle at the origin's height."""
    cols, rows = CANVASES[design].cols, CANVASES[design].rows
    for col, row in CANVASES[design].tiles:
        r.part("cube", x, ((row + 0.5) / rows - 0.5) * high, (0.5 - (col + 0.5) / cols) * wide, 0.04, high / rows,
               wide / cols, WHITE, tex=f"loom_painting_{design}_{col}{row}")  # fmt: skip


def _frame(r, x, wide, high, k=1.0, lean=False):
    """A deep carved frame round a canvas `wide` by `high`, `k` times a great picture's, in four steps from
    the wall in: walnut, a gilt roll, a dark hollow, a gilt fillet; leaves clasp its corners. `lean` does
    without the roll and the fillet's shadow, for what is drawn every frame."""
    steps = ((0.21, 0.04, 0.12, 0.1, FRAME_WOOD), (0.13, 0.09, 0.14, 0.1, FRAME_GILT_WORN),
             (0.06, 0.06, 0.1, 0.08, FRAME_WOOD), (0.01, 0.05, 0.08, 0.04, FRAME_GILT_WORN))  # fmt: skip
    if lean:
        steps = ((0.17, 0.05, 0.12, 0.16, FRAME_GILT_WORN), (0.05, 0.04, 0.1, 0.1, FRAME_WOOD))
    for grow, out, deep, broad, rgb in steps:
        z, y, broad = wide / 2 + grow * k, high / 2 + grow * k, broad * k
        for s in (-1, 1):
            r.part("cube", x + out, 0, s * z, deep, 2 * y + broad, broad, rgb)
            r.part("cube", x + out, s * y, 0, deep, broad, 2 * z + broad, rgb)
    for sy in (-1, 1):
        for sz in (-1, 1):
            at = (sy * (high / 2 + 0.12 * k), sz * (wide / 2 + 0.12 * k))
            r.part("cube", x + 0.12, *at, 0.14 * k, 0.3 * k, 0.3 * k, FRAME_GILT_WORN, rx=math.pi / 4)
            r.part("sphere", x + 0.12 + 0.08 * k, *at, 0.08, 0.16 * k, 0.16 * k, FRAME_GILT)


def _flaked(r, x, half, high, seed, n, k=1.0):
    """Where the gilt has flaked off a frame's roll, down to the wood."""
    for i in range(n):
        s, along = (-1, 1)[i % 2], ((seed * 7 + i * 5) % 11 / 10 - 0.5) * (high - 0.6 * k)
        r.part(
            "cube", x + 0.162, along, s * (half + 0.13 * k), 0.004, 0.1 + i % 3 * 0.07, 0.07 * k, FRAME_WOOD
        )


def great_painting(r, seed, style="queen"):
    """One of the great pictures of Luciana's hall (`texture_gen.PAINTINGS`), as tall as a doorway, its
    foot at the origin's height on the wall behind (-X): old oils in a deep carved frame whose gilt has
    worn to the wood, her crown over it, a candle on a bracket either side. It has slipped a little on its
    chain, and the spiders have had its corners. Its flames are `painting_flames`."""
    x = -0.95
    high, half = PAINTING_HIGH, PAINTING_HALF
    with r.at(0, high / 2, 0, rx=(seed % 5 - 2) * 0.012):
        canvas(r, x + 0.03, style, 2 * half, high)
        _frame(r, x, 2 * half, high)
        for sy in (-1, 1):  # carved leaves clasping the middle of each side
            r.part("cube", x + 0.13, sy * (high / 2 + 0.12), 0, 0.12, 0.2, 0.56, FRAME_GILT_WORN)
            r.part("cube", x + 0.12, 0, sy * (half + 0.12), 0.12, 0.5, 0.18, FRAME_GILT_WORN)
        _flaked(r, x, half, high, seed, 6)
        _crown(r, x + 0.16, high / 2 + 0.34, 0.62, FRAME_GILT)
        side = 1 if seed % 2 else -1
        web_card(r, x + 0.2, -high / 2 + 0.42, side * (half - 0.36), 1.0, 1.0, tex="web_corner",
                 rx=math.pi if side < 0 else math.pi / 2, rgb=SILK_OLD)  # fmt: skip
        web_card(r, x + 0.21, high / 2 - 0.2, -side * (half - 0.3), 0.7, 0.9, tex="web_rag", rgb=SILK_OLD)
    for s in (-1, 1):  # the candles' brackets
        z = s * SCONCE
        r.part("cube", x + 0.03, SCONCE_HIGH - 0.1, z, 0.05, 0.34, 0.14, IRON)
        _bar(r, (x + 0.04, SCONCE_HIGH - 0.2, z), (x + 0.24, SCONCE_HIGH - 0.03, z), 0.035, IRON)
        r.part("cyl", x + 0.24, SCONCE_HIGH, z, 0.18, 0.035, 0.18, FRAME_GILT_WORN)
        r.part("cyl", x + 0.24, SCONCE_HIGH + 0.1, z, 0.075, 0.18, 0.075, TALLOW)
        r.part("cube", x + 0.27, SCONCE_HIGH - 0.06, z + 0.04, 0.025, 0.12, 0.025, TALLOW)  # a drip


def painting_flames(r, t):
    """The candles burning either side of a great picture, drawn live over it."""
    for s in (-1, 1):
        _flame(r, -0.71, SCONCE_HIGH + 0.23, s * SCONCE, 0.1, t + s)


GALLERY_WIDE = 2.4  # a gallery picture's canvas
GALLERY_HIGH = 1.5
GALLERY_FOOT = 1.45  # how far up the wall its foot hangs


def gallery_painting(r, seed, style="span"):
    """One of the Royal Gallery's other pictures (`texture_gen.GALLERY`), broader than it is high, on the
    wall behind (-X): old oils in a worn gilt frame, hung on two cords from a rail and none too straight."""
    x, half, high = -0.95, GALLERY_WIDE / 2, GALLERY_HIGH
    with r.at(0, GALLERY_FOOT + high / 2, 0, rx=(seed % 5 - 2) * 0.012):
        canvas(r, x + 0.03, style, GALLERY_WIDE, high)
        _frame(r, x, GALLERY_WIDE, high, 0.7)
        r.part("cube", x + 0.13, -high / 2 - 0.09, 0, 0.1, 0.12, 0.5, FRAME_GILT)  # a plate, its words gone
        _flaked(r, x, half, high, seed, 4, 0.7)
        for s in (-1, 1):
            _bar(r, (x + 0.02, high / 2 + 0.1, s * 0.8), (x + 0.02, high / 2 + 0.62, s * 0.5), 0.02, OAK)
        side = 1 if seed % 2 else -1
        web_card(r, x + 0.18, high / 2 - 0.16, side * (half - 0.3), 0.7, 0.8, tex="web_rag", rgb=SILK_OLD)
    r.part("cube", x, GALLERY_FOOT + high + 0.64, 0, 0.06, 0.05, 1.4, FRAME_WOOD)


MONARCH_WIDE = 1.66
MONARCH_HIGH = 2.36
MONARCH_FOOT = 1.5


def royal_portrait(r, reign, lit, t):
    """One of the Line of Monarchs (`texture_gen.MONARCHS`, in order of `reign`): a king or queen to the
    waist in old oils, with what they are remembered by, the last one's face scratched out; a gilt frame
    under a crown, and below it a candle on an iron bracket, alight once you have lit it."""
    x, half, high = -0.95, MONARCH_WIDE / 2, MONARCH_HIGH
    with r.at(0, MONARCH_FOOT + high / 2, 0):
        canvas(r, x + 0.03, tuple(MONARCHS)[reign - 1], MONARCH_WIDE, high)
        _frame(r, x, MONARCH_WIDE, high, 0.75, lean=True)
        _crown(r, x + 0.14, high / 2 + 0.24, 0.46, FRAME_GILT)
        if lit:  # its lower edge, and the gilt either side, catching the flame
            r.part("cube", x + 0.12, -high / 2 - 0.01, 0, 0.03, 0.03, 2 * half, (224, 164, 88), glow=True)
            for s in (-1, 1):
                r.part(
                    "cube",
                    x + 0.12,
                    -high / 4,
                    s * (half + 0.01),
                    0.03,
                    high / 2,
                    0.02,
                    (150, 106, 58),
                    glow=True,
                )
    r.part("cube", x + 0.11, 0.92, 0, 0.26, 0.05, 0.07, IRON)  # the bracket
    r.part("cyl", x + 0.24, 0.96, 0, 0.18, 0.04, 0.18, IRON)
    r.part("cyl", x + 0.24, 1.07, 0, 0.08, 0.2, 0.08, TALLOW)
    if lit:
        _flame(r, x + 0.24, 1.2, 0, 0.18, t)
    else:
        r.part("cube", x + 0.24, 1.19, 0, 0.012, 0.05, 0.012, (30, 26, 24))


# --- the doors ----------------------------------------------------------------------------------------

DOOR_HALF = 0.88  # half the width of the opening, jamb to jamb
DOOR_TOP = 3.7  # the underside of its lintel, half as high again as a plain door's
DOOR_SWING = 1.5  # how far each leaf swings (radians)
DOOR_BAR_LIFT = 0.3  # the share of its opening a barred one spends lifting the bar
PORTAL_HALF = 1.62  # how far out the portal round it reaches on the wall's face
PORTAL_HIGH = 5.0  # and how high, to the tip of its crown
# The queen's colours gone dull with the years, though still light enough to show in the gloom of the walls.
LACQUER = (122, 54, 56)  # her wine red, dried to old blood
WALNUT = (142, 110, 86)
DOOR_GILT = (176, 148, 98)
DOOR_GILT_WORN = (138, 116, 78)


def loom_door(r, open_t, frame, swing=1, bar=0, wall_tex=STONE_TEX, portals=()):
    """The door of Luciana's Castle (`door model=loom`): two tall leaves of walnut and wine-red lacquer,
    gilt round their panels and a carved rose on each, under a lintel with her crown on it. Half as high
    again as any plain door, it blocks movement along X. The leaves part toward `swing` (+1 or -1 along
    X: away from whoever opened them); a barred one (`bar`: the side its bar is on) first lifts its bar
    out of the way. The wall's own stone (`wall_tex`) fills the passage over it up to `frame`; `portals`
    are the sides (+1, -1) whose wall has the room for the carved portal round it."""
    half, top = DOOR_HALF, DOOR_TOP
    for s in (-1, 1):
        r.part("cube", 0, top / 2, s * (half + 0.06), 0.5, top, 0.12, DRESSED, tex=STONE_TEX)  # the jamb
        for face in (-1, 1):
            r.part("cyl", face * 0.27, top / 2, s * (half + 0.05), 0.08, top, 0.08, DOOR_GILT_WORN)
    r.part("cube", 0, top + 0.16, 0, 0.6, 0.32, 2.0, DRESSED, tex=STONE_TEX)  # the lintel
    r.part("cube", 0, top + 0.03, 0, 0.64, 0.06, 2.0, DOOR_GILT_WORN)
    if frame > top + 0.32:  # the wall over it, up to the ceiling
        r.part("cube", 0, (top + 0.32 + frame) / 2, 0, 0.44, frame - top - 0.32, 2.0, WHITE, tex=wall_tex)
    for face in (-1, 1):
        if face not in portals:  # the crown on the lintel, where no portal carries one
            _crown(r, face * 0.32, top + 0.17, 0.5)
    r.part("cube", 0, 0.02, 0, 0.56, 0.04, 2 * half, _dim(DRESSED, 0.8), tex=STONE_TEX)  # the threshold
    k = min(max(open_t, 0.0), 1.0)
    lift = min(k / DOOR_BAR_LIFT, 1.0) if bar else 1.0
    turn = _ease(max(k - DOOR_BAR_LIFT, 0.0) / (1 - DOOR_BAR_LIFT) if bar else k) * DOOR_SWING
    with r.at(0, 0, -half, ry=swing * turn):
        _leaf(r, half - 0.01, top - 0.05)
    with r.at(0, 0, half, ry=math.pi - swing * turn):
        _leaf(r, half - 0.01, top - 0.05)
    if bar:
        for z in (-0.6, 0.6):  # the brackets it lies in, on the leaves until they part
            if k == 0:
                r.part("cube", bar * 0.14, 1.5, z, 0.12, 0.24, 0.1, IRON)
        with r.at(bar * 0.2, 1.52, -half + 0.1, rx=-lift * 1.5):
            r.part("cube", 0, 0, half - 0.1, 0.1, 0.16, 2 * half - 0.1, OAK, tex="wood_plank")
            for z in (0.06, 2 * half - 0.26):
                r.part("cube", 0, 0, z, 0.12, 0.18, 0.08, DOOR_GILT_WORN)
    for side in portals:
        _portal(r, side)


def _leaf(r, width, height):
    """One leaf of the castle's door, hung at z = 0 and reaching out to +Z by `width`. All but its handles
    and a web runs through it, so each part serves both faces."""
    r.part("cube", 0, height / 2 + 0.03, width / 2, 0.09, height, width, WALNUT, tex="door_wood")
    r.part("cube", 0, 0.2, width / 2, 0.11, 0.34, width, DOOR_GILT_WORN, tex="iron_plate")  # the kick plate
    mid = width / 2
    for y, h in ((0.86, 0.8), (1.86, 0.96), (2.98, 1.04)):  # its panels, a gilt moulding round each
        r.part("cube", 0, y, mid, 0.11, h, width - 0.16, DOOR_GILT)
        r.part("cube", 0, y, mid, 0.13, h - 0.08, width - 0.24, LACQUER)
        r.part("cube", 0, y, mid, 0.14, h - 0.26, width - 0.42, _dim(LACQUER, 0.72))
    for y, size in ((0.86, 0.26), (2.98, 0.36)):  # a rose carved on the lowest and the highest
        r.part("cyl", 0, y, mid, size, 0.17, size, DOOR_GILT, rz=math.pi / 2)
        r.part("cyl", 0, y, mid, size * 0.66, 0.19, size * 0.66, LACQUER, rz=math.pi / 2)
        r.part("cyl", 0, y, mid, size * 0.3, 0.21, size * 0.3, DOOR_GILT, rz=math.pi / 2)
    r.part(
        "cube", 0, 1.86, mid, 0.16, 0.62, 0.05, DOOR_GILT_WORN
    )  # a spindle on the middle one, thread on it
    r.part("sphere", 0, 1.82, mid, 0.18, 0.3, 0.18, DOOR_GILT)
    for y in (0.5, height - 0.3):  # hinge straps
        r.part("cube", 0, y, 0.16, 0.15, 0.07, 0.32, DOOR_GILT_WORN)
    for face in (-1, 1):  # a long gilt pull by the meeting edge
        r.part("cube", face * 0.12, 1.36, width - 0.06, 0.04, 0.62, 0.05, DOOR_GILT)
    web_card(r, 0.09, 0.5, 0.42, 0.8, 0.8, tex="web_corner", rx=math.pi)  # web in a lower corner


def _crown(r, x, y, size, rgb=DOOR_GILT):
    """Luciana's crown, carved and gilt, against a face at `x`."""
    r.part("cube", x, y - size * 0.16, 0, 0.06, size * 0.16, size, rgb)
    for k in range(5):
        z = (k - 2) * size * 0.22
        high = size * (0.46 if k == 2 else 0.34 if k % 2 == 0 else 0.26)
        r.part("cube", x, y - size * 0.08 + high / 2, z, 0.05, high, size * 0.1, rgb)
        r.part("sphere", x, y - size * 0.08 + high, z, 0.08, size * 0.14, size * 0.14, rgb)


def _portal(r, side):
    """The carved portal round a door on the wall's face at x = `side`: a fluted pier and a slimmer shaft
    each side on moulded bases, a deep entablature with a gilt frieze, and over it a steep gable with
    her crown and a rose in it. Wound here and there with silk."""
    top = DOOR_TOP
    with r.at(side, 0, 0, ry=0 if side > 0 else math.pi):
        for s in (-1, 1):
            z = s * 1.3
            r.part("cube", 0.1, 0.24, z, 0.34, 0.48, 0.56, DRESSED, tex=STONE_TEX)
            r.part("cube", 0.08, top / 2, z, 0.24, top, 0.42, DRESSED, tex=STONE_TEX)
            for dz in (-0.1, 0.1):  # its flutes
                r.part("cube", 0.2, top / 2 + 0.1, z + dz, 0.02, top - 1.1, 0.06, _dim(DRESSED, 0.45))
            r.part("cyl", 0.16, top / 2, s * 1.03, 0.12, top, 0.12, DOOR_GILT_WORN)
            # its capital, a plain block of the same stone on a gilt necking
            r.part("frustum", 0.12, top - 0.14, z, 0.36, 0.3, 0.58, DRESSED, tex=STONE_TEX, rx=math.pi)
            r.part("cube", 0.1, top - 0.31, z, 0.3, 0.05, 0.48, DOOR_GILT_WORN)
            _bar(
                r, (0.14, top + 0.42, s * PORTAL_HALF), (0.14, PORTAL_HIGH - 0.16, 0), 0.18, DRESSED
            )  # gable
            _bar(
                r,
                (0.2, top + 0.36, s * (PORTAL_HALF - 0.14)),
                (0.2, PORTAL_HIGH - 0.32, 0),
                0.06,
                DOOR_GILT_WORN,
            )
        r.part("cube", 0.12, top + 0.2, 0, 0.36, 0.4, 2 * PORTAL_HALF, DRESSED, tex=STONE_TEX)  # entablature
        r.part("cube", 0.31, top + 0.2, 0, 0.02, 0.14, 2 * PORTAL_HALF - 0.5, DOOR_GILT_WORN)  # its frieze
        r.part("wedge", 0.04, (top + PORTAL_HIGH) / 2 + 0.1, 0, 2 * PORTAL_HALF - 0.2, PORTAL_HIGH - top - 0.4,
               0.12, _dim(DRESSED, 0.8), tex=STONE_TEX, ry=math.pi / 2)  # fmt: skip
        r.part("cyl", 0.1, top + 0.72, 0, 0.6, 0.06, 0.6, _dim(GOWN, 1.2), rz=math.pi / 2)
        _crown(r, 0.16, top + 0.7, 0.46)
        r.part("cone", 0.14, PORTAL_HIGH - 0.06, 0, 0.14, 0.26, 0.14, DOOR_GILT)
        web_card(r, 0.36, top - 0.36, 1.22, 1.0, 0.9, tex="web_rag")  # silk off the entablature
        web_card(r, 0.36, 0.5, -1.3, 0.9, 0.7, tex="web_corner", rx=math.pi)
        _bar(r, (0.3, top - 0.05, -1.5), (0.3, 2.3, -1.0), 0.016, SILK)


# --- the webs up its walls ----------------------------------------------------------------------------

CORNER_WEBS = ("fan", "funnel", "hammock")
WALL_WEBS = ("orb", "curtain", "nest", "pair")


def _wad(r, x, y, z, size, tilt=0.4):
    """Something small wound in silk."""
    r.part("sphere", x, y, z, size * 0.9, size * 1.7, size, SILK, rx=tilt)
    r.part("cube", x, y, z, size * 0.94, size * 0.14, size * 1.02, SILK_DARK, rx=tilt + 0.3)


def _hung_wad(r, x, top, z, drop, size):
    """The same, hung by a thread from `top`."""
    _bar(r, (x, top, z), (x, top - drop, z), 0.014, SILK)
    _wad(r, x, top - drop - size * 0.7, z, size, tilt=0.1)


def loom_web(r, seed, ceil_h, corner=0, style=None):
    """An old web on a wall of Luciana's Castle, at local -X under a ceiling `ceil_h` metres up. Where
    another wall meets this one on the side `corner` (+1 or -1 along Z) it fills the corner between them,
    in one of CORNER_WEBS; on an open stretch it is one of WALL_WEBS. `style` picks which, else `seed`."""
    looks = CORNER_WEBS if corner else WALL_WEBS
    if style not in looks:
        style = looks[(seed * 2654435761 >> 16) % len(looks)]
    top = min(ceil_h - 0.06, 3.3 + seed % 4 * 0.35)
    if corner:
        _corner_web(r, seed, top, corner, style)
    else:
        _wall_web(r, seed, top, style)


def _corner_card(r, x, top, corner, size, rgb=SILK):
    """A quarter web in the wall's plane `x`, its root up in the corner at z = `corner`."""
    z = corner * (0.98 - size / 2)
    web_card(
        r, x, top - size / 2, z, size, size, tex="web_corner", rgb=rgb, rx=0 if corner > 0 else -math.pi / 2
    )


def _across(r, y, corner, reach, size, tex, rgb=SILK, **turn):
    """A sheet of web slung across the corner from wall to wall, `reach` metres out from it."""
    with r.at(-0.98 + reach / 2, y, corner * (0.98 - reach / 2), ry=corner * math.pi / 4):
        web_card(r, 0, 0, 0, size, reach * math.sqrt(2), tex=tex, rgb=rgb, **turn)


def _corner_web(r, seed, top, corner, style):
    edge = corner * 0.97
    _corner_card(r, -0.97, top, corner, 1.5 + seed % 3 * 0.15)
    with r.at(0, 0, 0, ry=corner * math.pi / 2):  # and one on the wall beside it
        _corner_card(r, -0.96, top - 0.1, -corner, 1.2, SILK_DARK)
    if style == "fan":  # sheets one over the other across the corner
        for k, reach in enumerate((0.5, 0.9, 1.25)):
            _across(r, top - 0.45 - k * 0.28, corner, reach, 0.8, "web_orb", (SILK, SILK_DARK, SILK_OLD)[k])
        _hung_wad(r, -0.7, top - 0.3, edge * 0.72, 0.7 + seed % 3 * 0.2, 0.15)
    elif style == "funnel":  # a tunnel of silk running back into the corner, its mouth ringed with threads
        x, y, z = -0.74, top - 1.1, edge * 0.76
        for k in range(3):
            size = 0.26 + k * 0.13
            with r.at(
                x + k * 0.1, y - k * 0.05, z - corner * k * 0.1, ry=corner * math.pi / 4, rz=math.pi / 2
            ):
                r.part("cyl", 0, 0, 0, size, 0.16, size, (SILK_OLD, SILK_DARK, SILK)[k], tex="web_wall")
        with r.at(x + 0.26, y - 0.12, z - corner * 0.26, ry=corner * math.pi / 4, rz=math.pi / 2):
            r.part("cyl", 0, 0, 0, 0.4, 0.04, 0.4, (14, 12, 14))
        with r.at(x + 0.16, y - 0.06, z - corner * 0.16, ry=corner * math.pi / 4):  # the sheet it opens in
            web_card(r, 0, 0, 0, 1.5, 1.3, rx=0.4)
            web_card(r, 0.06, 0, 0, 0.9, 0.9, rgb=SILK_DARK, rx=1.2)
        for k in range(7):
            a = k * math.tau / 7 + 0.3
            foot = (-0.97, y + math.sin(a) * 1.0, z - corner * (0.5 + math.cos(a) * 0.4))
            if k % 2:
                foot = (x + 0.5 + math.cos(a) * 0.4, y + math.sin(a) * 1.0, edge)
            _bar(r, (x + 0.2, y - 0.1 + math.sin(a) * 0.24, z - corner * 0.2), foot, 0.016, SILK)
    else:  # a hammock of matted silk, egg sacs laid in it
        y = top - 0.9
        with r.at(-0.5, y, edge * 0.52, ry=corner * 0.7):
            r.part("sphere", 0, 0, 0, 0.85, 0.2, 1.05, SILK_DARK, tex="web_wall")
            for k in range(4):
                a = k * 1.7 + seed
                r.part("sphere", math.cos(a) * 0.2, 0.12, math.sin(a) * 0.26, 0.24, 0.26, 0.24, SPINNER_BODY)
        _across(r, y - 0.35, corner, 1.0, 0.75, "web_rag")
        for dx, dz in ((-0.97, 0.1), (-0.97, 0.6), (-0.4, 0.97), (0.2, 0.97)):
            _bar(r, (-0.5, y, edge * 0.5), (dx, top, corner * dz), 0.018, SILK)


def _wall_web(r, seed, top, style):
    x = -0.96
    lean = (seed % 5 - 2) * 0.05
    if style == "orb":  # one great wheel, its maker dried at the hub, and what it caught
        size = 2.1
        y, z = top - size / 2, lean
        web_card(r, x, y, z, size, size, rx=seed * 0.5)
        web_card(r, x - 0.01, y, z, size * 0.5, size * 0.5, rgb=SILK_DARK, rx=1.0)
        r.part("sphere", x + 0.06, y - 0.02, z, 0.12, 0.2, 0.16, SPINNER_BODY)
        for s in (-1, 1):
            for k in range(4):
                _bar(r, (x + 0.04, y, z), (x + 0.02, y + (k - 1.5) * 0.12, z + s * 0.22), 0.018, (58, 50, 62))
        for k in range(1 + seed % 3):
            a = k * 2.2 + seed
            _wad(r, x + 0.05, y + math.sin(a) * 0.6, z + math.cos(a) * 0.6, 0.11, tilt=a)
    elif style == "curtain":  # rags off a sagging rope, the nearer ones shorter
        pts = [(x + 0.05, top - 0.5 * (1 - (f / 2) ** 2), f * 0.48) for f in (-2, -1, 0, 1, 2)]
        for a, b in itertools.pairwise(pts):
            _bar(r, a, b, 0.04, SILK)
        for k, (z, high) in enumerate(((-0.62, 1.5), (0.0, 1.1), (0.6, 1.9))):
            hang = top - 0.46 + abs(z) * 0.45
            web_card(r, x + k * 0.03, hang - high / 2, z, high, 0.74, tex="web_rag",
                     rgb=(SILK, SILK_OLD, SILK_DARK)[(k + seed) % 3])  # fmt: skip
        _hung_wad(r, x + 0.1, top - 0.42, 0.3 + lean, 0.8, 0.14)
    elif style == "nest":  # a mat of silk crowded with egg sacs, one burst
        y = top - 0.75
        web_card(r, x, y, 0, 1.9, 1.9, rgb=SILK_OLD, rx=seed * 0.4)
        r.part("sphere", x, y, 0, 0.14, 0.9, 1.05, SILK_DARK, tex="web_wall")
        for k in range(6):
            a = k * 1.15 + seed
            d = 0.12 + k * 0.055
            size = 0.22 + (k * 3 + seed) % 3 * 0.05
            r.part("sphere", x + 0.1, y + math.sin(a) * d, math.cos(a) * d, size, size * 1.15, size,
                   SPINNER_BODY if k % 2 else SILK)  # fmt: skip
        r.part("sphere", x + 0.2, y - 0.1, 0.06, 0.12, 0.16, 0.14, (30, 24, 24))
        web_card(r, x + 0.02, y - 0.75, lean, 0.9, 0.8, tex="web_rag")
    else:  # two webs at odds, a thread from one to the other
        for s, y, size in ((1, top - 0.65, 1.25), (-1, top - 1.5, 0.95)):
            web_card(r, x + s * 0.01, y, s * 0.36, size, size, rgb=SILK if s > 0 else SILK_DARK, rx=seed + s)
            _wad(r, x + 0.05, y - 0.16, s * 0.5, 0.1, tilt=s * 0.6)
        _bar(r, (x, top - 0.1, 0.95), (x, top - 2.0, -0.9), 0.016, SILK)


# --- its curtain walls --------------------------------------------------------------------------------

SLIT = (12, 16, 13)  # the dark behind an arrow slit
PLINTH_TOP = 0.95


def curtain_bay(r, seed, kind, height):
    """One 2 m bay of the castle's outer wall, on its face (the plane x = 0, facing +X, the ground at
    y = 0, the wall's top at `height`, its battlements `cemetery_models.crenels`): a battered plinth and
    a string course, and either a `pier` (a buttress in two stages, each shed off in a weathered slope)
    or an `arch` (bare curtain, two in three pierced by a cross-shaped arrow slit). Nothing a walker
    could reach stands out more than 0.4 m."""
    dark = _dim(DRESSED, 0.78)
    r.part("cube", 0, 0.3, 0, 0.5, 0.6, 2.0, dark, tex=STONE_TEX)
    r.part(
        "cube", 0.0, 0.72, 0, 0.36, 0.34, 2.0, DRESSED, tex=STONE_TEX, rz=0.35
    )  # its battered upper course
    belt = height * 0.62
    r.part("cube", 0, belt, 0, 0.26, 0.16, 2.0, DRESSED, tex=STONE_TEX)
    r.part("cube", 0, belt - 0.11, 0, 0.16, 0.08, 2.0, _dim(DRESSED, 0.6))  # its drip
    if kind == "pier":
        top = height - 0.75  # under the battlements' corbels
        r.part("cube", 0, belt / 2, 0, 0.78, belt, 0.96, DRESSED, tex=STONE_TEX)
        r.part("cube", 0.12, belt + 0.05, 0, 0.56, 0.14, 1.06, dark, tex=STONE_TEX, rz=-0.55)
        r.part("cube", 0, (belt + top) / 2, 0, 0.44, top - belt, 0.72, DRESSED, tex=STONE_TEX)
        r.part("cube", 0.06, top, 0, 0.36, 0.12, 0.82, dark, tex=STONE_TEX, rz=-0.6)
        for s in (-1, 1):  # dressed quoins up its corners
            for k in range(int(belt / 0.9)):
                r.part(
                    "cube", 0.2, 0.75 + k * 0.9, s * 0.44, 0.42, 0.34, 0.14, _dim(DRESSED, 1.1), tex=STONE_TEX
                )
        return
    if seed % 3 == 0:
        return
    mid = (PLINTH_TOP + belt) / 2 + 0.3
    high = min(belt - PLINTH_TOP - 0.7, 1.7)
    r.part("cube", 0, mid, 0, 0.12, high + 0.34, 0.66, DRESSED, tex=STONE_TEX)  # its dressed surround
    r.part("cube", 0, mid + high * 0.14, 0, 0.128, 0.36, 0.94, DRESSED, tex=STONE_TEX)
    r.part("cube", 0.06, mid, 0, 0.02, high, 0.13, SLIT)
    r.part("cube", 0.061, mid + high * 0.14, 0, 0.02, 0.13, 0.66, SLIT)
    r.part(
        "cyl", 0.06, mid - high / 2, 0, 0.26, 0.022, 0.26, SLIT, rz=math.pi / 2
    )  # the fishtail's round foot


# --- the long table -----------------------------------------------------------------------------------

TABLE_TOP = 0.88
TABLE_HALF = 0.98  # half its width, guest to guest
PEWTER = (158, 158, 164)
PEWTER_DARK = (104, 104, 112)
CRUST = (146, 98, 52)
ROAST = (112, 62, 36)
WINE = (70, 14, 26)
LINEN = (190, 182, 158)
ROTTEN = ((116, 44, 40), (96, 92, 44), (84, 58, 82))  # apples, pears and plums, long past eating
BRANCHES = ((0.0, 0.62), (-0.3, 0.5), (0.3, 0.5))  # a candelabrum's candles: (along the table, how high)


def banquet_table(r, i, n):
    """Tile `i` of the Great Hall's table, `n` tiles long along X (each draws its own 2 m, so the row
    reads as one board): oak a hand thick on carved trestles joined by a stretcher, a wine-red runner
    edged in gilt and hanging over either end, a place laid on each side, and down the middle the feast:
    a boar on its platter, pies, fruit and candles, all of it years old and spun over with silk."""
    ends = [s for s, last in ((-1, i == 0), (1, i == n - 1)) if last]
    r.part("cube", 0, TABLE_TOP - 0.06, 0, 2.0, 0.12, 2 * TABLE_HALF, WHITE, tex="wood_plank")
    for s in (-1, 1):  # its moulded edge, and the apron under it
        r.part("cube", 0, TABLE_TOP - 0.06, s * TABLE_HALF, 2.0, 0.08, 0.05, OAK)
        r.part("cube", 0, TABLE_TOP - 0.2, s * 0.72, 2.0, 0.16, 0.06, OAK, tex="wood_plank")
        r.part("cube", 0, TABLE_TOP - 0.2, s * 0.755, 2.0, 0.03, 0.01, GILT_WORN)
    for s in ends:
        r.part("cube", s * 0.99, TABLE_TOP - 0.06, 0, 0.05, 0.14, 2 * TABLE_HALF + 0.05, OAK)
    r.part("cube", 0, 0.24, 0, 2.0, 0.1, 0.14, OAK, tex="wood_plank")  # the stretcher
    for s in (-1, 1):  # a trestle: turned legs on a sledge foot
        r.part("cyl", 0, 0.42, s * 0.58, 0.18, 0.66, 0.18, OAK, tex="wood_plank")
        r.part("sphere", 0, 0.44, s * 0.58, 0.27, 0.26, 0.27, OAK)
        r.part("cyl", 0, 0.62, s * 0.58, 0.25, 0.05, 0.25, GILT_WORN)
    r.part("cube", 0, 0.06, 0, 0.24, 0.12, 1.6, OAK, tex="wood_plank")
    r.part("cube", 0, TABLE_TOP + 0.006, 0, 2.0, 0.012, 0.62, GOWN)  # the runner
    for s in (-1, 1):
        r.part("cube", 0, TABLE_TOP + 0.008, s * 0.28, 2.0, 0.014, 0.04, GILT_WORN)
    for s in ends:
        r.part("cube", s * 1.025, TABLE_TOP - 0.25, 0, 0.015, 0.5, 0.62, GOWN)
        r.part("cube", s * 1.03, TABLE_TOP - 0.46, 0, 0.015, 0.05, 0.62, GILT_WORN)
        for k in range(5):
            r.part("cone", s * 1.03, TABLE_TOP - 0.54, (k - 2) * 0.13, 0.04, 0.1, 0.04, GILT_WORN, rx=math.pi)
    for s in (-1, 1):
        _place(r, s, i * 2 + (s > 0))
    _DISHES[i % len(_DISHES)](r)
    # years of silk: a sheet over a corner, and threads off the edge to the floor
    side = 1 if i % 2 else -1
    web_card(r, 0.55, TABLE_TOP - 0.32, side * (TABLE_HALF + 0.04), 0.7, 0.8, tex="web_rag", ry=math.pi / 2)
    _bar(r, (-0.7, TABLE_TOP, side * TABLE_HALF), (-0.9, 0.02, side * 1.25), 0.014, SILK)
    _bar(r, (0.8, TABLE_TOP + 0.02, -side * 0.9), (0.1, TABLE_TOP + 0.16, side * 0.2), 0.012, SILK_DARK)


def _place(r, s, k):
    """A place laid at the table's edge toward `s`: a pewter plate and what is left on it, a knife and a
    goblet, one in four knocked over."""
    y, z = TABLE_TOP, s * 0.68
    r.part("cyl", 0, y + 0.015, z, 0.42, 0.03, 0.42, PEWTER_DARK)
    r.part("cyl", 0, y + 0.026, z, 0.3, 0.02, 0.3, PEWTER)
    if k % 3 == 0:
        r.part("sphere", 0.03, y + 0.06, z, 0.17, 0.1, 0.13, CRUST)  # a heel of bread
    elif k % 3 == 1:
        r.part("cyl", 0, y + 0.06, z, 0.05, 0.24, 0.05, LINEN, rz=math.pi / 2, ry=0.5)  # a picked bone
        r.part("sphere", 0.08, y + 0.07, z, 0.14, 0.1, 0.12, ROAST)
    else:
        r.part("sphere", 0, y + 0.05, z, 0.24, 0.09, 0.24, SILK_OLD)  # whatever it was, the silk has it
    r.part("cube", 0.28, y + 0.01, z, 0.025, 0.012, 0.26, PEWTER)
    with r.at(-0.3, y, s * 0.52, rz=math.pi / 2 if k % 4 == 2 else 0):
        r.part("cyl", 0, 0.015, 0, 0.12, 0.03, 0.12, GILT)
        r.part("cyl", 0, 0.08, 0, 0.035, 0.12, 0.035, GILT)
        r.part("frustum", 0, 0.19, 0, 0.14, 0.13, 0.14, GILT, rx=math.pi)
        if k % 4 != 2:
            r.part("cyl", 0, 0.252, 0, 0.11, 0.008, 0.11, WINE)


def _platter(r, long, wide):
    r.part("cyl", 0, TABLE_TOP + 0.03, 0, long, 0.04, wide, PEWTER_DARK)
    r.part("cyl", 0, TABLE_TOP + 0.05, 0, long * 0.88, 0.02, wide * 0.84, PEWTER)


def _fruit(r):
    """A footed bowl heaped with fruit gone to rot, and a jug of wine."""
    y = TABLE_TOP
    r.part("cyl", 0, y + 0.03, 0, 0.28, 0.06, 0.28, GILT_WORN)
    r.part("cyl", 0, y + 0.12, 0, 0.08, 0.16, 0.08, GILT_WORN)
    r.part("frustum", 0, y + 0.24, 0, 0.58, 0.16, 0.58, GILT, rx=math.pi)
    for k in range(9):
        a, d, up = k * 2.4, 0.17 if k < 6 else 0.07, 0.36 if k < 6 else 0.46
        r.part("sphere", math.cos(a) * d, y + up, math.sin(a) * d, 0.16, 0.15, 0.16, ROTTEN[k % 3])
    _jug(r, 0.66, 0.1)


def _jug(r, x, z):
    y = TABLE_TOP
    r.part("sphere", x, y + 0.14, z, 0.24, 0.28, 0.24, PEWTER_DARK)
    r.part("cyl", x, y + 0.3, z, 0.12, 0.14, 0.12, PEWTER_DARK)
    r.part("cyl", x, y + 0.375, z, 0.16, 0.02, 0.16, PEWTER)
    r.part("cube", x + 0.14, y + 0.24, z, 0.03, 0.2, 0.04, PEWTER)


def _boar(r):
    """The boar, whole on its platter, an apple in its jaws and silk over its back."""
    _platter(r, 1.64, 0.62)
    y = TABLE_TOP + 0.24
    r.part("sphere", -0.08, y, 0, 1.0, 0.42, 0.46, ROAST)
    r.part("sphere", -0.42, y + 0.01, 0, 0.46, 0.4, 0.44, _dim(ROAST, 0.9))  # the hams
    r.part("sphere", 0.46, y + 0.05, 0, 0.42, 0.34, 0.34, _dim(ROAST, 1.1))  # the head
    r.part("cyl", 0.68, y - 0.01, 0, 0.16, 0.2, 0.17, ROAST, rz=math.pi / 2)  # its snout
    r.part("sphere", 0.79, y - 0.03, 0, 0.14, 0.14, 0.14, ROTTEN[0])
    for s in (-1, 1):
        r.part("cone", 0.4, y + 0.24, s * 0.12, 0.1, 0.16, 0.05, _dim(ROAST, 0.8), rx=s * 0.4)  # ears
        r.part("cone", 0.68, y + 0.05, s * 0.1, 0.035, 0.14, 0.035, LINEN, rx=s * 0.3)  # tusks
        for x in (-0.46, 0.2):  # its trotters, tucked under
            r.part("cyl", x + 0.1, y - 0.12, s * 0.2, 0.09, 0.34, 0.09, _dim(ROAST, 0.8), rz=math.pi / 2)
    for k in range(4):  # the scored crackling
        r.part("cube", -0.34 + k * 0.17, y + 0.195, 0, 0.02, 0.03, 0.24, _dim(ROAST, 0.5))
    for x, tilt in ((-0.3, 0.25), (0.08, -0.2)):
        web_card(r, x, y + 0.04, 0, 0.56, 0.74, tex="web_rag", ry=tilt)
    _bar(r, (-0.5, y + 0.2, 0.1), (0.5, y + 0.24, -0.08), 0.014, SILK)


def _candelabrum(r):
    """A gilt three-branched candelabrum, its candles still alight (`banquet_flames`), and two loaves."""
    y = TABLE_TOP
    r.part("cyl", 0, y + 0.03, 0, 0.3, 0.06, 0.3, GILT)
    r.part("cyl", 0, y + 0.26, 0, 0.05, 0.46, 0.05, GILT)
    r.part("sphere", 0, y + 0.24, 0, 0.12, 0.12, 0.12, GILT)
    for x, high in BRANCHES:
        if x:
            _bar(r, (0, y + 0.3, 0), (x, y + high - 0.08, 0), 0.035, GILT)
        r.part("cyl", x, y + high - 0.07, 0, 0.14, 0.03, 0.14, GILT)
        r.part("cyl", x, y + high + 0.03, 0, 0.07, 0.2, 0.07, TALLOW)
        r.part("cube", x + 0.03, y + high - 0.04, 0.01, 0.025, 0.12, 0.025, TALLOW)  # wax run down it
    for x, turn in ((-0.66, 0.3), (0.66, -0.5)):
        r.part("sphere", x, y + 0.08, 0, 0.42, 0.18, 0.2, CRUST, ry=turn)
        for k in (-1, 0, 1):
            r.part("cube", x + k * 0.1, y + 0.165, 0, 0.02, 0.02, 0.12, _dim(CRUST, 0.6), ry=turn)
    web_card(r, 0, y + 0.36, 0.04, 0.4, 0.56, tex="web_corner", ry=math.pi / 2)


def _pie(r):
    """A raised pie with a wedge gone from it, a wheel of cheese turned green, and the jug."""
    y = TABLE_TOP
    r.part("cyl", -0.4, y + 0.02, 0, 0.6, 0.03, 0.56, PEWTER_DARK)
    r.part("cyl", -0.4, y + 0.13, 0, 0.5, 0.2, 0.46, CRUST)
    r.part("cyl", -0.4, y + 0.24, 0, 0.54, 0.04, 0.5, _dim(CRUST, 1.15))
    r.part("cube", -0.26, y + 0.17, 0.12, 0.2, 0.2, 0.14, (52, 30, 24), ry=0.6)  # where it was cut
    r.part("cyl", 0.2, y + 0.08, 0.05, 0.36, 0.14, 0.36, (150, 148, 84))
    r.part("cyl", 0.2, y + 0.155, 0.05, 0.22, 0.01, 0.22, (98, 116, 78))  # its mould
    _jug(r, 0.68, -0.08)


_DISHES = (_fruit, _candelabrum, _boar, _candelabrum, _pie)


def banquet_flames(r, i, n, t):
    """The flames of tile `i`'s candles, drawn live over the baked table."""
    if _DISHES[i % len(_DISHES)] is _candelabrum:
        for k, (x, high) in enumerate(BRANCHES):
            _flame(r, x, TABLE_TOP + high + 0.17, 0, 0.045, t + i * 1.3 + k * 0.7)


# --- the chandelier ---------------------------------------------------------------------------------------

CHANDELIER_RING = 3.9  # metres up that its ring of candles hangs
CHANDELIER_WIDE = 1.6  # the ring's radius
CHANDELIER_ARMS = 8
CROWN_RING = 4.95  # the little crown of candles over its body
CROWN_WIDE = 0.5
CHANDELIER_DEAD = (2, 5, 6, 9, 11)  # the candles burnt out: the ring's eight first, then the crown's four
CHANDELIER_IRON = (46, 46, 52)
CHANDELIER_BRASS = (94, 92, 76)  # gone dull and cold, or its candles would turn it the roots' orange


def _spoke(k, n, radius, y):
    a = (k + 0.5) * math.tau / n
    return math.cos(a) * radius, y, math.sin(a) * radius


def _chandelier_candles():
    """(x, y, z) of the foot of each candle: the ring's, then the crown's."""
    ring = [
        _spoke(k, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING + 0.1) for k in range(CHANDELIER_ARMS)
    ]
    return ring + [_spoke(k, 4, CROWN_WIDE, CROWN_RING + 0.08) for k in range(4)]


def _candle_high(k):
    return 0.07 if k in CHANDELIER_DEAD else 0.16 + k * 5 % 4 * 0.03


def _hung(r, ceil_h):
    """The chandelier's frame: hung a little out of true from its rosette in the ceiling."""
    lean = 0.035
    return r.at(-math.sin(lean) * ceil_h, (1 - math.cos(lean)) * ceil_h, 0, rz=-lean)


def chandelier(r, seed, ceil_h):
    """The Great Hall's chandelier, hung on a chain from a ceiling `ceil_h` metres up, high enough to walk
    under: eight arms of blackened brass that bend like a spider's legs from a swollen body, a candle at the
    foot of each, joined by an iron ring, and a little crown of four more over it. Nearly half are burnt
    out. Silk hangs in the arms, and something small is wrapped up in it. Its flames are drawn live
    (`chandelier_flames`)."""
    with _hung(r, ceil_h):
        r.part("cyl", 0, ceil_h - 0.06, 0, 0.8, 0.12, 0.8, CHANDELIER_BRASS)  # the rosette
        r.part("cyl", 0, ceil_h - 0.16, 0, 0.44, 0.12, 0.44, CHANDELIER_IRON)
        links = max(1, int((ceil_h - 5.75) / 0.2))
        step = (ceil_h - 0.2 - 5.55) / links
        for k in range(links):  # the chain, its links turned each across the last
            wide, deep = (0.13, 0.04) if k % 2 else (0.04, 0.13)
            r.part("cube", 0, 5.55 + (k + 0.5) * step, 0, wide, step * 1.15, deep, CHANDELIER_IRON)
        r.part("cyl", 0, 5.5, 0, 0.26, 0.12, 0.26, CHANDELIER_BRASS)  # the collar, and the shaft below it
        r.part("cyl", 0, 4.9, 0, 0.1, 1.2, 0.1, CHANDELIER_BRASS)
        r.part("sphere", 0, 5.2, 0, 0.24, 0.2, 0.24, GILT)
        r.part("sphere", 0, 4.22, 0, 0.62, 0.72, 0.62, CHANDELIER_BRASS)  # the body, banded, and its drop
        r.part("cyl", 0, 4.3, 0, 0.64, 0.06, 0.64, GILT)
        r.part("cyl", 0, 4.08, 0, 0.6, 0.05, 0.6, GILT)
        r.part("sphere", 0, 3.82, 0, 0.26, 0.22, 0.26, GILT)
        r.part("cone", 0, 3.6, 0, 0.16, 0.34, 0.16, CHANDELIER_BRASS, rx=math.pi)
        for k in range(CHANDELIER_ARMS):  # an arm: up to its knee, then down to its foot on the ring
            hip = _spoke(k, CHANDELIER_ARMS, 0.26, 4.26)
            knee = _spoke(k, CHANDELIER_ARMS, 0.95, 4.66)
            foot = _spoke(k, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING)
            _bar(r, hip, knee, 0.1, CHANDELIER_BRASS)
            _bar(r, knee, foot, 0.075, CHANDELIER_BRASS)
            r.part("sphere", *knee, 0.17, 0.17, 0.17, GILT)
            _bar(
                r,
                foot,
                _spoke(k + 1, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING),
                0.06,
                CHANDELIER_IRON,
            )
            r.part("cone", foot[0], foot[1] - 0.14, foot[2], 0.09, 0.2, 0.09, CHANDELIER_BRASS, rx=math.pi)
        for k in range(4):  # the crown, held off the shaft, and the stays up to the collar
            at = _spoke(k, 4, CROWN_WIDE, CROWN_RING)
            _bar(r, (0, CROWN_RING - 0.16, 0), at, 0.045, CHANDELIER_BRASS)
            _bar(r, at, _spoke(k + 1, 4, CROWN_WIDE, CROWN_RING), 0.045, CHANDELIER_IRON)
            _bar(
                r,
                (0, 5.5, 0),
                _spoke(k * 2, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING),
                0.022,
                CHANDELIER_IRON,
            )
        for k, (x, y, z) in enumerate(_chandelier_candles()):
            high = _candle_high(k)
            r.part(
                "cyl", x, y - 0.05, z, 0.24, 0.04, 0.24, CHANDELIER_BRASS
            )  # its pan, the candle, and wax run down it
            r.part("cyl", x, y + high / 2, z, 0.1, high, 0.1, TALLOW)
            r.part(
                "cube", x * 1.03, y - 0.1 - k % 3 * 0.03, z * 1.03, 0.03, 0.14 + k % 3 * 0.06, 0.03, TALLOW
            )
            if k in CHANDELIER_DEAD:
                r.part("cube", x, y + high + 0.02, z, 0.014, 0.05, 0.014, SLIT)  # a black wick
        _chandelier_silk(r, seed)


def _chandelier_silk(r, seed):
    """The silk on the chandelier: sheets between its arms, threads off its ring, and a small wrapped thing
    hung from it."""
    for k, tex in ((0, "web_corner"), (3, "web_rag"), (5, "web_rag")):
        a = (k + seed % 2) * math.tau / CHANDELIER_ARMS
        r_mid = 1.0
        web_card(r, math.cos(a) * r_mid, 3.95, math.sin(a) * r_mid, 0.9, 0.95, tex=tex, rgb=SILK_OLD, ry=-a)
    for k in (1, 4, 6):  # rags of it off the ring
        x, y, z = _spoke(k, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING)
        _bar(r, (x, y, z), (x * 0.96, y - 0.3 - k * 0.06, z * 0.96), 0.014, SILK_DARK)
    x, y, z = _spoke(2, CHANDELIER_ARMS, CHANDELIER_WIDE, CHANDELIER_RING)
    _bar(r, (x, y, z), (x, y - 0.35, z), 0.016, SILK)
    r.part("sphere", x, y - 0.5, z, 0.17, 0.36, 0.17, SILK_OLD)
    r.part("cyl", x, y - 0.46, z, 0.165, 0.03, 0.165, SILK_DARK, rz=0.3)


def chandelier_flames(r, ceil_h, t):
    """The flames of the candles still alight, drawn live over the baked chandelier."""
    with _hung(r, ceil_h):
        for k, (x, y, z) in enumerate(_chandelier_candles()):
            if k not in CHANDELIER_DEAD:
                _flame(r, x, y + _candle_high(k) + 0.07, z, 0.1, t + k * 0.9)


# --- the lane over the servants' passage --------------------------------------------------------------

LANE_THICK = 0.6  # metres from the lane's earth to the crown of the passage under it: one step of the lane


def lane_bridge(r):
    """One tile of the bridge that carries the postern's lane over the servants' passage (`bridge
    model=lane`), its deck at y = 0: the lane's own trodden earth on slabs of her stone, and under them a
    rib across the passage and a timber laid to prop it."""
    r.part("cube", 0, -0.03, 0, 2.0, 0.06, 2.0, WHITE, tex="dirt_path")
    r.part("cube", 0, -(LANE_THICK + 0.06) / 2, 0, 2.0, LANE_THICK - 0.06, 2.0, WHITE, tex=STONE_TEX)
    r.part("cube", 0, -LANE_THICK - 0.05, 0, 0.36, 0.1, 2.0, DRESSED, tex=STONE_TEX)
    for s in (-1, 1):  # corbels where the rib meets the walls
        r.part("cube", 0, -LANE_THICK - 0.18, s * 0.92, 0.3, 0.2, 0.16, DRESSED, tex=STONE_TEX)


# --- the Three Hearths --------------------------------------------------------------------------------

BRAZIER_IRON = (44, 42, 48)  # blackened by the years of fires in it
BRAZIER_GILT = (134, 120, 86)  # tarnished past the frames' gilt, or its own fire would turn it orange
BRAZIER_ASH = (90, 88, 86)
BRAZIER_BOWL = 0.95  # the middle of its bowl, as the plain brazier's (`models.brazier`)
BRAZIER_ROSES = 4  # the roundels round the bowl, one to each side


def noble_brazier(r, t, lit=True):
    """A hearth of the Three Hearths (`brazier model=noble`): the plain fire-bowl on its post (`models.brazier`)
    made for a queen. A round plinth stepped in gilt on three gilt lion's paws; the post of blackened iron
    ringed with gilt knops, four gilt scrolls curling up from it under the bowl; the bowl banded in gilt at
    lip and foot, a roundel on each face with her wine-lacquer rose in it, and a crown of little gilt
    flames round its rim. Cold, a bowl of grey ash and charred sticks; lit, it burns as the plain one does.
    It is drawn live, like every fire that can be kindled."""
    iron, gilt = BRAZIER_IRON, BRAZIER_GILT
    r.part("cyl", 0, 0.12, 0, 0.62, 0.1, 0.62, iron)  # the plinth, stepped
    r.part("cyl", 0, 0.185, 0, 0.66, 0.03, 0.66, gilt)
    r.part("cyl", 0, 0.24, 0, 0.42, 0.08, 0.42, iron)
    r.part("cyl", 0, 0.29, 0, 0.34, 0.03, 0.34, gilt)
    for k in range(3):  # its paws, each a pad and three toes
        a = k * math.tau / 3 + math.pi / 6
        x, z = math.cos(a) * 0.3, math.sin(a) * 0.3
        r.part("sphere", x, 0.08, z, 0.2, 0.15, 0.2, gilt)
        for c in (-0.4, 0.0, 0.4):
            r.part("sphere", x + math.cos(a + c) * 0.12, 0.035, z + math.sin(a + c) * 0.12, 0.07, 0.07, 0.07,
                   gilt)  # fmt: skip
    r.part("cyl", 0, 0.58, 0, 0.12, 0.58, 0.12, iron)  # the post
    for y, w in ((0.38, 0.18), (0.6, 0.22), (0.8, 0.16)):  # its knops
        r.part("sphere", 0, y, 0, w, 0.09, w, gilt)
    for k in range(4):  # the scrolls up to the bowl, each curled back at its foot and its head
        with r.at(0, 0, 0, ry=k * math.tau / 4 + math.pi / 4):
            _bar(r, (0.05, 0.64, 0), (0.17, 0.7, 0), 0.03, gilt)
            _bar(r, (0.17, 0.7, 0), (0.22, 0.82, 0), 0.03, gilt)
            r.part("sphere", 0.2, 0.66, 0, 0.06, 0.06, 0.04, gilt)
            r.part("sphere", 0.22, 0.83, 0, 0.05, 0.05, 0.05, gilt)
    y = BRAZIER_BOWL
    r.part("cyl", 0, y - 0.13, 0, 0.4, 0.06, 0.4, gilt)  # the collar under the bowl
    r.part("cyl", 0, y, 0, 0.6, 0.2, 0.6, iron)  # the bowl
    r.part("cyl", 0, y - 0.085, 0, 0.62, 0.03, 0.62, gilt)  # its bands, at foot and lip
    r.part("cyl", 0, y + 0.095, 0, 0.66, 0.04, 0.66, gilt)
    for k in range(BRAZIER_ROSES):  # her rose in a gilt roundel on each face
        with r.at(0, 0, 0, ry=k * math.tau / BRAZIER_ROSES):
            r.part("cyl", 0.3, y, 0, 0.13, 0.03, 0.13, gilt, rz=math.pi / 2)
            r.part("sphere", 0.318, y, 0, 0.04, 0.07, 0.07, LACQUER)
    for k in range(8):  # the crown of gilt flames round the rim
        a = (k + 0.5) * math.tau / 8
        r.part("cone", math.cos(a) * 0.31, y + 0.16, math.sin(a) * 0.31, 0.06, 0.12, 0.06, gilt)
    if not lit:  # a cold bowl of grey ash and charred sticks
        r.part("cyl", 0, y + 0.11, 0, 0.5, 0.06, 0.5, BRAZIER_ASH)
        for k in range(3):
            r.part("cube", 0, y + 0.15, 0, 0.42, 0.05, 0.05, (40, 32, 26), ry=k * 1.05)
        return
    flicker = 1 + math.sin(t * 13) * 0.12
    r.part("cone", 0, y + 0.25, 0, 0.4 * flicker, 0.45 * flicker, 0.4 * flicker, (255, 150, 50), glow=True)
    r.part("cone", 0, y + 0.25, 0, 0.22, 0.6 * flicker, 0.22, (255, 230, 140), glow=True)
