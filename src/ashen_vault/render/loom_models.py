"""Luciana's Castle's own models: the queen herself where she rises out of the spider's back, her Rafter
Spiders and Silk Spinners, her guests and the Green Patrol in silk, the pieces of the castle's three
puzzles, its loom, its dead garden and its towers. Original low-poly models assembled from primitives, in
pale mossy stone, old silk and tarnished gilt.

Models face +X. A wall prop is drawn with its wall at local -X (the tile's edge at x = -1). All are
static, baked once, but the foes and the puzzles' pieces (`castle_puzzles`)."""

import itertools
import math

from ashen_vault.render.parts import (
    LEATHER,
    WHITE,
    _bar,
    _dim,
    _ease,
    _flame,
    crest_badge,
    death_fall,
    hand,
    hit_tint,
    skull,
)
from ashen_vault.render.prison_models import WATCH_MAIL, WATCH_TABARD, _kettle_helm

STONE_TEX = "loom_stone"
SILK = (222, 218, 204)
SILK_DARK = (176, 172, 158)
SILK_OLD = (150, 148, 132)
CHITIN = (58, 50, 62)
CHITIN_BAND = (132, 104, 74)
SPINNER_BODY = (176, 168, 146)  # a Silk Spinner's pale, swollen abdomen
SPINNER_LEG = (104, 92, 78)
EYE = (190, 255, 110)
EYE_HOT = (255, 70, 50)
EYE_DEAD = (40, 44, 36)
SKIN = (186, 178, 160)  # the queen's, years out of the sun
GOWN = (98, 70, 86)  # a wine-coloured silk, rotted pale along its folds
GOWN_WORN = (140, 118, 122)
CROWN = (136, 118, 62)
HAIR = (70, 66, 62)
OAK = (84, 62, 42)
OAK_DARK = (54, 40, 28)
IRON = (74, 74, 80)
GILT = (176, 142, 70)
GILT_OLD = (138, 114, 70)  # the same on frames nobody has dusted
TALLOW = (208, 198, 166)
SILK_HOLLOW = (92, 84, 72)  # where a face has sunk in under it
SILK_FRESH = (214, 210, 194)  # not yet gone grey
DEAD_SKIN = (168, 152, 122)  # a man's, dried on the bone
EARTH = (52, 44, 34)
CANE = (74, 62, 44)
ROSE = (74, 22, 30)
DEAD_PETALS = ((134, 46, 56), (112, 34, 62), (150, 104, 92))  # crimson, wine, and one bleached to paper
LEAF_DEAD = (104, 84, 50)
SLATE = (64, 70, 66)
PANE = (116, 156, 96)  # the green light in a tower's window

THREAD_HIGH = 5.4  # metres up that the strands cross under the thread room's rafters
HANG_HIGH = 3.0  # metres up that the counterweight and the sacks hang, clear of your head
PLINTH = 0.5  # the stone plinth the counterweight comes down on


# --- Luciana ------------------------------------------------------------------------------------------


def luciana(r, e, t, rear, curl):
    """The queen, where the spider's head and chest end: a gaunt woman's trunk in the rags of a silk
    gown that spreads over its plates, long thin arms, a tarnished crown over lank hair and a veil of web
    before the face. Drawn in the spider's own frame, so she rides with its every lunge (`rear`); the
    arms lift as a blow is wound up and come down with it. Slain (`curl`), she folds forward over it."""
    hurt = e.flashing
    skin = hit_tint(SKIN) if hurt else SKIN
    gown = hit_tint(GOWN) if hurt else GOWN
    sway = math.sin(t * 1.1) * 0.04
    raise_ = 0.0
    if e.state == "windup":
        raise_ = _ease(min(e.state_t / max(e.windup_time, 1e-3), 1))
    elif e.state == "attack":
        raise_ = 1 - _ease(min(e.state_t / 0.15, 1))
    raise_ *= 1 - curl
    with r.at(0.2, 1.1, 0, rz=-rear * 0.6 - 0.08 + sway * 0.4 - 1.55 * curl, rx=sway):
        r.part("frustum", 0, 0.1, 0, 0.94, 0.34, 0.86, gown)  # the skirts, spread over the chitin
        for k in range(7):  # their torn hem, hanging down its sides
            a = k * math.tau / 7 + 0.2
            drop = 0.3 + (k * 5 % 4) * 0.07
            r.part("cube", math.cos(a) * 0.42, -0.06 - drop / 2, math.sin(a) * 0.4, 0.16, drop, 0.05,
                   GOWN_WORN if k % 2 else gown, ry=-a + math.pi / 2)  # fmt: skip
        r.part("frustum", 0, 0.42, 0, 0.36, 0.4, 0.38, gown)  # the bodice, laced to nothing
        r.part("cube", 0.0, 0.74, 0, 0.24, 0.34, 0.4, gown)  # the chest
        for k in range(3):  # ribs showing through the rents in it
            r.part("cube", 0.125, 0.62 + k * 0.08, 0.02, 0.015, 0.025, 0.24 - k * 0.03, _dim(skin, 0.85))
        r.part("cube", 0.0, 0.93, 0, 0.2, 0.07, 0.5, skin)  # bare shoulders, all bone
        for s in (1, -1):
            r.part("sphere", 0, 0.9, s * 0.27, 0.13, 0.13, 0.13, skin)
            r.part("cube", 0.02, 0.82, s * 0.3, 0.16, 0.16, 0.1, GOWN_WORN, rz=0.3)  # a puffed sleeve's rag
            _queen_arm(r, s, raise_, curl, t, skin)
        r.part("cyl", 0.02, 1.04, 0, 0.1, 0.2, 0.1, skin)  # the long neck
        with r.at(0.05, 1.14, 0, rz=-0.12 + 0.2 * raise_ + sway):
            _queen_head(r, e, t, skin)


def _queen_arm(r, side, raised, curl, t, skin):
    """One of her own two arms, thin as a distaff: out to the side and bent up at rest, fingers working
    an unseen thread, flung wide and high as she winds up."""
    work = math.sin(t * 5 + side) * 0.08
    shoulder = (0.02, 0.9, side * 0.28)
    elbow = (0.24 - 0.2 * raised, 0.62 + 0.55 * raised - 0.1 * curl, side * (0.42 + 0.14 * raised))
    wrist = (0.52 - 0.3 * raised, 0.74 + 0.78 * raised + work - 0.3 * curl, side * (0.2 + 0.5 * raised))
    _bar(r, shoulder, elbow, 0.065, skin)
    _bar(r, elbow, wrist, 0.05, skin)
    r.part("cube", *elbow, 0.07, 0.07, 0.07, _dim(skin, 0.85))
    for k in range(4):  # long fingers, each ending in a claw of chitin
        z = (k - 1.5) * 0.035
        tip = (wrist[0] + 0.15, wrist[1] + 0.03 - 0.03 * (k % 2), wrist[2] + z * 1.8)
        _bar(r, (wrist[0], wrist[1], wrist[2] + z), tip, 0.02, skin if k % 2 else CHITIN)


def _queen_head(r, e, t, skin):
    dead = e.state == "dead"
    eye = EYE_DEAD if dead else EYE_HOT if e.state == "windup" else EYE
    r.part("cube", 0, 0.12, 0, 0.2, 0.26, 0.19, skin)  # a long narrow face
    r.part("cube", 0.04, -0.02, 0, 0.13, 0.08, 0.12, skin)  # the chin
    for z in (-1, 1):
        r.part("cube", 0.1, 0.14, z * 0.05, 0.02, 0.045, 0.05, (30, 24, 30))  # sunken sockets
        r.part("cube", 0.112, 0.14, z * 0.05, 0.012, 0.02, 0.025, eye, glow=not dead)
        r.part("cube", 0.1, 0.06, z * 0.07, 0.015, 0.07, 0.03, _dim(skin, 0.75))  # hollow cheeks
        r.part("cube", -0.02, 0.02, z * 0.12, 0.16, 0.5, 0.04, HAIR, rx=z * 0.08)  # lank hair
    r.part("cube", -0.1, 0.0, 0, 0.06, 0.6, 0.24, HAIR, rz=-0.08)
    r.part("cube", -0.01, 0.26, 0, 0.23, 0.06, 0.22, HAIR)
    r.part("cyl", 0, 0.31, 0, 0.27, 0.06, 0.27, CROWN)  # the crown, its gilt gone brown
    for k in range(7):
        if k == 2:
            continue  # a point of it is broken off
        a = k * math.tau / 7
        r.part("cone", math.cos(a) * 0.12, 0.4, math.sin(a) * 0.12, 0.05, 0.15 - 0.04 * (k % 2), 0.05, CROWN)
    for k in range(6):  # the veil, strands of web hung from the crown before the face
        z = (k - 2.5) * 0.045
        stir = math.sin(t * 1.7 + k) * 0.01
        r.part("cube", 0.145 + stir, 0.13 - 0.02 * (k % 3), z, 0.008, 0.36, 0.01, SILK)
    for y in (0.22, 0.1, -0.02):
        r.part("cube", 0.145, y, 0, 0.008, 0.01, 0.23, SILK_DARK)
    r.part("cube", -0.15, 0.06, 0, 0.02, 0.7, 0.34, SILK_OLD, rz=-0.14)  # and a longer one down her back


# --- her spiders --------------------------------------------------------------------------------------


def _leg(r, i, side, phase, amp, rgb, band, curl, reach=1.0, drawn=0.0):
    """One leg of a small spider, hip on its chest, its foot on the floor. `curl` folds it up over the
    body in death; `drawn` pulls it in close, as a spider hangs from its thread."""
    spread = (0.95, 0.35, -0.3, -0.9)[i]
    swing = math.sin(phase) * 0.3 * amp
    lift = max(math.sin(phase + math.pi / 2), 0) * 0.25 * amp
    fold = max(curl, drawn)
    with (
        r.at(0.16 - i * 0.1, 0.34, side * 0.12, ry=-side * (math.pi / 2 - spread - swing)),
        r.at(0, 0, 0, rz=0.75 + lift + 0.6 * fold, s=reach),
    ):
        r.part("cube", 0.2, 0, 0, 0.42, 0.055, 0.055, rgb)
        r.part("cube", 0.4, 0, 0, 0.07, 0.07, 0.07, band)
        with r.at(0.42, 0, 0, rz=-1.75 - lift * 0.5 - 0.9 * fold):
            r.part("cube", 0.22, 0, 0, 0.46, 0.04, 0.04, rgb)
            r.part("cube", 0.44, 0, 0, 0.06, 0.05, 0.05, band)
            r.part("cube", 0.56, 0, 0, 0.22, 0.028, 0.028, rgb, rz=-0.2)


def _eyes(r, e, x, y, spots, size=0.05):
    dead = e.state == "dead"
    rgb = EYE_DEAD if dead else EYE_HOT if e.state in ("windup", "dropping") else EYE
    for k, (dy, z) in enumerate(spots):
        s = size if k < 2 else size * 0.65
        r.part("sphere", x - abs(z) * 0.25, y + dy, z, s, s, s, rgb, glow=not dead)


FACE_EYES = ((0, -0.05), (0, 0.05), (0.06, -0.1), (0.06, 0.1), (0.1, -0.04), (0.1, 0.04), (-0.05, 0.11),
             (-0.05, -0.11))  # fmt: skip


def _gait(e, t, quick):
    moving = e.state in ("chase", "idle")
    return (t * quick if moving else t * 2), (1.0 if moving else 0.12)


def rafter_spider(r, e, t):
    """A lean, long-legged spider the colour of old beams. It hangs head down on one bright thread, legs
    drawn in, its eyes all that shows; dropped, it runs low, crouches and springs."""
    body = hit_tint(CHITIN) if e.flashing else CHITIN
    phase, amp = _gait(e, t, 16)
    curl = death_fall(e, 0.5)
    hung = e.state == "hanging" or (e.state == "dropping" and e.alt > 0.6)
    rear = 0.0
    if e.state == "windup":
        rear = 0.45 * min(e.state_t / e.windup_time, 1)
    elif e.state == "attack":
        rear = -0.25
    sway = math.sin(t * 0.9 + e.home_x) * 0.12 if e.state == "hanging" else 0.0
    if e.state == "hanging":  # its thread, up into the dark
        r.part("cube", 0.07, 1.95, 0, 0.014, 1.6, 0.014, SILK, glow=True)
    if e.alive and not hung:  # a few loose threads still trailing from it
        for k in range(3):
            r.part("cube", -0.75, 0.3 + k * 0.04, (k - 1) * 0.06, 0.4, 0.01, 0.01, SILK, rz=-0.3)
    with r.at(0, (0.35 if hung else 0) - 0.1 * curl, 0, rz=-1.2 if hung else rear, rx=sway, ry=sway * 2):
        breathe = 1 + math.sin(t * 2) * 0.04
        with r.at(-0.36, 0.42, 0, rz=0.2):
            r.part("sphere", 0, 0, 0, 0.66, 0.4 * breathe, 0.42 * breathe, body)
            for k in range(4):  # pale chevrons down the back
                r.part(
                    "wedge", 0.18 - k * 0.12, 0.18 - k * 0.012, 0, 0.05, 0.05, 0.26 - k * 0.04, CHITIN_BAND
                )
            r.part("cone", -0.36, -0.02, 0, 0.08, 0.14, 0.08, _dim(body, 0.8), rz=math.pi / 2)
        r.part("sphere", 0.06, 0.36, 0, 0.36, 0.24, 0.3, body)
        r.part("sphere", 0.1, 0.45, 0, 0.22, 0.1, 0.2, _dim(body, 1.3))
        _eyes(r, e, 0.25, 0.37, FACE_EYES, 0.06)
        gape = 0.5 if e.state == "windup" else 0.15
        for s in (1, -1):
            with r.at(0.22, 0.28, s * 0.06, rx=s * gape):
                r.part("cone", 0.02, -0.09, 0, 0.04, 0.17, 0.04, (214, 206, 176), rx=math.pi)
            _bar(r, (0.22, 0.34, s * 0.1), (0.42, 0.26, s * 0.13), 0.03, body)  # its feelers
            for i in range(4):
                _leg(r, i, s, phase + i * math.pi / 2 + (math.pi / 2 if s < 0 else 0), amp, body, CHITIN_BAND,
                     curl, 1.25, 0.6 if hung else 0.0)  # fmt: skip


def silk_spinner(r, e, t):
    """A slow, bloated spider, its pale abdomen swollen with silk and wound in its own thread, a hank of
    it held ready between the forelegs; it tips its spinnerets up over its back to spit."""
    body = hit_tint(SPINNER_BODY) if e.flashing else SPINNER_BODY
    dark = hit_tint(SPINNER_LEG) if e.flashing else SPINNER_LEG
    phase, amp = _gait(e, t, 7)
    curl = death_fall(e, 0.7)
    tip = 0.0
    if e.state == "windup":
        tip = _ease(min(e.state_t / e.windup_time, 1))
    elif e.state == "attack":
        tip = 1 - _ease(min(e.state_t / 0.2, 1))
    with r.at(0, -0.14 * curl, 0):
        swell = 1 + math.sin(t * 1.4) * 0.04 + 0.08 * tip
        with r.at(-0.2, 0.4, 0, rz=0.15 - 0.75 * tip), r.at(-0.42, 0.16, 0):
            r.part("sphere", 0, 0, 0, 1.0 * swell, 0.82 * swell, 0.9 * swell, body)
            for k in range(4):  # the silk wound round it
                r.part("cyl", -0.27 + k * 0.17, 0, 0, 0.84 - abs(k - 1.5) * 0.14, 0.03, 0.9 - abs(k - 1.5) * 0.14,
                       SILK, rz=math.pi / 2 + 0.15 * (k % 2))  # fmt: skip
            for s in (1, -1):
                r.part("sphere", 0.1, 0.3, s * 0.2, 0.2, 0.1, 0.16, (120, 84, 62))
            for k in range(3):  # the spinnerets
                r.part(
                    "cone",
                    -0.5,
                    0.02 + (k - 1) * 0.07,
                    (k % 2) * 0.06 - 0.03,
                    0.07,
                    0.16,
                    0.07,
                    dark,
                    rz=math.pi / 2,
                )
            if tip > 0.3 and e.alive:  # a wad of silk swelling at them
                r.part(
                    "sphere", -0.6, 0.06, 0, 0.26 * tip, 0.26 * tip, 0.26 * tip, (236, 236, 226), glow=True
                )
        r.part("sphere", 0.1, 0.4, 0, 0.46, 0.34, 0.42, dark)
        _eyes(r, e, 0.34, 0.42, FACE_EYES, 0.06)
        for s in (1, -1):
            r.part("cone", 0.32, 0.24, s * 0.06, 0.05, 0.16, 0.05, (214, 206, 176), rx=math.pi)
            for i in range(4):
                _leg(
                    r,
                    i,
                    s,
                    phase + i * math.pi / 2 + (math.pi / 2 if s < 0 else 0),
                    amp,
                    dark,
                    SILK_OLD,
                    curl,
                    1.35,
                )
        if e.alive:  # the hank it is working
            r.part("sphere", 0.52, 0.22 + math.sin(t * 4) * 0.02, 0, 0.16, 0.12, 0.2, SILK)


# --- guests in silk -----------------------------------------------------------------------------------


def _bands(r, turns):
    """Thread wound round a limb or a trunk: each turn (x, y, z, deep, wide, tilt) a ring just proud of it."""
    for x, y, z, deep, wide, tilt in turns:
        r.part("cyl", x, y, z, deep, 0.022, wide, SILK_DARK, rx=tilt, rz=tilt * 0.6)


def _wrapped(r, seed, silk=SILK):
    """A body wound in silk, sat on a seat 0.5 m up and slumped in it: thighs and shins bound together,
    the arms folded under the thread, and a bowed head, its sockets and open mouth hollows in the silk."""
    for s in (-1, 1):
        r.part("sphere", 0.26, 0.58, s * 0.1, 0.6, 0.24, 0.23, silk)  # the thighs
        r.part("sphere", 0.5, 0.55, s * 0.09, 0.21, 0.23, 0.2, silk)  # the knees
        r.part("sphere", 0.5, 0.32, s * 0.075, 0.2, 0.54, 0.18, silk)  # the shins
        r.part("sphere", 0.56, 0.07, s * 0.07, 0.28, 0.13, 0.13, silk)  # the feet
        r.part("sphere", 0.03, 1.12, s * 0.2, 0.2, 0.22, 0.2, silk)  # the shoulders
        _bar(r, (0.04, 1.08, s * 0.24), (0.1, 0.84, s * 0.25), 0.12, silk)  # the arms, folded
        _bar(r, (0.1, 0.84, s * 0.25), (0.2, 0.86 + s * 0.04, -s * 0.05), 0.1, silk)
    r.part("sphere", -0.02, 0.66, 0, 0.4, 0.36, 0.44, silk)  # the hips
    r.part("sphere", 0.0, 0.94, 0, 0.34, 0.62, 0.42, silk)  # the trunk
    _bands(r, [(0.03, 0.7 + k * 0.1, 0, 0.36 - abs(k - 2) * 0.02, 0.55 - abs(k - 2) * 0.03, 0.22 * (k % 2 - 0.5))
               for k in range(5)])  # fmt: skip
    _bands(r, [(0.5, 0.18 + k * 0.12, 0, 0.21, 0.35, 0.3 * (k % 2 - 0.5)) for k in range(4)])
    for k in range(3):
        r.part(
            "cyl", 0.14 + k * 0.13, 0.58, 0, 0.25, 0.022, 0.43, SILK_DARK, rz=math.pi / 2, ry=0.16 * (k - 1)
        )
    _bar(r, (0.0, 1.14, 0), (0.07, 1.3, 0), 0.12, silk)  # the neck
    with r.at(0.1, 1.36, 0, rz=-0.4 - seed % 3 * 0.12, rx=(seed % 5 - 2) * 0.11):
        r.part("sphere", -0.01, 0.03, 0, 0.26, 0.27, 0.23, silk)
        r.part("sphere", 0.05, -0.08, 0, 0.17, 0.2, 0.16, silk)  # the jaw, fallen open
        for z in (-0.048, 0.048):
            r.part("sphere", 0.1, 0.025, z, 0.05, 0.055, 0.06, SILK_HOLLOW)
        r.part("sphere", 0.122, -0.09, 0, 0.04, 0.085, 0.07, SILK_HOLLOW)
        _bar(r, (0.135, 0.07, -0.1), (0.135, -0.03, 0.1), 0.012, SILK_DARK)
        _bands(r, [(0, 0.085, 0, 0.26, 0.235, 0.2), (0.02, -0.03, 0, 0.26, 0.215, -0.25)])


def _chair(r):
    for x in (-0.22, 0.22):
        for z in (-0.22, 0.22):
            r.part("cube", x, 0.22, z, 0.06, 0.44, 0.06, OAK_DARK)
    r.part("cube", 0, 0.46, 0, 0.52, 0.06, 0.52, OAK, tex="wood_plank")
    for z in (-0.22, 0.22):
        r.part("cube", -0.24, 0.9, z, 0.06, 0.9, 0.06, OAK_DARK)
    r.part("cube", -0.24, 1.1, 0, 0.04, 0.5, 0.42, OAK, tex="wood_plank")
    r.part("cube", -0.24, 1.38, 0, 0.07, 0.08, 0.54, OAK_DARK)


def _anchors(r, seed, high=1.2):
    """Threads tying a wrapped body down to the floor round it."""
    for k in range(4):
        a = k * 1.57 + 0.5 + seed % 3 * 0.2
        _bar(r, (0, high, 0), (math.cos(a) * 0.85, 0.02, math.sin(a) * 0.85), 0.014, SILK)


def silk_guest(r, seed, crowned=False):
    """One of the queen's guests, years at her table: sat in a high-backed chair, wound in silk from the
    ankles to the crown of the head. The guest of honour (`crowned`) has been given a circlet."""
    _chair(r)
    _wrapped(r, seed)
    _anchors(r, seed)
    if crowned:
        with r.at(0.06, 1.5, 0, rz=-0.3):
            r.part("cyl", 0, 0, 0, 0.26, 0.04, 0.26, GILT)
            for k in range(5):
                a = k * math.tau / 5
                r.part("cone", math.cos(a) * 0.11, 0.06, math.sin(a) * 0.11, 0.04, 0.09, 0.04, GILT)
    else:  # something they wore, showing at the neck
        r.part("cube", 0.1, 1.2, 0, 0.14, 0.05, 0.2, ((96, 44, 40), (48, 66, 88), (92, 84, 44))[seed % 3])


def silk_watchman(r, seed, seated=False):
    """One of the Green Patrol, taken alive and wound in fresh silk, the watch's red tabard showing through
    a gap and the kettle helm still on: `seated` at the queen's table, or hung up in a web that fills the
    wall behind (-X)."""
    if not seated:
        _hung_watchman(r, seed)
        return
    _chair(r)
    _wrapped(r, seed, SILK_FRESH)
    _anchors(r, seed)
    r.part("cube", 0.17, 1.02, 0.02, 0.03, 0.2, 0.17, WATCH_TABARD, rz=0.2)
    with r.at(0.1, 1.42, 0, rz=-0.4 - seed % 3 * 0.12, rx=(seed % 5 - 2) * 0.11):
        _kettle_helm(r)


def _hung_watchman(r, seed):
    """The body in the web: bound from the feet to the ribs, the legs drawn together and one boot out of
    the silk; over it the mail and tabard he came in, a note pinned to them. One wrist is caught in the web
    over his head, the other arm hangs, and his own head has dropped on his chest, the jaw open."""
    side = 1 if seed % 2 else -1  # the arm that is caught
    web_card(r, -0.92, 1.4, 0, 2.6, 1.95, rgb=_dim(SILK_OLD, 0.8))  # dim, so he stands out against it
    for y, z, to_y, to_z in ((1.5, 0.2, 2.3, 0.85), (1.5, -0.2, 2.35, -0.8), (0.95, 0.18, 0.8, 0.95),
                             (0.95, -0.18, 1.0, -0.95), (0.3, 0.05, 0.03, 0.6), (0.3, -0.05, 0.03, -0.65),
                             (1.6, 0.0, 2.6, 0.1)):  # fmt: skip
        _bar(r, (-0.62, y, z), (-0.93, to_y, to_z), 0.018, SILK)  # the ropes that hold him up
    with r.at(-0.64, 0.05, 0, rx=-side * 0.05):
        for s in (-1, 1):
            r.part("sphere", 0.02, 0.76, s * 0.085, 0.23, 0.6, 0.21, SILK_FRESH)  # the thighs
            r.part("sphere", 0.03, 0.42, s * 0.06, 0.17, 0.52, 0.16, SILK_FRESH)  # the shins
        r.part("sphere", 0.05, 0.16, side * 0.05, 0.15, 0.2, 0.12, SILK_FRESH)  # a foot, still wrapped
        _bar(r, (0.03, 0.24, -side * 0.06), (0.05, 0.14, -side * 0.06), 0.1, LEATHER)  # a boot that isn't
        _bar(r, (0.04, 0.12, -side * 0.06), (0.17, 0.04, -side * 0.07), 0.085, LEATHER)
        r.part("sphere", 0, 1.02, 0, 0.31, 0.44, 0.38, SILK_FRESH)  # the hips
        r.part("sphere", 0, 1.24, 0, 0.3, 0.5, 0.39, SILK_FRESH)  # the ribs
        _bands(r, [(0.03, 0.3, 0, 0.18, 0.25, 0.2), (0.03, 0.42, 0, 0.19, 0.29, -0.16),
                   (0.03, 0.53, 0, 0.2, 0.31, 0.24), (0.02, 0.68, 0, 0.24, 0.37, -0.2),
                   (0.02, 0.8, 0, 0.25, 0.385, 0.14), (0.01, 0.93, 0, 0.305, 0.385, -0.22),
                   (0.0, 1.05, 0, 0.325, 0.395, 0.18), (0.0, 1.17, 0, 0.315, 0.4, -0.12)])  # fmt: skip
        # what the silk has not covered: mail, and the tabard over it
        r.part("frustum", 0, 1.4, 0, 0.27, 0.34, 0.4, WATCH_MAIL, rx=math.pi)
        for s in (-1, 1):
            r.part("sphere", 0, 1.52, s * 0.19, 0.18, 0.18, 0.18, WATCH_MAIL)
        r.part("cube", 0.128, 1.4, 0, 0.02, 0.3, 0.23, WATCH_TABARD, rz=-0.12)
        crest_badge(r, 0.15, 1.46, 0.75)
        for z, high in ((-0.085, 0.1), (-0.03, 0.05), (0.04, 0.12), (0.095, 0.07)):  # its torn hem
            r.part("cube", 0.155, 1.25 - high / 2, z, 0.015, high, 0.05, _dim(WATCH_TABARD, 0.8))
        r.part("cube", 0.172, 1.27, -side * 0.05, 0.008, 0.13, 0.1, (176, 164, 130), rx=0.12)  # the note
        r.part("cube", 0.178, 1.32, -side * 0.05, 0.008, 0.018, 0.018, IRON)
        for z0, z1, y in ((-0.2, 0.17, 1.31), (0.2, -0.12, 1.5)):  # threads drawn over the breast
            _bar(r, (0.15, y, z0), (0.17, y + 0.07, z1), 0.016, SILK)
        # the arm caught overhead, its hand limp out of the knot of silk
        mail = _dim(WATCH_MAIL, 1.35)  # a little polish left on it, to show in the gloom
        elbow, wrist = (-0.04, 1.8, side * 0.4), (-0.16, 2.06, side * 0.36)
        _bar(r, (0, 1.53, side * 0.21), elbow, 0.1, mail)
        _bar(r, elbow, wrist, 0.06, DEAD_SKIN)
        r.part("sphere", *wrist, 0.13, 0.15, 0.13, SILK_FRESH)
        _bar(r, wrist, (-0.28, 2.5, side * 0.5), 0.022, SILK)
        with r.at(wrist[0] + 0.05, wrist[1] + 0.05, wrist[2], rz=0.9, ry=0.3):
            hand(r, DEAD_SKIN, 0.09, bony=True, curl=-0.5)
        # and the one that hangs
        elbow, wrist = (0.02, 1.25, -side * 0.29), (0.1, 1.0, -side * 0.27)
        _bar(r, (0, 1.52, -side * 0.22), elbow, 0.1, mail)
        _bar(r, elbow, wrist, 0.06, DEAD_SKIN)
        with r.at(*wrist):
            hand(r, DEAD_SKIN, 0.09, bony=True, curl=0.35)
        _bar(r, (0.0, 1.54, 0), (0.08, 1.66, -side * 0.02), 0.085, _dim(DEAD_SKIN, 0.85))  # the neck
        with r.at(0.13, 1.71, -side * 0.04, rz=-0.22, rx=-side * 0.24, ry=side * 0.15):
            skull(r, DEAD_SKIN, eyes=(28, 22, 20), jaw=0.4)
            for s in (-1, 1):  # lank hair, and the cheeks fallen in
                r.part("cube", 0.0, -0.04, s * 0.115, 0.13, 0.24, 0.025, HAIR, rx=s * 0.1)
                r.part("cube", 0.07, -0.095, s * 0.065, 0.08, 0.07, 0.02, _dim(DEAD_SKIN, 0.7))
            with r.at(-0.03, 0.06, 0, rz=0.22):
                _kettle_helm(r)


# --- the puzzles --------------------------------------------------------------------------------------


def silk_strand(r, to, open_t, t, high=THREAD_HIGH):
    """One of the four threads: a wad of silk stuck to the wall, and from it a thread as thick as a wrist
    up under the rafters, across, and down to what hangs over `to` (in this prop's own frame). Burnt
    (`open_t`), the flame runs along it from the wall and nothing is left but a scorch."""
    path = [(-0.9, 1.2, 0.0), (-0.75, high, 0.0), (to[0], high, to[1]), (to[0], HANG_HIGH + 0.9, to[1])]
    if open_t > 0:
        r.part("sphere", -0.95, 1.2, 0, 0.12, 0.3, 0.3, (44, 38, 34))
    else:
        r.part("sphere", -0.93, 1.2, 0, 0.22, 0.46, 0.46, SILK)
        for k in range(5):  # stuck out over the stone
            a = k * math.tau / 5 + 0.4
            _bar(r, (-0.92, 1.2, 0), (-0.98, 1.2 + math.sin(a) * 0.55, math.cos(a) * 0.55), 0.03, SILK_DARK)
    if open_t >= 1:
        return
    total = sum(math.dist(a, b) for a, b in itertools.pairwise(path))
    burnt = min(open_t * 1.6, 1.0) * total
    for a, b in itertools.pairwise(path):
        d = math.dist(a, b)
        if burnt >= d:
            burnt -= d
            continue
        if burnt > 0:
            k = burnt / d
            a = tuple(p + (q - p) * k for p, q in zip(a, b, strict=True))
            _flame(r, *a, 0.35, t)
            burnt = 0.0
        _bar(r, a, b, 0.07, SILK)
        mid = tuple((p + q) / 2 for p, q in zip(a, b, strict=True))
        r.part("sphere", *mid, 0.13, 0.13, 0.13, SILK_DARK)  # a knot in it


def _fallen(open_t):
    """How far (0..1) a load has dropped once its thread parts: the thread burns first, then it falls."""
    return min(max(open_t - 0.35, 0.0) / 0.35, 1.0) ** 2


def counterweight(r, open_t, t):
    """The portcullis's counterweight, an iron drum banded and ringed, hung from silk where its chain
    rusted through, over the stone plinth it drops onto."""
    r.part("cube", 0, PLINTH / 2, 0, 1.5, PLINTH, 1.5, WHITE, tex=STONE_TEX)
    r.part("cube", 0, PLINTH + 0.02, 0, 1.2, 0.05, 1.2, _dim(IRON, 0.6))
    k = _fallen(open_t)
    with r.at(0, PLINTH + 0.05 + (HANG_HIGH - PLINTH) * (1 - k), 0):
        r.part("cyl", 0, 0.4, 0, 0.95, 0.75, 0.95, IRON, tex="iron_plate")
        for y in (0.1, 0.4, 0.7):
            r.part("cyl", 0, y, 0, 1.02, 0.07, 1.02, _dim(IRON, 0.7))
        for i in range(4):
            a = i * math.pi / 2
            r.part("sphere", math.cos(a) * 0.5, 0.55, math.sin(a) * 0.5, 0.1, 0.1, 0.1, (112, 78, 54))
        r.part("cube", 0, 0.86, 0, 0.3, 0.16, 0.08, _dim(IRON, 1.2))  # its eye
        if open_t <= 0:
            r.part("sphere", 0, 0.94, 0, 0.3, 0.2, 0.3, SILK)  # the thread made fast


def brood_sack(r, open_t, t, seed):
    """A sack of silk hung from a thread, something stirring in it; dropped, a heap of torn rags."""
    k = _fallen(open_t)
    if k >= 1:
        for i in range(6):
            a = i * 1.05 + seed
            r.part("sphere", math.cos(a) * 0.45, 0.05, math.sin(a) * 0.45, 0.5, 0.1, 0.3, SILK_OLD, ry=a)
        r.part("sphere", 0, 0.08, 0, 0.5, 0.16, 0.5, SILK_DARK)
        return
    stir = math.sin(t * 3 + seed) * 0.05
    with r.at(0, HANG_HIGH * (1 - k) + 0.1, 0, rx=stir, rz=stir * 0.7):
        r.part("sphere", 0, 0.4, 0, 0.8, 1.0, 0.8, SILK)
        r.part("cone", 0, 0.92, 0, 0.36, 0.3, 0.36, SILK)
        for i in range(4):
            r.part("cyl", 0, 0.16 + i * 0.16, 0, 0.8 - abs(i - 1.5) * 0.1, 0.025, 0.8 - abs(i - 1.5) * 0.1,
                   SILK_DARK, rz=0.2 * (i % 2 - 0.5))  # fmt: skip
        for i in range(5):  # small dark shapes pressing at the silk
            a = i * 1.3 + seed
            r.part("sphere", math.cos(a) * 0.36, 0.3 + (i % 3) * 0.13, math.sin(a) * 0.36, 0.13, 0.11, 0.13,
                   (96, 80, 70))  # fmt: skip


def royal_portrait(r, reign, lit, t):
    """One of the Line of Monarchs: a tall gilt frame on the wall behind, its sitter told by what is
    painted with them (a cornerstone, an arched bridge, a mourning veil, a bell; the last scratched out),
    and under it a candle on an iron bracket, alight once you have lit it."""
    x = -0.96
    for dy in (-1, 1):
        r.part("cube", x + 0.02, 2.35 + dy * 0.92, 0, 0.1, 0.12, 1.5, GILT_OLD)
    for dz in (-1, 1):
        r.part("cube", x + 0.02, 2.35, dz * 0.69, 0.1, 1.9, 0.12, GILT_OLD)
        for dy in (-1, 1):
            r.part("cube", x + 0.04, 2.35 + dy * 0.92, dz * 0.69, 0.12, 0.2, 0.2, _dim(GILT_OLD, 1.25))
    ground = ((92, 87, 70), (76, 88, 86), (86, 77, 84), (99, 84, 64), (84, 91, 70))[reign - 1]
    r.part("cube", x, 2.35, 0, 0.04, 1.78, 1.3, ground)
    coat = ((142, 126, 99), (88, 106, 124), (36, 33, 38), (148, 104, 66), (132, 86, 96))[reign - 1]
    f = x + 0.03
    r.part("cube", f, 1.85, 0, 0.02, 0.76, 0.74, coat)  # the shoulders
    r.part("cube", f, 2.2, 0, 0.02, 0.16, 0.5, coat)
    r.part("cube", f + 0.005, 2.52, 0, 0.02, 0.4, 0.28, (162, 140, 114))  # the face
    r.part("cube", f + 0.008, 2.76, 0, 0.02, 0.1, 0.32, GILT_OLD)  # the crown
    for k in range(3):
        r.part("cube", f + 0.008, 2.84, (k - 1) * 0.12, 0.02, 0.08, 0.05, GILT_OLD)
    if reign != 5:
        for z in (-0.06, 0.06):
            r.part("cube", f + 0.018, 2.56, z, 0.01, 0.03, 0.05, (36, 28, 26))
    g = f + 0.02
    if reign == 1:  # the cornerstone, and a grey beard
        r.part("cube", g, 2.32, 0, 0.015, 0.26, 0.24, (150, 146, 138))
        r.part("cube", g, 1.72, 0.1, 0.02, 0.3, 0.44, (138, 134, 122))
    elif reign == 2:  # the bridge, arch on arch behind the king
        r.part("cube", g, 1.82, 0, 0.015, 0.07, 1.16, (146, 138, 116))
        for z in (-0.42, 0.0, 0.42):
            r.part("cube", g, 1.66, z, 0.015, 0.28, 0.08, (146, 138, 116))
        r.part("cube", f, 1.55, 0, 0.018, 0.12, 1.2, (58, 72, 66))
    elif reign == 3:  # the veil
        r.part("cube", g + 0.004, 2.48, 0, 0.01, 0.5, 0.4, (34, 32, 40))
        r.part("cube", g + 0.008, 2.56, 0, 0.01, 0.03, 0.16, (150, 140, 136))
    elif reign == 4:  # the bell
        r.part("frustum", g, 1.82, 0, 0.03, 0.36, 0.36, (136, 112, 68))
        r.part("cube", g, 2.02, 0, 0.02, 0.08, 0.1, (136, 112, 68))
        r.part("cube", g, 1.62, 0, 0.02, 0.06, 0.08, (90, 70, 40))
    else:  # the last of them, scratched through: eight strokes
        for k in range(8):
            r.part("cube", g + 0.004, 2.5 + (k % 3 - 1) * 0.04, (k - 3.5) * 0.045, 0.008, 0.46, 0.014,
                   (206, 200, 178), rx=0.35 - k * 0.04)  # fmt: skip
        r.part("cube", g + 0.002, 2.4, 0, 0.004, 0.3, 0.3, (110, 96, 80))
    r.part("cube", x + 0.12, 1.02, 0, 0.26, 0.05, 0.07, IRON)  # the bracket
    r.part("cyl", x + 0.24, 1.06, 0, 0.18, 0.04, 0.18, IRON)
    r.part("cyl", x + 0.24, 1.17, 0, 0.08, 0.2, 0.08, TALLOW)
    if lit:
        _flame(r, x + 0.24, 1.28, 0, 0.22, t)
        r.part("cube", g + 0.02, 1.42, 0, 0.01, 0.04, 0.9, (255, 196, 110), glow=True)  # gilt catching it
    else:
        r.part("cube", x + 0.24, 1.29, 0, 0.012, 0.05, 0.012, (30, 26, 24))


# --- furniture and garden -----------------------------------------------------------------------------


def great_loom(r, seed):
    """A standing loom as tall as a door: posts, a warp beam and a cloth beam, the warp strung down it, a
    gown half woven on it whose sleeves are all spider silk, and baskets of thread at its foot."""
    for z in (-0.82, 0.82):
        r.part("cube", 0, 1.1, z, 0.14, 2.2, 0.14, OAK, tex="wood_plank")
        r.part("cube", 0.05, 0.08, z, 0.9, 0.14, 0.16, OAK_DARK, tex="wood_plank")
        _bar(r, (0.4, 0.12, z), (0.02, 1.0, z), 0.09, OAK_DARK)
    for y, w in ((2.12, 0.2), (0.62, 0.17)):
        with r.at(0, y, 0, rx=math.pi / 2):
            r.part("cyl", 0, 0, 0, w, 1.75, w, OAK)
    for k in range(17):
        r.part("cube", 0.08, 1.36, -0.72 + k * 0.09, 0.012, 1.5, 0.014, SILK)
    r.part("cube", 0.1, 0.95, 0, 0.03, 0.62, 0.8, GOWN)  # the gown, linen-dark to the waist
    r.part("cube", 0.11, 1.34, 0, 0.03, 0.26, 0.6, SILK)
    for k in range(4):  # its sleeves
        for s in (1, -1):
            r.part("cube", 0.125, 1.36 - k * 0.1, s * 0.48, 0.02, 0.06, 0.46, SILK if k % 2 else SILK_DARK,
                   rx=-s * (0.35 - k * 0.16))  # fmt: skip
    r.part("cube", 0.16, 1.55, 0.1, 0.05, 0.06, 0.34, OAK_DARK)  # the shuttle, left in the shed
    for k in range(3):
        z = -0.5 + k * 0.5 + seed % 2 * 0.08
        r.part("frustum", 0.5, 0.12, z, 0.3, 0.24, 0.3, (116, 92, 58), rx=math.pi)
        r.part("sphere", 0.5, 0.26, z, 0.26, 0.18, 0.26, (SILK, GOWN_WORN, SILK_DARK)[k])


def web_card(r, x, y, z, high, wide, tex="web_orb", rgb=SILK, **turn):
    """A sheet of web (`web_orb`, `web_corner` or `web_rag`) standing in the plane x, `wide` along Z: cut
    out of a texture, so it costs one part however fine its threads."""
    r.part("cube", x, y, z, 0.001, high, wide, rgb, tex=tex, **turn)


def _dead_rose(r, x, y, z, size, turn, petals, wrapped=False):
    """A rose that died open: petals curled round a black heart, nodding on its neck to `turn`; or a knob
    of silk with a little of its red showing (`wrapped`)."""
    with r.at(x, y, z, ry=turn, rz=-0.9):
        if wrapped:
            r.part("sphere", 0, 0, 0, size * 1.1, size * 1.4, size * 1.1, SILK)
            r.part("cube", 0, 0, 0, size * 1.14, size * 0.16, size * 1.14, SILK_DARK, rx=0.3)
            r.part("sphere", 0, size * 0.55, 0, size * 0.5, size * 0.4, size * 0.5, petals)
            return
        r.part("cone", 0, -size * 0.4, 0, size * 0.5, size * 0.5, size * 0.5, LEAF_DEAD, rx=math.pi)
        for k in range(5):
            a = k * math.tau / 5
            r.part("sphere", math.cos(a) * size * 0.36, 0, math.sin(a) * size * 0.36, size * 0.62, size * 0.5,
                   size * 0.3, petals if k % 2 else _dim(petals, 0.75), ry=math.pi / 2 - a)  # fmt: skip
        r.part("sphere", 0, size * 0.12, 0, size * 0.4, size * 0.4, size * 0.4, _dim(ROSE, 0.55))


def _rose_bush(r, x, z, seed, high, canes=4, spread=0.42):
    """A rose bush gone to bare wood, rooted at (x, z): canes arching out of one gnarled stock, thorned,
    with brown leaves still hanging, each ending in a dead bloom, a hip or a snapped end."""
    r.part("frustum", x, 0.24, z, 0.16, 0.2, 0.16, _dim(CANE, 0.75), tex="bark")
    for k in range(canes):
        a = k * math.tau / canes + seed * 0.83
        out = spread * (0.7 + (k * 3 + seed) % 4 * 0.14)
        up = high * (0.72 + (k * 5 + seed) % 4 * 0.1)
        c, s = math.cos(a), math.sin(a)
        foot = (x, 0.26, z)
        mid = (x + c * out * 0.35, 0.2 + up * 0.62, z + s * out * 0.35)
        top = (x + c * out, 0.2 + up, z + s * out)
        _bar(r, foot, mid, 0.05, CANE)
        _bar(r, mid, top, 0.034, _dim(CANE, 1.25))
        for i in range(3):  # thorns and shrivelled leaves up the cane
            f = 0.35 + i * 0.3
            px, py, pz = (foot[n] + (mid[n] - foot[n]) * f for n in range(3))
            r.part("cone", px + s * 0.04, py, pz - c * 0.04, 0.03, 0.09, 0.03, _dim(CANE, 1.4), rx=1.2, ry=a)
            qx, qy, qz = (mid[n] + (top[n] - mid[n]) * f for n in range(3))
            r.part("wedge", qx, qy - 0.06, qz, 0.1, 0.13, 0.03, LEAF_DEAD, ry=a + i * 2.1, rx=0.5)
        end = (k + seed) % 4
        if end < 3:
            petals = DEAD_PETALS[(k + seed // 2) % len(DEAD_PETALS)]
            _dead_rose(r, *top, 0.17 + (seed + k) % 3 * 0.025, -a, petals, wrapped=end == 2)
        else:
            r.part("sphere", *top, 0.07, 0.09, 0.07, ROSE)  # a hip


def _garden_spider(r, x, y, z, size=0.1):
    """A small pale spider head down on its web, in the plane x."""
    r.part("sphere", x, y + size * 0.4, z, size * 0.8, size * 1.2, size, SPINNER_BODY)
    r.part("sphere", x, y - size * 0.4, z, size * 0.6, size * 0.6, size * 0.6, CHITIN)
    for s in (-1, 1):
        for k in range(4):
            _bar(
                r, (x, y - size * 0.2, z), (x, y + (k - 1.6) * size * 0.8, z + s * size * 1.5), 0.014, CHITIN
            )


def rose_bed(r, seed):
    """A bed of roses long dead and long spun over: a mossy stone kerb, one stone of it slipped, grey
    earth under fallen leaves and petals, and the bushes in one of four looks by `seed`: a thicket with
    an orb web slung between its canes; a bush shrouded in a tent of old silk; a standard rose on one
    tall stem, rags hanging from its crown; or two low bushes joined by a sheet with prey wound in it."""
    for s in (1, -1):
        r.part("cube", s * 0.8, 0.1, 0, 0.16, 0.22, 1.76, WHITE, tex=STONE_TEX)
    r.part("cube", 0, 0.1, 0.8, 1.44, 0.2, 0.16, WHITE, tex=STONE_TEX)
    r.part("cube", -0.36, 0.1, -0.8, 0.72, 0.2, 0.16, WHITE, tex=STONE_TEX)
    r.part("cube", 0.36, 0.08, -0.84, 0.66, 0.2, 0.16, WHITE, tex=STONE_TEX, ry=0.16, rz=-0.06)  # slipped
    r.part("cube", 0, 0.08, 0, 1.46, 0.16, 1.46, EARTH, tex="dirt")
    r.part("sphere", 0, 0.14, 0, 1.3, 0.16, 1.3, (104, 88, 62), tex="leaf_litter")
    for k in range(7):  # petals and leaves come down
        a = k * 2.4 + seed
        d = 0.3 + k * 0.07
        r.part("cube", math.cos(a) * d, 0.205 - k * 0.004, math.sin(a) * d, 0.09, 0.015, 0.07,
               DEAD_PETALS[k % 3] if k % 2 else LEAF_DEAD, ry=a)  # fmt: skip
    look = (seed * 2654435761 >> 7) % 4
    if look == 0:
        for k, (x, z) in enumerate(((-0.38, -0.4), (0.36, -0.08), (-0.2, 0.44))):
            _rose_bush(r, x, z, seed + k, 0.85 + (seed + k) % 3 * 0.13)
        with r.at(0.02, 0.74, 0.02, ry=0.5 + seed % 3 * 0.4):
            web_card(r, 0, 0, 0, 1.0, 1.15, rx=0.2)
            _garden_spider(r, 0.03, 0.04, -0.04)
        with r.at(-0.2, 0.5, 0.5, ry=-0.9):
            web_card(r, 0, 0, 0, 0.6, 0.6, rgb=SILK_DARK, rx=1.1)
    elif look == 1:
        _rose_bush(r, 0, 0, seed, 1.15, canes=5, spread=0.4)
        for k in range(6):  # the tent: rags from the bush's crown down to the kerb
            with r.at(0, 0, 0, ry=k * math.tau / 6 + seed):
                web_card(r, 0.4, 0.74, 0, 1.1, 0.72, tex="web_rag", rgb=SILK if k % 2 else SILK_OLD, rz=0.42)
        r.part("sphere", 0, 1.26, 0, 0.36, 0.16, 0.36, SILK)
        for k in range(4):
            a = k * math.pi / 2 + 0.6
            _bar(r, (0, 1.28, 0), (math.cos(a) * 0.82, 0.22, math.sin(a) * 0.82), 0.016, SILK)
    elif look == 2:
        _bar(r, (0, 0.14, 0), (0.05, 1.2, 0.03), 0.08, _dim(CANE, 0.85))  # the standard, tied to its stake
        _bar(r, (-0.12, 0.1, 0.05), (-0.06, 1.3, 0.05), 0.05, OAK)
        r.part("cyl", -0.02, 0.8, 0.03, 0.2, 0.05, 0.14, SILK_OLD)
        with r.at(0.05, 0.94, 0.03):
            _rose_bush(r, 0, 0, seed, 0.5, canes=6, spread=0.52)
            for k in range(3):
                with r.at(0, 0, 0, ry=k * 2.1 + seed):
                    web_card(r, 0.36, 0.16, 0, 0.8, 0.6, tex="web_rag", rgb=SILK if k else SILK_DARK)
            web_card(r, 0, 0.36, 0, 0.85, 1.0, ry=seed * 0.7)
        for s in (-1, 1):  # two more at its foot, cut back to the stock
            _rose_bush(r, s * 0.46, -s * 0.4, seed + s, 0.45, canes=3, spread=0.24)
    else:
        _rose_bush(r, -0.4, -0.3, seed, 0.95)
        _rose_bush(r, 0.4, 0.34, seed + 3, 0.8)
        with r.at(0, 0.62, 0, ry=-0.7):  # the sheet slung between them, sagging
            web_card(r, 0, 0.06, 0, 1.2, 1.3, rx=0.1, rz=1.15)
            web_card(r, 0.1, -0.16, 0, 0.5, 0.9, tex="web_rag")
            for k, (z, size) in enumerate(((-0.24, 0.2), (0.2, 0.14))):  # a thrush, a moth: something once
                r.part("sphere", 0.08, 0.02 - k * 0.05, z, size, size * 0.8, size * 1.7, SILK, rx=0.3)
                r.part("cube", 0.08, 0.02 - k * 0.05, z, size * 1.04, size * 0.84, 0.03, SILK_DARK, rx=0.3)
    for k in range(3):  # threads moored to the kerb
        a = seed * 1.3 + k * 2.2
        x, z = math.cos(a), math.sin(a)
        m = 0.8 / max(abs(x), abs(z))
        _bar(r, (x * 0.3, 0.75, z * 0.3), (x * m, 0.2, z * m), 0.014, SILK)


def dry_fountain(r, seed):
    """A garden fountain with no water in it: a broad mossy basin choked with leaves and silk, a stem, a
    tilted bowl, and what is left of a dancing figure on top."""
    r.part("cyl", 0, 0.06, 0, 1.96, 0.12, 1.96, WHITE, tex=STONE_TEX)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        r.part("cube", math.cos(a) * 0.84, 0.32, math.sin(a) * 0.84, 0.16, 0.52, 0.74, WHITE, tex=STONE_TEX,
               ry=-a)  # fmt: skip
    r.part("cyl", 0, 0.2, 0, 1.6, 0.1, 1.6, (70, 60, 40), tex="leaf_litter")
    for i in range(4):
        a = i * 1.7 + seed
        r.part("sphere", math.cos(a) * 0.5, 0.28, math.sin(a) * 0.5, 0.4, 0.12, 0.3, SILK_OLD)
    r.part("cyl", 0, 0.75, 0, 0.26, 1.1, 0.26, WHITE, tex=STONE_TEX)
    with r.at(0, 1.3, 0, rx=0.12, rz=-0.08):
        r.part("cyl", 0, 0, 0, 0.95, 0.14, 0.95, WHITE, tex=STONE_TEX)
        r.part("cyl", 0, 0.08, 0, 0.8, 0.02, 0.8, (48, 52, 40))
        r.part("frustum", 0, 0.34, 0, 0.3, 0.55, 0.3, WHITE, tex=STONE_TEX)  # the dancer's skirts
        r.part("cube", 0.02, 0.72, 0, 0.16, 0.24, 0.22, WHITE, tex=STONE_TEX, rz=-0.1)
        _bar(r, (0, 0.8, 0.1), (0.1, 1.1, 0.28), 0.07, (124, 124, 108))  # one arm left, flung up
    for k in range(5):
        a = k * math.tau / 5 + seed
        _bar(r, (0, 1.28, 0), (math.cos(a) * 0.85, 0.58, math.sin(a) * 0.85), 0.014, SILK)


def web_span(r, seed, span):
    """A great web strung `span` metres along Z between two statues, over your head: two sagging ropes of
    silk, the threads laced between them, and rags of it hanging."""
    n = max(int(span), 4)

    def rope(k, top):
        f = k / n * 2 - 1
        return (math.sin(k * 1.9 + seed) * 0.12, (2.75 if top else 2.2) + 0.65 * f * f, f * span / 2)

    for k in range(n):
        for top in (True, False):
            _bar(r, rope(k, top), rope(k + 1, top), 0.035, SILK)
        _bar(r, rope(k, True), rope(k + 1, False), 0.014, SILK_DARK)
        _bar(r, rope(k, False), rope(k + 1, True), 0.014, SILK_DARK)
        if (k * 3 + seed) % 4 == 0:
            x, y, z = rope(k, False)
            drop = 0.25 + (k * 5 + seed) % 3 * 0.12
            r.part("cube", x, y - drop / 2, z, 0.02, drop, 0.16, SILK_OLD)
    _, y, _ = rope(n // 2, False)
    r.part("sphere", 0, y + 0.1, 0.6, 0.3, 0.5, 0.3, SILK)  # something small, wrapped and kept


# --- the towers ---------------------------------------------------------------------------------------


def loom_tower(r, seed, height=22.0, width=4.4, style="round"):
    """One of the castle's towers, over the trees from across the river: a shaft of pale, mossy stone
    with ivy up it, slit windows a few of which show a green light, a broken parapet, a steep slate roof
    (the `keep`'s square, with a turret at two of its corners) and web strung from its eaves."""
    half = width / 2
    if style == "keep":
        for k in range(math.ceil(height / 4)):  # in lifts, so the stone's courses keep their size
            h = min(4.0, height - k * 4)
            r.part("cube", 0, k * 4 + h / 2, 0, width, h, width, WHITE, tex=STONE_TEX)
    else:
        for k in range(math.ceil(height / 4)):
            h = min(4.0, height - k * 4)
            r.part("cyl", 0, k * 4 + h / 2, 0, width, h, width, WHITE, tex=STONE_TEX)
    lip = width + 0.7
    kind = "cube" if style == "keep" else "cyl"
    r.part(kind, 0, height - 0.2, 0, lip, 0.6, lip, (200, 200, 190), tex=STONE_TEX)
    for k in range(12):  # the parapet's merlons, some fallen
        if (k * 7 + seed) % 5 == 0:
            continue
        a = k * math.tau / 12
        d = lip / 2 - 0.2
        if style == "keep":
            m = max(abs(math.cos(a)), abs(math.sin(a)))
            d /= m
        r.part("cube", math.cos(a) * d, height + 0.5, math.sin(a) * d, 0.5, 0.9, 0.7, WHITE, tex=STONE_TEX,
               ry=0 if style == "keep" else -a)  # fmt: skip
    roof = height * 0.28
    r.part("cone", 0, height + 0.2 + roof / 2, 0, width * 0.96, roof, width * 0.96, SLATE, tex="slate")
    _bar(r, (0, height + roof, 0), (0.1, height + roof + 1.4, 0), 0.1, IRON)
    if style == "keep":
        for dx, dz in ((1, 1), (-1, -1)):
            x, z = dx * half, dz * half
            r.part("cyl", x, height - 1.0, z, 1.7, 5.0, 1.7, WHITE, tex=STONE_TEX)
            r.part("cone", x, height + 2.9, z, 2.0, 2.8, 2.0, SLATE, tex="slate")
    for k in range(5):  # slit windows up it, on each side
        y = height * (0.3 + 0.14 * k)
        for face in range(4):
            a = face * math.pi / 2
            lit = (seed + k * 3 + face * 2) % 4 == 0
            with r.at(math.cos(a) * half, y, math.sin(a) * half, ry=-a):
                r.part("cube", 0, 0, 0, 0.16, 1.5, 0.62, (140, 140, 126))
                r.part("cube", 0.05, 0, 0, 0.12, 1.2, 0.34, PANE if lit else (20, 24, 22), glow=lit)
    for k in range(9):  # ivy climbing it
        a = k * 0.7 + seed
        high = height * (0.25 + (k * 3 % 5) * 0.1)
        r.part("cube", math.cos(a) * half, high / 2, math.sin(a) * half, 0.3, high, 0.9, (110, 130, 90),
               tex="vine_wall", ry=-a)  # fmt: skip
    for k in range(5):  # and old web from the eaves
        a = k * math.tau / 5 + seed
        _bar(r, (math.cos(a) * half * 1.15, height, math.sin(a) * half * 1.15),
             (math.cos(a + 0.5) * half * 1.02, height - 3.5 - k % 3, math.sin(a + 0.5) * half * 1.02), 0.06,
             SILK_DARK)  # fmt: skip
