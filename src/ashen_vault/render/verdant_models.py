"""The Verdant Hollow's own models: the withy gate (`door model=withy`), the hollow's plain door; its meadow
grass and the roots through its ceilings; and the furniture of its earthen houses, the table, chair and shelf
that whoever lived there cut out of the wood round them. +X is forward, as in every model; a door blocks
movement along X and spans its tile along Z."""

import math
import random

from ashen_vault.render.parts import WHITE, _bar, _dim, _ease, _flame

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
