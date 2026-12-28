"""Where work was done in Luciana's Castle, and where it was prayed over: Herran's laboratory (his brass and
glass tubes with her spiders' dead in them, the one pinned out on a board, the shelf of Blue Moss), the
queen's sewing hall (her gown of eight sleeves on its stand, the loom, the wheel, the cutting table, the
shelves of cloth) and the little altar to Lyra in the chapel.
(Her bedchamber is in `loom_chambers`, the castle's pictures, doors and webs in `loom_dressing`.)

Models face +X. A wall prop is drawn with its wall at local -X (the tile's edge at x = -1). All are static,
baked once, but the altar's flames (`shrine_flames`)."""

import math

from ashen_vault.render.loom_chambers import IVORY, LINEN, VELVET, VELVET_DARK
from ashen_vault.render.loom_dressing import DOOR_GILT, DOOR_GILT_WORN, WALNUT, _crown
from ashen_vault.render.loom_models import (
    CHITIN,
    CHITIN_BAND,
    DEAD_PETALS,
    IRON,
    OAK,
    OAK_DARK,
    SILK,
    SILK_DARK,
    SILK_OLD,
    SKIN,
    SPINNER_BODY,
    SPINNER_LEG,
    TALLOW,
    web_card,
)
from ashen_vault.render.parts import WHITE, _bar, _dim, _flame

# --- the laboratory -----------------------------------------------------------------------------------

BRASS = (112, 84, 56)  # tarnished brown: the tubes' own light brings the yellow back
BRASS_DARK = (74, 56, 42)
VERDIGRIS = (72, 84, 78)  # where the brass has wept down its own seams
FLUID = ((112, 122, 46), (134, 112, 44), (92, 116, 62))  # what the dead are steeped in: bile, tea, pond
TUBE_WIDE = 0.5  # metres from a tube's middle to its glass
TUBE_FOOT = 0.62  # where the glass starts, over its iron foot
TUBE_HIGH = 1.75  # how tall the glass is
TUBE_STYLES = ("curled", "splayed", "bride", "broken")


def _ring(r, y, radius, high, deep, rgb, n=12):
    """A flat band of metal round the vertical axis, open in the middle so what it binds shows through."""
    wide = 2 * radius * math.tan(math.pi / n) * 1.08
    for k in range(n):
        a = (k + 0.5) * math.tau / n
        r.part("cube", math.cos(a) * radius, y, math.sin(a) * radius, deep, high, wide, rgb, ry=-a)


def _staves(r, radius, y, high, rgb, n, span, about=0.0, **look):
    """Upright panes round the vertical axis, `n` of them over `span` radians about the bearing `about`."""
    wide = 2 * radius * math.tan(span / n / 2) * 1.04
    for k in range(n):
        a = about + ((k + 0.5) / n - 0.5) * span
        r.part("cube", math.cos(a) * radius, y, math.sin(a) * radius, 0.012, high, wide, rgb, ry=-a, **look)


def _dead_leg(r, hip, side, k, rgb, band, splay, long=1.0):
    """One leg of a dead spider hung head down, its hip at `hip`: drawn in to a knot before the belly, as a
    dead spider's are, or (`splay` 1) spread out against the glass."""
    out, rise = 0.2 + 0.03 * k, 0.26 - k * 0.14
    knee = (
        hip[0] + 0.16 - 0.1 * splay,
        hip[1] + (rise + 0.06) * long,
        hip[2] + side * (out + 0.12 * splay) * long,
    )
    shin = (
        hip[0] + (0.34 - 0.28 * splay) * long,
        hip[1] + (rise * (0.1 + splay) - 0.12 + 0.2 * splay * (1 if k < 2 else -1.4)) * long,
        hip[2] + side * (0.15 + 0.21 * splay) * long,
    )
    claw = (
        shin[0] - 0.05 + 0.06 * splay,
        shin[1] + (-0.2 if k > 1 or not splay else 0.22) * long,
        shin[2] - side * (0.1 - 0.06 * splay) * long,
    )
    _bar(r, hip, knee, 0.05, rgb)
    _bar(r, knee, shin, 0.04, rgb)
    _bar(r, shin, claw, 0.026, rgb)
    r.part("sphere", *knee, 0.07, 0.07, 0.07, band)


def _dead_spider(r, seed, splay=0.0, opened=False):
    """A spider of the castle's, drowned and hung head down, its belly to +X: a swollen pale one or a lean
    dark one by `seed`, sewn up the belly in Herran's black thread, or laid open (`opened`)."""
    pale = seed % 2 == 0
    body, leg, band = (
        (SPINNER_BODY, SPINNER_LEG, SILK_OLD)
        if pale
        else (_dim(CHITIN, 1.5), _dim(CHITIN, 1.25), CHITIN_BAND)
    )
    wide = 0.5 if pale else 0.38
    r.part("sphere", -0.04, 0.3, 0, wide * 0.9, 0.62, wide, body)  # the abdomen, uppermost
    for s in (-1, 1):
        r.part("cone", -0.02, 0.64, s * 0.04, 0.05, 0.12, 0.05, leg)  # its spinnerets
    if opened:  # the belly cut and pinned back, what is in it gone grey
        r.part("sphere", wide * 0.3, 0.3, 0, 0.16, 0.44, 0.24, (70, 34, 36))
        for s in (-1, 1):
            r.part("cube", wide * 0.42, 0.3, s * 0.15, 0.02, 0.38, 0.12, _dim(body, 1.12), ry=s * 0.7)
            for y in (0.16, 0.44):
                r.part("sphere", wide * 0.42 + 0.03, y, s * 0.17, 0.03, 0.03, 0.03, BRASS)
        for k in range(3):
            r.part(
                "sphere", wide * 0.46, 0.18 + k * 0.12, (k % 2 - 0.5) * 0.07, 0.08, 0.1, 0.09, (128, 92, 78)
            )
    else:  # sewn shut
        r.part("cube", wide * 0.42, 0.3, 0, 0.02, 0.42, 0.014, (26, 22, 24))
        for k in range(5):
            r.part("cube", wide * 0.43, 0.14 + k * 0.08, 0, 0.02, 0.014, 0.1, (26, 22, 24), rx=0.2)
    r.part("sphere", 0, -0.1, 0, 0.28, 0.32, 0.3, leg)  # the chest
    r.part("sphere", 0.05, -0.28, 0, 0.2, 0.16, 0.2, _dim(leg, 0.85))  # the head
    for k in range(6):  # its eyes, boiled white
        size = 0.05 if k < 2 else 0.032
        r.part("sphere", 0.145 - k // 2 * 0.012, -0.3 + k // 2 * 0.045, (k % 2 - 0.5) * (0.07 + k // 2 * 0.03),
               size, size, size, (204, 206, 186))  # fmt: skip
    for s in (-1, 1):
        r.part("cone", 0.1, -0.4, s * 0.04, 0.04, 0.13, 0.04, IVORY, rx=math.pi)  # the fangs
        for k in range(4):
            _dead_leg(r, (0.06, 0.02 - k * 0.07, s * 0.12), s, k, leg, band, splay)


def _dead_bride(r, seed):
    """What Herran was working toward: a thing with a spider's belly and hind legs and, sewn on where its
    head should be, a woman's pale trunk, arms crossed on the breast and the hair floated up off her."""
    r.part("sphere", -0.06, -0.22, 0, 0.48, 0.5, 0.52, SPINNER_BODY)  # the belly under her
    for k in range(4):
        r.part("cyl", -0.06, -0.36 + k * 0.1, 0, 0.5 - abs(k - 1.5) * 0.06, 0.016, 0.54 - abs(k - 1.5) * 0.06,
               SILK_OLD, rz=0.12 * (k % 2 - 0.5))  # fmt: skip
    for s in (-1, 1):
        for k in range(3):
            _dead_leg(r, (0.04, -0.06 - k * 0.12, s * 0.18), s, k + 1, SPINNER_LEG, SILK_OLD, 0.25, 0.9)
    r.part("frustum", 0, 0.18, 0, 0.26, 0.34, 0.3, SKIN, rx=math.pi)  # her waist, rising to the breast
    r.part("sphere", 0, 0.4, 0, 0.26, 0.26, 0.4, SKIN)
    for k in range(7):  # the seam between the two of them
        a = (k - 3) * 0.36
        r.part("cube", math.cos(a) * 0.14, 0.03, math.sin(a) * 0.16, 0.02, 0.1, 0.014, (26, 22, 24), ry=-a)
    for s in (-1, 1):
        _bar(r, (0.0, 0.46, s * 0.19), (0.1, 0.22, s * 0.24), 0.07, SKIN)
        _bar(r, (0.1, 0.22, s * 0.24), (0.2, 0.4 + s * 0.02, -s * 0.06), 0.055, SKIN)
        r.part("sphere", 0.2, 0.42 + s * 0.02, -s * 0.08, 0.05, 0.1, 0.08, SKIN)
    _bar(r, (0, 0.48, 0), (0.03, 0.62, 0), 0.08, SKIN)
    with r.at(0.05, 0.72, 0, rz=-0.35, rx=0.16):  # the bowed head, its eyes sewn shut
        r.part("sphere", 0, 0, 0, 0.2, 0.26, 0.19, SKIN)
        for s in (-1, 1):
            r.part("cube", 0.09, 0.02, s * 0.045, 0.02, 0.012, 0.05, (40, 30, 32))
        r.part("cube", 0.09, -0.07, 0, 0.02, 0.012, 0.05, (110, 70, 70))
        for k in range(7):
            a = (k - 3) * 0.42
            _bar(r, (-0.04, 0.08, math.sin(a) * 0.08),
                 (-0.12 + 0.03 * (k % 2), 0.3 + 0.06 * (k % 3), math.sin(a) * 0.26), 0.035, (62, 52, 46))  # fmt: skip


def _tube_foot(r, seed):
    """The iron foot a tube stands on: claws, a riveted drum, a pressure dial and a tap, dripping."""
    r.part("cyl", 0, 0.3, 0, 1.0, 0.36, 1.0, IRON, tex="iron_plate")
    r.part("cyl", 0, 0.1, 0, 1.16, 0.08, 1.16, _dim(IRON, 0.8))
    r.part("cyl", 0, 0.51, 0, 1.14, 0.07, 1.14, BRASS_DARK)
    r.part("cyl", 0, TUBE_FOOT - 0.06, 0, 1.06, 0.07, 1.06, BRASS)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        r.part("sphere", math.cos(a) * 0.56, 0.08, math.sin(a) * 0.56, 0.24, 0.17, 0.24, _dim(IRON, 0.9))
    for k in range(10):
        a = k * math.tau / 10
        r.part("sphere", math.cos(a) * 0.55, 0.51, math.sin(a) * 0.55, 0.05, 0.05, 0.05, BRASS)
    z = 0.2 if seed % 2 else -0.2
    r.part("cyl", 0.5, 0.32, z, 0.22, 0.06, 0.22, BRASS, rz=math.pi / 2)  # the dial
    r.part("cyl", 0.515, 0.32, z, 0.17, 0.06, 0.17, IVORY, rz=math.pi / 2)
    r.part("cube", 0.55, 0.335, z + 0.02, 0.01, 0.07, 0.014, (90, 30, 28), rx=-0.7 - seed % 3 * 0.5)
    _bar(r, (0.46, 0.3, -z), (0.62, 0.3, -z), 0.06, BRASS)  # the tap
    _bar(r, (0.61, 0.3, -z), (0.61, 0.2, -z), 0.05, BRASS)
    r.part("cube", 0.57, 0.36, -z, 0.03, 0.03, 0.14, BRASS_DARK)
    r.part("cyl", 0.66, 0.012, -z, 0.26, 0.012, 0.2, (58, 64, 34))  # and what has dripped from it


def _tube_cap(r, seed, top, reach):
    """The brass bell a tube is sealed with, its wheel, and the pipes out of it up to the ceiling, `reach`
    metres over the floor."""
    r.part("cyl", 0, top + 0.05, 0, 1.1, 0.12, 1.1, BRASS)
    r.part("cyl", 0, top + 0.13, 0, 1.0, 0.06, 1.0, BRASS_DARK)
    r.part("sphere", 0, top + 0.15, 0, 0.92, 0.6, 0.92, BRASS)
    for k in range(8):  # its ribs
        a = k * math.tau / 8
        _bar(r, (math.cos(a) * 0.46, top + 0.18, math.sin(a) * 0.46),
             (math.cos(a) * 0.14, top + 0.45, math.sin(a) * 0.14), 0.035, BRASS_DARK)  # fmt: skip
    r.part("cyl", 0, top + 0.5, 0, 0.16, 0.16, 0.16, BRASS_DARK)
    with r.at(0.24, top + 0.42, 0, rz=-0.85):  # the wheel that screws it down
        _ring(r, 0, 0.13, 0.03, 0.03, (112, 52, 42), n=8)
        for k in range(2):
            r.part("cube", 0, 0, 0, 0.26, 0.02, 0.025, (112, 52, 42), ry=k * math.pi / 2)
    if reach > top + 0.6:
        r.part("cyl", 0, (top + 0.5 + reach) / 2, 0, 0.11, reach - top - 0.5, 0.11, BRASS_DARK)
        r.part("cyl", 0, reach - 0.04, 0, 0.26, 0.06, 0.26, BRASS)
        r.part("cyl", 0, (top + 0.56 + reach) / 2, 0, 0.16, 0.07, 0.16, BRASS)
    s = 1 if seed % 2 else -1  # a thinner pipe, bent down behind the glass to the foot
    _bar(r, (-0.2, top + 0.32, s * 0.2), (-0.5, top + 0.36, s * 0.42), 0.07, VERDIGRIS)
    _bar(r, (-0.5, top + 0.38, s * 0.42), (-0.5, 0.4, s * 0.42), 0.07, VERDIGRIS)


def specimen_tube(r, seed, style="curled", reach=4.0):
    """One of Herran's specimen tubes, its back to -X: a brass-bound cylinder of old glass on a clawed iron
    foot, as high as a man can reach, capped with a brass bell piped up to the ceiling at `reach`. In its
    cloudy fluid hangs one of the castle's spiders (TUBE_STYLES): `curled` as it died, `splayed` on wires
    and laid open, or the `bride`, half a woman. The `broken` one has burst and let its dead out on the floor."""
    top = TUBE_FOOT + TUBE_HIGH
    broken = style == "broken"
    fluid = FLUID[seed % len(FLUID)]
    _tube_foot(r, seed)
    _tube_cap(r, seed, top, reach)
    mid = TUBE_FOOT + TUBE_HIGH / 2
    for k in range(5):  # the cage of rods round the glass, none across the front of it
        a = math.radians(52 + k * 64)
        r.part("cyl", math.cos(a) * 0.53, mid, math.sin(a) * 0.53, 0.045, TUBE_HIGH, 0.045, BRASS_DARK)
    _ring(r, TUBE_FOOT + 0.03, 0.53, 0.09, 0.04, BRASS)
    _ring(r, top - 0.03, 0.53, 0.09, 0.04, BRASS)
    if broken:
        _burst_tube(r, seed, fluid)
        return
    # the fluid, seen against the far side of the glass: clouded at the foot, darker toward the top
    for k, (dim, share) in enumerate(((0.5, 0.2), (0.78, 0.3), (0.62, 0.3), (0.4, 0.2))):
        y = TUBE_FOOT + TUBE_HIGH * (sum((0.2, 0.3, 0.3, 0.2)[:k]) + share / 2)
        _staves(r, 0.48, y, TUBE_HIGH * share, _dim(fluid, dim), 8, math.pi * 1.16, math.pi, glow=True)
    r.part("cyl", 0, TUBE_FOOT + 0.02, 0, 0.94, 0.05, 0.94, _dim(fluid, 0.5))  # the silt
    for k in range(5):  # and what has come off it
        a = k * 1.9 + seed
        r.part(
            "sphere", math.cos(a) * 0.28, TUBE_FOOT + 0.06, math.sin(a) * 0.28, 0.12, 0.05, 0.1, SPINNER_LEG
        )
    bride = style == "bride"
    with r.at(
        0.02, mid + (-0.08 if bride else 0.04), 0, ry=(seed % 5 - 2) * 0.12, rz=0.08, rx=(seed % 3 - 1) * 0.08
    ):
        if bride:
            _dead_bride(r, seed)
        else:
            _dead_spider(r, seed, 1.0 if style == "splayed" else 0.0, opened=style == "splayed")
    for s in (-1, 1):  # the wires it hangs by
        _bar(r, (0.02, mid + 0.42, s * 0.12), (0, top, s * 0.2), 0.014, IRON)
    for k in range(6):  # bubbles that never rose
        a = k * 2.2 + seed
        size = 0.03 + k % 3 * 0.012
        r.part("sphere", math.cos(a) * 0.34, TUBE_FOOT + 0.3 + k * 0.22, math.sin(a) * 0.34, size, size, size,
               (186, 196, 140), glow=True)  # fmt: skip
    for k, about in enumerate((-0.95, 0.3, 1.1)):  # the near side of the glass, only its glints to be seen
        _staves(r, 0.51, mid, TUBE_HIGH, _dim(WHITE, (0.8, 0.55, 0.7)[k]), 1, 0.42, about, tex="tube_glass")
    web_card(r, 0.57, top - 0.28, (seed % 2 - 0.5) * 0.5, 0.6, 0.5, tex="web_rag", rgb=SILK_OLD)


def _burst_tube(r, seed, fluid):
    """The inside of a tube that has burst: dry dark glass behind, teeth of it left round the rim, and its
    spider slid out over the front of the foot in a pool of what it was kept in."""
    mid = TUBE_FOOT + TUBE_HIGH / 2
    _staves(r, 0.48, mid, TUBE_HIGH, _dim(fluid, 0.34), 8, math.pi * 1.16, math.pi)
    for k in range(9):
        a = (k - 4) * 0.36
        high = 0.16 + (k * 7 + seed) % 5 * 0.08
        for y, turn in ((TUBE_FOOT + high / 2, 0), (TUBE_FOOT + TUBE_HIGH - high * 0.35, math.pi)):
            with r.at(math.cos(a) * 0.5, y, math.sin(a) * 0.5, ry=-a + math.pi / 2):
                r.part(
                    "wedge", 0, 0, 0, 0.17, high if not turn else high * 0.7, 0.014, (134, 152, 132), rz=turn
                )
    r.part("cyl", 0.5, 0.014, 0.0, 0.96, 0.012, 1.5, _dim(fluid, 0.5))  # the pool
    r.part("cyl", 0.6, 0.022, -0.3, 0.6, 0.012, 0.7, _dim(fluid, 0.62))
    with r.at(0.5, 0.62, 0.04, rz=-0.5, rx=0.1):  # the spider, half in and half out
        _dead_spider(r, seed, 0.15)
    for k in range(6):  # glass on the floor
        a = (k - 2.5) * 0.4
        r.part("wedge", 0.45 + math.cos(a) * 0.36, 0.035, math.sin(a) * 0.8, 0.12, 0.02, 0.09, (146, 164, 142),
               ry=k * 1.3)  # fmt: skip


def pinned_spider(r, seed):
    """A spider as wide as a man's reach pinned out on a board on the wall at local -X: legs stretched to
    brass pins, threads run from them to labels in Herran's hand, its parts drawn beside it in brown ink."""
    x, mid = -0.95, 1.75
    ink = (84, 58, 42)
    r.part("cube", x, mid, 0, 0.06, 1.7, 1.84, WALNUT, tex="wood_plank")
    for s in (-1, 1):
        r.part("cube", x + 0.03, mid + s * 0.85, 0, 0.08, 0.08, 1.92, OAK_DARK)
        r.part("cube", x + 0.03, mid, s * 0.92, 0.08, 1.78, 0.08, OAK_DARK)
    r.part("cube", x + 0.035, mid, 0, 0.02, 1.56, 1.68, (176, 160, 122))  # the sheet it is pinned to
    f = x + 0.05
    r.part("sphere", f + 0.05, mid + 0.26, 0, 0.2, 0.6, 0.46, _dim(CHITIN, 1.5))  # abdomen, chest and head
    for k in range(4):
        r.part("wedge", f + 0.14, mid + 0.44 - k * 0.1, 0, 0.04, 0.05, 0.24 - k * 0.03, CHITIN_BAND)
    r.part("sphere", f + 0.04, mid - 0.12, 0, 0.16, 0.3, 0.28, _dim(CHITIN, 1.25))
    r.part("sphere", f + 0.05, mid - 0.3, 0, 0.13, 0.14, 0.18, CHITIN)
    for k in range(4):
        r.part("sphere", f + 0.11, mid - 0.31 + k // 2 * 0.05, (k % 2 - 0.5) * 0.08, 0.03, 0.03, 0.03, IVORY)
    pins = []
    for s in (-1, 1):
        r.part("cone", f + 0.05, mid - 0.4, s * 0.04, 0.04, 0.12, 0.04, IVORY, rx=math.pi)
        for k, (knee, foot) in enumerate((((0.34, 0.4), (0.62, 0.72)), ((0.16, 0.5), (0.32, 0.8)),
                                          ((-0.18, 0.48), (-0.34, 0.8)), ((-0.36, 0.38), (-0.68, 0.64)))):  # fmt: skip
            hip = (f + 0.04, mid - 0.02 - k * 0.07, s * 0.1)
            at = (f + 0.06, mid + knee[0], s * knee[1])
            end = (f + 0.02, mid + foot[0], s * foot[1])
            _bar(r, hip, at, 0.05, _dim(CHITIN, 1.25))
            _bar(r, at, end, 0.034, _dim(CHITIN, 1.25))
            r.part("sphere", *at, 0.06, 0.06, 0.06, CHITIN_BAND)
            r.part("sphere", f + 0.06, end[1], end[2], 0.045, 0.045, 0.045, BRASS)
            pins.append(end)
    for n in (1, 3, 4, 6):  # labels under some of them
        _, y, z = pins[n]
        r.part("cube", f + 0.004, y - 0.1, z * 0.9, 0.01, 0.07, 0.18, (214, 204, 172))
        r.part("cube", f + 0.012, y - 0.1, z * 0.9, 0.004, 0.012, 0.13, ink)
    r.part("cube", f + 0.004, mid - 0.67, 0.0, 0.012, 0.16, 0.56, (214, 204, 172))  # its name
    for k in range(2):
        r.part("cube", f + 0.014, mid - 0.64 - k * 0.055, 0, 0.004, 0.016, 0.44 - k * 0.14, ink)
    web_card(r, f + 0.18, mid + 0.55, 0.62 if seed % 2 else -0.62, 0.7, 0.6, tex="web_rag", rgb=SILK_OLD)


MOSS_HIGH = 2.05
OAK_SHELF = (138, 108, 78)  # paler than the castle's other oak, or its own light would leave it black


def moss_shelf(r, seed):
    """Herran's shelf of Blue Moss, against the wall at local -X: three slate trays in an oak rack, each
    under one low cushion of moss grown right across it and spilling over the lip in a ragged mat, pale
    stars of flower open on it. However much is taken there is as much again, so it never looks barer."""
    x, deep, wide = -0.76, 0.42, 1.5
    r.part("cube", -0.96, MOSS_HIGH / 2, 0, 0.04, MOSS_HIGH, wide, _dim(OAK, 0.9), tex="wood_plank")
    for s in (-1, 1):
        r.part("cube", x, MOSS_HIGH / 2, s * wide / 2, deep, MOSS_HIGH, 0.07, OAK_SHELF, tex="wood_plank")
    r.part("cube", x, MOSS_HIGH + 0.03, 0, deep + 0.08, 0.07, wide + 0.16, OAK_SHELF, tex="wood_plank")
    lip = x + deep / 2 + 0.02
    for row, y in enumerate((0.34, 0.92, 1.5)):
        r.part("cube", x, y - 0.06, 0, deep, 0.05, wide, OAK_SHELF, tex="wood_plank")
        r.part("cube", x, y, 0, deep + 0.02, 0.1, wide - 0.1, (70, 74, 78), tex="rough_stone")  # the tray
        r.part("cube", x, y + 0.06, 0, deep, 0.05, wide - 0.14, WHITE, tex="blue_moss", glow=True)
        for k in range(6):  # its cushions, broad and low, each grown into the next
            n = (seed * 3 + row * 11 + k * 7) % 10
            z = (k - 2.5) * 0.225 + (n - 4.5) * 0.008
            r.part("sphere", x - 0.02 + (n % 3 - 1) * 0.05, y + 0.075, z, 0.36, 0.11 + n * 0.007, 0.36, WHITE,
                   tex="blue_moss", ry=n * math.pi / 2, glow=True)  # fmt: skip
        for k in range(2):  # the mat over the lip, all of a piece
            z = (k - 0.5) * (wide - 0.14) / 2
            r.part("cube", lip + k * 0.004, y - 0.035, z, 0.002, 0.25, (wide - 0.14) / 2 + 0.01, WHITE,
                   tex="moss_fringe", glow=True)  # fmt: skip
        for k in range(4):  # its flowers
            n = (seed * 5 + row * 7 + k * 3) % 8
            z, up = (k - 1.5) * 0.32 + (n - 3.5) * 0.02, y + 0.115 - n % 3 * 0.05
            for turn in (0, math.pi / 4):
                r.part("cube", lip + 0.012, up, z, 0.008, 0.045, 0.045, (206, 232, 240), rx=turn, glow=True)
            r.part("cube", lip + 0.018, up, z, 0.008, 0.016, 0.016, (238, 206, 120), glow=True)
    r.part("cube", lip + 0.02, MOSS_HIGH - 0.13, 0, 0.02, 0.15, 0.44, IVORY)  # its label, in his hand
    for k in range(2):
        r.part(
            "cube", lip + 0.032, MOSS_HIGH - 0.1 - k * 0.05, 0.02 * k, 0.004, 0.014, 0.32 - k * 0.08, OAK_DARK
        )


# --- the sewing hall ----------------------------------------------------------------------------------

CLOTHS = ((126, 48, 56), (86, 104, 82), (72, 88, 116), (176, 150, 96), (200, 190, 166), (104, 72, 96))
GOWN_LINEN = (136, 54, 64)  # her wine red, new enough to have kept its colour


def _skirt(r, y, high, foot, waist, rgb, hem=None, folds=12):
    """A full skirt hung from `y` down `high` metres, in folds lit and shadowed by turns."""
    for k in range(folds):
        a = (k + 0.5) * math.tau / folds
        out = (foot + waist) / 2
        lean = math.atan2(foot - waist, high)
        with r.at(math.cos(a) * out, y - high / 2, math.sin(a) * out, ry=-a):
            r.part("cube", 0, 0, 0, 0.07, high / math.cos(lean), 2 * foot * math.sin(math.pi / folds) * 1.05,
                   rgb if k % 2 else _dim(rgb, 0.78), rz=lean)  # fmt: skip
        if hem:
            r.part("cube", math.cos(a) * foot * 1.01, y - high + 0.05, math.sin(a) * foot * 1.01, 0.075, 0.07,
                   2 * foot * math.sin(math.pi / folds) * 1.08, hem, ry=-a)  # fmt: skip
    r.part("cyl", 0, y - 0.02, 0, waist * 2.1, 0.06, waist * 2.1, _dim(rgb, 0.7))


def gown_stand(r, seed):
    """The gown the queen was sewing herself, on its stand on a round dais: a skirt of wine linen with a
    gilt hem, and from the waist up spider silk: a laced bodice, a high lace collar with no head over it,
    and eight sleeves, four a side, each held out by a thread to the hoop hung over it."""
    r.part("cyl", 0, 0.07, 0, 1.84, 0.14, 1.84, WALNUT, tex="wood_plank")
    r.part("cyl", 0, 0.18, 0, 1.5, 0.1, 1.5, VELVET_DARK)
    r.part("cyl", 0, 0.14, 0, 1.6, 0.04, 1.6, DOOR_GILT_WORN)
    waist, foot = 1.38, 0.62
    _skirt(r, waist, 1.14, foot, 0.17, GOWN_LINEN, hem=DOOR_GILT)
    r.part("cube", 0.36, 0.84, 0, 0.05, 1.16, 0.3, SILK, rz=0.38)  # the silk front let into it
    for k in range(4):
        r.part("cube", 0.2 + k * 0.1, 1.2 - k * 0.25, 0, 0.02, 0.05, 0.12 + k * 0.03, DOOR_GILT, rz=0.38)
    r.part("frustum", 0, waist + 0.16, 0, 0.36, 0.34, 0.42, SILK, rx=math.pi)  # the bodice
    r.part("sphere", 0.02, waist + 0.38, 0, 0.34, 0.34, 0.5, SILK)
    for k in range(4):  # its lacing
        for s in (-1, 1):
            r.part(
                "cube",
                0.18 + k * 0.012,
                waist + 0.08 + k * 0.09,
                0,
                0.02,
                0.016,
                0.15,
                GOWN_LINEN,
                rx=s * 0.5,
            )
    r.part("cyl", 0, waist + 0.58, 0, 0.12, 0.16, 0.12, WALNUT)  # the stand's neck, and its knob
    r.part("sphere", 0, waist + 0.7, 0, 0.15, 0.13, 0.15, DOOR_GILT)
    for k in range(9):  # the collar, stiffened and fanned up behind
        a = math.pi + (k - 4) * 0.3
        with r.at(math.cos(a) * 0.17, waist + 0.64, math.sin(a) * 0.24, ry=-a, rz=-0.35):
            r.part("cube", 0, 0.05, 0, 0.016, 0.3 + k % 2 * 0.04, 0.085, SILK if k % 2 else SILK_DARK)
    hoop = 3.15
    _ring(r, hoop, 0.74, 0.035, 0.035, DOOR_GILT_WORN, n=12)
    _bar(r, (0, hoop + 0.9, 0), (0, hoop + 0.35, 0), 0.02, IRON)
    for k in range(3):
        a = k * math.tau / 3
        _bar(r, (0, hoop + 0.36, 0), (math.cos(a) * 0.74, hoop, math.sin(a) * 0.74), 0.014, SILK_DARK)
    for s in (-1, 1):
        for k in range(4):  # the sleeves: a puff, the arm of it, a lace cuff hanging open
            at = (0.05 - 0.03 * k, waist + 0.5 - k * 0.13, s * (0.23 - 0.015 * k))
            rise, fore = 0.36 - k * 0.2, 0.2 - 0.12 * k
            elbow = (at[0] + fore * 0.5, at[1] + rise * 0.5, s * 0.5)
            cuff = (at[0] + fore, at[1] + rise * 0.8 + 0.06, s * (0.8 - abs(k - 1.5) * 0.05))
            r.part(
                "sphere", at[0], at[1], at[2] + s * 0.04, 0.2, 0.2, 0.22, SILK if k % 2 == 0 else SILK_DARK
            )
            _bar(r, at, elbow, 0.12, SILK_DARK if k % 2 else SILK)
            _bar(r, elbow, cuff, 0.1, SILK_DARK if k % 2 else SILK)
            r.part("sphere", *cuff, 0.17, 0.16, 0.1, LINEN)
            r.part("sphere", cuff[0], cuff[1], cuff[2] + s * 0.035, 0.09, 0.09, 0.06, (60, 50, 48))  # empty
            a = math.atan2(cuff[2], cuff[0])
            _bar(r, cuff, (math.cos(a) * 0.74, hoop, math.sin(a) * 0.74), 0.01, SILK)
    r.part("cube", 0.66, 0.25, 0.4, 0.14, 0.05, 0.1, VELVET)  # a pincushion left on the dais
    for k in range(3):
        _bar(r, (0.64 + k * 0.03, 0.27, 0.4), (0.62 + k * 0.05, 0.35, 0.38 + k * 0.02), 0.01, IVORY)


DRESS_STYLES = ("court", "pattern", "shroud")


def dress_form(r, seed, style="court"):
    """A dressmaker's form on a turned stand, as tall as a woman and headless, wearing (DRESS_STYLES) a
    `court` gown finished for a guest, a `pattern` in pale linen still chalked and pinned, or a `shroud`
    of web the spiders have made over it."""
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        _bar(r, (0, 0.22, 0), (math.cos(a) * 0.36, 0.03, math.sin(a) * 0.36), 0.06, WALNUT)
    r.part("cyl", 0, 0.6, 0, 0.07, 0.9, 0.07, WALNUT)
    cloth = {"court": CLOTHS[1 + seed % 2], "pattern": CLOTHS[4], "shroud": CLOTHS[5]}[style]
    waist = 1.16
    if style == "pattern":  # no skirt yet but a breadth of it pinned on one side
        r.part("cube", 0.04, 0.8, 0.12, 0.2, 0.72, 0.26, cloth, rx=-0.12)
        r.part("cyl", 0, waist - 0.06, 0, 0.32, 0.12, 0.36, _dim(cloth, 0.85))
    else:
        _skirt(r, waist, 0.98, 0.46, 0.15, cloth, hem=DOOR_GILT_WORN if style == "court" else None, folds=10)
    r.part("frustum", 0, waist + 0.14, 0, 0.32, 0.3, 0.37, cloth, rx=math.pi)
    r.part("sphere", 0.02, waist + 0.32, 0, 0.3, 0.3, 0.44, cloth)
    r.part("cyl", 0, waist + 0.5, 0, 0.11, 0.14, 0.11, LINEN)
    r.part("sphere", 0, waist + 0.6, 0, 0.14, 0.1, 0.14, DOOR_GILT_WORN)
    if style == "pattern":
        for y, turn in ((waist + 0.34, 0.25), (waist + 0.2, -0.2), (waist + 0.08, 0.1)):  # chalk and pins
            r.part("cube", 0.165, y, 0, 0.012, 0.014, 0.26, (112, 60, 62), rx=turn)
        for k in range(4):
            r.part("sphere", 0.17, waist + 0.36 - k * 0.09, 0.1 - k % 2 * 0.2, 0.025, 0.025, 0.025, BRASS)
        _bar(
            r, (0.1, waist + 0.44, 0.1), (0.2, waist - 0.12, 0.14), 0.022, DOOR_GILT
        )  # the tape round its neck
        _bar(r, (0.1, waist + 0.44, -0.1), (0.2, waist - 0.02, -0.14), 0.022, DOOR_GILT)
        return
    for s in (-1, 1):
        r.part("sphere", 0.0, waist + 0.38, s * 0.24, 0.2, 0.24, 0.2, _dim(cloth, 1.12))
        _bar(r, (0.0, waist + 0.3, s * 0.28), (0.1, waist - 0.08, s * 0.32), 0.09, cloth)
        r.part("sphere", 0.1, waist - 0.12, s * 0.32, 0.13, 0.12, 0.13, LINEN)
    if style == "court":
        r.part("cube", 0.17, waist + 0.2, 0, 0.02, 0.36, 0.12, DOOR_GILT_WORN)  # the stomacher
        r.part("cube", 0.32, 0.68, 0, 0.04, 0.96, 0.22, LINEN, rz=0.31)
        r.part("sphere", 0.17, waist + 0.4, 0, 0.06, 0.06, 0.06, (150, 62, 66))
        return
    for k, turn in enumerate((0.3, 1.5, 2.7)):  # web drawn over it from collar to floor
        with r.at(0, 0, 0, ry=turn):
            web_card(r, 0.4, 0.8, 0, 1.5, 1.0, tex="web_rag", rgb=SILK if k % 2 else SILK_OLD)
    for s in (-1, 1):
        _bar(r, (0, waist + 0.6, 0), (0.5, 0.02, s * 0.6), 0.012, SILK)


def great_loom(r, seed):
    """A tapestry loom as tall as a door, a weaver's bench drawn up to it: the warp strung white from beam
    to beam and, as high as the weaver got, wine cloth in a gilt border with a rose and its eight thorned
    stems worked in it, the top of it still ragged. The shuttle is in the shed."""
    for z in (-0.86, 0.86):
        r.part("cube", -0.2, 1.2, z, 0.16, 2.4, 0.14, WALNUT, tex="wood_plank")
        r.part("cube", -0.1, 0.07, z, 0.9, 0.14, 0.18, OAK_DARK, tex="wood_plank")
        _bar(r, (0.28, 0.12, z), (-0.18, 0.9, z), 0.09, OAK_DARK)
        r.part("sphere", -0.2, 2.46, z, 0.18, 0.18, 0.18, DOOR_GILT_WORN)
    for y, w in ((2.26, 0.22), (0.4, 0.22)):  # the two beams, cloth wound on the lower
        r.part("cyl", -0.2, y, 0, w, 1.82, w, WALNUT if y > 1 else VELVET, rx=math.pi / 2)
    x = -0.12
    for k in range(19):
        r.part("cube", x, 1.34, (k - 9) * 0.08, 0.012, 1.8, 0.014, SILK)
    top = 1.42
    r.part("cube", x, (0.42 + top) / 2, 0, 0.03, top - 0.42, 1.5, VELVET)  # what is woven
    for k in range(8):  # its ragged edge, some wefts beaten up further than others
        r.part("cube", x, top + 0.03, (k - 3.5) * 0.187, 0.028, 0.06 + k * 5 % 4 * 0.04, 0.15,
               VELVET if k % 2 else VELVET_DARK)  # fmt: skip
    for s in (-1, 1):
        r.part("cube", x + 0.012, (0.42 + top) / 2, s * 0.68, 0.02, top - 0.42, 0.08, DOOR_GILT)
        r.part("cube", x + 0.012, (0.42 + top) / 2, s * 0.6, 0.02, top - 0.42, 0.03, IVORY)
    with r.at(x + 0.02, 0.96, 0):  # the rose
        for k in range(8):
            a = k * math.tau / 8 + math.tau / 16
            r.part("cube", 0, math.sin(a) * 0.3, math.cos(a) * 0.36, 0.012, 0.028, 0.4, (96, 112, 74),
                   rx=-math.atan2(math.sin(a) * 0.3, math.cos(a) * 0.36))  # fmt: skip
        for k, (size, rgb) in enumerate(((0.36, IVORY), (0.27, (168, 70, 72)), (0.13, DOOR_GILT))):
            r.part("cyl", 0.006 + k * 0.006, 0, 0, size, 0.014, size, rgb, rz=math.pi / 2)
    r.part("cube", x + 0.06, 1.72, 0, 0.05, 0.06, 1.66, OAK)  # the heddle bar and the reed
    r.part("cube", x + 0.08, 1.56, 0, 0.05, 0.05, 1.66, OAK_DARK)
    r.part("cube", x + 0.1, 1.62, 0.24, 0.06, 0.05, 0.3, DOOR_GILT)
    r.part("cube", 0.62, 0.48, 0, 0.32, 0.06, 1.2, WALNUT, tex="wood_plank")  # the bench
    for z in (-0.5, 0.5):
        r.part("cube", 0.62, 0.23, z, 0.26, 0.46, 0.07, OAK_DARK)
    r.part("cube", 0.62, 0.53, 0, 0.3, 0.05, 0.6, VELVET)
    web_card(r, x + 0.12, 1.96, 0.5 if seed % 2 else -0.5, 0.7, 0.7, tex="web_corner", rgb=SILK_OLD)


def spinning_wheel(r, seed):
    """A spinning wheel, its length along Z: the great wheel between two posts over a slanted bench on three
    legs, the treadle under it, a distaff dressed with a cloud of raw silk and the thread run between."""
    hub, size = (0, 0.86, -0.32), 0.46
    for k in range(16):  # the rim
        a = k * math.tau / 16
        r.part("cube", 0, hub[1] + math.sin(a) * size, hub[2] + math.cos(a) * size, 0.07, 0.06, 0.19, WALNUT,
               rx=math.pi / 2 - a)  # fmt: skip
    for k in range(10):
        a = k * math.tau / 10
        _bar(r, hub, (0, hub[1] + math.sin(a) * size, hub[2] + math.cos(a) * size), 0.026, OAK_SHELF)
    r.part("cyl", *hub, 0.14, 0.2, 0.14, DOOR_GILT_WORN, rz=math.pi / 2)
    for s in (-1, 1):
        _bar(r, (s * 0.11, 0.36, hub[2] + 0.04), (s * 0.11, hub[1] + 0.06, hub[2]), 0.055, WALNUT)
    r.part("cube", 0, 0.42, 0.08, 0.26, 0.07, 1.2, WALNUT, tex="wood_plank", rx=-0.2)  # the bench
    for x, z, y in ((0.16, -0.5, 0.3), (-0.16, -0.5, 0.3), (0, 0.58, 0.5)):
        _bar(r, (x * 0.5, y, z * 0.85), (x * 1.5, 0.0, z * 1.12), 0.06, WALNUT)
    r.part("cube", 0, 0.1, -0.1, 0.3, 0.03, 0.46, OAK, rx=0.12)  # the treadle, and its rod
    _bar(r, (0.1, 0.12, -0.3), (0.1, hub[1], hub[2]), 0.022, IRON)
    for z in (0.36, 0.56):  # the maidens, the flyer between them
        _bar(r, (0, 0.5, z), (0, 0.86, z), 0.05, WALNUT)
    r.part("cyl", 0, 0.8, 0.46, 0.1, 0.17, 0.1, SILK, rx=math.pi / 2)
    _bar(r, (0.0, hub[1] + size, hub[2]), (0, 0.85, 0.46), 0.012, SILK_DARK)  # its two drive cords
    _bar(r, (0.0, hub[1] - size, hub[2] + 0.04), (0, 0.75, 0.46), 0.012, SILK_DARK)
    _bar(r, (0, 0.5, 0.64), (0.04, 1.3, 0.7), 0.04, WALNUT)  # the distaff
    r.part("sphere", 0.04, 1.3, 0.7, 0.24, 0.44, 0.24, SILK)
    r.part("cone", 0.04, 1.54, 0.7, 0.14, 0.2, 0.14, SILK_OLD)
    r.part("cyl", 0.04, 1.26, 0.7, 0.25, 0.03, 0.25, (150, 62, 66))  # tied round with a ribbon
    _bar(r, (0.06, 1.12, 0.66), (0, 0.82, 0.46), 0.012, SILK)
    r.part(
        "frustum", 0.5, 0.13, 0.2 + seed % 2 * 0.1, 0.34, 0.26, 0.34, (116, 92, 58), rx=math.pi
    )  # its basket
    for k in range(3):
        a = k * math.tau / 3
        r.part("sphere", 0.5 + math.cos(a) * 0.08, 0.28, 0.2 + seed % 2 * 0.1 + math.sin(a) * 0.08, 0.15, 0.15,
               0.15, (SILK, CLOTHS[0], CLOTHS[3])[k])  # fmt: skip


def cutting_table(r, seed):
    """The long table cloth was cut on, its length along Z: a bolt of wine linen run out across it and over
    the front, paper patterns pinned down, great iron shears, chalk, reels and a tape."""
    top = 0.88
    r.part("cube", 0, top - 0.04, 0, 0.94, 0.08, 1.92, WALNUT, tex="wood_plank")
    r.part("cube", 0, top - 0.13, 0, 0.82, 0.1, 1.76, OAK_DARK)
    for x in (-0.36, 0.36):
        for z in (-0.82, 0.82):
            r.part("cyl", x, top / 2 - 0.06, z, 0.1, top - 0.12, 0.1, WALNUT)
            r.part("sphere", x, 0.36, z, 0.16, 0.2, 0.16, WALNUT)
    r.part("cube", 0.02, top + 0.012, -0.22, 0.96, 0.02, 0.9, GOWN_LINEN)  # the linen, over the front edge
    r.part("cube", 0.5, top - 0.2, -0.22, 0.025, 0.44, 0.9, GOWN_LINEN)
    for k in range(4):
        r.part(
            "cube",
            0.515,
            top - 0.22 - k % 2 * 0.03,
            -0.55 + k * 0.22,
            0.02,
            0.4,
            0.07,
            _dim(GOWN_LINEN, 0.75),
        )
    r.part("cyl", -0.36, top + 0.09, -0.22, 0.17, 1.0, 0.17, GOWN_LINEN, rx=math.pi / 2)  # the bolt
    for z in (-0.74, 0.3):
        r.part("cyl", -0.36, top + 0.09, z, 0.05, 0.06, 0.05, OAK, rx=math.pi / 2)
    for x, z, w, h, turn in ((0.12, -0.4, 0.4, 0.2, 0.2), (0.18, -0.02, 0.34, 0.24, -0.3)):  # the patterns
        r.part("cube", x, top + 0.028, z, w, 0.008, h, (214, 204, 172), ry=turn)
        r.part("cube", x, top + 0.036, z, w * 0.8, 0.004, 0.012, (112, 60, 62), ry=turn)
    with r.at(0.14, top + 0.04, 0.46, ry=0.5):  # the shears
        for s in (-1, 1):
            _bar(r, (0, 0, 0), (0.3, 0, s * 0.05), 0.035, (150, 150, 156))
            _bar(r, (0, 0, 0), (-0.14, 0, s * 0.07), 0.03, IRON)
            with r.at(-0.2, 0, s * 0.09):
                _ring(r, 0, 0.055, 0.025, 0.02, IRON, n=6)
        r.part("sphere", 0, 0.015, 0, 0.04, 0.03, 0.04, BRASS)
    for k in range(4):  # reels of thread
        x, z = -0.3 + k % 2 * 0.15, 0.56 + k // 2 * 0.16
        r.part("cyl", x, top + 0.07, z, 0.08, 0.11, 0.08, CLOTHS[(k + seed) % len(CLOTHS)])
        for y in (0.012, 0.13):
            r.part("cyl", x, top + y, z, 0.1, 0.02, 0.1, OAK)
    r.part("cube", 0.3, top + 0.01, 0.8, 0.5, 0.012, 0.03, DOOR_GILT, ry=0.15)  # the tape, off its end
    r.part("sphere", 0.02, top + 0.04, 0.76, 0.13, 0.09, 0.13, VELVET)  # the pincushion
    r.part(
        "cube", -0.02, 0.3, 0, 0.7, 0.04, 1.66, OAK, tex="wood_plank"
    )  # the shelf under, cloth folded on it
    for k in range(3):
        for n in range(2 + k % 2):
            r.part(
                "cube", 0.02, 0.36 + n * 0.08, (k - 1) * 0.5, 0.5, 0.075, 0.4, CLOTHS[(k * 2 + n + seed) % 6]
            )


def cloth_shelves(r, seed):
    """Her stock of cloth, against the wall at local -X: an oak press with its doors off, bolts racked end
    out, lengths folded on the shelves under them and reels of thread along the top, in every colour the
    court wore; a spider has had one corner of it."""
    x, deep, wide, tall = -0.7, 0.54, 1.8, 2.3
    r.part("cube", -0.96, tall / 2, 0, 0.04, tall, wide, _dim(OAK, 0.8), tex="wood_plank")
    for s in (-1, 1):
        r.part("cube", x, tall / 2, s * wide / 2, deep, tall, 0.07, OAK_SHELF, tex="wood_plank")
    r.part("cube", x, 0.06, 0, deep, 0.12, wide, OAK_SHELF, tex="wood_plank")
    r.part("cube", x, tall + 0.04, 0, deep + 0.1, 0.09, wide + 0.16, OAK_SHELF, tex="wood_plank")
    r.part("cube", x + deep / 2 + 0.03, tall - 0.04, 0, 0.03, 0.06, wide, DOOR_GILT_WORN)
    _crown(r, x + deep / 2 + 0.04, tall + 0.2, 0.36)
    for y in (0.62, 1.14, 1.86):
        r.part("cube", x, y, 0, deep, 0.05, wide - 0.05, OAK_SHELF, tex="wood_plank")
    for row in range(3):  # bolts, racked in a stack
        n = 7 - row
        for k in range(n):
            rgb = CLOTHS[(k * 5 + row * 2 + seed) % 6]
            y, z = 1.27 + row * 0.185, (k - (n - 1) / 2) * 0.235
            r.part(
                "cyl", x + 0.02 + (k + row) % 3 * 0.02, y, z, 0.215, deep - 0.06, 0.215, rgb, rz=math.pi / 2
            )
            r.part("cyl", x + 0.035 + (k + row) % 3 * 0.02, y, z, 0.12, deep - 0.06, 0.12, _dim(rgb, 0.7),
                   rz=math.pi / 2)  # fmt: skip
            r.part(
                "cyl",
                x + 0.05 + (k + row) % 3 * 0.02,
                y,
                z,
                0.05,
                deep - 0.06,
                0.05,
                OAK_DARK,
                rz=math.pi / 2,
            )
    for base, most in ((0.645, 5), (0.12, 5)):  # folded lengths
        for k in range(4):
            for n in range(most - (k * 3 + seed) % 3):
                r.part("cube", x + (n * 7 + k) % 3 * 0.015, base + 0.04 + n * 0.082, (k - 1.5) * 0.43, deep - 0.08,
                       0.076, 0.39, CLOTHS[(k * 2 + n * 3 + seed) % 6])  # fmt: skip
    for k in range(8):  # reels
        r.part("cyl", x + 0.12, 1.96, (k - 3.5) * 0.2, 0.11, 0.14, 0.11, CLOTHS[(k + seed) % 6])
        r.part("cyl", x + 0.12, 2.04, (k - 3.5) * 0.2, 0.13, 0.02, 0.13, OAK)
    s = 1 if seed % 2 else -1
    web_card(r, x + deep / 2 + 0.05, tall - 0.42, s * 0.5, 0.9, 0.8, tex="web_rag", rgb=SILK_OLD)


# --- the chapel's little altar ------------------------------------------------------------------------

SHRINE_STONE = (190, 194, 200)  # Lyra's pale moonstone, carried here from Vesperholm
SHRINE_STONE_DARK = (124, 130, 144)
SHRINE_SILVER = (170, 176, 190)
SHRINE_HALO = (150, 164, 204)
SHRINE_CANDLES = (
    (0.42, 1.27, -0.6),
    (0.42, 1.21, 0.62),
    (0.2, 1.33, -0.74),
    (0.2, 1.29, 0.74),
)  # flames' feet


def lyra_shrine(r, seed):
    """A little altar to Lyra the Embracer, newer than the chapel round it, its back to the wall at -X: one
    step, a plain block of pale stone under clean linen, and on it the old god no bigger than a child,
    faceless, her six arms out under a thin silver halo. Two more arms have been bound on her in silk."""
    stone, dark = SHRINE_STONE, SHRINE_STONE_DARK
    r.part("cube", -0.1, 0.07, 0, 1.6, 0.14, 1.9, dark, tex="moonstone")
    r.part("cube", -0.2, 0.6, 0, 0.9, 0.92, 1.5, stone, tex="moonstone")
    r.part("cube", -0.2, 1.09, 0, 1.02, 0.09, 1.66, _dim(stone, 1.08), tex="moonstone")
    r.part("cube", -0.2, 1.14, 0, 1.04, 0.02, 0.62, LINEN)  # the linen, down over its face
    r.part("cube", 0.325, 0.82, 0, 0.02, 0.64, 0.62, LINEN)
    r.part("cube", 0.33, 0.52, 0, 0.022, 0.05, 0.62, SHRINE_SILVER)
    for k in range(3):  # an open hand worked on it, plainly
        r.part("cube", 0.34, 0.98, (k - 1) * 0.06, 0.012, 0.14, 0.035, SHRINE_SILVER)
    r.part("cube", 0.34, 0.86, 0, 0.012, 0.12, 0.17, SHRINE_SILVER)
    for s in (-1, 1):
        _bar(r, (0.34, 0.85, s * 0.08), (0.34, 0.95, s * 0.14), 0.03, SHRINE_SILVER)
    with r.at(-0.36, 1.14, 0):  # her
        r.part("cube", 0, 0.06, 0, 0.44, 0.12, 0.56, dark, tex="moonstone")
        r.part("cone", 0, 0.6, 0, 0.46, 1.04, 0.52, stone, tex="moonstone")
        for y in (0.28, 0.6):
            r.part("cyl", 0, y, 0, 0.42 - y * 0.34, 0.03, 0.47 - y * 0.36, SHRINE_SILVER)
        r.part("sphere", 0, 1.0, 0, 0.24, 0.24, 0.42, stone)
        with r.at(0.04, 1.26, 0, rz=-0.2):  # the blank head, bowed
            r.part("sphere", 0, 0, 0, 0.22, 0.29, 0.22, stone)
            r.part("cube", 0.07, -0.02, 0, 0.06, 0.17, 0.13, _dim(stone, 1.06))
        for s in (-1, 1):
            for k in range(3):
                at = (0.03, 1.06 - k * 0.11, s * 0.17)
                elbow = (0.14 + 0.05 * k, 1.04 - k * 0.15, s * (0.38 - 0.05 * k))
                palm = (0.3 + 0.07 * k, 1.16 - k * 0.2, s * (0.5 - 0.12 * k))
                _bar(r, at, elbow, 0.075, stone)
                _bar(r, elbow, palm, 0.06, stone)
                r.part("cube", palm[0] + 0.03, palm[1] + 0.02, palm[2], 0.12, 0.035, 0.1, _dim(stone, 1.06))
            # and the one bound on under them, a stick and a twist of silk for a hand
            _bar(r, (0.04, 0.72, s * 0.14), (0.16, 0.62, s * 0.42), 0.05, SILK_OLD)
            _bar(r, (0.16, 0.62, s * 0.42), (0.34, 0.76, s * 0.5), 0.04, SILK)
            r.part("sphere", 0.36, 0.78, s * 0.5, 0.09, 0.07, 0.08, SILK)
        for k in range(4):
            r.part(
                "cyl",
                0,
                0.66 + k * 0.035,
                0,
                0.27,
                0.014,
                0.32,
                SILK if k % 2 else SILK_DARK,
                rx=0.1 * (k - 1.5),
            )
    with r.at(-0.93, 2.42, 0):  # the halo on the wall behind her head
        for k in range(20):
            a = k * math.tau / 20
            r.part("cube", 0, math.sin(a) * 0.48, math.cos(a) * 0.48, 0.05, 0.05, 0.17, SHRINE_SILVER,
                   rx=math.pi / 2 - a)  # fmt: skip
            if k % 2 == 0:
                r.part(
                    "cube", 0, math.sin(a) * 0.62, math.cos(a) * 0.62, 0.03, 0.035, 0.15, SHRINE_SILVER, rx=-a
                )
        r.part("cyl", -0.02, 0, 0, 0.9, 0.02, 0.9, SHRINE_HALO, rz=math.pi / 2, glow=True)
    for k, (x, y, z) in enumerate(SHRINE_CANDLES):  # candles, their flames live over them
        r.part("cyl", x, (1.14 + y) / 2 - 0.02, z, 0.075, y - 1.14, 0.075, TALLOW)
        r.part("cyl", x, 1.145, z, 0.14, 0.012, 0.13, _dim(TALLOW, 0.9))
        r.part("cube", x + 0.035, y - 0.06, z + 0.01 * k, 0.02, 0.08, 0.02, TALLOW)
    for k in range(5):  # roses laid before her, long dead
        z = (k - 2) * 0.1
        _bar(r, (0.0, 1.165, z * 0.6), (0.24, 1.165, z), 0.014, (84, 82, 50))
        r.part("sphere", 0.26, 1.18, z, 0.08, 0.07, 0.08, DEAD_PETALS[k % len(DEAD_PETALS)])
    r.part("cyl", 0.5, 0.17, -0.5, 0.26, 0.06, 0.26, SHRINE_SILVER)  # a bowl on the step
    r.part("cyl", 0.5, 0.2, -0.5, 0.21, 0.01, 0.21, (70, 78, 92))


def shrine_flames(r, t):
    """The candles burning on the little altar, drawn live over it."""
    for k, (x, y, z) in enumerate(SHRINE_CANDLES):
        _flame(r, x, y + 0.03, z, 0.075, t + k * 1.7)
