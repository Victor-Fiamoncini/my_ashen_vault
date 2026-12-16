"""What furnishes the upper rooms and the cellar of Luciana's Castle: her bedchamber (the great bed and its
bench, the carpet, her dressing table and wardrobe, the little portraits on its walls) and the shelf of
Blue Moss Herran kept for her.
(The castle's pictures, doors and webs are in `loom_dressing`, its foes and puzzles in `loom_models`.)

Models face +X. A wall prop is drawn with its wall at local -X (the tile's edge at x = -1). All are static,
baked once."""

import math

from ashen_vault.render.loom_dressing import (
    DOOR_GILT,
    DOOR_GILT_WORN,
    FRAME_GILT,
    FRAME_GILT_WORN,
    LACQUER,
    WALNUT,
    _crown,
    canvas,
)
from ashen_vault.render.loom_models import GOWN, GOWN_WORN, OAK, OAK_DARK, SILK, SILK_OLD, web_card
from ashen_vault.render.parts import _bar, _dim

LINEN = (206, 198, 176)
VELVET = (116, 44, 52)  # the bed's hangings and the carpet's field, her wine red
VELVET_DARK = (78, 30, 40)
IVORY = (188, 174, 138)

# --- the bedchamber -----------------------------------------------------------------------------------

BED_HIGH = 3.1  # metres to the top of its tester
BED_FOOT = 1.5  # how far its foot reaches past its tile's middle, over the edge of the next


def noble_bed(r, seed):
    """The bed of a queen and her king: four turned posts under a tester hung with wine velvet and a gilt
    fringe, a tall carved headboard against the wall at local -X with her crown on it, and pillows for
    two. One side is slept in. Nobody has lain on the other since the silk came. It reaches `BED_FOOT`
    over the next tile, where its `bed_bench` stands."""
    back, foot, half = -0.97, BED_FOOT, 0.95
    mid, long = (back + foot) / 2, foot - back
    r.part("cube", mid, 0.26, 0, long, 0.3, 2 * half - 0.06, WALNUT, tex="wood_plank")  # the frame
    r.part("cube", mid, 0.43, 0, long + 0.02, 0.05, 2 * half, DOOR_GILT_WORN)
    r.part("cube", mid + 0.04, 0.56, 0, long - 0.16, 0.24, 1.74, LINEN)  # the feather mattress
    r.part("cube", back + 0.07, 1.1, 0, 0.1, 1.7, 1.72, WALNUT, tex="door_wood")  # the headboard
    r.part("cube", back + 0.11, 1.96, 0, 0.16, 0.1, 1.8, DOOR_GILT_WORN)
    for s in (-1, 1):  # two panels in it, a rose on each: his and hers
        r.part("cube", back + 0.13, 1.4, s * 0.43, 0.04, 0.86, 0.7, DOOR_GILT_WORN)
        r.part("cube", back + 0.145, 1.4, s * 0.43, 0.04, 0.76, 0.6, LACQUER)
        for size, rgb in ((0.34, DOOR_GILT), (0.23, _dim(LACQUER, 0.8)), (0.1, DOOR_GILT)):
            r.part("cyl", back + 0.2 - size * 0.1, 1.46, s * 0.43, size, 0.05, size, rgb, rz=math.pi / 2)
    _crown(r, back + 0.22, 2.14, 0.6, FRAME_GILT)
    # the coverlet, its gilt border, and how it hangs down the sides and over the foot
    r.part("cube", 0.5, 0.71, 0.0, 1.9, 0.08, 1.82, VELVET)
    r.part("cube", 0.5, 0.755, 0.0, 1.72, 0.012, 1.4, VELVET_DARK)
    for s in (-1, 1):
        r.part("cube", 0.5, 0.75, s * 0.76, 1.9, 0.016, 0.07, DOOR_GILT_WORN)
        r.part("cube", 0.5, 0.56, s * 0.925, 1.9, 0.32, 0.035, VELVET)
        r.part("cube", 0.5, 0.42, s * 0.93, 1.9, 0.05, 0.04, DOOR_GILT_WORN)
    r.part("cube", foot - 0.04, 0.57, 0, 0.04, 0.3, 1.74, VELVET)
    r.part("cube", foot - 0.035, 0.45, 0, 0.04, 0.05, 1.74, DOOR_GILT_WORN)
    for x in (0.1, 0.62, 1.14):  # lozenges stitched down it
        r.part("cube", x, 0.762, 0, 0.26, 0.01, 0.26, DOOR_GILT_WORN, ry=math.pi / 4)
        r.part("cube", x, 0.768, 0, 0.15, 0.01, 0.15, VELVET, ry=math.pi / 4)
    r.part("cube", -0.42, 0.74, -0.45, 0.24, 0.09, 0.88, LINEN)  # the sheet, turned down smooth on his side
    r.part(
        "cube", -0.3, 0.76, 0.46, 0.5, 0.1, 0.86, _dim(LINEN, 0.92), ry=0.3, rz=0.1
    )  # and thrown back on hers
    r.part("cube", -0.06, 0.8, 0.42, 0.3, 0.1, 0.8, VELVET, ry=-0.24, rz=0.14)
    for s in (-1, 1):  # two pillows each, hers with the hollow of a head in it
        r.part("sphere", -0.74, 0.84, s * 0.44, 0.26, 0.42, 0.76, _dim(LINEN, 0.9), rz=0.35)
        r.part("sphere", -0.58, 0.79, s * 0.43, 0.42, 0.2, 0.66, LINEN, ry=0.12 if s > 0 else 0.0)
    r.part("sphere", -0.55, 0.87, 0.44, 0.2, 0.06, 0.26, _dim(LINEN, 0.72))
    for x in (back + 0.1, foot - 0.08):  # the posts: a block, a turned stem, gilt rings and a knop
        for s in (-1, 1):
            z = s * (half - 0.07)
            r.part("cube", x, 0.4, z, 0.16, 0.8, 0.16, WALNUT, tex="wood_plank")
            r.part("cyl", x, 1.8, z, 0.1, 2.1, 0.1, WALNUT, tex="wood_plank")
            for y, w in ((0.84, 0.17), (1.3, 0.13), (2.2, 0.13)):
                r.part("cyl", x, y, z, w, 0.06, w, DOOR_GILT_WORN)
            r.part("sphere", x, 1.06, z, 0.18, 0.34, 0.18, WALNUT)
            r.part("sphere", x, BED_HIGH + 0.02, z, 0.15, 0.18, 0.15, DOOR_GILT)
            # its curtain, gathered to the post and tied with a cord
            inward = 0.11 if x < 0 else -0.11
            for k in range(3):
                r.part("cube", x + inward * (0.5 + k * 0.7), 2.12, z, 0.07, 1.3, 0.1 + k % 2 * 0.04,
                       VELVET if k % 2 else VELVET_DARK)  # fmt: skip
                r.part(
                    "cube",
                    x + inward * (0.5 + k * 0.4),
                    1.12,
                    z,
                    0.06,
                    0.76,
                    0.1,
                    VELVET_DARK if k % 2 else VELVET,
                )
            r.part("cube", x + inward * 0.9, 1.48, z, 0.2, 0.06, 0.15, DOOR_GILT)
    r.part("cube", mid, BED_HIGH - 0.06, 0, long + 0.04, 0.08, 2 * half + 0.02, WALNUT, tex="wood_plank")
    r.part("cube", mid, BED_HIGH - 0.12, 0, long - 0.1, 0.02, 2 * half - 0.12, VELVET_DARK)  # its lining
    for s in (-1, 1):  # the valance round it, cut in scallops over a gilt fringe
        r.part("cube", mid, BED_HIGH - 0.22, s * half, long + 0.04, 0.28, 0.03, VELVET)
        for k in range(7):
            x = back + (k + 0.5) * long / 7
            r.part("cyl", x, BED_HIGH - 0.36, s * half, long / 7, 0.03, 0.2, VELVET, rx=math.pi / 2)
            r.part("sphere", x, BED_HIGH - 0.48, s * half, 0.05, 0.08, 0.05, DOOR_GILT)
    r.part("cube", foot + 0.02, BED_HIGH - 0.22, 0, 0.03, 0.28, 2 * half, VELVET)
    for k in range(5):
        z = (k - 2) * 2 * half / 5
        r.part("cyl", foot + 0.02, BED_HIGH - 0.36, z, 0.2, 0.03, 2 * half / 5, VELVET, rz=math.pi / 2)
        r.part("sphere", foot + 0.02, BED_HIGH - 0.48, z, 0.05, 0.08, 0.05, DOOR_GILT)
    _crown(r, foot + 0.05, BED_HIGH + 0.08, 0.5, FRAME_GILT)
    web_card(r, foot - 0.12, BED_HIGH - 0.62, -half + 0.42, 0.9, 0.8, tex="web_corner", rgb=SILK_OLD)
    web_card(r, back + 0.3, 1.2, -0.46, 1.1, 0.9, tex="web_rag", rgb=SILK)  # silk let down over his pillow


def bed_bench(r, seed):
    """The bench at the foot of the bed, set back toward it (-X): walnut scrolls, a buttoned velvet seat and
    a gown laid over one end."""
    x = -0.1
    for z in (-0.66, 0.66):
        r.part("cube", x, 0.2, z, 0.42, 0.4, 0.09, WALNUT, tex="wood_plank")
        with r.at(x, 0.56, z + math.copysign(0.07, z), rz=math.pi / 2):
            r.part("cyl", 0, 0, 0, 0.17, 0.48, 0.17, WALNUT)  # a scrolled arm
    r.part("cube", x, 0.39, 0, 0.48, 0.08, 1.42, DOOR_GILT_WORN)
    r.part("cube", x, 0.48, 0, 0.46, 0.13, 1.36, VELVET)
    for k in range(5):
        r.part("sphere", x, 0.545, (k - 2) * 0.26, 0.04, 0.025, 0.04, DOOR_GILT)
    r.part("cube", x, 0.57, 0.38, 0.5, 0.05, 0.42, GOWN, ry=0.08)  # the gown
    r.part("cube", x + 0.26, 0.36, 0.4, 0.04, 0.44, 0.38, GOWN, rz=0.08)
    r.part("cube", x + 0.285, 0.3, 0.3, 0.03, 0.5, 0.07, GOWN_WORN, rz=0.08)


CARPET_LONG = 5.6  # metres along its length (local X)
CARPET_WIDE = 4.2


def royal_carpet(r, seed):
    """A great carpet under foot, its middle on its tile and reaching `CARPET_LONG` by `CARPET_WIDE` round
    it: a wine field in a border of ivory and gilt, roses at the corners, and in the middle a medallion
    with eight threads run out of it. It lies flat, and nothing stands in the way of a step."""
    long, wide = CARPET_LONG, CARPET_WIDE
    cols, rows = 6, 4
    for i in range(cols):  # its pile, laid in pieces so each takes the light where it lies
        for j in range(rows):
            x, z = ((i + 0.5) / cols - 0.5) * long, ((j + 0.5) / rows - 0.5) * wide
            worn = 1.0 - 0.08 * ((i * 5 + j * 3 + seed) % 3)
            r.part("cube", x, 0.008, z, long / cols, 0.016, wide / rows, _dim(VELVET, worn), tex="plaster")

    def border(inset, thick, y, rgb):
        for s in (-1, 1):
            for k in range(4):
                x = ((k + 0.5) / 4 - 0.5) * (long - 2 * inset)
                r.part("cube", x, y, s * (wide / 2 - inset), (long - 2 * inset) / 4, 0.008, thick, rgb)
                z = ((k + 0.5) / 4 - 0.5) * (wide - 2 * inset)
                r.part("cube", s * (long / 2 - inset), y, z, thick, 0.008, (wide - 2 * inset) / 4, rgb)

    border(0.05, 0.1, 0.02, VELVET_DARK)
    border(0.15, 0.05, 0.022, DOOR_GILT_WORN)
    border(0.36, 0.34, 0.02, (64, 54, 62))  # a dark band, its lozenges ivory and gilt by turns
    border(0.56, 0.05, 0.022, DOOR_GILT_WORN)
    for s in (-1, 1):
        for k in range(11):
            x = (k - 5) * (long - 0.72) / 11
            r.part("cube", x, 0.034, s * (wide / 2 - 0.36), 0.16, 0.008, 0.16, IVORY if k % 2 else DOOR_GILT,
                   ry=math.pi / 4)  # fmt: skip
        for k in range(7):
            z = (k - 3) * (wide - 0.72) / 7
            r.part("cube", s * (long / 2 - 0.36), 0.034, z, 0.16, 0.008, 0.16, IVORY if k % 2 else DOOR_GILT,
                   ry=math.pi / 4)  # fmt: skip
        for k in range(26):  # the fringe at both ends
            z = ((k + 0.5) / 26 - 0.5) * wide
            r.part(
                "cube", s * (long / 2 + 0.05), 0.006, z, 0.1, 0.01, 0.06, IVORY, ry=((k * 7) % 5 - 2) * 0.1
            )
        for t in (-1, 1):  # a rose in each corner of the field
            at = (s * (long / 2 - 0.92), t * (wide / 2 - 0.92))
            for k in range(5):
                a = k * math.tau / 5
                r.part(
                    "cyl",
                    at[0] + math.cos(a) * 0.13,
                    0.021,
                    at[1] + math.sin(a) * 0.13,
                    0.2,
                    0.01,
                    0.2,
                    IVORY,
                )
            r.part("cyl", at[0], 0.036, at[1], 0.22, 0.01, 0.22, (150, 62, 66))
            r.part("cyl", at[0], 0.048, at[1], 0.1, 0.01, 0.1, DOOR_GILT)
    for k in range(8):  # the threads, each ending in a bead
        a = k * math.tau / 8 + math.tau / 16
        r.part("cube", math.cos(a) * 0.85, 0.02, math.sin(a) * 0.85, 0.7, 0.008, 0.05, IVORY, ry=-a)
        r.part("cyl", math.cos(a) * 1.22, 0.021, math.sin(a) * 1.22, 0.15, 0.01, 0.15, DOOR_GILT)
    for size, y, rgb in ((1.3, 0.025, DOOR_GILT_WORN), (1.18, 0.037, (64, 54, 62)), (0.78, 0.049, IVORY),
                         (0.68, 0.061, (150, 62, 66)), (0.24, 0.073, DOOR_GILT)):  # fmt: skip
        r.part("cyl", 0, y, 0, size, 0.01, size, rgb)
    for k in range(8):
        a = k * math.tau / 8
        r.part(
            "cube",
            math.cos(a) * 0.48,
            0.05,
            math.sin(a) * 0.48,
            0.1,
            0.008,
            0.1,
            DOOR_GILT,
            ry=math.pi / 4 - a,
        )


# (height of its middle, along the wall, width, picture) of each little portrait in a cluster.
LITTLE_HANGS = {
    "family": (
        (1.95, 0.0, 0.62, "pair"),
        (2.12, 0.64, 0.38, "child"),
        (1.62, 0.62, 0.36, "rose"),
        (1.86, -0.64, 0.44, "hound"),
    ),
    "keepsakes": (
        (2.0, -0.34, 0.48, "child"),
        (1.94, 0.34, 0.54, "hound"),
        (1.36, -0.2, 0.34, "rose"),
        (1.4, 0.3, 0.3, "pair"),
    ),
}


def little_portraits(r, seed, style="family"):
    """A cluster of little portraits on the wall at local -X, each in its own gilt or walnut frame and
    each a little askew: the pair she and her king made, a child, her hound and a rose."""
    x = -0.97
    for k, (y, z, wide, design) in enumerate(LITTLE_HANGS[style]):
        high = wide * 1.25
        rgb = FRAME_GILT if k % 2 == 0 else WALNUT
        with r.at(0, y, z, rx=((seed + k * 3) % 5 - 2) * 0.025):
            r.part("cube", x, 0, 0, 0.05, high + 0.14, wide + 0.14, rgb)
            r.part("cube", x + 0.015, 0, 0, 0.05, high + 0.06, wide + 0.06, _dim(FRAME_GILT_WORN, 0.7))
            canvas(r, x + 0.03, design, wide, high)
            r.part(
                "cube", x + 0.01, high / 2 + 0.09, 0, 0.05, 0.07, 0.14, rgb
            )  # its boss, and the cord over it
            for s in (-1, 1):
                _bar(r, (x, high / 2 + 0.2, 0), (x, high / 2 + 0.05, s * wide * 0.3), 0.012, OAK_DARK)
    side = 1 if seed % 2 else -1
    web_card(r, x + 0.09, 2.3, side * 0.7, 0.6, 0.7, tex="web_rag", rgb=SILK_OLD)


def dressing_table(r, seed):
    """Her dressing table, its back to the wall at local -X: a walnut table in a velvet skirt, a tall oval
    mirror she has hung with silk, a comb, a jewel box left open, scent bottles, and a stool before it."""
    x = -0.66
    r.part("cube", x, 0.78, 0, 0.6, 0.06, 1.3, WALNUT, tex="wood_plank")
    r.part("cube", x, 0.74, 0, 0.62, 0.03, 1.32, DOOR_GILT_WORN)
    for k in range(9):  # its skirt, in folds
        r.part(
            "cube",
            x + 0.24 + k % 2 * 0.03,
            0.39,
            (k - 4) * 0.142,
            0.05,
            0.68,
            0.142,
            VELVET if k % 2 else VELVET_DARK,
        )
    for z in (-0.6, 0.6):
        r.part("cube", x, 0.39, z, 0.5, 0.7, 0.05, VELVET_DARK)
    with r.at(x - 0.14, 1.42, 0, rz=0.06):  # the mirror
        r.part("cyl", 0, 0, 0, 1.12, 0.05, 0.74, FRAME_GILT, rz=math.pi / 2)
        r.part("cyl", 0.02, 0, 0, 0.98, 0.05, 0.6, (96, 112, 112), rz=math.pi / 2)
        _crown(r, 0.03, 0.62, 0.3, FRAME_GILT)
        web_card(r, 0.06, 0.04, 0.02, 1.15, 0.8, tex="web_rag", rgb=SILK)
        web_card(r, 0.07, 0.2, -0.06, 0.8, 0.7, tex="web_orb", rgb=SILK_OLD)
    r.part("cube", x - 0.14, 0.85, 0, 0.2, 0.1, 0.3, WALNUT)  # its foot
    r.part("cube", x + 0.02, 0.86, -0.42, 0.2, 0.1, 0.28, LACQUER)  # the jewel box, its lid up
    r.part("cube", x - 0.09, 0.97, -0.42, 0.02, 0.16, 0.28, LACQUER)
    r.part("cube", x + 0.02, 0.915, -0.42, 0.15, 0.02, 0.22, DOOR_GILT)
    for k, (z, rgb) in enumerate(((0.34, (96, 132, 112)), (0.45, (136, 74, 84)), (0.54, (150, 130, 84)))):
        r.part("cyl", x - 0.08 + k % 2 * 0.1, 0.89, z, 0.08, 0.15, 0.08, rgb)
        r.part("sphere", x - 0.08 + k % 2 * 0.1, 0.99, z, 0.05, 0.07, 0.05, DOOR_GILT)
    r.part("cube", x + 0.18, 0.82, 0.2, 0.06, 0.02, 0.2, IVORY, ry=0.3)  # the comb
    r.part("cyl", 0.05, 0.4, 0.1, 0.46, 0.12, 0.46, VELVET)  # the stool
    r.part("cyl", 0.05, 0.33, 0.1, 0.48, 0.04, 0.48, DOOR_GILT_WORN)
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        _bar(r, (0.05 + math.cos(a) * 0.15, 0.32, 0.1 + math.sin(a) * 0.15),
             (0.05 + math.cos(a) * 0.2, 0.0, 0.1 + math.sin(a) * 0.2), 0.05, WALNUT)  # fmt: skip


def noble_wardrobe(r, seed):
    """Her wardrobe, its back to the wall at local -X: walnut and wine lacquer under a carved cornice, one
    door ajar on a row of gowns, the last of them cut with eight sleeves."""
    x, wide, high = -0.66, 1.6, 2.3
    r.part("cube", -0.94, high / 2 + 0.1, 0, 0.05, high, wide, WALNUT, tex="wood_plank")  # its back
    for s in (-1, 1):
        r.part("cube", x, high / 2 + 0.1, s * (wide / 2 - 0.03), 0.6, high, 0.06, WALNUT, tex="wood_plank")
    r.part("cube", x, 0.1, 0, 0.64, 0.2, wide + 0.04, OAK_DARK, tex="wood_plank")
    r.part("cube", x, high + 0.12, 0, 0.7, 0.1, wide + 0.12, WALNUT, tex="wood_plank")
    r.part("cube", x, high + 0.2, 0, 0.74, 0.06, wide + 0.18, DOOR_GILT_WORN)
    _crown(r, x + 0.3, high + 0.34, 0.5, FRAME_GILT)

    def door(z):  # a leaf in the plane x = 0, its middle at z
        r.part("cube", 0, 1.22, z, 0.05, 2.0, 0.76, WALNUT, tex="door_wood")
        for y, h in ((0.72, 0.86), (1.7, 0.9)):
            r.part("cube", 0.015, y, z, 0.05, h, 0.6, DOOR_GILT_WORN)
            r.part("cube", 0.025, y, z, 0.05, h - 0.08, 0.52, LACQUER)
            r.part("cyl", 0.05, y, z, 0.22, 0.03, 0.22, DOOR_GILT, rz=math.pi / 2)

    with r.at(x + 0.31, 0, 0):
        door(-0.39)
        with r.at(0, 0, 0.78, ry=0.95):
            door(-0.39)
    r.part("cube", x, 1.98, 0.39, 0.04, 0.04, 0.74, DOOR_GILT_WORN)  # the rail, and what hangs on it
    for k, rgb in enumerate((GOWN, (88, 96, 84), VELVET, SILK)):
        z = 0.12 + k * 0.17
        r.part("frustum", x, 1.1, z, 0.4, 1.5, 0.15, rgb)
        r.part("cube", x, 1.8, z, 0.34, 0.14, 0.1, _dim(rgb, 0.85))
    for k in range(4):
        _bar(r, (x + 0.16, 1.78 - k * 0.1, 0.63), (x + 0.27, 1.3 - k * 0.1, 0.55 + k * 0.05), 0.04, SILK_OLD)


# --- the laboratory -----------------------------------------------------------------------------------

MOSS = ((60, 140, 190), (88, 176, 214), (44, 108, 164))
MOSS_HIGH = 2.05
OAK_SHELF = (138, 108, 78)  # paler than the castle's other oak, or its own light would leave it black


def moss_shelf(r, seed):
    """Herran's shelf of Blue Moss, against the wall at local -X: three slate trays of black soil in an oak
    rack, moss heaped on them and trailing over their lips, glowing as it does on the cliffs. However much
    is taken there is as much again, so it never looks any barer."""
    x, deep, wide = -0.76, 0.42, 1.5
    r.part("cube", -0.96, MOSS_HIGH / 2, 0, 0.04, MOSS_HIGH, wide, _dim(OAK, 0.9), tex="wood_plank")
    for s in (-1, 1):
        r.part("cube", x, MOSS_HIGH / 2, s * wide / 2, deep, MOSS_HIGH, 0.07, OAK_SHELF, tex="wood_plank")
    r.part("cube", x, MOSS_HIGH + 0.03, 0, deep + 0.08, 0.07, wide + 0.16, OAK_SHELF, tex="wood_plank")
    for row, y in enumerate((0.34, 0.92, 1.5)):
        r.part("cube", x, y - 0.06, 0, deep, 0.05, wide, OAK_SHELF, tex="wood_plank")
        r.part("cube", x, y, 0, deep + 0.02, 0.1, wide - 0.1, (70, 74, 78), tex="rough_stone")  # the tray
        r.part("cube", x, y + 0.045, 0, deep - 0.06, 0.03, wide - 0.18, (34, 28, 24))
        for k in range(7):
            n = (seed * 3 + row * 11 + k * 7) % 10
            z = (k - 3) * 0.2 + (n - 4.5) * 0.008
            size = 0.2 + n * 0.012
            r.part("sphere", x + 0.03 + (n % 3 - 1) * 0.07, y + 0.09, z, size * 1.15, size * 0.85, size * 1.2,
                   MOSS[(n + k) % 3], glow=True)  # fmt: skip
            if n % 3 != 1:  # a strand of it, trailing over the lip
                drop = 0.1 + n * 0.018
                r.part(
                    "cube",
                    x + deep / 2 + 0.025,
                    y + 0.03 - drop / 2,
                    z,
                    0.03,
                    drop,
                    0.06,
                    MOSS[n % 3],
                    glow=True,
                )
                r.part(
                    "sphere", x + deep / 2 + 0.03, y + 0.03 - drop, z, 0.06, 0.07, 0.07, MOSS[1], glow=True
                )
    r.part(
        "cube", x + deep / 2 + 0.04, MOSS_HIGH - 0.13, 0, 0.02, 0.15, 0.44, IVORY
    )  # its label, in his hand
    for k in range(2):
        r.part("cube", x + deep / 2 + 0.052, MOSS_HIGH - 0.1 - k * 0.05, 0.02 * k, 0.004, 0.014, 0.32 - k * 0.08,
               OAK_DARK)  # fmt: skip
