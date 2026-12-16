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
