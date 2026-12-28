"""The servants' wing of Luciana's Castle, left as it was the day she sent the court home: the cots, drawers
and trunks of the dormitory, the wash stand, the uniforms on their pegs and the board of bells. Its plain
table and chair are the castle's own, and stand in its kitchen and sewing hall too.

Models face +X. A wall prop is drawn with its wall at local -X (the tile's edge at x = -1). All are static,
baked once, but the flame on a table with a candle (`loom_table_flame`)."""

import itertools
import math

from ashen_vault.render.loom_chambers import IVORY, LINEN
from ashen_vault.render.loom_dressing import DOOR_GILT, DOOR_GILT_WORN, WALNUT
from ashen_vault.render.loom_models import IRON, OAK, OAK_DARK, SILK, SILK_OLD, TALLOW, web_card
from ashen_vault.render.parts import _bar, _dim, _flame

PEWTER = (128, 130, 134)
CROCK = (150, 132, 104)
BLANKETS = ((92, 70, 72), (78, 88, 74), (98, 88, 68))  # coarse wool: wine, moss and dun, all gone dull
TICKING = (168, 158, 132)  # a straw mattress's cover
LIVERY = (86, 46, 52)  # the household's wine wool
APRON = (178, 170, 148)

# --- the castle's plain table and chair ---------------------------------------------------------------

TABLE_TOP = 0.82  # metres from the floor to the boards
TABLE_STYLES = ("laid", "candle", "mending")
TABLE_CANDLE = (-0.08, -0.36)  # where the candle stands on a table that has one


def table_style(seed):
    return TABLE_STYLES[seed % len(TABLE_STYLES)]


def _spider_pedestal(r, z):
    """A bobbin of turned walnut with four jointed legs out of it, knee up and foot out, as a spider's."""
    r.part("cyl", 0, 0.56, z, 0.13, 0.42, 0.13, WALNUT, tex="wood_plank")
    for y in (0.38, 0.73):  # the bobbin's two flanges, its thread wound between
        r.part("cyl", 0, y, z, 0.25, 0.045, 0.25, OAK_DARK)
    r.part("cyl", 0, 0.555, z, 0.18, 0.2, 0.18, SILK_OLD)
    r.part("sphere", 0, 0.32, z, 0.17, 0.14, 0.17, WALNUT)
    for sx in (-1, 1):
        for sz in (-1, 1):
            knee = (sx * 0.24, 0.43, z + sz * 0.12)
            _bar(r, (sx * 0.04, 0.34, z + sz * 0.02), knee, 0.055, WALNUT)
            _bar(r, knee, (sx * 0.42, 0.02, z + sz * 0.22), 0.045, WALNUT)
            r.part("sphere", *knee, 0.08, 0.08, 0.08, DOOR_GILT_WORN)


def loom_table(r, seed, style=None):
    """The castle's plain table, its length along Z: walnut boards with clipped corners and a thread of worn
    gilt round the edge, on two bobbin pedestals of four spider's legs each. Laid for a meal nobody ate
    (`laid`), lit by one candle (`candle`), or left with somebody's mending (`mending`)."""
    style, top = style or table_style(seed), TABLE_TOP
    r.part("cube", 0, top - 0.03, 0, 0.98, 0.06, 1.42, WALNUT, tex="wood_plank")
    for s in (-1, 1):  # the ends, narrower, so the corners read as clipped
        r.part("cube", 0, top - 0.03, s * 0.78, 0.74, 0.06, 0.16, WALNUT, tex="wood_plank")
        r.part("cube", s * 0.485, top - 0.045, 0, 0.025, 0.025, 1.42, DOOR_GILT_WORN)
        r.part("cube", 0, top - 0.045, s * 0.855, 0.74, 0.025, 0.025, DOOR_GILT_WORN)
        _spider_pedestal(r, s * 0.46)
    r.part("cube", 0, top - 0.085, 0, 0.5, 0.06, 1.3, OAK_DARK)
    _bar(r, (0, 0.33, -0.46), (0, 0.33, 0.46), 0.06, WALNUT)  # the stretcher
    r.part("cube", 0, top + 0.005, 0, 0.34, 0.01, 1.74, _dim(LINEN, 0.82))  # a linen runner, over both ends
    for s in (-1, 1):
        r.part("cube", 0, top - 0.1, s * 0.875, 0.34, 0.2, 0.012, _dim(LINEN, 0.74))
        for k in range(5):  # its fringe
            r.part("cube", (k - 2) * 0.07, top - 0.23, s * 0.875, 0.02, 0.06, 0.01, SILK_OLD)
    if style == "laid":
        for s in (-1, 1):
            x, z = s * 0.3, s * 0.34
            r.part("cyl", x, top + 0.012, z, 0.28, 0.02, 0.28, PEWTER)
            r.part("cyl", x, top + 0.025, z, 0.19, 0.012, 0.19, _dim(PEWTER, 0.75))
            r.part("cube", x, top + 0.012, z + 0.2, 0.18, 0.012, 0.025, IRON)  # a knife beside it
            r.part("cyl", x - s * 0.04, top + 0.075, z - 0.24, 0.1, 0.14, 0.1, CROCK)  # a cup
        r.part("sphere", 0.3, top + 0.06, 0.34, 0.15, 0.08, 0.13, (92, 86, 66))  # bread gone to mould
        r.part("cyl", 0, top + 0.12, 0, 0.18, 0.22, 0.18, CROCK)  # the jug
        r.part("cyl", 0, top + 0.25, 0, 0.11, 0.06, 0.11, _dim(CROCK, 0.8))
    elif style == "candle":
        x, z = TABLE_CANDLE
        r.part("cyl", x, top + 0.02, z, 0.2, 0.025, 0.2, PEWTER)
        r.part("cyl", x, top + 0.1, z, 0.065, 0.15, 0.065, TALLOW)
        r.part("cube", 0.22, top + 0.02, 0.16, 0.24, 0.03, 0.32, (96, 58, 52), ry=0.25)  # the household book
        r.part("cube", 0.22, top + 0.04, 0.16, 0.22, 0.012, 0.3, IVORY, ry=0.25)
        r.part("cyl", -0.28, top + 0.075, 0.42, 0.1, 0.14, 0.1, CROCK)
    else:
        r.part("frustum", -0.18, top + 0.08, -0.3, 0.34, 0.16, 0.34, OAK)  # the work basket
        for k, rgb in enumerate(BLANKETS):
            r.part("sphere", -0.18 + (k - 1) * 0.08, top + 0.18, -0.3 + k % 2 * 0.08, 0.11, 0.1, 0.11, rgb)
        r.part("cube", 0.16, top + 0.03, 0.3, 0.46, 0.05, 0.4, APRON, ry=0.2)  # an apron, half hemmed
        r.part("cube", 0.47, top - 0.12, 0.34, 0.02, 0.26, 0.3, APRON)
        r.part("cyl", 0.28, top + 0.06, -0.16, 0.06, 0.09, 0.06, SILK)


def loom_table_flame(r, seed, t, style=None):
    """The candle on a `candle` table, drawn live over it."""
    if (style or table_style(seed)) == "candle":
        x, z = TABLE_CANDLE
        _flame(r, x, TABLE_TOP + 0.21, z, 0.06, t)


SEAT = 0.46


def loom_chair(r, seed, fallen=False):
    """The castle's plain chair, drawn up to what stands before it (+X): a rush seat on four splayed legs and
    a hooped back filled with a web of thin rails; or `fallen`, on its back where it was pushed away."""
    if fallen:
        with r.at(0.16, 0.29, 0, ry=0.4 + seed % 3 * 0.3, rz=math.pi / 2), r.at(0, -SEAT, 0):
            _chair(r, seed)
        return
    with r.at(0.42, 0, (seed % 3 - 1) * 0.06, ry=(seed % 5 - 2) * 0.07):
        _chair(r, seed)


def _chair(r, seed):
    r.part("cube", 0, SEAT - 0.02, 0, 0.44, 0.05, 0.46, WALNUT, tex="wood_plank")
    r.part("cube", 0.01, SEAT + 0.01, 0, 0.36, 0.03, 0.38, (136, 116, 74), tex="leaf_litter")  # the rush
    for sx in (-1, 1):
        for sz in (-1, 1):
            _bar(r, (sx * 0.17, SEAT - 0.03, sz * 0.17), (sx * 0.23, 0.02, sz * 0.23), 0.045, WALNUT)
    for sz in (-1, 1):
        _bar(r, (-0.2, 0.2, sz * 0.2), (0.2, 0.2, sz * 0.2), 0.025, OAK_DARK)
    hub, n = (-0.22, SEAT + 0.16), 6
    rim = []
    for k in range(n + 1):  # the hoop, from one side of the seat over to the other
        a = k * math.pi / n
        rim.append((-0.2 - math.sin(a) * 0.1, SEAT + 0.03 + math.sin(a) * 0.56, math.cos(a) * 0.22))
    for a, b in itertools.pairwise(rim):
        _bar(r, a, b, 0.045, WALNUT)
    for k, at in enumerate(rim[1:-1]):  # the web's spokes, one of them gone
        if k != seed % 7:
            _bar(r, (hub[0], hub[1], 0), at, 0.018, SILK_OLD)
    for grow in (0.45, 0.75):  # and two turns of its thread
        ring = [
            (hub[0] + (x - hub[0]) * grow, hub[1] + (y - hub[1]) * grow, z * grow) for x, y, z in rim[1:-1]
        ]
        for a, b in itertools.pairwise(ring):
            _bar(r, a, b, 0.014, SILK_OLD)
    r.part("sphere", hub[0], hub[1], 0, 0.06, 0.06, 0.06, DOOR_GILT_WORN)


# --- the dormitory ------------------------------------------------------------------------------------


def servant_bed(r, seed):
    """A servant's cot, its head to the wall at local -X: a low oak frame, straw ticking and one wool blanket.
    Four looks by seed: made up tight, thrown back, stripped to the straw, or under a sheet of silk."""
    look, wool = seed % 4, BLANKETS[seed % 3]
    for sx, high in ((-0.93, 0.94), (0.9, 0.56)):
        for sz in (-1, 1):
            r.part("cube", sx, high / 2, sz * 0.42, 0.08, high, 0.08, OAK_DARK)
            r.part("sphere", sx, high + 0.02, sz * 0.42, 0.1, 0.08, 0.1, OAK)
        r.part("cube", sx, high - 0.12, 0, 0.04, 0.1, 0.8, OAK, tex="wood_plank")
        r.part("cube", sx, high - 0.3, 0, 0.03, 0.08, 0.8, OAK, tex="wood_plank")
    for sz in (-1, 1):
        r.part("cube", 0, 0.3, sz * 0.42, 1.8, 0.12, 0.05, OAK, tex="wood_plank")
    r.part("cube", 0, 0.4, 0, 1.76, 0.16, 0.8, TICKING)
    for k in range(5):  # the ticking's stripes
        r.part("cube", 0, 0.482, (k - 2) * 0.16, 1.74, 0.006, 0.025, _dim(BLANKETS[0], 1.1))
    if look != 2:
        r.part("cube", -0.68, 0.53, 0, 0.3, 0.1, 0.56, _dim(LINEN, 0.85), rz=0.1)
    if look in (0, 3):
        r.part("cube", 0.2, 0.5, 0, 1.36, 0.05, 0.86, wool)
        for sz in (-1, 1):
            r.part("cube", 0.2, 0.39, sz * 0.445, 1.36, 0.22, 0.02, _dim(wool, 0.85))
        r.part("cube", -0.42, 0.53, 0, 0.16, 0.02, 0.86, _dim(LINEN, 0.8))  # the sheet, turned down
    elif look == 1:
        r.part("cube", 0.42, 0.52, 0.08, 0.84, 0.07, 0.8, wool, ry=0.14)
        r.part("cube", 0.02, 0.57, 0.1, 0.24, 0.12, 0.72, _dim(wool, 0.85), ry=0.3)
        r.part("cube", 0.36, 0.28, 0.46, 0.5, 0.44, 0.03, _dim(wool, 0.9), rx=-0.08)
    else:  # stripped: the blanket folded at its foot, straw out of a split seam
        for k in range(3):
            r.part("cube", 0.66, 0.51 + k * 0.05, 0, 0.36 - k * 0.02, 0.045, 0.6, _dim(wool, 1 - k * 0.07))
        for k in range(7):
            a = k * 2.4 + seed
            r.part("cube", -0.2 + math.cos(a) * 0.14, 0.5, math.sin(a) * 0.14, 0.22, 0.015, 0.02,
                   (150, 128, 76), ry=a)  # fmt: skip
    if look == 3:
        web_card(r, 0.15, 0.62, 0.0, 1.0, 0.8, tex="web_rag", rgb=SILK)
        web_card(r, -0.86, 0.9, 0.1, 0.8, 0.7, tex="web_rag", rgb=SILK_OLD)


def servant_drawers(r, seed):
    """A narrow chest of drawers shared by two cots, its back to the wall at local -X: four plain oak drawers
    with a knob each, emptied in a hurry, and on top whatever was left."""
    x, wide, high = -0.7, 0.92, 1.02
    r.part("cube", x, high / 2 + 0.06, 0, 0.5, high - 0.08, wide, OAK, tex="wood_plank")
    r.part("cube", x + 0.01, high + 0.05, 0, 0.58, 0.05, wide + 0.1, OAK_DARK, tex="wood_plank")
    for sx in (-0.2, 0.2):
        for sz in (-1, 1):
            r.part("cyl", x + sx, 0.05, sz * (wide / 2 - 0.07), 0.08, 0.1, 0.08, OAK_DARK)
    for k in range(4):
        y = 0.24 + k * 0.225
        out = (0.0, 0.2, 0.0, 0.1)[(k + seed) % 4]
        if out:
            r.part("cube", x + 0.25 + out / 2, y - 0.07, 0, out, 0.03, wide - 0.16, OAK_DARK)  # its box
            for sz in (-1, 1):
                r.part("cube", x + 0.25 + out / 2, y, sz * (wide / 2 - 0.09), out, 0.16, 0.025, OAK_DARK)
            r.part("cube", x + 0.24 + out / 2, y + 0.04, 0.1, out, 0.07, 0.4, _dim(LINEN, 0.8))
        r.part("cube", x + 0.26 + out, y, 0, 0.03, 0.2, wide - 0.1, _dim(OAK, 1.15), tex="door_wood")
        for sz in (-0.2, 0.2):
            r.part("sphere", x + 0.29 + out, y, sz, 0.05, 0.05, 0.05, IRON)
    top = high + 0.075
    if seed % 3 == 0:  # a basin and its jug
        r.part("cyl", x, top + 0.04, -0.14, 0.34, 0.08, 0.34, CROCK)
        r.part("cyl", x, top + 0.082, -0.14, 0.27, 0.006, 0.27, (58, 64, 62))
        r.part("cyl", x - 0.04, top + 0.13, 0.26, 0.16, 0.26, 0.16, _dim(CROCK, 0.85))
    elif seed % 3 == 1:  # a comb, a cap, a candle burnt out
        r.part("cyl", x, top + 0.02, 0.26, 0.17, 0.02, 0.17, PEWTER)
        r.part("cyl", x, top + 0.05, 0.26, 0.06, 0.06, 0.06, TALLOW)
        r.part("sphere", x + 0.02, top + 0.05, -0.16, 0.26, 0.13, 0.24, APRON)
    else:  # letters tied in a ribbon, never sent
        for k in range(3):
            r.part("cube", x + 0.04, top + 0.012 + k * 0.02, -0.1, 0.2, 0.016, 0.28, IVORY, ry=0.2 + k * 0.1)
        r.part("cube", x + 0.04, top + 0.066, -0.1, 0.21, 0.008, 0.03, LIVERY, ry=0.3)


def servant_trunk(r, seed):
    """A servant's box at the foot of the wall (local -X), everything they owned: iron straps, a rope handle
    at each end and the lid left up on a few folded things."""
    x = -0.55
    r.part("cube", x, 0.24, 0, 0.56, 0.44, 0.98, OAK, tex="wood_plank")
    r.part("cube", x, 0.462, 0, 0.5, 0.01, 0.92, (34, 28, 24))
    with r.at(x - 0.28, 0.47, 0, rz=0.18):  # the lid, leaning on the wall
        r.part("cube", -0.02, 0.28, 0, 0.06, 0.56, 1.0, OAK, tex="wood_plank")
        for sz in (-0.3, 0.3):
            r.part("cube", 0.012, 0.28, sz, 0.012, 0.56, 0.06, IRON)
    for sz in (-0.3, 0.3):
        r.part("cube", x + 0.285, 0.24, sz, 0.014, 0.44, 0.06, IRON)
    r.part("cube", x + 0.295, 0.38, 0, 0.02, 0.12, 0.12, IRON)
    for s in (-1, 1):
        _bar(r, (x - 0.1, 0.34, s * 0.5), (x, 0.26, s * 0.54), 0.025, SILK_OLD)
        _bar(r, (x, 0.26, s * 0.54), (x + 0.1, 0.34, s * 0.5), 0.025, SILK_OLD)
    for k, rgb in enumerate((LIVERY, APRON, BLANKETS[seed % 3])):
        r.part("cube", x, 0.48 + k % 2 * 0.02, (k - 1) * 0.29, 0.42, 0.07, 0.27, rgb, ry=(k - 1) * 0.08)
    r.part("cube", x + 0.36, 0.02, 0.3, 0.22, 0.03, 0.34, APRON, ry=0.5)  # something dropped in the hurry


def wash_stand(r, seed):
    """Where they washed, against the wall at local -X: an oak stand with a basin let into it, a pail under,
    a towel on its rail and a scrap of mirror, crazed."""
    x = -0.64
    for sx in (-0.24, 0.24):
        for sz in (-0.46, 0.46):
            r.part("cube", x + sx, 0.4, sz, 0.06, 0.8, 0.06, OAK_DARK)
    r.part("cube", x, 0.8, 0, 0.58, 0.05, 1.06, OAK, tex="wood_plank")
    r.part("cube", x - 0.27, 0.9, 0, 0.03, 0.18, 1.06, OAK, tex="wood_plank")
    r.part("cube", x, 0.2, 0, 0.5, 0.04, 0.94, OAK, tex="wood_plank")
    r.part("cyl", x + 0.02, 0.86, -0.14, 0.42, 0.09, 0.42, CROCK)
    r.part("cyl", x + 0.02, 0.907, -0.14, 0.34, 0.006, 0.34, (50, 58, 52))  # water gone green
    r.part("cyl", x - 0.02, 0.97, 0.32, 0.18, 0.28, 0.18, CROCK)
    r.part("cyl", x - 0.02, 1.13, 0.32, 0.12, 0.06, 0.12, _dim(CROCK, 0.8))
    r.part("cyl", x, 0.37, 0.12, 0.34, 0.3, 0.34, OAK_DARK, tex="wood_plank")  # the pail
    for y in (0.28, 0.46):
        r.part("cyl", x, y, 0.12, 0.36, 0.03, 0.36, IRON)
    _bar(r, (x + 0.32, 0.72, -0.46), (x + 0.32, 0.72, 0.46), 0.03, OAK)
    r.part("cube", x + 0.34, 0.54, 0.16 - seed % 2 * 0.3, 0.02, 0.4, 0.34, _dim(LINEN, 0.8))
    r.part("cube", -0.96, 1.62, 0, 0.04, 0.5, 0.4, OAK_DARK)  # the mirror
    r.part("cube", -0.94, 1.62, 0, 0.03, 0.42, 0.32, (92, 104, 104))
    _bar(r, (-0.92, 1.45, -0.12), (-0.92, 1.8, 0.1), 0.008, OAK_DARK)
    _bar(r, (-0.92, 1.64, 0.0), (-0.92, 1.56, 0.15), 0.008, OAK_DARK)


# --- on the walls -------------------------------------------------------------------------------------


def peg_rail(r, seed):
    """A rail of pegs on the wall at local -X with the household's livery still on them: wine coats, aprons,
    a cap; one or two pegs bare."""
    r.part("cube", -0.96, 1.72, 0, 0.05, 0.12, 1.7, OAK, tex="wood_plank")
    for k in range(5):
        z = (k - 2) * 0.36
        _bar(r, (-0.95, 1.71, z), (-0.82, 1.76, z), 0.03, OAK_DARK)
        what = (seed * 3 + k * 2) % 5
        if what in (0, 3):  # a coat, its sleeves hanging
            r.part("frustum", -0.86, 1.3, z, 0.17, 0.82, 0.3, LIVERY)
            for s in (-1, 1):
                _bar(r, (-0.86, 1.64, z + s * 0.08), (-0.85, 1.12, z + s * 0.17), 0.07, _dim(LIVERY, 0.82))
            for n in range(3):
                r.part("sphere", -0.775 + n * 0.004, 1.46 - n * 0.13, z, 0.025, 0.025, 0.025, DOOR_GILT)
        elif what == 1:  # an apron
            r.part("cube", -0.88, 1.36, z, 0.03, 0.66, 0.26, APRON, rx=0.05)
            r.part("cube", -0.86, 1.4, z, 0.02, 0.03, 0.28, _dim(APRON, 0.75))
        elif what == 2:  # a cap
            r.part("sphere", -0.84, 1.7, z, 0.18, 0.16, 0.2, APRON)
    web_card(r, -0.9, 1.9, 0.6 if seed % 2 else -0.6, 0.6, 0.5, tex="web_rag", rgb=SILK_OLD)


BELLS = 7


def bell_board(r, seed):
    """The board of bells on the wall at local -X, a wire from each to a room upstairs: seven on coiled
    springs, a painted label under every one. Silk runs to the last, the queen's, and holds it taut."""
    r.part("cube", -0.965, 2.0, 0, 0.05, 0.62, 1.84, WALNUT, tex="wood_plank")
    for s in (-1, 1):
        r.part("cube", -0.95, 2.0 + s * 0.31, 0, 0.07, 0.04, 1.88, DOOR_GILT_WORN)
    for k in range(BELLS):
        z = (k - (BELLS - 1) / 2) * 0.25
        queens = k == BELLS - 1
        lean = 0.05 if queens else 0.0
        r.part("cube", -0.935, 2.16, z, 0.012, 0.16, 0.03, IRON)  # the spring
        _bar(r, (-0.93, 2.23, z), (-0.85, 2.17, z + lean), 0.018, IRON)
        with r.at(-0.85, 2.06, z + lean):
            r.part("cone", 0, 0.02, 0, 0.13, 0.15, 0.13, DOOR_GILT if queens else DOOR_GILT_WORN)
            r.part("cyl", 0, -0.055, 0, 0.145, 0.025, 0.145, DOOR_GILT if queens else DOOR_GILT_WORN)
            r.part("sphere", 0, -0.08, 0, 0.035, 0.05, 0.035, IRON)
        r.part("cube", -0.935, 1.8, z, 0.012, 0.08, 0.19, IVORY)
        r.part("cube", -0.927, 1.8, z, 0.006, 0.014, 0.13, OAK_DARK)
        _bar(r, (-0.95, 2.3, z), (-0.95, 2.62, z * 0.5), 0.012, IRON)  # its wire, away up the wall
    _bar(r, (-0.85, 2.0, 0.8), (-0.93, 1.1, 0.94), 0.016, SILK)
    web_card(r, -0.88, 1.6, 0.66, 0.6, 0.6, tex="web_rag", rgb=SILK)


# --- the corridor -------------------------------------------------------------------------------------

RAG = ((112, 70, 64), (98, 102, 78), (132, 116, 82), (86, 46, 52), (150, 138, 112), (82, 88, 104))
RAG_BAND = 0.32  # metres of the runner to each band of cloth
BOOT = (62, 46, 36)
BOOT_PALE = (96, 74, 54)
CLOG = (126, 100, 70)
CANE = (150, 124, 82)
SAMPLER_LINEN = (196, 186, 160)
STITCH = ((132, 46, 52), (62, 96, 64), (64, 74, 128), (160, 130, 64))
LAVENDER = (118, 98, 138)
SLATE = (50, 54, 56)
CHALK = (196, 196, 186)


def rag_runner(r, seed, length=4):
    """A runner of braided rags down the servants' corridor, from the prop's tile toward local -X for `length`
    tiles: a band of whatever cloth the household wore out to every `RAG_BAND`, wine, moss, dun and faded
    blue, a dark border down both sides, a fringe at each end, and a band here and there worn to the
    weave. It lies flat, in the way of no step."""
    x0, x1 = 0.75, 1.25 - length * 2.0
    n = max(1, round((x0 - x1) / RAG_BAND))
    band = (x0 - x1) / n
    for k in range(n):
        worn = 0.8 if (k + seed) % 7 == 3 else 1.0
        rgb = _dim(RAG[(k * 5 + k // 3 + seed) % len(RAG)], worn)
        r.part("cube", x0 - (k + 0.5) * band, 0.012, 0, band, 0.02, 0.9, rgb, tex="plaster")
    for s in (-1, 1):
        r.part("cube", (x0 + x1) / 2, 0.016, s * 0.44, x0 - x1, 0.022, 0.05, (60, 44, 38))
    for x, s in ((x0, 1), (x1, -1)):
        for k in range(7):  # its fringes
            r.part("cube", x + s * 0.06, 0.006, (k - 3) * 0.12, 0.12, 0.008, 0.03, APRON)


def _rag_doll(r, x, y, z):
    """A child's doll of rags, sat with its back to the wall and its legs out before it."""
    r.part("cube", x, y + 0.13, z, 0.1, 0.18, 0.14, LIVERY)  # its dress, cut from an old coat
    r.part("sphere", x + 0.01, y + 0.29, z, 0.12, 0.12, 0.12, LINEN)
    r.part("sphere", x - 0.01, y + 0.33, z, 0.12, 0.08, 0.14, (122, 84, 50))  # wool hair
    for s in (-1, 1):
        r.part("cube", x + 0.065, y + 0.3, z + s * 0.025, 0.01, 0.015, 0.015, OAK_DARK)  # button eyes
        _bar(r, (x, y + 0.2, z + s * 0.07), (x + 0.06, y + 0.06, z + s * 0.12), 0.035, LINEN)
        _bar(r, (x + 0.02, y + 0.04, z + s * 0.035), (x + 0.2, y + 0.03, z + s * 0.05), 0.04, LINEN)


def boot_bench(r, seed):
    """The settle at the corridor's end where they sat to pull their boots on, its back to the wall at local
    -X: an oak bench with a back board, the household's boots lined up under it (one pair a child's) and a
    pair of clogs kicked off beside it, a shawl folded on the seat, a basket of wool, and a rag doll
    somebody's daughter left sitting there."""
    x, seat = -0.7, 0.46
    r.part("cube", x, seat, 0, 0.42, 0.06, 1.7, OAK, tex="wood_plank")
    for sz in (-0.76, 0.76):  # its ends
        r.part("cube", x, seat / 2, sz, 0.38, seat, 0.06, OAK_DARK, tex="wood_plank")
    r.part("cube", -0.95, seat + 0.36, 0, 0.05, 0.62, 1.7, OAK, tex="wood_plank")  # the back board
    r.part("cube", -0.93, seat + 0.68, 0, 0.09, 0.05, 1.76, OAK_DARK)
    for z, size, rgb in (
        (-0.52, 1.0, BOOT),
        (-0.12, 1.0, BOOT_PALE),
        (0.26, 0.6, BOOT),
        (0.56, 0.9, BOOT_PALE),
    ):
        if seed % 4 == 0 and z > 0.5:
            continue  # a pair gone: whoever wore it walked out in it
        for s in (-1, 1):
            bz = z + s * 0.07 * size
            r.part("cube", x - 0.02, 0.13 * size, bz, 0.1 * size, 0.26 * size, 0.09 * size, rgb)  # the leg
            r.part("cube", x + 0.06 * size, 0.04 * size, bz, 0.26 * size, 0.08 * size, 0.09 * size, rgb)
            r.part("cube", x - 0.02, 0.255 * size, bz, 0.11 * size, 0.02, 0.1 * size, _dim(rgb, 0.7))
    r.part("cube", 0.0, 0.04, 0.46, 0.24, 0.08, 0.1, CLOG, ry=0.3)  # the clogs, one kicked over
    r.part("cube", 0.08, 0.05, 0.68, 0.24, 0.1, 0.08, CLOG, ry=-0.6, rx=1.3)
    shawl = BLANKETS[seed % len(BLANKETS)]
    r.part("cube", x, seat + 0.05, -0.46, 0.34, 0.05, 0.42, shawl)
    r.part("cube", x + 0.18, seat - 0.06, -0.46, 0.02, 0.18, 0.42, _dim(shawl, 0.85))  # its end hanging
    r.part("frustum", x, seat + 0.1, 0.06, 0.3, 0.16, 0.3, CANE)  # the basket, its wool and needles
    for k, rgb in enumerate(BLANKETS):
        r.part("sphere", x + (k - 1) * 0.06, seat + 0.2, 0.06 + k % 2 * 0.06, 0.11, 0.1, 0.11, rgb)
    _bar(r, (x - 0.06, seat + 0.18, 0.0), (x + 0.08, seat + 0.36, 0.14), 0.012, WALNUT)
    _rag_doll(r, x - 0.08, seat + 0.03, 0.5)


def sampler(r, seed):
    """A sampler framed on the wall at local -X, a girl's first needlework: a border of stitched vine, the
    letters in rows of coloured cross-stitch, a house with a red door and a rose either side of it; a posy
    of lavender, long dry, hung on a nail beside it."""
    cy, w, h = 1.6, 0.56, 0.7
    r.part("cube", -0.97, cy, 0, 0.04, h + 0.08, w + 0.08, OAK_DARK, tex="wood_plank")
    r.part("cube", -0.95, cy, 0, 0.02, h, w, SAMPLER_LINEN, tex="plaster")
    face = -0.938
    for k in range(9):  # the vine round it
        for y in (cy - h / 2 + 0.04, cy + h / 2 - 0.04):
            r.part("cube", face, y, (k - 4) * 0.058, 0.006, 0.02, 0.03, STITCH[1])
    for k in range(11):
        for z in (-w / 2 + 0.04, w / 2 - 0.04):
            r.part("cube", face, cy - h / 2 + 0.06 + k * 0.058, z, 0.006, 0.03, 0.02, STITCH[1])
    for row in range(3):  # the letters
        for k in range(8):
            if (k * 3 + row + seed) % 7 == 0:
                continue  # a gap between words
            rgb = STITCH[(row + (k > 3)) % len(STITCH)]
            r.part("cube", face, cy + 0.24 - row * 0.075, (k - 3.5) * 0.054, 0.006, 0.045, 0.03, rgb)
    hy = cy - 0.12
    r.part("cube", face, hy, 0, 0.006, 0.14, 0.16, STITCH[3])  # the house
    r.part("cube", face - 0.001, hy + 0.1, 0, 0.006, 0.06, 0.2, STITCH[0])  # its roof
    r.part("cube", face - 0.002, hy - 0.03, 0, 0.006, 0.08, 0.04, STITCH[0])  # its door
    for s in (-1, 1):
        r.part("cube", face, hy - 0.03, s * 0.17, 0.006, 0.05, 0.05, STITCH[0])  # the roses, and their stems
        r.part("cube", face, hy - 0.1, s * 0.17, 0.006, 0.09, 0.012, STITCH[1])
    r.part("cube", face, cy - h / 2 + 0.11, 0, 0.006, 0.025, 0.3, STITCH[2])  # her name under it
    z = w / 2 + 0.22 if seed % 2 else -w / 2 - 0.22
    r.part("cube", -0.95, cy + 0.2, z, 0.06, 0.02, 0.02, IRON)  # the nail, and the posy on it
    _bar(r, (-0.93, cy + 0.19, z), (-0.92, cy - 0.12, z), 0.05, (98, 104, 70))
    r.part("cube", -0.92, cy + 0.1, z, 0.06, 0.04, 0.07, LIVERY)  # its ribbon
    for k in range(7):
        r.part("sphere", -0.91, cy - 0.1 - k % 3 * 0.05, z + (k - 3) * 0.025, 0.04, 0.08, 0.04, LAVENDER)


def rota_board(r, seed):
    """The housekeeper's slate of the week's work, framed on the wall at local -X: chalked columns for the
    days, the tasks down its side with a name and a tick against each, the last of them rubbed half out; a
    stick of chalk on a string, and beside it her hook, where the ring of keys still hangs."""
    cy, w, h = 1.55, 0.9, 0.62
    r.part("cube", -0.97, cy, 0, 0.04, h + 0.08, w + 0.08, OAK, tex="wood_plank")
    r.part("cube", -0.95, cy, 0, 0.02, h, w, SLATE)
    face = -0.938
    r.part("cube", face, cy + h / 2 - 0.08, 0, 0.004, 0.012, w - 0.08, CHALK)  # the head of its columns
    for k in range(6):  # the days
        r.part("cube", face, cy, -w / 2 + 0.26 + k * 0.11, 0.004, h - 0.1, 0.008, _dim(CHALK, 0.7))
    for row in range(6):  # the tasks, and against each a name or a tick
        y = cy + 0.17 - row * 0.075
        r.part("cube", face, y, -w / 2 + 0.12, 0.004, 0.02, 0.1 + (row * 3 + seed) % 4 * 0.02, CHALK)
        for k in range(6 if row < 5 else 2):
            zz = -w / 2 + 0.315 + k * 0.11
            if (row + k + seed) % 3:
                _bar(r, (face, y - 0.01, zz - 0.02), (face, y - 0.025, zz), 0.008, CHALK)
                _bar(r, (face, y - 0.025, zz), (face, y + 0.02, zz + 0.03), 0.008, CHALK)
            else:
                r.part("cube", face, y, zz, 0.004, 0.016, 0.07, _dim(CHALK, 0.85))
    r.part("cube", face, cy - 0.2, 0.08, 0.004, 0.04, 0.4, _dim(SLATE, 1.5))  # where it was rubbed out
    _bar(r, (-0.94, cy - h / 2, w / 2 - 0.04), (-0.9, cy - h / 2 - 0.3, w / 2 - 0.02), 0.01, APRON)
    r.part("cube", -0.9, cy - h / 2 - 0.34, w / 2 - 0.02, 0.03, 0.07, 0.03, CHALK)
    z = -(w / 2 + 0.2)
    _bar(r, (-0.97, cy + 0.1, z), (-0.86, cy + 0.14, z), 0.035, OAK_DARK)  # her hook
    r.part("cyl", -0.86, cy + 0.03, z, 0.15, 0.015, 0.15, IRON, rz=math.pi / 2)  # the ring
    for k in range(4):  # and her keys on it
        a = -0.5 + k * 0.33
        x0, y0 = -0.86, cy + 0.03 - 0.07 * math.cos(a)
        z0 = z + 0.07 * math.sin(a)
        _bar(r, (x0, y0, z0), (x0 + 0.01, y0 - 0.14 - k % 2 * 0.04, z0 + a * 0.06), 0.018, (112, 98, 70))
        r.part(
            "cube",
            x0 + 0.01,
            y0 - 0.16 - k % 2 * 0.04,
            z0 + a * 0.06 + 0.02,
            0.012,
            0.03,
            0.04,
            (112, 98, 70),
        )


def broom_corner(r, seed):
    """Where the broom was put away, against the wall at local -X: a besom of twigs and a mop leaning on the
    wall by a wooden pail, a scrubbing brush on its rim and a rag drying over its side. It stands back
    against the wall, out of the way of the corridor."""
    side = 1 if seed % 2 else -1
    px, pz = -0.72, side * 0.4
    r.part("cyl", px, 0.17, pz, 0.36, 0.34, 0.36, OAK, tex="wood_plank")  # the pail
    for y in (0.06, 0.28):
        r.part("cyl", px, y, pz, 0.375, 0.03, 0.375, IRON)
    r.part("cyl", px, 0.33, pz, 0.3, 0.006, 0.3, (54, 60, 54))  # grey water in it
    _bar(r, (px, 0.34, pz - 0.18), (px + 0.1, 0.52, pz), 0.015, IRON)
    _bar(r, (px + 0.1, 0.52, pz), (px, 0.34, pz + 0.18), 0.015, IRON)
    r.part("cube", px + 0.04, 0.36, pz - side * 0.06, 0.1, 0.05, 0.18, OAK_DARK, ry=0.4)  # the brush
    r.part("cube", px + 0.04, 0.33, pz - side * 0.06, 0.09, 0.02, 0.16, (150, 134, 98), ry=0.4)
    r.part("cube", px + 0.18, 0.24, pz, 0.02, 0.22, 0.2, APRON)  # the rag, over its side
    r.part("cube", px + 0.17, 0.35, pz, 0.04, 0.02, 0.2, APRON)
    foot, top = (-0.62, 0.0, -side * 0.12), (-0.96, 1.5, -side * 0.02)  # the besom
    _bar(r, (foot[0], 0.36, foot[2]), top, 0.04, WALNUT)
    for k in range(9):  # its twigs, bound and splayed
        a = (k - 4) * 0.06
        _bar(r, (foot[0] - 0.03, 0.4, foot[2]), (foot[0] + 0.05 + abs(a) * 0.3, 0.02, foot[2] + a * 2.2), 0.02,
             (104, 86, 56))  # fmt: skip
    r.part("cube", foot[0] - 0.02, 0.36, foot[2], 0.07, 0.05, 0.12, IRON)  # the binding
    mfoot, mtop = (-0.58, 0.0, -side * 0.48), (-0.96, 1.42, -side * 0.42)  # the mop
    _bar(r, (mfoot[0], 0.2, mfoot[2]), mtop, 0.035, OAK)
    r.part("sphere", mfoot[0], 0.12, mfoot[2], 0.26, 0.22, 0.26, (138, 132, 116))
    for k in range(5):
        a = k * math.tau / 5
        r.part("cube", mfoot[0] + math.cos(a) * 0.12, 0.04, mfoot[2] + math.sin(a) * 0.12, 0.05, 0.08, 0.05,
               (126, 120, 104), ry=a)  # fmt: skip
