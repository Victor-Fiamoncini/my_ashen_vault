"""The Verdant Hollow's own models: the withy gate (`door model=withy`), the hollow's plain door; its meadow
grass and the roots through its ceilings; the two cast-stone bridges over the Greenwater; and the furniture of its earthen houses, the table, chair and shelf
that whoever lived there cut out of the wood round them. +X is forward, as in every model; a door blocks
movement along X and spans its tile along Z."""

import itertools
import math
import random

from ashen_vault.render import prison_models, sunken_models
from ashen_vault.render.parts import RUST, WHITE, _bar, _dim, _ease, _flame
from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE

WITHY_HALF = 0.74  # half the width of a withy gate's opening, post to post
WITHY_TOP = 2.45  # the underside of its lintel log
WITHY_SWING = 1.62  # how far its leaf swings open (radians), back against the passage's wall
WITHY_BAR_LIFT = 0.3  # the part of `open_t` spent lifting the bar before the leaf moves
STAKE = (112, 88, 62)  # the hurdle's stakes, peeled pale where the bark is gone
WITHY = (92, 104, 52)  # green withies woven through them
LASHING = (70, 84, 40)  # vine bound round the joints
POST = (86, 66, 46)  # the bark-clad posts and lintel
MOSS = (64, 98, 44)
VINE = (54, 96, 40)
VINE_LEAF = (76, 128, 52)
FUNGUS_CAP = (150, 120, 84)
FUNGUS_GLOW = (90, 230, 210)


def withy_gate(r, open_t, frame, bar=0, wall_tex="cliff_rock", t=0.0):
    """The Verdant Hollow's plain door (`door model=withy`): a hurdle of sharpened sapling stakes woven
    through with green withies and lashed with vine, hung on rope loops between two bark-clad log posts
    under a lintel log, moss along the lintel, vines hanging over the opening and teal shelf fungus
    glowing up one post. The passage's own wall (`wall_tex`) fills the jambs and the opening over the
    lintel up to `frame`. It blocks movement along X. A one-way door (`bar` +1 or -1: the side, along
    X, its bar is on) has a stripped branch laid across the doorway in two forked crooks there;
    opening, the bar first swings up on its lashing and then the leaf swings away from that side."""
    half, top = WITHY_HALF, WITHY_TOP
    frame = max(frame, top + 0.4)
    jamb = 1.0 - half  # from the post's face out to the tile's edge
    for z in (-1, 1):
        r.part("cube", 0, frame / 2, z * (1.0 - jamb / 2), 0.5, frame, jamb, WHITE, tex=wall_tex)
        r.part("cyl", 0, (top + 0.3) / 2, z * (half + 0.1), 0.3, top + 0.3, 0.3, POST, tex="bark")  # post
    with r.at(0, top + 0.16, 0, rx=math.pi / 2):  # the lintel log, its ends sunk in the wall
        r.part("cyl", 0, 0, 0, 0.34, 2.0, 0.34, POST, tex="bark")
    if frame > top + 0.32:  # the wall over it, up to the ceiling
        r.part("cube", 0, (top + 0.32 + frame) / 2, 0, 0.4, frame - top - 0.32, 2 * half, WHITE, tex=wall_tex)
    for z, d in ((-0.5, 0.5), (0.15, 0.62), (0.7, 0.42)):  # moss on the lintel
        r.part("sphere", 0, top + 0.3, z, 0.42, 0.16, d, MOSS)
    for k in range(6):  # vines hanging over the opening, stirring
        z = -0.62 + k * 0.25
        length = 0.3 + (k * 37 % 5) * 0.12
        sway = math.sin(t * 1.2 + k * 1.7) * 0.03
        for x in (-0.14, 0.14):
            r.part("cube", x, top - length / 2, z + sway, 0.03, length, 0.04, VINE)
        r.part("cube", 0.14 if k % 2 else -0.14, top - length, z + sway, 0.08, 0.1, 0.12, VINE_LEAF)
    pulse = 1 + math.sin(t * 0.9) * 0.08
    for k, y in enumerate((0.6, 1.0, 1.35)):  # shelf fungus up the post on the hinge side
        w = 0.28 - k * 0.05
        for x in (-1, 1):
            r.part("sphere", x * 0.16, y, -half - 0.1, w, 0.08, w, FUNGUS_CAP)
            r.part("cyl", x * 0.16, y - 0.04, -half - 0.1, w * 0.8 * pulse, 0.02, w * 0.8 * pulse,
                   FUNGUS_GLOW, glow=True)  # fmt: skip
    r.part("cube", 0, 0.02, 0, 0.5, 0.04, 2 * half, _dim(POST, 0.7), tex="bark")  # the trodden sill log
    k = min(max(open_t, 0.0), 1.0)
    lift = min(k / WITHY_BAR_LIFT, 1.0)
    swing = _ease(max(k - WITHY_BAR_LIFT, 0.0) / (1 - WITHY_BAR_LIFT))
    away = -1 if bar > 0 else 1  # the leaf swings away from the bar, into the far side's passage
    for y in (0.45, top - 0.45):  # the rope loops it hangs on, round the post
        r.part("cyl", 0, y, -half + 0.02, 0.14, 0.08, 0.14, LASHING)
    with r.at(0, 0, -half + 0.05, ry=away * swing * WITHY_SWING):
        _withy_leaf(r, 2 * half - 0.1, top - 0.2)  # its points clear of the lintel
    if bar:  # the bar, lashed to the hinge-side crook, swinging up off the latch-side one
        x = bar * 0.2
        for z in (-1, 1):  # a forked crook on each post, its two tines
            for tilt in (-0.4, 0.4):
                r.part("cube", x, 1.18, z * (half - 0.02), 0.05, 0.26, 0.05, POST, rx=tilt)
        with r.at(x, 1.26, -half + 0.06, rx=-lift * 1.35):
            r.part("cyl", 0, 0, half - 0.06, 0.1, 2 * half - 0.08, 0.1, STAKE, tex="bark", rx=math.pi / 2)
            r.part("cyl", 0, 0, 0.08, 0.14, 0.1, 0.14, LASHING, rx=math.pi / 2)  # its lashing


def _withy_leaf(r, width, height):
    """A withy gate's leaf, hung at z = 0 and reaching out to +Z by `width`: two thick stiles and
    sharpened stakes between them, three withies woven in and out through the stakes, a brace on
    each face, vine lashed round the joints of the stiles and a sprig still in leaf here and there."""
    for z in (0.04, width - 0.04):  # the stiles
        r.part("cyl", 0, height / 2, z, 0.12, height, 0.12, _dim(STAKE, 0.85), tex="bark")
        r.part("cone", 0, height + 0.08, z, 0.12, 0.16, 0.12, STAKE)
    n = 6
    for i in range(n):  # the stakes, each a little taller or shorter, pointed
        z = (i + 1) * width / (n + 1)
        h = height - 0.12 + (i * 5 % 3) * 0.08
        r.part("cyl", 0, h / 2, z, 0.08, h, 0.08, STAKE if i % 2 else _dim(STAKE, 1.1), tex="bark")
        r.part("cone", 0, h + 0.06, z, 0.08, 0.12, 0.08, STAKE)
    for j, y in enumerate((0.4, 1.15, height - 0.35)):  # the withies, in front then behind
        x = 0.05 if j % 2 else -0.05
        r.part("cube", x, y, width / 2, 0.04, 0.09, width, WITHY)
        r.part("cube", -x, y + 0.1, width / 2, 0.04, 0.07, width, _dim(WITHY, 0.85))
        for z in (0.04, width - 0.04):  # vine lashed round the stiles there
            r.part("cube", 0, y + 0.05, z, 0.16, 0.12, 0.16, LASHING)
    brace = math.hypot(width - 0.2, height - 1.0)
    for face in (-1, 1):  # the braces, from the hinge's foot up to the latch
        r.part("cube", face * 0.07, height / 2, width / 2, 0.04, 0.08, brace, _dim(STAKE, 0.8),
               rx=-math.atan2(height - 1.0, width - 0.2))  # fmt: skip
    for z, y in ((width * 0.3, 1.6), (width * 0.75, 0.75), (width * 0.55, height - 0.1)):  # sprigs in leaf
        r.part("sphere", 0, y, z, 0.18, 0.12, 0.16, VINE_LEAF)


# Sickly, half-dead grass: dull olive blades with withered, straw-brown ones among them.
GRASS = ((66, 82, 44), (82, 92, 52), (54, 66, 38), (104, 96, 62))
GRASS_SEED = (118, 104, 74)  # a seed head gone to dry husk
GRASS_FLOWER = ((150, 142, 116), (116, 98, 110), (138, 118, 70))  # faded, wilting flowers


def _blades(r, x, z, count, height, seed, spread=0.5):
    """A tuft: thin tapering blades fanning out from one spot, each leaning its own way."""
    for k in range(count):
        a = k * 2.39 + seed
        lean = 0.15 + (k * 7 + seed) % 4 * 0.1
        h = height * (0.6 + (k * 5 + seed) % 5 * 0.1)
        with r.at(x + math.cos(a) * 0.04, 0, z + math.sin(a) * 0.04, ry=-a, rz=-lean * spread * 2):
            r.part("pyramid", 0, h / 2, 0, 0.1, h, 0.04, GRASS[(k + seed) % len(GRASS)])


def grass_tuft(r, seed):
    """Short meadow grass spread over its tile, in one of four looks: a few loose tufts, a dense
    clump with seed heads standing out of it, tufts and a sprinkle of small wild flowers, or a long
    swathe flattened one way, as if something passed through it."""
    look = (seed * 2654435761 >> 7) % 4
    spots = [
        (math.cos(k * 2.1 + seed) * (0.3 + k * 0.17), math.sin(k * 2.1 + seed) * (0.3 + k * 0.17))
        for k in range(5)
    ]
    if look == 0:  # loose tufts
        for k, (x, z) in enumerate(spots):
            _blades(r, x, z, 7, 0.65 + (k + seed) % 3 * 0.12, seed + k)
    elif look == 1:  # a dense clump and its seed heads
        _blades(r, 0.1, -0.1, 13, 0.85, seed, spread=0.4)
        for k in range(3):
            a = k * 2.1 + seed
            x, z = 0.1 + math.cos(a) * 0.1, -0.1 + math.sin(a) * 0.1
            with r.at(x, 0, z, ry=-a, rz=-0.12):
                r.part("cube", 0, 0.55, 0, 0.025, 1.1, 0.025, GRASS[1])
                r.part("sphere", 0, 1.14, 0, 0.05, 0.14, 0.05, GRASS_SEED)
        for x, z in spots[3:]:
            _blades(r, x, z, 6, 0.55, seed + 3)
    elif look == 2:  # tufts and wild flowers
        for k, (x, z) in enumerate(spots[:4]):
            _blades(r, x, z, 7, 0.6, seed + k)
        for k in range(6):
            a = k * 1.9 + seed
            d = 0.25 + k * 0.12
            h = 0.3 + (k + seed) % 3 * 0.08
            x, z = math.cos(a) * d, math.sin(a) * d
            r.part("cube", x, h / 2, z, 0.015, h, 0.015, GRASS[0])
            r.part("sphere", x, h, z, 0.1, 0.05, 0.1, GRASS_FLOWER[(k + seed) % len(GRASS_FLOWER)])
    else:  # a swathe, combed flat one way
        lay = seed * 0.9
        for k in range(6):
            x, z = (k - 2.5) * 0.3 * math.cos(lay), (k - 2) * 0.32 * math.sin(lay)
            with r.at(x, 0, z, ry=-lay):
                for j in range(4):
                    h = 0.55 + (j + k + seed) % 3 * 0.12
                    r.part(
                        "pyramid",
                        0.08,
                        h * 0.35,
                        (j - 1.5) * 0.08,
                        0.1,
                        h,
                        0.04,
                        GRASS[(j + k) % 4],
                        rz=-0.9,
                    )


ROOTS = ((112, 90, 64), (92, 72, 50), (128, 106, 78))  # creeping roots, dark with age
ROOT_TIP = (150, 130, 98)  # the young ends that hang
TWIG = (84, 64, 46)


def _hanging_root(r, rng, x, top, z, length):
    """One root hanging from the ceiling: three crooked lengths, thinning and paling, twigs off it."""
    rgb = rng.choice(ROOTS)
    a = (x, top, z)
    for k in range(3):
        b = (a[0] + rng.uniform(-0.09, 0.09), a[1] - length / 3, a[2] + rng.uniform(-0.09, 0.09))
        _bar(r, a, b, 0.055 - k * 0.014, ROOT_TIP if k == 2 else rgb)
        if k < 2 and length > 0.35:  # a bare twig forking off the joint
            turn = rng.uniform(0, math.tau)
            out = rng.uniform(0.12, 0.26)
            end = (b[0] + math.cos(turn) * out, b[1] - rng.uniform(-0.04, 0.12), b[2] + math.sin(turn) * out)
            _bar(r, b, end, 0.018, TWIG)
        a = b


def ceiling_roots(r, tuft, ceil_h):
    """One tile's share of the roots grown through a ceiling (`world/ceiling_roots.py`): thick ones
    from each edge they cross meet in a knot near the middle, those over a wall creeping a little way
    down it, with twigs splayed flat against the ceiling between them and roots hanging below."""
    rng = random.Random(tuft.seed)
    top = ceil_h - 0.03
    knot = (rng.uniform(-0.35, 0.35), top, rng.uniform(-0.35, 0.35))
    spots = [knot]
    for x, z in (*tuft.links, *tuft.walls):
        rgb = rng.choice(ROOTS)
        bend = (
            (x + knot[0]) / 2 + rng.uniform(-0.2, 0.2),
            top - rng.uniform(0, 0.05),
            (z + knot[2]) / 2 + rng.uniform(-0.2, 0.2),
        )
        _bar(r, (x, top, z), bend, 0.1, rgb)
        _bar(r, bend, knot, 0.08, rgb)
        spots.append(bend)
        turn = rng.uniform(0, math.tau)
        out = rng.uniform(0.3, 0.5)
        tip = [
            max(-0.95, min(0.95, v)) for v in (bend[0] + math.cos(turn) * out, bend[2] + math.sin(turn) * out)
        ]
        _bar(r, bend, (tip[0], top, tip[1]), 0.035, TWIG)  # a twig along the ceiling
    for x, z in tuft.walls:  # down the wall's face from where it broke in
        along = rng.uniform(-0.2, 0.2)
        dx, dz = (0.0, along) if abs(x) > abs(z) else (along, 0.0)
        drop = rng.uniform(0.3, 0.8)
        mid = (x * 0.98 + dx, top - drop * 0.6, z * 0.98 + dz)
        _bar(r, (x * 0.98, top, z * 0.98), mid, 0.07, ROOTS[1])
        _bar(r, mid, (x * 0.98 - dx * 0.5, top - drop, z * 0.98 - dz * 0.5), 0.04, ROOTS[0])
    for k in range(rng.randint(3, 6)):
        x, _, z = spots[k % len(spots)]
        x = max(-0.85, min(0.85, x + rng.uniform(-0.25, 0.25)))
        z = max(-0.85, min(0.85, z + rng.uniform(-0.25, 0.25)))
        _hanging_root(r, rng, x, top, z, tuft.hang * rng.uniform(0.4, 1.0))


# --- the bridges over the Greenwater ------------------------------------------------------------------
# The ancients' cast stone (`cast_stone`, `cast_deck`), the wood long since grown over it. What grows on
# it or has broken off it is for show: the deck you walk on is the whole tile, flat.

CAST = (236, 238, 222)  # tints the cast stone's textures
CAST_DARK = (176, 182, 160)
CAST_WET = (158, 172, 136)  # the piers below the river's high mark
IVY = (214, 240, 176)  # tints `vine_wall`, the ivy hanging in sheets
FERN = ((70, 108, 44), (88, 124, 52), (58, 92, 42))
SPAN_DECK = 0.9  # metres of cast stone under the Old Span's paving, down to its arches' crowns
SPAN_ARCH = 2.6  # metres from an arch's crown down to where it springs from its piers
SPAN_PIER = 0.8  # metres a pier stands along the span
SPAN_SLICES = 5  # strips of walling each tile's arch is cast in, along the span
PARAPET = 0.8  # how high the Old Span's parapet stands where it is whole
WET_MARK = 2.2  # metres up a pier the river stains it
LIFT = 2.0  # metres of a pier cast at a time
SLAB = 0.34  # how thick the Low Span's slabs are


def _fern(r, x, y, z, size, seed):
    """A fern: long fronds arching out from one crown, each a stem of two lengths, its tip drooping."""
    for k in range(6):
        a = k * math.tau / 6 + seed * 0.7
        reach = size * (0.75 + (k * 5 + seed) % 4 * 0.12)
        rgb = FERN[(k + seed) % len(FERN)]
        with r.at(x, y, z, ry=-a):
            r.part("pyramid", reach * 0.3, size * 0.32, 0, 0.16 * size, reach * 0.95, 0.03, rgb, rz=-0.75)
            r.part("pyramid", reach * 0.72, size * 0.5, 0, 0.2 * size, reach * 0.7, 0.02, _dim(rgb, 1.15),
                   rz=-1.75)  # fmt: skip


def _ivy(r, rng, x, y, z, drop, wide, out=1):
    """A sheet of ivy hanging `drop` metres down a face turned to local X by `out` (+1 or -1), ragged at
    its foot, sprigs standing off it."""
    lengths = 3
    for k in range(lengths):
        d = drop * (1.0 if k == 1 else rng.uniform(0.45, 0.85))
        dz = (k - 1) * wide / lengths
        r.part("cube", x + out * 0.03, y - d / 2, z + dz, 0.05 + k * 0.012, d, wide / lengths + 0.04, IVY,
               tex="vine_wall")  # fmt: skip
        for _ in range(2):
            r.part("sphere", x + out * 0.08, y - d * rng.uniform(0.1, 0.95), z + dz + rng.uniform(-0.1, 0.1),
                   0.12, 0.14, 0.2, rng.choice((VINE, VINE_LEAF)))  # fmt: skip


def _rebar(r, rng, x, y, z, height):
    """A rusted iron rod left standing out of broken cast stone, bent as it was when it broke."""
    a = (x, y, z)
    for k in range(2):
        b = (a[0] + rng.uniform(-0.12, 0.12), a[1] + height / 2, a[2] + rng.uniform(-0.16, 0.16))
        _bar(r, a, b, 0.035, RUST if k else _dim(RUST, 0.8))
        a = b


def _deck_crack(r, rng, x0, z0, x1, z1, wide=0.05):
    """A crack run crookedly across a deck, grass finding its way up through it here and there."""
    n = 5
    a = (x0, z0)
    for k in range(1, n + 1):
        u = k / n
        bend = 0.0 if k == n else 0.18
        b = (x0 + (x1 - x0) * u + rng.uniform(-bend, bend), z0 + (z1 - z0) * u + rng.uniform(-bend, bend))
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        r.part("cube", (a[0] + b[0]) / 2, 0.004, (a[1] + b[1]) / 2, length + wide, 0.02, wide, (34, 34, 28),
               ry=-math.atan2(b[1] - a[1], b[0] - a[0]))  # fmt: skip
        if rng.random() < 0.4:
            _blades(r, *b, 4, 0.2, k)
        a = b


def _parapet(r, rng, side, look):
    """One tile of the Old Span's parapet along its `side` (-1 or +1 of local X): "whole", a low cast
    wall under its coping; "worn", its top crumbled away in steps; "broken", gone but for a stump at
    each end, the iron that ran through it bent and rusting, its rubble on the deck."""
    h = T / 2
    x = side * (h - 0.2)
    if look == "whole":
        r.part("cube", x, PARAPET / 2, 0, 0.36, PARAPET, T, CAST, tex="cast_stone")
        r.part("cube", x, PARAPET + 0.04, 0, 0.48, 0.12, T + 0.01, CAST_DARK, tex="cast_stone")
        for _ in range(2):  # moss in cushions along the coping
            r.part("sphere", x, PARAPET + 0.1, rng.uniform(-0.8, 0.8), 0.4, 0.1, rng.uniform(0.3, 0.6), MOSS)
        return
    n = 4
    stand = [rng.uniform(0.4, 0.78) for _ in range(n)]
    if look == "broken":
        stand = [rng.uniform(0.5, 0.7), 0.12, 0.08, rng.uniform(0.35, 0.6)]
    for k, top in enumerate(stand):
        z = -h + T * (k + 0.5) / n
        r.part("cube", x, top / 2, z, 0.36, top, T / n + 0.01, CAST, tex="cast_stone")
        if top > 0.3:
            r.part("cube", x, top, z, 0.26, 0.14, T / n * 0.7, CAST_DARK, tex="cast_stone",
                   rx=rng.uniform(-0.3, 0.3), ry=rng.uniform(-0.3, 0.3))  # fmt: skip
    if look == "worn":
        r.part("sphere", x, min(stand) + 0.05, rng.uniform(-0.6, 0.6), 0.38, 0.14, 0.5, MOSS)
        return
    for _ in range(3):
        _rebar(r, rng, x, 0.05, rng.uniform(-0.45, 0.45), rng.uniform(0.35, 0.7))
    for _ in range(4):  # its rubble, small enough to step over
        s = rng.uniform(0.1, 0.24)
        r.part("cube", side * rng.uniform(0.35, 0.75), s * 0.3, rng.uniform(-0.7, 0.7), s, s * 0.7, s * 1.2,
               CAST_DARK, tex="cast_stone", ry=rng.uniform(0, 3), rz=rng.uniform(-0.3, 0.3))  # fmt: skip
    _fern(r, side * 0.72, 0.0, rng.uniform(-0.3, 0.3), 0.4, rng.randrange(9))


def _cast_lifts(r, x, y0, y1, z, w, d, rgb, ry=0.0):
    """A pier from `y0` up to `y1`, cast in lifts of about LIFT metres, so the print of its moulds keeps
    its size however tall it stands."""
    n = max(1, round((y1 - y0) / LIFT))
    lift = (y1 - y0) / n
    for k in range(n):
        give = 0.02 if k % 2 else 0.0  # no two moulds were quite of a size
        r.part("cube", x, y0 + lift * (k + 0.5), z, w - give, lift, d - give, rgb, tex="cast_stone", ry=ry)


def _span_pier(r, rng, z, depth):
    """One of the Old Span's piers, from its arches' springing down to the river `depth` metres under the
    deck: battered, a cutwater on each face, stained by the river about its foot, mushrooms on its head."""
    half = T / 2
    top = -0.12 - SPAN_DECK - SPAN_ARCH
    tall = depth + top
    _cast_lifts(r, 0, top - tall, top, z, T + 0.1, SPAN_PIER, CAST)
    r.part("cube", 0, top + 0.08, z, T + 0.34, 0.24, SPAN_PIER + 0.22, CAST_DARK, tex="cast_stone")  # its cap
    wet = top - tall  # the river's face
    r.part("cube", 0, wet + WET_MARK / 2, z, T + 0.3, WET_MARK, SPAN_PIER + 0.2, CAST_WET, tex="cast_stone")
    for side in (-1, 1):
        x = side * (half + 0.2)
        _cast_lifts(r, x, top - tall, top, z, 0.6, 0.5, CAST_DARK, ry=math.pi / 4)
        r.part("pyramid", x, top + 0.3, z, 0.62, 0.6, 0.62, CAST_DARK, tex="cast_stone", ry=math.pi / 4)
        r.part("cube", x, wet + WET_MARK / 2, z, 0.72, WET_MARK * 0.9, 0.62, CAST_WET, tex="cast_stone",
               ry=math.pi / 4)  # fmt: skip
        for k in range(3):  # shelf mushrooms up under the cap
            w = rng.uniform(0.16, 0.34)
            y = top - 0.25 - k * rng.uniform(0.25, 0.45)
            r.part("sphere", side * (half + 0.06), y, z + rng.uniform(-0.3, 0.3), w, 0.08, w, FUNGUS_CAP)
        r.part(
            "sphere", x, wet + 0.1, z, 1.1, 0.5, 0.9, (146, 208, 100), tex="leaf_litter"
        )  # weed and silt at its foot


def cast_span(r, span, seed):
    """One tile of the Verdant Hollow's Old Span (`bridge rise= model=cast`), its deck at y=0: arches of
    cast stone springing from piers that stand in the river `span.depth` metres down, a low parapet on
    its outer side (`span.sides`), worn or broken through in places and whole where the bridge meets the
    ground. Ivy hangs down its faces, roots have split its walls and run down them, and grass and ferns
    stand in the cracks of its deck. `span` is the tile's `terrain.BridgeSpan`."""
    rng = random.Random(seed * 7919 + 11)
    h = T / 2
    r.part("cube", 0, -0.06, 0, T, 0.12, T, CAST, tex="cast_deck")
    r.part("cube", 0, -0.12 - SPAN_DECK / 2, 0, T, SPAN_DECK, T, CAST, tex="cast_stone")
    u0, u1 = span.u
    step = T / SPAN_SLICES
    for i in range(SPAN_SLICES):  # the walling over the arch, deeper toward the piers it springs from
        u = u0 + (u1 - u0) * (i + 0.5) / SPAN_SLICES
        drop = SPAN_ARCH * (1 - math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2)))
        z = -h + step * (i + 0.5)
        foot = -0.12 - SPAN_DECK - drop
        if drop > 0.05:
            r.part("cube", 0, foot + drop / 2, z, T, drop, step + 0.01, _dim(CAST, 0.9), tex="cast_stone")
        for side in span.sides:  # the arch's ring, standing proud of the face and stepping round it
            r.part("cube", side * (h + 0.02), foot + 0.14, z, 0.12, 0.34, step + 0.06, CAST_DARK,
                   tex="cast_stone")  # fmt: skip
    for end in span.piers:
        _span_pier(r, rng, end * (h - SPAN_PIER / 2), span.depth)
    for side in span.sides:
        r.part(
            "cube", side * (h - 0.02), -0.2, 0, 0.2, 0.16, T, CAST_DARK, tex="cast_stone"
        )  # the string course
        look = "whole" if span.ends else rng.choice(("whole", "worn", "worn", "broken"))
        _parapet(r, rng, side, look)
        for end in span.ends:  # a squat block closing the parapet where the bridge begins
            z = end * (h - 0.25)
            r.part("cube", side * (h - 0.2), 0.55, z, 0.56, 1.1, 0.5, CAST, tex="cast_stone")
            r.part("pyramid", side * (h - 0.2), 1.24, z, 0.6, 0.28, 0.54, CAST_DARK, tex="cast_stone")
        for _ in range(2):  # ivy down the face, from the parapet's foot
            _ivy(r, rng, side * (h + 0.08), rng.uniform(0.0, 0.5), rng.uniform(-0.7, 0.7),
                 rng.uniform(0.8, 3.0), rng.uniform(0.4, 0.9), side)  # fmt: skip
        if rng.random() < 0.6:  # a root over the wall and down, splitting it
            z = rng.uniform(-0.5, 0.5)
            at = (side * (h - 0.7), 0.04, z)
            for dx, y in ((0.36, 0.5), (0.7, PARAPET + 0.1), (0.86, 0.3), (0.82, -0.8), (0.84, -1.9)):
                z += rng.uniform(-0.16, 0.16)
                to = (side * (h - 0.7 + dx), y, z)
                _bar(r, at, to, 0.1 if y > -0.5 else 0.06, ROOTS[0])
                at = to
        for _ in range(2):  # grass and a fern along the parapet's foot, where the dirt has gathered
            x, z = side * rng.uniform(0.35, 0.55), rng.uniform(-0.8, 0.8)
            _blades(r, x, z, 6, rng.uniform(0.25, 0.45), rng.randrange(9))
        if rng.random() < 0.5:
            _fern(r, side * 0.5, 0.0, rng.uniform(-0.7, 0.7), rng.uniform(0.35, 0.55), rng.randrange(9))
    if rng.random() < 0.7:
        _deck_crack(r, rng, -h, rng.uniform(-0.7, 0.7), h, rng.uniform(-0.7, 0.7))


def low_span(r, i, n, depth, seed):
    """One tile of the Low Span (`bridge model=slab`), the `i`th of `n` from the bank along local +X, its
    deck at y=0: two thin slabs of cast stone, one from either end, meeting on a single pier that leans in
    the current `depth` metres below. It has no parapet, only a kerb knocked away in places, and the iron
    it was cast round shows rusting along its broken edge."""
    rng = random.Random(seed * 6151 + 5)
    h = T / 2
    r.part("cube", 0, -SLAB / 2, 0, T, SLAB, T - 0.1, CAST, tex="cast_deck")
    r.part("cube", 0, -SLAB - 0.1, 0, T, 0.2, 0.9, _dim(CAST, 0.8), tex="cast_stone")  # the rib beneath
    for side in (-1, 1):
        edge = side * (h - 0.05)
        r.part("cube", 0, -SLAB / 2, edge, T, SLAB + 0.04, 0.06, CAST_DARK, tex="cast_stone")
        for k in range(4):  # the kerb, a block of it gone now and then
            x = -h + T * (k + 0.5) / 4
            if rng.random() < 0.3:
                if rng.random() < 0.6:
                    _rebar(r, rng, x, 0.0, edge - side * 0.12, rng.uniform(0.2, 0.4))
                continue
            top = rng.uniform(0.12, 0.2)
            r.part("cube", x, top / 2, edge - side * 0.1, T / 4 - 0.03, top, 0.2, CAST, tex="cast_stone",
                   ry=rng.uniform(-0.05, 0.05))  # fmt: skip
        for _ in range(2):  # the edge broken away, its iron bare and drooping
            x = rng.uniform(-0.8, 0.8)
            _bar(r, (x, -0.16, edge), (x + rng.uniform(-0.2, 0.2), -rng.uniform(0.4, 0.7), edge + side * 0.14),
                 0.03, RUST)  # fmt: skip
        with r.at(rng.uniform(-0.5, 0.5), 0, 0, ry=-side * math.pi / 2):  # ivy and moss over the side
            _ivy(r, rng, h - 0.02, 0.02, 0, rng.uniform(0.5, 1.6), rng.uniform(0.4, 0.8))
        r.part("sphere", rng.uniform(-0.7, 0.7), 0.0, edge - side * 0.3, 0.7, 0.07, 0.4, MOSS)
        _blades(r, rng.uniform(-0.8, 0.8), edge - side * 0.28, 6, rng.uniform(0.2, 0.4), rng.randrange(9))
    _deck_crack(r, rng, rng.uniform(-0.7, 0.7), -h + 0.1, rng.uniform(-0.7, 0.7), h - 0.1)
    if i == n // 2:  # the joint between the slabs, and the pier they share, leaning downstream
        r.part("cube", -h, 0.006, 0, 0.1, 0.03, T - 0.1, (34, 34, 28))
        _fern(r, -h + 0.1, 0.0, rng.uniform(-0.5, 0.5), 0.4, 3)
        tall = depth - SLAB - 0.3
        r.part("cube", -h, -SLAB - 0.2, 0, 1.1, 0.4, T - 0.3, CAST_DARK, tex="cast_stone")  # its head
        with r.at(-h, -SLAB - 0.3, 0, rx=0.07):
            _cast_lifts(r, 0, -tall - 0.1, 0.1, 0, 0.7, 1.2, CAST)
            r.part("cube", 0, -tall + WET_MARK / 2, 0, 0.84, WET_MARK, 1.34, CAST_WET, tex="cast_stone")
            for side in (-1, 1):
                r.part("cube", 0, -tall * 0.35, side * 0.6, 0.5, tall * 0.7, 0.05, IVY, tex="vine_wall")
            r.part(
                "cube", 0.36, -tall * 0.4, 0.1, 0.02, tall * 0.4, 0.06, (40, 40, 34), rx=0.12
            )  # split down
            r.part("sphere", 0, -tall + 0.1, 0, 1.5, 0.6, 1.9, (146, 208, 100), tex="leaf_litter")
    if i in (0, n - 1):  # the corbel it rests on in the bank
        r.part("cube", -h + 0.2 if i == 0 else h - 0.2, -SLAB - 0.3, 0, 0.5, 0.6, T - 0.3, CAST_DARK,
               tex="cast_stone")  # fmt: skip


def broken_pier(r, top, seed):
    """The stump of an older bridge's pier, on a wall tile `top` metres over its floor: its broken head of
    jagged cast stone, rusted iron standing out of it, and the moss, ferns and ivy that have it now."""
    rng = random.Random(seed)
    half = T / 2
    for gx in range(3):
        for gz in range(3):
            x, z = (gx - 1) * 0.62, (gz - 1) * 0.62
            h = rng.uniform(0.15, 0.4) + (
                0.35 if gz == 0 else 0.0
            )  # highest at the back, broken off this way
            r.part("cube", x, top + h / 2 - 0.05, z, 0.6, h, 0.6, CAST if (gx + gz) % 2 else CAST_DARK,
                   tex="cast_stone", rx=rng.uniform(-0.2, 0.2), rz=rng.uniform(-0.2, 0.2))  # fmt: skip
    for _ in range(4):
        _rebar(r, rng, rng.uniform(-0.6, 0.6), top + 0.2, rng.uniform(-0.6, 0.3), rng.uniform(0.4, 0.8))
    for side in (-1, 1):
        _ivy(r, rng, side * half, top + 0.1, rng.uniform(-0.4, 0.4), top * rng.uniform(0.5, 0.9), 0.8, side)
    for _ in range(3):
        r.part("sphere", rng.uniform(-0.6, 0.6), top + 0.22, rng.uniform(-0.4, 0.7), 0.6, 0.16, 0.5,
               (146, 208, 100), tex="leaf_litter")  # fmt: skip
    _fern(r, 0.5, top + 0.25, 0.5, 0.5, 2)
    _fern(r, -0.55, top + 0.3, -0.2, 0.6, 5)
    with r.at(-0.2, top + 0.25, 0.6):
        _blades(r, 0, 0, 7, 0.4, 3)


# --- the old god on the Reed Islet ----------------------------------------------------------------

LEAFAGE = ((146, 208, 100), (118, 178, 84), (172, 218, 118))  # tint `canopy` and `leaf_litter`
BLOSSOM = ((226, 220, 196), (206, 196, 214))  # the fig's few pale flowers


def _creep(r, points, thick, rgb):
    """A root or stem through `points`, thinning toward its end."""
    n = len(points) - 1
    for k, (a, b) in enumerate(itertools.pairwise(points)):
        w = thick * (1 - 0.6 * k / n)
        _bar(r, a, b, w, rgb)
        if k:
            r.part("sphere", *a, w * 1.1, w * 1.1, w * 1.1, rgb)  # its joints never gape


def _trail(r, rng, x, y, z, drop):
    """A vine hanging free from (x, y, z), leaves down it."""
    n = max(2, int(drop / 0.5))
    a = (x, y, z)
    for k in range(n):
        b = (a[0] + rng.uniform(-0.06, 0.06), a[1] - drop / n, a[2] + rng.uniform(-0.06, 0.06))
        _bar(r, a, b, 0.045, VINE)
        r.part("sphere", b[0], b[1] + 0.1, b[2], 0.2, 0.16, 0.24, VINE_LEAF if k % 2 else VINE)
        a = b


def lyra_overgrown(r, seed):
    """A colossus of Lyra the Embracer (`prison_models.lyra_ruin`) that the jungle has had for longer than
    the old cities did (`lyra_statue model=overgrown`): a strangler fig has seeded itself behind her and
    stands over her head, its roots down her shoulders and wound round her robe to the ground. Ivy has
    taken her plinth, ferns the bowl in her lap, and vines trail from what arms she has left."""
    prison_models.lyra_ruin(r, seed)
    rng = random.Random(seed * 4409 + 3)
    for face in range(4):  # ivy in sheets down the plinth, and over its steps
        with r.at(0, 0, 0, ry=face * math.pi / 2):
            for z in (-0.65, 0.1, 0.7):
                if rng.random() < 0.8:
                    _ivy(r, rng, 1.04, 1.78, z + rng.uniform(-0.1, 0.1), rng.uniform(0.6, 1.5), 0.55)
            r.part(
                "sphere",
                1.1,
                0.82,
                rng.uniform(-0.6, 0.6),
                0.5,
                0.16,
                0.9,
                LEAFAGE[face % 3],
                tex="leaf_litter",
            )
            _fern(r, 1.25, 0.0, rng.uniform(-0.9, 0.9), rng.uniform(0.6, 0.95), rng.randrange(9))
    for face in range(4):  # it has her robe too: ivy down over her crossed legs, moss run down the stone
        reach = (0.84, 0.96, 1.08, 0.96)[face]  # how far each face of her legs stands from her middle
        with r.at(0, 0, 0, ry=face * math.pi / 2):
            for k in range(5):
                z = (k - 2) * 0.38 + rng.uniform(-0.06, 0.06)
                _ivy(r, rng, reach, 3.74, z, rng.uniform(0.5, 1.9), rng.uniform(0.3, 0.46))
            for z in (-0.6, 0.45):
                r.part("cube", reach + 0.015, 2.75, z, 0.02, 1.9, rng.uniform(0.3, 0.5), LEAFAGE[face % 3],
                       tex="leaf_litter")  # fmt: skip
    for z, drop in ((-0.62, 1.5), (-0.28, 0.7), (0.34, 1.1), (0.66, 1.7)):  # and down her breast
        _ivy(r, rng, 0.84, 7.3, z, drop, 0.34)
    _ivy(r, rng, 0.62, 8.5, 0.0, 0.5, 0.4)  # over her brow
    for turn, start in ((1.15, 0.5), (-1.3, 2.6)):  # two great roots wound up round her robe
        points = []
        for k in range(12):
            u = k / 11
            a = start + turn * math.tau * u
            reach = 1.45 - 0.35 * u if u < 0.45 else 1.29 - 0.62 * (u - 0.45) / 0.55
            points.append((math.cos(a) * reach, 0.05 + 6.0 * u, math.sin(a) * reach))
        _creep(r, points, 0.3, ROOTS[0] if turn > 0 else ROOTS[1])
    # The fig behind her: its trunk up her back, forking about her head, its crown over it.
    _creep(r, ((-1.15, 0.0, 0.25), (-1.1, 2.4, 0.05), (-0.95, 4.6, -0.2), (-0.75, 6.6, -0.1), (-0.6, 8.2, 0.1),
               (-0.4, 9.4, 0.2)), 0.62, ROOTS[2])  # fmt: skip
    for s in (-1, 1):
        _creep(
            r,
            ((-0.8, 6.4, 0), (-0.5, 7.5, s * 0.7), (-0.2, 8.6, s * 1.4), (0.1, 9.2, s * 2.0)),
            0.3,
            ROOTS[2],
        )
        # and its roots down over each shoulder to her lap
        _creep(r, ((-0.7, 7.2, s * 0.3), (0.0, 7.4, s * 0.55), (0.75, 6.9, s * 0.6), (0.85, 5.6, s * 0.5),
                   (0.9, 4.4, s * 0.75), (1.15, 3.0, s * 0.9), (1.1, 1.8, s * 0.95)), 0.24, ROOTS[s])  # fmt: skip
        r.part(
            "sphere", 0.1, 7.2, s * 0.72, 1.0, 0.3, 0.7, LEAFAGE[1], tex="leaf_litter"
        )  # moss on her shoulders
    for k in range(13):  # the crown
        a = k * 2.399
        reach = 0.4 + 0.5 * math.sqrt(k)
        y = 10.1 - reach * 0.42 + rng.uniform(-0.2, 0.2)
        size = rng.uniform(1.3, 1.9)
        at = (-0.35 + math.cos(a) * reach * 0.8, y, math.sin(a) * reach * 1.15)
        r.part("sphere", *at, size, size * 0.6, size, LEAFAGE[k % 3], tex="canopy")
        if k > 4:
            _trail(r, rng, at[0], y - size * 0.2, at[2], rng.uniform(0.8, 2.4))
        if k % 4 == 0:
            r.part("sphere", at[0] + 0.5, y - size * 0.2, at[2], 0.14, 0.12, 0.14, BLOSSOM[k % 2])
    for k in range(3):  # vines off her arms, wherever one is left to hang them on
        for side in (-1, 1):
            shoulder, elbow, _wrist = prison_models.lyra_arm_at(k, side)
            for (x, y, z), drop in ((shoulder, 0.9), (elbow, 1.8 - 0.3 * k)):
                if prison_models.lyra_arm_whole(seed, k, side, elbow=True) or (x, y, z) == shoulder:
                    _trail(r, rng, x, y, z, drop * rng.uniform(0.7, 1.2))
    _fern(r, 0.75, 4.0, 0.0, 1.0, 4)  # in the bowl in her lap
    _fern(r, 0.65, 3.95, 0.25, 0.7, 7)
    for k in range(5):  # shelf mushrooms up the fig's root
        w = rng.uniform(0.18, 0.36)
        r.part("sphere", -1.1 + 0.05 * k, 1.0 + k * 0.45, 0.35, w, 0.08, w, FUNGUS_CAP)


# --- the old road to the castle -------------------------------------------------------------------

FENCE_AT = 0.72  # how far toward the road its railing stands from its tile's middle
FENCE_HIGH = 1.24  # the top rail's height
FENCE_LOOKS = ("whole", "whole", "leaning", "broken", "swallowed")  # only the last still in leaf
FENCE_IRON = (52, 56, 50)  # wrought iron, its black gone green
HEDGE = ((104, 118, 74), (92, 104, 66), (122, 118, 78))  # tint `canopy`: half dead


def _hedge(r, rng, high):
    """What is left of the hedge behind the railing: a low bush or two and a tangle of dead brambles."""
    for k in range(2 if high > 1 else 1):
        size = rng.uniform(0.5, 0.75)
        top = high * rng.uniform(0.45, 0.6)
        r.part("sphere", rng.uniform(-0.6, 0.0), top * 0.4, (k - 0.5) * 0.9 + rng.uniform(-0.2, 0.2), size,
               top * 1.1, size, rng.choice(HEDGE), tex="canopy")  # fmt: skip
    for k in range(5):  # canes arching out of the dead roots
        a = (rng.uniform(-0.7, 0.1), 0.0, (k - 2) * 0.36 + rng.uniform(-0.15, 0.15))
        b = (a[0] + rng.uniform(-0.2, 0.3), high * rng.uniform(0.5, 0.95), a[2] + rng.uniform(-0.3, 0.3))
        _bar(r, a, b, 0.03, TWIG)
        _bar(r, b, (b[0] + 0.25, b[1] - 0.25, b[2] + rng.uniform(-0.3, 0.3)), 0.022, TWIG)


def _railing(r, rng, side, look):
    """Half a tile of iron railing from the pier at its middle out along `side` of Z: two rails and their
    spear-headed bars, some of them bent or gone."""
    start, end = 0.2, 1.0
    if look == "broken" and side > 0:  # fallen flat into the road's edge, all but a stub
        _bar(r, (0, 0.5, start), (0.05, 0.42, 0.5), 0.05, RUST)
        _bar(r, (0, 1.05, start), (0.1, 0.95, 0.42), 0.05, RUST)
        for k in range(3):
            _bar(r, (0.1, 0.04, 0.35 + k * 0.2), (0.24, 0.05, 0.5 + k * 0.16), 0.03, RUST)
        return
    with r.at(0, 0, 0, rz=-0.16 if look == "leaning" else 0.0):
        for y in (0.46, 1.06):
            r.part("cube", 0, y, side * (start + end) / 2, 0.05, 0.05, end - start, FENCE_IRON)
        for k in range(4):
            if look != "whole" and rng.random() < 0.2:
                continue
            z = side * (start + 0.1 + k * 0.2)
            bend = rng.uniform(-0.12, 0.12) if look != "whole" else 0.0
            rgb = RUST if rng.random() < 0.25 else FENCE_IRON
            r.part("cube", 0, 0.28 + FENCE_HIGH / 2 - 0.1, z, 0.03, FENCE_HIGH - 0.2, 0.03, rgb, rx=bend)
            r.part("pyramid", 0, FENCE_HIGH + 0.14, z - bend * 0.5, 0.06, 0.16, 0.06, rgb, rx=bend)


def noble_fence(r, seed, style=None):
    """One tile of the fence along the old road to Luciana's Castle, the road at local +X: a kerb and a
    pier of cast stone, wrought-iron railings out to either side of it, and behind them the dead tangle
    of its hedge, a little green still in it, over the rest of the tile. Its look is one of `FENCE_LOOKS` by `seed`; `style=pier` is a
    tall gate pier with a stone urn instead."""
    rng = random.Random(seed * 5381 + 7)
    if style == "pier":
        _gate_pier(r, rng)
        return
    look = FENCE_LOOKS[(seed * 2654435761 >> 16) % len(FENCE_LOOKS)]
    _hedge(r, rng, 1.5 if look == "swallowed" else 1.05)
    with r.at(FENCE_AT, 0, 0):
        r.part("cube", 0, 0.13, 0, 0.36, 0.26, T, CAST, tex="cast_stone")
        r.part("cube", 0, 0.28, 0, 0.26, 0.06, T, CAST_DARK, tex="cast_stone")
        with r.at(0, 0, 0, rx=0.05 if look == "leaning" else 0.0):
            top = 0.8 if look == "broken" else 1.36
            r.part("cube", 0, top / 2, 0, 0.38, top, 0.38, CAST, tex="cast_stone")
            if look == "broken":
                r.part("cube", 0.02, top, 0.03, 0.28, 0.14, 0.26, CAST_DARK, tex="cast_stone", rx=0.3, rz=0.2)
                _rebar(r, rng, 0, top, 0, 0.4)
            else:
                r.part("cube", 0, top + 0.04, 0, 0.5, 0.1, 0.5, CAST_DARK, tex="cast_stone")
                r.part("pyramid", 0, top + 0.19, 0, 0.42, 0.22, 0.42, CAST, tex="cast_stone")
            if rng.random() < 0.4:
                r.part("sphere", 0, top + 0.08, 0.08, 0.4, 0.07, 0.26, MOSS)
        for side in (-1, 1):
            _railing(r, rng, side, look)
        if look == "swallowed":  # ivy up the pier, and the hedge through the bars beside it
            _ivy(r, rng, 0.17, rng.uniform(0.9, 1.3), rng.uniform(-0.1, 0.1), 0.7, 0.3)
            r.part("sphere", 0.0, 0.5, 0.6, 0.4, 0.7, 0.55, rng.choice(HEDGE), tex="canopy")
        if rng.random() < 0.5:
            _blades(r, 0.2, rng.uniform(-0.8, 0.8), 4, rng.uniform(0.2, 0.35), rng.randrange(9))
    if look == "broken":  # its head lies where it fell
        r.part(
            "cube", FENCE_AT + 0.1, 0.36, -0.55, 0.32, 0.24, 0.36, CAST_DARK, tex="cast_stone", ry=0.5, rz=0.4
        )


def _gate_pier(r, rng):
    """A gate pier where the road turns or comes to the castle's grounds: cast stone on a stepped foot, a
    panel sunk in each face and an urn on its head, whose roses died in it; ivy up one face."""
    r.part("cube", 0, 0.15, 0, 1.5, 0.3, 1.5, CAST_DARK, tex="cast_stone")
    r.part("cube", 0, 0.4, 0, 1.24, 0.24, 1.24, CAST, tex="cast_stone")
    r.part("cube", 0, 1.5, 0, 1.0, 2.0, 1.0, CAST, tex="cast_stone")
    for face in range(4):
        with r.at(0, 0, 0, ry=face * math.pi / 2):
            r.part("cube", 0.505, 1.5, 0, 0.02, 1.4, 0.64, _dim(CAST_DARK, 0.8), tex="cast_stone")
            if face == 0:
                _ivy(r, rng, 0.52, 2.5, rng.uniform(-0.25, 0.25), rng.uniform(0.9, 1.6), 0.45)
            elif face == 2:
                _fern(r, 0.8, 0.0, rng.uniform(-0.6, 0.6), 0.45, rng.randrange(9))
    r.part("cube", 0, 2.56, 0, 1.24, 0.14, 1.24, CAST_DARK, tex="cast_stone")
    r.part("cube", 0, 2.7, 0, 1.06, 0.14, 1.06, CAST, tex="cast_stone")
    r.part("cyl", 0, 2.86, 0, 0.3, 0.2, 0.3, CAST_DARK, tex="cast_stone")  # the urn
    with r.at(0, 3.16, 0, rx=math.pi):
        r.part("cone", 0, 0.0, 0, 0.8, 0.6, 0.8, CAST, tex="cast_stone")
    r.part("cyl", 0, 3.42, 0, 0.86, 0.1, 0.86, CAST_DARK, tex="cast_stone")
    r.part("cyl", 0, 3.47, 0, 0.72, 0.04, 0.72, _dim(TWIG, 0.6))  # the earth in it, and the dead canes
    for k in range(7):
        a = k * 0.9 + 0.4
        b = (math.cos(a) * 0.4, 3.47 + rng.uniform(0.35, 0.7), math.sin(a) * 0.4)
        _bar(r, (math.cos(a) * 0.12, 3.47, math.sin(a) * 0.12), b, 0.035, TWIG)
        _bar(r, b, (b[0] * 1.5, b[1] - 0.16, b[2] * 1.5), 0.025, TWIG)
    _trail(r, rng, 0.38, 3.45, 0.26, rng.uniform(0.6, 1.0))


def paving_growth(r, seed):
    """What has broken up a tile of the old road: cracks with grass in them, and by `seed` a root heaved
    across it, a slab tipped up on one, or leaf mould with ferns in it. All low enough to walk over."""
    rng = random.Random(seed * 3571 + 13)
    h = T / 2
    _deck_crack(r, rng, -h, rng.uniform(-0.7, 0.7), h, rng.uniform(-0.7, 0.7))
    look = seed % 3
    if look == 0:
        z = rng.uniform(-0.4, 0.4)
        for s in (-1, 1):
            points = [
                (s * h * k / 3, 0.03 if k else 0.07, z + rng.uniform(-0.25, 0.25) * k) for k in range(4)
            ]
            _creep(r, points, 0.15, ROOTS[0])
    elif look == 1:
        with r.at(rng.uniform(-0.3, 0.3), 0.0, rng.uniform(-0.3, 0.3), ry=rng.uniform(0, 3), rz=0.1):
            r.part("cube", 0, 0.02, 0, 0.9, 0.1, 0.9, CAST, tex="cast_stone")
            _blades(r, 0.5, 0.1, 5, 0.3, 3)
    else:
        for _ in range(3):
            r.part("sphere", rng.uniform(-0.6, 0.6), 0.0, rng.uniform(-0.6, 0.6), 0.9, 0.09, 0.7,
                   rng.choice(LEAFAGE), tex="leaf_litter")  # fmt: skip
        _fern(r, rng.uniform(-0.5, 0.5), 0.0, rng.uniform(-0.5, 0.5), 0.45, seed % 9)
    r.part("sphere", rng.uniform(-0.6, 0.6), 0.0, rng.uniform(-0.6, 0.6), 0.6, 0.06, 0.5, MOSS)
    for _ in range(3):
        _blades(
            r, rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), 5, rng.uniform(0.15, 0.32), rng.randrange(9)
        )


# --- the gorge's cliffs ------------------------------------------------------------------------------
# What grows on them (`world/gorge_dressing.py`): local +X out of the rock, whose face is x = 0, the
# origin at the river's level and `height` metres of cliff over it.

GORGE_CRACK = ((14, 18, 12), (52, 56, 42), (60, 92, 44))  # a crack in the wet rock: core, lip, seep
ROCK = (236, 236, 220)  # tints `gorge_rock` where it stands out of the cliff
ROCK_WET = (176, 192, 164)
STREAK = ((150, 216, 104), (122, 186, 92), (176, 226, 122))  # tint `leaf_litter`, dark itself
GROWN = (146, 208, 100)  # moss over a ledge or a boulder, the same


def _hanging_vines(r, rng, height):
    """Ivy and bare roots let down over the brink, the longest halfway to the water."""
    for _ in range(rng.randint(1, 2)):
        _ivy(r, rng, 0.02, height + 0.05, rng.uniform(-0.6, 0.6), rng.uniform(0.16, 0.5) * height,
             rng.uniform(0.6, 1.2))  # fmt: skip
    for _ in range(rng.randint(2, 4)):  # roots, crooked, feeling their way down the rock
        z = rng.uniform(-0.9, 0.9)
        a = (0.06, height + 0.04, z)
        drop = rng.uniform(0.12, 0.45) * height
        for k in range(4):
            z += rng.uniform(-0.25, 0.25)
            b = (rng.uniform(0.04, 0.2), a[1] - drop / 4, z)
            _bar(r, a, b, 0.1 - k * 0.02, rng.choice(ROOTS))
            a = b


def _rock_ledge(r, rng, height):
    """A shelf of rock standing out of the cliff, earth caught on it, and what has seeded itself there."""
    y = height * rng.uniform(0.28, 0.82)
    for k in range(3):
        wide, deep = rng.uniform(0.7, 1.1), rng.uniform(0.5, 0.95)
        z = (k - 1) * 0.6
        r.part("cube", deep / 2 - 0.1, y - 0.16 - k % 2 * 0.1, z, deep, 0.34, wide, ROCK, tex="gorge_rock",
               ry=rng.uniform(-0.25, 0.25), rz=rng.uniform(-0.12, 0.12))  # fmt: skip
        r.part("cube", deep / 4, y - 0.5, z, deep * 0.55, 0.5, wide * 0.7, _dim(ROCK, 0.75), tex="gorge_rock",
               rz=0.3)  # fmt: skip
    r.part("sphere", 0.28, y + 0.02, 0, 0.7, 0.14, 1.5, GROWN, tex="leaf_litter")
    with r.at(0.3, y + 0.04, 0):
        for _ in range(3):
            _blades(
                r, rng.uniform(-0.1, 0.2), rng.uniform(-0.7, 0.7), 6, rng.uniform(0.4, 0.8), rng.randrange(9)
            )
    _fern(r, 0.4, y + 0.05, rng.uniform(-0.5, 0.5), rng.uniform(0.6, 1.0), rng.randrange(9))
    _ivy(r, rng, 0.5, y - 0.1, rng.uniform(-0.5, 0.5), rng.uniform(0.5, 1.6), 0.5)


def _moss_streak(r, rng, height):
    """Moss down the rock where the water seeps out of it: broad under the seep, trailing off below."""
    y = height * rng.uniform(0.55, 0.98)
    wide = rng.uniform(0.7, 1.3)
    z = 0.0
    for k in range(4):
        tall = rng.uniform(0.9, 1.7)
        r.part("cube", 0.02, y - tall / 2, z, 0.05 + 0.01 * (k % 2), tall, wide, STREAK[k % 3],
               tex="leaf_litter")  # fmt: skip
        for side in (-1, 1):  # ragged at its edges
            h = tall * rng.uniform(0.3, 0.7)
            r.part("cube", 0.015, y - rng.uniform(0.2, 0.7) * tall, z + side * wide * 0.55, 0.04, h, wide * 0.3,
                   STREAK[(k + 1) % 3], tex="leaf_litter")  # fmt: skip
        y -= tall * 0.92
        z += rng.uniform(-0.15, 0.15)
        wide *= rng.uniform(0.6, 0.85)
        if y < 1.2:
            break


def _river_boulders(r, rng):
    """Rocks fallen from the cliff, lying in the river at its foot, weed on their heads."""
    for k in range(rng.randint(3, 5)):
        s = rng.uniform(0.5, 1.5) * (1.0 if k else 1.25)
        x, z = rng.uniform(0.2, 1.1), rng.uniform(-1.3, 1.3)
        r.part("cube", x, s * 0.12, z, s, s * 0.75, s * 0.9, ROCK_WET, tex="gorge_rock",
               rx=rng.uniform(-0.5, 0.5), ry=rng.uniform(0, 3), rz=rng.uniform(-0.5, 0.5))  # fmt: skip
        if s > 0.9:
            r.part("sphere", x, s * 0.5, z, s * 0.7, 0.16, s * 0.6, GROWN, tex="leaf_litter")


def cliff_growth(r, style, height, seed):
    """One growth on the gorge's cliffs: "vines" over the brink, a "ledge" with ferns on it, a streak of
    "moss" or fallen "boulders" at the waterline."""
    rng = random.Random(seed)
    if style == "vines":
        _hanging_vines(r, rng, height)
    elif style == "ledge":
        _rock_ledge(r, rng, height)
    elif style == "moss":
        _moss_streak(r, rng, height)
    else:
        _river_boulders(r, rng)


# --- walls of bare earth -----------------------------------------------------------------------------
# What shows in one 2 m stretch of them (`world/earth_dressing.py`): local +X out of the wall, whose face
# is x = 0, the origin at the middle of its foot.

EARTH_DARK = (40, 28, 20)  # the depth of a crack
EARTH_LIP = (86, 62, 44)
CLOD = ((196, 178, 160), (168, 150, 134), (214, 192, 168))  # tint `earth_wall`
BEDDED = ((190, 182, 166), (164, 158, 146), (206, 190, 166))  # stones, tinting `rough_stone`


def _earth_crack(r, rng, height):
    """A crack climbing the soil from near its foot, forking once or twice, its lips crumbling."""
    crack_path, crack_seg = sunken_models._crack_path, sunken_models._crack_seg
    top = height * rng.uniform(0.75, 0.98)
    trunk = crack_path(rng, rng.uniform(0.0, 0.3), rng.uniform(-0.4, 0.4), top, 0.75, 0.32, 0.0, 0.7)
    n = len(trunk) - 1
    with r.at(rz=-math.pi / 2):
        for i in range(n):
            w = 0.07 * (0.35 + 0.65 * math.sin(math.pi * (i + 0.5) / n))
            crack_seg(r, trunk[i], trunk[i + 1], w * 2.4, 0.02, EARTH_LIP)
            crack_seg(r, trunk[i], trunk[i + 1], w, 0.035, EARTH_DARK)
            if i and rng.random() < 0.55:
                y, z = trunk[i]
                lean = rng.choice((-1, 1)) * rng.uniform(0.7, 1.2)
                fork = crack_path(rng, y, z, min(top, y + rng.uniform(0.3, 0.7)), 0.9, 0.2, lean, 0.4)
                for a, b in itertools.pairwise(fork):
                    crack_seg(r, a, b, w * 0.55, 0.035, EARTH_DARK)
    for _ in range(4):  # crumbs broken out along it
        y, z = rng.choice(trunk)
        s = rng.uniform(0.06, 0.13)
        r.part("sphere", 0.01, y, z + rng.uniform(-0.12, 0.12), s, s * 0.8, s * 1.3, rng.choice(CLOD),
               tex="earth_wall")  # fmt: skip


def _bedded_stones(r, rng, height):
    """Stones bedded in the soil, dark hollows round the biggest where it has shrunk back from them."""
    for k in range(rng.randint(5, 8)):
        s = rng.uniform(0.34, 0.5) if k < 2 else rng.uniform(0.1, 0.26)
        y, z = rng.uniform(0.15, height - 0.3), rng.uniform(-0.8, 0.8)
        tilt = rng.uniform(-0.6, 0.6)
        if k < 2:
            r.part("sphere", 0.0, y - 0.03, z, 0.05, s * 0.95, s * 1.4, EARTH_DARK, rx=tilt)
        r.part("sphere", 0.02, y, z, s * 0.55, s * 0.75, s * 1.2, rng.choice(BEDDED), tex="rough_stone",
               rx=tilt)  # fmt: skip


def _root_ends(r, rng, height):
    """Roots come through the soil: thick ones crossing the face, thin ends feeling out into the dark."""
    for _ in range(rng.randint(1, 2)):
        z = rng.uniform(-0.8, -0.4)
        a = (0.0, height * rng.uniform(0.45, 0.95), z)
        for k in range(4):
            b = (0.05 if k < 3 else -0.02, a[1] - rng.uniform(0.05, 0.3), a[2] + rng.uniform(0.25, 0.45))
            _bar(r, a, b, 0.09 - k * 0.015, ROOTS[k % len(ROOTS)])
            a = b
    for _ in range(rng.randint(4, 7)):
        a = (0.0, height * rng.uniform(0.3, 0.95), rng.uniform(-0.8, 0.8))
        for k in range(2):
            b = (a[0] + rng.uniform(0.06, 0.16), a[1] - rng.uniform(0.04, 0.2), a[2] + rng.uniform(-0.1, 0.1))
            _bar(r, a, b, 0.032 - k * 0.012, ROOT_TIP if k else ROOTS[0])
            a = b


def _slump(r, rng, height):
    """Soil fallen out of the wall: the dark hollow it left and the heap of it at the foot."""
    y, z = height * rng.uniform(0.45, 0.7), rng.uniform(-0.3, 0.3)
    for k in range(5):  # the hollow, ragged, darkest under its upper lip
        wide = rng.uniform(0.3, 0.6)
        r.part("cube", 0.012 + k * 0.004, y + (k - 2) * 0.13, z + rng.uniform(-0.14, 0.14), 0.02, 0.17, wide,
               _dim(CLOD[1], 0.8 - 0.07 * k), tex="earth_wall", rx=rng.uniform(-0.25, 0.25))  # fmt: skip
    for dz in (-0.2, 0.15):  # its lip, overhanging
        r.part("sphere", 0.04, y + 0.36, z + dz, 0.2, 0.14, 0.5, CLOD[0], tex="earth_wall")
    r.part("sphere", 0.08, 0.02, z, 0.5, 0.34, 1.2, CLOD[1], tex="earth_wall")
    for _ in range(5):
        s = rng.uniform(0.1, 0.22)
        r.part("sphere", rng.uniform(0.1, 0.36), s * 0.3, z + rng.uniform(-0.6, 0.6), s, s * 0.75, s * 1.1,
               rng.choice(CLOD), tex="earth_wall", ry=rng.uniform(0, 3))  # fmt: skip


def earth_face(r, look, height, seed):
    """One stretch of a wall cut in the ground, `height` metres to the ceiling: a "crack", "stones", "roots"
    or a "slump", and whatever the look a few clods and pebbles along its foot."""
    rng = random.Random(seed)
    if look == "crack":
        _earth_crack(r, rng, height)
    elif look == "stones":
        _bedded_stones(r, rng, height)
    elif look == "roots":
        _root_ends(r, rng, height)
    else:
        _slump(r, rng, height)
    for k in range(rng.randint(3, 6)):
        s = rng.uniform(0.05, 0.15)
        rgb, tex = (rng.choice(BEDDED), "rough_stone") if k % 3 == 2 else (rng.choice(CLOD), "earth_wall")
        r.part("sphere", rng.uniform(0.04, 0.22), s * 0.25, rng.uniform(-0.9, 0.9), s * 1.2, s * 0.8, s, rgb,
               tex=tex, ry=rng.uniform(0, 3))  # fmt: skip


# --- the chimneys ------------------------------------------------------------------------------------
# A hearth against the wall at local -X (`hearth chimney=<style>`), its breast running up to the ceiling,
# and the chimney over it out on the roof. The fire burns in an open firebox, on the wall side of x = -0.3.

BREAST = 1.6  # metres up a hearth its mantel stands, the breast above it
FIREBOX = 1.1  # how wide its fire is laid, and how high the opening over it
STACK = 2.3  # metres a chimney stands clear of its roof
STACK_AT = -0.72  # its middle, over the hearth's
FIELDSTONE = (255, 244, 222)  # tints `rough_stone`: the House's, gathered off the field
LOOM_PALE = (228, 226, 214)  # tints `loom_stone`
SOOT = (30, 27, 25)
HEARTH_SMOKE = (168, 178, 166)
EMBERS = (255, 120, 40)


def _breast_of_daub(r, ceil):
    """The House's: fieldstone shoulders stepping in over the mantel, and daub smoothed over the flue
    above them, cracked by the heat, with herbs hung to dry and a smoke-blacked beam across it."""
    r.part("cube", -0.74, BREAST + 0.16, 0, 0.52, 0.36, 1.66, FIELDSTONE, tex="rough_stone")
    top = ceil - BREAST - 0.3
    if top <= 0:
        return
    r.part("cube", -0.78, BREAST + 0.3 + top / 2, 0, 0.44, top, 1.3, WHITE, tex="daub_wall")
    for k in range(max(2, round(top / 0.3))):  # quoins up either edge, long and short
        y = BREAST + 0.42 + k * 0.3
        if y > ceil - 0.1:
            break
        for side in (-1, 1):
            wide = 0.34 if (k + (side > 0)) % 2 else 0.2
            r.part("cube", -0.76, y, side * (0.66 - wide / 2), 0.46, 0.25, wide, _dim(FIELDSTONE, 0.9 + k % 3 * 0.05),
                   tex="rough_stone")  # fmt: skip
    r.part("cube", -0.5, BREAST + 0.5, 0, 0.1, 0.14, 1.5, _dim(POST, 0.6), tex="bark")  # the drying beam
    for k in range(5):  # bunches of herbs hung from it
        z = -0.56 + k * 0.28
        drop = 0.2 + k % 2 * 0.08
        r.part(
            "cone", -0.46, BREAST + 0.42 - drop / 2, z, 0.14, drop, 0.14, GRASS[k % len(GRASS)], rx=math.pi
        )
    crack = [(BREAST + 0.62, 0.1), (BREAST + 0.85, -0.04), (BREAST + 1.1, 0.08), (BREAST + 1.3, -0.02)]
    for (y0, z0), (y1, z1) in itertools.pairwise(crack):
        if y1 < ceil:
            _bar(r, (-0.555, y0, z0), (-0.555, y1, z1), 0.022, SOOT)


def _breast_of_stone(r, ceil):
    """The castle's: a tall hood of its pale stone drawn in course by course to the ceiling, a moulding
    over the mantel and under the cornice, the queen's rose on its face and old web in its corners."""
    n = 6
    rise = (ceil - BREAST) / n
    for k in range(n):
        u = (k + 0.5) / n
        wide = 1.9 - 0.7 * min(1.0, u * 1.5)
        deep = 0.66 - 0.24 * min(1.0, u * 1.5)
        r.part("cube", -1.0 + deep / 2, BREAST + rise * (k + 0.5), 0, deep, rise + 0.01, wide, LOOM_PALE,
               tex="loom_stone")  # fmt: skip
    for y, deep, wide in ((BREAST + 0.06, 0.8, 2.0), (BREAST + 0.2, 0.74, 1.94), (ceil - 0.1, 0.56, 1.36)):
        r.part("cube", -1.0 + deep / 2, y, 0, deep, 0.1, wide, _dim(LOOM_PALE, 0.82), tex="loom_stone")
    rose = BREAST + 0.62
    face = -0.4
    r.part("cyl", face, rose, 0, 0.5, 0.08, 0.5, _dim(LOOM_PALE, 0.8), tex="loom_stone", rz=math.pi / 2)
    for k in range(5):
        a = k * math.tau / 5
        r.part(
            "sphere", face + 0.05, rose + math.cos(a) * 0.13, math.sin(a) * 0.13, 0.06, 0.16, 0.16, LOOM_PALE
        )
    r.part("sphere", face + 0.07, rose, 0, 0.06, 0.1, 0.1, _dim(LOOM_PALE, 0.7))


def hearth(r, style, ceil, t):
    """A hearth with a chimney: a fire of logs on iron dogs in an open firebox, its back black with soot, a
    pot on a crane over it, a mantel and what stands on it, and the breast above up to the ceiling `ceil`
    metres over the floor. `style` as `chimney`'s."""
    loom = style == "loom"
    stone, tex = (LOOM_PALE, "loom_stone") if loom else (FIELDSTONE, "rough_stone")
    half = FIREBOX / 2
    cheek = 0.95 - half
    for side in (-1, 1):  # the cheeks either side of the firebox, splayed a little
        r.part("cube", -0.68, BREAST / 2, side * (half + cheek / 2), 0.64, BREAST, cheek, stone, tex=tex)
        r.part("cube", -0.7, FIREBOX / 2, side * (half - 0.01), 0.58, FIREBOX, 0.03, SOOT)
    r.part(
        "cube", -0.68, (FIREBOX + BREAST) / 2, 0, 0.64, BREAST - FIREBOX, FIREBOX, stone, tex=tex
    )  # lintel
    r.part("cube", -0.98, FIREBOX / 2, 0, 0.04, FIREBOX, FIREBOX, SOOT)  # its back
    r.part("cube", -0.66, FIREBOX - 0.02, 0, 0.6, 0.04, FIREBOX, SOOT)
    r.part("cube", -0.5, 0.05, 0, 1.0, 0.1, 1.9, _dim(stone, 0.85), tex="flagstone")  # the hearthstone
    if loom:  # a carved keystone, and a moulded shelf
        r.part("cube", -0.34, 1.32, 0, 0.1, 0.42, 0.3, _dim(stone, 0.85), tex=tex)
        r.part("cube", -0.58, BREAST, 0, 0.84, 0.12, 2.0, _dim(stone, 0.9), tex=tex)
    else:  # a baulk of old timber, its bark still on
        r.part("cube", -0.58, BREAST, 0, 0.8, 0.16, 1.96, (150, 116, 84), tex="bark")
    for side in (-1, 1):  # the fire dogs
        r.part("cube", -0.62, 0.2, side * 0.34, 0.5, 0.04, 0.04, (70, 68, 72))
        r.part("cube", -0.38, 0.27, side * 0.34, 0.05, 0.34, 0.05, (70, 68, 72))
    r.part("sphere", -0.68, 0.12, 0, 0.46, 0.1, 0.86, (74, 66, 60))  # ash, and embers in it
    for k in range(5):
        pulse = 0.7 + 0.3 * math.sin(t * 2.3 + k * 1.9)
        r.part("cube", -0.6 + (k * 37 % 5) * 0.04 - 0.08, 0.16, -0.32 + k * 0.16, 0.08, 0.04, 0.1,
               _dim(EMBERS, pulse), glow=True, ry=k)  # fmt: skip
    for x, y, turn in ((-0.72, 0.27, 0.06), (-0.54, 0.26, -0.08), (-0.64, 0.38, 0.22)):  # the logs
        r.part("cyl", x, y, 0, 0.13, 0.84, 0.13, (128, 92, 62), tex="bark", rx=math.pi / 2, ry=turn)
    for k, (z, size) in enumerate(((-0.24, 0.24), (0.02, 0.34), (0.26, 0.22))):
        _flame(r, -0.62, 0.42, z, size, t + k * 1.3)
    r.part("cube", -0.86, 0.96, -0.02, 0.04, 0.04, 0.96, (70, 68, 72))  # the crane, and the pot on it
    r.part("cube", -0.86, 0.88, 0.3, 0.02, 0.16, 0.02, (70, 68, 72))
    r.part("sphere", -0.86, 0.74, 0.3, 0.26, 0.24, 0.26, (58, 56, 58))
    shelf = BREAST + 0.08
    for k, z in enumerate((-0.72, -0.54, 0.6)):  # jars on the mantel, and a candle burnt down
        tall = 0.14 + k % 2 * 0.06
        r.part("cyl", -0.32, shelf + tall / 2, z, 0.11, tall, 0.11, (CLAY, CLAY_PALE, CLAY)[k])
    r.part("cyl", -0.32, shelf + 0.05, 0.78, 0.07, 0.1, 0.07, (214, 204, 170))
    (_breast_of_stone if loom else _breast_of_daub)(r, ceil)


def chimney(r, style, roof):
    """The chimney over a hearth, seen from outside: its stack, from under the roof at `roof` metres over
    the hearth's floor up STACK metres clear of it. "daub" is the
    House's, of fieldstone and daub, moss on its shoulders; "loom" Luciana's Castle's, of her pale stone."""
    y0, y1 = roof - 0.3, roof + STACK
    if style == "loom":
        stone, tex, wide = LOOM_PALE, "loom_stone", 1.5
    else:
        stone, tex, wide = FIELDSTONE, "rough_stone", 1.1
    deep = 0.9
    r.part(
        "cube", STACK_AT, roof + 0.2, 0, deep + 0.24, 1.0, wide + 0.24, _dim(stone, 0.85), tex=tex
    )  # its foot
    r.part("cube", STACK_AT, (y0 + y1) / 2, 0, deep, y1 - y0, wide, stone, tex=tex)
    for k in range(2):  # the courses oversailing at its head
        r.part("cube", STACK_AT, y1 - 0.06 - k * 0.14, 0, deep + 0.28 - k * 0.14, 0.14, wide + 0.28 - k * 0.14,
               _dim(stone, 0.9), tex=tex)  # fmt: skip
    if style == "loom":  # three tall pots in a row
        for k in (-1, 0, 1):
            r.part("cyl", STACK_AT, y1 + 0.3, k * 0.42, 0.3, 0.6, 0.3, _dim(CLAY, 0.8))
            r.part("cyl", STACK_AT, y1 + 0.6, k * 0.42, 0.36, 0.08, 0.36, _dim(CLAY, 0.65))
            r.part("cyl", STACK_AT, y1 + 0.65, k * 0.42, 0.24, 0.03, 0.24, SOOT)
    else:  # a slab propped on stones over the flue, against the rain
        for x in (-0.3, 0.3):
            for z in (-0.38, 0.38):
                r.part("cube", STACK_AT + x, y1 + 0.14, z, 0.2, 0.28, 0.2, _dim(stone, 0.8), tex=tex)
        r.part("cube", STACK_AT, y1 + 0.02, 0, 0.5, 0.04, 0.6, SOOT)
        r.part("cube", STACK_AT, y1 + 0.33, 0, deep + 0.2, 0.1, wide + 0.2, stone, tex=tex, rx=0.05, rz=-0.04)
        r.part("sphere", STACK_AT, y1 + 0.4, 0.1, 0.7, 0.12, 0.8, MOSS)
        r.part("sphere", STACK_AT + 0.4, roof + 0.72, -0.2, 0.4, 0.16, 0.8, MOSS)  # moss on its shoulder
        for side in (-1, 1):
            r.part(
                "cube", STACK_AT, roof + 1.1, side * (wide / 2 + 0.02), 0.5, 1.2, 0.04, IVY, tex="vine_wall"
            )


def chimney_smoke(r, t, roof):
    """The thin smoke of a fire kept in, leaning off down the wind as it climbs out of the chimney."""
    y = roof + STACK + 0.7
    for k in range(7):
        u = (t * 0.07 + k / 7) % 1.0
        size = (0.45 + 1.3 * u) * min(1.0, (1.0 - u) * 2.5)
        r.part("cube", STACK_AT + u * u * 2.6 + math.sin(t * 0.5 + k * 2.1) * 0.16 * u, y + u * 5.5,
               math.cos(t * 0.4 + k * 1.7) * 0.2 * u + u * 0.8, size, size * 0.8, size, HEARTH_SMOKE,
               tex="mist", ry=k + u * 1.4)  # fmt: skip


# --- the earthen houses' furniture --------------------------------------------------------------------

SPLIT_WOOD = (150, 116, 76)  # the sawn face of a split log
CLAY = (138, 96, 66)
CLAY_PALE = (164, 138, 104)
HOLLOW_TABLE_TOP = 0.8
HOLLOW_CANDLE = (0.1, -0.4)


def hollow_table(r, seed):
    """The earthen houses' table, its length along Z: two halves of one split trunk, bark still on their
    edges, laid over two sawn stumps and bound with vine, moss in the seam. Clay bowls and a candle stub."""
    top = HOLLOW_TABLE_TOP
    for s in (-1, 1):
        long = 1.62 - (seed + s) % 3 * 0.07  # neither half sawn to the other's length
        r.part("cube", s * 0.23, top - 0.04, s * 0.03, 0.42, 0.08, long, SPLIT_WOOD, tex="wood_plank")
        r.part("cyl", s * 0.42, top - 0.06, s * 0.03, 0.14, long, 0.12, POST, tex="bark", rx=math.pi / 2)
        z = s * 0.46
        r.part("cyl", 0, (top - 0.1) / 2, z, 0.44, top - 0.1, 0.44, POST, tex="bark")  # a stump
        r.part("cyl", 0, top - 0.09, z, 0.4, 0.03, 0.4, SPLIT_WOOD)
        for k in range(3):  # its roots
            a = k * math.tau / 3 + s + seed
            foot = (math.cos(a) * 0.38, 0.03, z + math.sin(a) * 0.3)
            _bar(r, (math.cos(a) * 0.16, 0.2, z + math.sin(a) * 0.16), foot, 0.09, POST)
        r.part("cube", 0, top + 0.004, z + s * 0.14, 0.98, 0.02, 0.06, LASHING)
        for x in (-0.49, 0.49):
            r.part("cube", x, top - 0.06, z + s * 0.14, 0.03, 0.14, 0.06, LASHING)
    for k in range(4):
        r.part("sphere", 0, top - 0.005, -0.5 + k * 0.34, 0.07, 0.04, 0.2, MOSS)
    r.part("cyl", -0.22, top + 0.04, 0.22, 0.26, 0.08, 0.26, CLAY)
    r.part("cyl", -0.22, top + 0.082, 0.22, 0.2, 0.006, 0.2, (52, 40, 30))
    r.part("cyl", 0.24, top + 0.08, 0.42, 0.12, 0.16, 0.12, CLAY_PALE)
    if seed % 2:
        r.part("cyl", 0.26, top + 0.03, 0.06, 0.22, 0.06, 0.22, CLAY, rz=0.12)
    else:
        for k in range(3):
            r.part("sphere", 0.22 + k * 0.07, top + 0.03, 0.02 + k % 2 * 0.08, 0.08, 0.07, 0.08, FUNGUS_CAP)
    x, z = HOLLOW_CANDLE
    r.part("cyl", x, top + 0.015, z, 0.18, 0.03, 0.18, CLAY)
    r.part("cyl", x, top + 0.08, z, 0.07, 0.12, 0.07, (214, 202, 168))


def hollow_table_flame(r, t):
    """The candle stub burning on a `hollow_table`, drawn live over it."""
    x, z = HOLLOW_CANDLE
    _flame(r, x, HOLLOW_TABLE_TOP + 0.17, z, 0.05, t)


def hollow_chair(r, seed):
    """The earthen houses' chair, drawn up to what stands before it (+X): a round of trunk for a seat on
    three forked legs, and a back of bent withies woven between two saplings with their bark on."""
    with r.at(0.42, 0, (seed % 3 - 1) * 0.07, ry=(seed % 5 - 2) * 0.1):
        r.part("cyl", 0, 0.42, 0, 0.48, 0.1, 0.48, POST, tex="bark")
        r.part("cyl", 0, 0.475, 0, 0.43, 0.02, 0.43, SPLIT_WOOD)
        for size, rgb in ((0.3, _dim(SPLIT_WOOD, 0.82)), (0.15, SPLIT_WOOD)):  # its rings
            r.part("cyl", 0, 0.486 + (0.3 - size) * 0.03, 0, size, 0.008, size, rgb)
        for k in range(3):
            a = k * math.tau / 3
            _bar(r, (math.cos(a) * 0.13, 0.4, math.sin(a) * 0.13),
                 (math.cos(a) * 0.24, 0.02, math.sin(a) * 0.24), 0.065, STAKE)  # fmt: skip
        for s in (-1, 1):
            _bar(r, (-0.17, 0.4, s * 0.16), (-0.27, 1.06 + (seed + s) % 2 * 0.08, s * 0.2), 0.05, STAKE)
            r.part("cube", -0.17, 0.47, s * 0.16, 0.08, 0.1, 0.08, LASHING)
        for k in range(5):  # the withies, in and out
            y, lean = 0.6 + k * 0.1, -0.2 - k * 0.015
            bow = 0.03 if k % 2 else -0.03
            _bar(r, (lean, y, -0.22), (lean + bow, y + 0.01, 0), 0.032, WITHY if k % 2 else STAKE)
            _bar(r, (lean + bow, y + 0.01, 0), (lean, y, 0.22), 0.032, WITHY if k % 2 else STAKE)
        r.part("sphere", -0.26, 1.04, 0.2, 0.1, 0.07, 0.12, VINE_LEAF)


def hollow_shelf(r, seed):
    """Two half-logs on forked pegs driven into the earth at local -X: clay crocks with cloth over them,
    dried caps on a string and a bundle of roots."""
    for y, long in ((1.22, 1.5), (1.78, 1.24)):
        r.part("cube", -0.84, y, 0, 0.28, 0.05, long, SPLIT_WOOD, tex="wood_plank")
        r.part("cyl", -0.71, y - 0.02, 0, 0.08, long, 0.08, POST, tex="bark", rx=math.pi / 2)
        for s in (-1, 1):
            _bar(r, (-0.98, y - 0.2, s * long * 0.38), (-0.74, y - 0.03, s * long * 0.38), 0.05, STAKE)
    for k in range(4):
        z, high = -0.52 + k * 0.34, 0.16 + (seed + k) % 3 * 0.05
        r.part("cyl", -0.85, 1.245 + high / 2, z, 0.18, high, 0.18, CLAY if (seed + k) % 2 else CLAY_PALE)
        r.part("cyl", -0.85, 1.255 + high, z, 0.2, 0.03, 0.2, _dim(SPLIT_WOOD, 0.9))
    for k in range(3):
        _bar(r, (-0.92, 1.84, -0.42 + k * 0.03), (-0.76, 1.84 + k * 0.03, -0.06 + k * 0.04), 0.045, ROOTS[k])
    r.part("sphere", -0.85, 1.89, 0.34, 0.2, 0.18, 0.2, CLAY)
    r.part("cyl", -0.85, 1.99, 0.34, 0.1, 0.05, 0.1, CLAY)
    for k in range(5):  # the caps, strung under the lower shelf
        sag = 0.08 * math.sin((k + 0.5) * math.pi / 5)
        r.part("sphere", -0.73, 1.1 - sag, (k - 2) * 0.17, 0.09, 0.05, 0.1, FUNGUS_CAP)


# --- the watch's hoard in the House's cellar ----------------------------------------------------------

GOLD = (196, 158, 70)
GOLD_DARK = (146, 114, 50)
GOLD_GLINT = (236, 206, 128)
SILVER = (164, 166, 170)
SILVER_DARK = (110, 112, 118)
GEMS = ((176, 32, 44), (40, 132, 76), (52, 74, 176), (148, 62, 158), (220, 210, 196))  # ruby to pearl
SACKING = (120, 102, 74)
SACKING_DARK = (90, 74, 52)
STRONGBOX = (88, 58, 40)
STRONGBOX_IRON = (62, 60, 58)
QUEENS_WINE = (112, 52, 56)  # her lacquer and velvet, carried off with the rest
HOARD_STYLES = ("heap", "chest", "sacks")


def hoard_style(style, seed):
    return style if style in HOARD_STYLES else HOARD_STYLES[seed % len(HOARD_STYLES)]


def _coin(r, rng, x, y, z):
    """One coin, lying as it fell."""
    rgb = rng.choice((GOLD, GOLD, GOLD_DARK, GOLD_GLINT, SILVER))
    r.part(
        "cyl", x, y + 0.008, z, 0.09, 0.016, 0.09, rgb, rx=rng.uniform(-0.4, 0.4), rz=rng.uniform(-0.4, 0.4)
    )


def _spill(r, rng, x, z, reach, count, y=0.0):
    """Coins strewn on the floor round (x, z), thinning out to `reach` metres."""
    for _ in range(count):
        a, d = rng.uniform(0, math.tau), reach * math.sqrt(rng.random())
        _coin(r, rng, x + math.cos(a) * d, y, z + math.sin(a) * d)


def _coin_heap(r, rng, x, y, z, wide, high):
    """A heap of coins: a lumpy mound of gold, a few coins stacked in columns at its foot, and loose coins
    thick over its slopes."""
    r.part("cone", x, y + high / 2, z, wide * 0.9, high, wide * 0.9, GOLD_DARK)
    for _ in range(6):  # its lumps, where the coin slid
        a, d = rng.uniform(0, math.tau), wide * rng.uniform(0.1, 0.3)
        size = wide * rng.uniform(0.25, 0.4)
        lx, lz = x + math.cos(a) * d, z + math.sin(a) * d
        lift = high * (1 - d / (wide / 2)) * 0.5
        r.part("sphere", lx, y + lift, lz, size, size * 0.5, size, rng.choice((GOLD, GOLD_DARK)))
    for _ in range(int(wide * 4)):  # coins stacked as they were counted, and knocked over
        a = rng.uniform(0, math.tau)
        sx, sz, n = x + math.cos(a) * wide * 0.55, z + math.sin(a) * wide * 0.55, rng.randint(3, 7)
        r.part("cyl", sx, y + n * 0.009, sz, 0.09, n * 0.018, 0.09, GOLD, rz=rng.uniform(-0.08, 0.08))
    for _ in range(int(wide * 40)):
        a, d = rng.uniform(0, math.tau), wide / 2 * rng.uniform(0.15, 1.0)
        _coin(r, rng, x + math.cos(a) * d, y + high * (1 - d / (wide / 2)) * 0.8, z + math.sin(a) * d)


def _gems(r, rng, x, y, z, reach, count):
    """Cut stones scattered among the coins, each catching what light there is."""
    for _ in range(count):
        a, d = rng.uniform(0, math.tau), reach * rng.random()
        size = rng.uniform(0.04, 0.07)
        r.part("cube", x + math.cos(a) * d, y + size / 2, z + math.sin(a) * d, size, size, size, rng.choice(GEMS),
               ry=rng.uniform(0, 1.5), rx=0.6)  # fmt: skip


def _goblet(r, x, y, z, rgb=GOLD, lying=False):
    """A goblet, standing, or knocked on its side."""
    with r.at(x, y + (0.07 if lying else 0.0), z, rx=math.pi / 2 if lying else 0.0):
        r.part("cyl", 0, 0.01, 0, 0.12, 0.02, 0.12, rgb)  # its foot
        r.part("cyl", 0, 0.08, 0, 0.03, 0.12, 0.03, rgb)
        r.part("sphere", 0, 0.14, 0, 0.05, 0.04, 0.05, rgb)
        r.part("cone", 0, 0.2, 0, 0.14, 0.12, 0.14, rgb, rx=math.pi)  # its cup
        r.part("cyl", 0, 0.255, 0, 0.145, 0.02, 0.145, GOLD_GLINT if rgb == GOLD else SILVER)


def _crown(r, x, y, z, tilt):
    """A crown thrown on the heap: a gilt band with five points and a stone in its front."""
    with r.at(x, y, z, rz=tilt, ry=0.6):
        r.part("cyl", 0, 0.05, 0, 0.26, 0.1, 0.26, GOLD)
        r.part("cyl", 0, 0.05, 0, 0.21, 0.11, 0.21, QUEENS_WINE)  # its velvet cap, gone dark
        for k in range(5):
            a = k * math.tau / 5
            r.part("cone", math.cos(a) * 0.12, 0.15, math.sin(a) * 0.12, 0.05, 0.11, 0.05, GOLD)
            r.part("sphere", math.cos(a) * 0.12, 0.21, math.sin(a) * 0.12, 0.03, 0.03, 0.03, GEMS[4])
        r.part("cube", 0.13, 0.05, 0, 0.02, 0.05, 0.05, GEMS[0])


def _candlestick(r, x, y, z, yaw, lying=True):
    """A silver candlestick, its socket empty."""
    with r.at(x, y + (0.09 if lying else 0.0), z, ry=yaw, rz=math.pi / 2 if lying else 0.0):
        r.part("cyl", 0, 0.02, 0, 0.18, 0.04, 0.18, SILVER)
        r.part("cyl", 0, 0.22, 0, 0.04, 0.36, 0.04, SILVER)
        for y_ in (0.12, 0.3):
            r.part("sphere", 0, y_, 0, 0.07, 0.05, 0.07, SILVER_DARK)
        r.part("cyl", 0, 0.42, 0, 0.1, 0.05, 0.1, SILVER)


def _pearls(r, a, b, sag, count=9):
    """A string of pearls drooping from `a` to `b`."""
    for k in range(count):
        f = k / (count - 1)
        x, y, z = (a[i] + (b[i] - a[i]) * f for i in range(3))
        r.part("sphere", x, y - sag * math.sin(f * math.pi), z, 0.035, 0.035, 0.035, GEMS[4])


def _sack(r, x, z, size, yaw, slit=False):
    """A sack of coarse cloth, stuffed and tied at its neck; a `slit` one has gold showing at the tear."""
    with r.at(x, 0, z, ry=yaw):
        r.part("sphere", 0, size * 0.45, 0, size, size * 0.9, size * 0.9, SACKING, tex="plaster")
        r.part("cyl", 0, size * 0.92, 0, size * 0.3, size * 0.12, size * 0.3, SACKING_DARK)  # gathered
        r.part("cyl", 0, size * 0.99, 0, size * 0.26, size * 0.04, size * 0.26, (64, 52, 36))  # the cord
        r.part("cone", 0, size * 1.1, 0, size * 0.36, size * 0.2, size * 0.36, SACKING)  # the neck's ruff
        if slit:
            r.part("sphere", size * 0.42, size * 0.3, 0, size * 0.12, size * 0.3, size * 0.4, GOLD)


def _strongbox(r, rng, x, z, ry):
    """The queen's treasure chest, its domed lid flung back against the wall, so full the gold heaps over
    its rim: lacquer gone dark under iron straps and studs, a hasp hanging broken, pearls over its lip."""
    with r.at(x, 0, z, ry=ry):
        w, d, h = 0.72, 1.1, 0.52
        r.part("cube", 0, h / 2, 0, w, h, d, STRONGBOX, tex="wood_plank")
        r.part("cube", 0, h / 2, 0, w + 0.02, h * 0.6, d + 0.02, QUEENS_WINE)  # the lacquered panels
        for sz in (-0.4, 0.0, 0.4):  # its straps, studded
            r.part("cube", 0, h / 2, sz, w + 0.04, h + 0.02, 0.06, STRONGBOX_IRON)
            for sy in (0.12, 0.4):
                r.part("sphere", w / 2 + 0.025, sy, sz, 0.04, 0.04, 0.04, GOLD_DARK)
        for sx in (-1, 1):  # its corners in gilt
            for sz in (-1, 1):
                r.part(
                    "cube", sx * (w / 2 - 0.02), h / 2, sz * (d / 2 - 0.02), 0.06, h + 0.03, 0.06, GOLD_DARK
                )
        with r.at(-w / 2, h, 0, rz=0.22):  # the lid, flung back onto the wall, its dome toward it
            r.part("cyl", -0.04, w / 2, 0, 0.2, d, w * 0.96, STRONGBOX, tex="wood_plank", rx=math.pi / 2)
            r.part("cube", 0.03, w / 2, 0, 0.04, w * 0.9, d * 0.94, QUEENS_WINE)  # its lining
            for sz in (-0.4, 0.0, 0.4):  # its straps, bent over the dome
                r.part("cyl", -0.04, w / 2, sz, 0.22, 0.06, w * 0.98, STRONGBOX_IRON, rx=math.pi / 2)
        r.part("cube", w / 2 + 0.03, h - 0.14, 0, 0.03, 0.12, 0.1, STRONGBOX_IRON, rz=-0.5)  # the hasp
        r.part("cube", 0, h - 0.02, 0, w * 0.92, 0.04, d * 0.92, GOLD_DARK)
        _coin_heap(r, rng, 0, h, 0, 0.9, 0.24)  # over its rim
        _gems(r, rng, 0, h + 0.1, 0, 0.32, 5)
        _pearls(r, (w / 2 + 0.02, h + 0.02, -0.34), (w / 2 + 0.02, h + 0.02, 0.18), 0.22)
        _goblet(r, 0.08, h + 0.14, 0.24, SILVER)


def treasure_hoard(r, seed, style=None):
    """What the watch carried off from Luciana's Castle and hid under the House, its back to the wall at
    local -X: a `heap` of coin with a crown thrown on it, a goblet and a silver plate leant at the wall;
    the queen's own treasure `chest`, flung open and spilling; or `sacks`, stuffed and tied, one slit, a
    little portrait of her in its gilt frame cut from its wall and leant behind them, candlesticks among
    them. Coins strew the floor round each. Static, baked."""
    rng = random.Random(seed * 7919 + 31)
    style = hoard_style(style, seed)
    if style == "heap":
        _coin_heap(r, rng, -0.3, 0, 0.05, 1.3, 0.5)
        _crown(r, -0.25, 0.42, 0.0, 0.35)
        _gems(r, rng, -0.2, 0.05, 0.1, 0.7, 9)
        r.part("cyl", -0.88, 0.42, -0.42, 0.62, 0.03, 0.62, SILVER, rz=1.3)  # a platter leant at the wall
        r.part("cyl", -0.86, 0.42, -0.42, 0.44, 0.032, 0.44, SILVER_DARK, rz=1.3)
        _goblet(r, 0.3, 0, 0.5, lying=True)
        _goblet(r, -0.62, 0, 0.62)
        _candlestick(r, 0.25, 0, -0.45, 0.8)
        _spill(r, rng, 0.15, 0.0, 0.75, 26)
    elif style == "chest":
        _strongbox(r, rng, -0.3, 0.0, 0.0)
        _spill(r, rng, 0.3, 0.0, 0.66, 30)
        _gems(r, rng, 0.3, 0.0, 0.0, 0.6, 5)
        _goblet(r, 0.42, 0, -0.5, lying=True)
    else:
        with r.at(-0.86, 0.34, 0.38, rz=0.14):  # the little portrait, leant at the wall
            r.part("cube", 0, 0, 0, 0.06, 0.66, 0.54, GOLD_DARK)
            r.part("cube", 0.032, 0, 0, 0.02, 0.5, 0.38, QUEENS_WINE)
            r.part("sphere", 0.045, 0.06, 0, 0.012, 0.13, 0.1, (176, 160, 136))  # her face, a pale oval
            r.part("cube", 0.04, -0.12, 0, 0.012, 0.16, 0.26, (60, 30, 36))  # her black
        _sack(r, -0.58, -0.32, 0.56, 0.4, slit=True)
        _sack(r, -0.3, 0.42, 0.46, -0.3)
        _sack(r, 0.12, -0.5, 0.36, 1.1)
        _candlestick(r, -0.1, 0, 0.0, 2.2, lying=False)
        _candlestick(r, 0.38, 0, 0.36, -0.4)
        _coin_heap(r, rng, -0.15, 0, -0.2, 0.36, 0.12)  # out of the slit
        _spill(r, rng, 0.0, -0.1, 0.8, 24)
        _gems(r, rng, 0.1, 0.0, 0.0, 0.6, 4)


def spilt_coins(r, seed):
    """The hoard's leavings across a floor where people still walk: coins, a stone or two, a dropped ring
    and a goblet. Flat, and in the way of no step. Static, baked."""
    rng = random.Random(seed * 104729 + 7)
    _spill(r, rng, 0, 0, 0.9, 22)
    _gems(r, rng, 0, 0.0, 0, 0.8, 3)
    a = rng.uniform(0, math.tau)
    r.part("cyl", math.cos(a) * 0.4, 0.02, math.sin(a) * 0.4, 0.09, 0.02, 0.09, GOLD, rx=math.pi / 2, ry=a)
    if seed % 2:
        _goblet(r, -0.3, 0, 0.35, SILVER, lying=True)


def looters_share(r, seed):
    """Beside a looter of the watch, what he died over: his own sack, slit, coin strewn round his boots,
    and the knife that did it."""
    rng = random.Random(seed * 613 + 5)
    _sack(r, -0.62, 0.62 if seed % 2 else -0.62, 0.42, seed * 0.7, slit=True)
    _spill(r, rng, 0.15, 0.0, 0.7, 16)
    with r.at(0.35, 0.015, -0.3 if seed % 2 else 0.3, ry=seed * 1.1):  # the knife
        r.part("cube", 0, 0, 0, 0.26, 0.012, 0.035, (150, 150, 156))
        r.part("cube", -0.17, 0.01, 0, 0.1, 0.03, 0.04, STAKE)
        r.part("cube", -0.12, 0.01, 0, 0.02, 0.03, 0.1, STRONGBOX_IRON)
