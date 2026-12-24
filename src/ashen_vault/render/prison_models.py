"""Models for the Abandoned Prison under Harrowmere's well: the Hollow Inmates (the prisoners it was shut
on, gone hollow in their cells), the remains of those who died in their chains, and the faceless idols
of the old gods its chapel made them kneel to. Original low-poly models assembled from primitives;
like everything in `models`, they face +X (a wall prop's wall is at -X)."""

import math
import random
from collections.abc import Callable
from typing import NamedTuple

from ashen_vault.render.parts import (
    BONE,
    CALL_PLATE,
    CREST_GOLD,
    DARK_IRON,
    IRON,
    LEATHER,
    PASSAGE_DARK,
    WHITE,
    _bar,
    _dim,
    _mix,
    _swing_pose,
    crest_badge,
    death_fall,
    hand,
    hit_tint,
    ribcage,
    skull,
    walk_cycle,
)
from ashen_vault.render.rig import scale

INMATE_SKIN = (150, 136, 118)  # grey, sunless skin stretched over bone
INMATE_RAGS = (92, 80, 62)  # what is left of a prison smock
RAGS_DARK = (62, 52, 42)
GRIME = (48, 40, 34)
RUST = (104, 62, 40)
IDOL_STONE = (104, 98, 92)
IDOL_DARK = (66, 62, 60)
OFFERING = (110, 26, 22)  # old blood, dried on the idol's bowl


def _links(r, a, b, sag, n, rgb=IRON):
    """A chain of `n` links hanging from point a to point b, sagging `sag` metres in the middle."""
    pts = []
    for i in range(n + 1):
        k = i / n
        pts.append((_mix(a[0], b[0], k), _mix(a[1], b[1], k) - sag * 4 * k * (1 - k), _mix(a[2], b[2], k)))
    for i in range(n):
        _bar(r, pts[i], pts[i + 1], 0.045 if i % 2 else 0.03, rgb)


def _cuff(r, rgb=DARK_IRON):
    """An iron manacle round a limb at the origin, the limb running along Y."""
    r.part("cyl", 0, 0, 0, 0.15, 0.08, 0.15, rgb)
    r.part("cube", 0.08, 0, 0, 0.04, 0.05, 0.05, RUST)  # its hasp


def hollow_inmate(r, e, t):
    """A prisoner the prison was shut on, gone hollow in the dark: gaunt and grey, ribs showing through
    a torn smock, an iron collar on its neck, manacles on its wrists with a length of chain still
    running between them and a cuff on one ankle trailing links. Left alone it kneels where it was
    made to, head bowed and rocking; roused, it shambles at you hunched, raises its chained hands
    overhead and brings the chain down. Slain, its knees fold and it pitches forward onto its face."""
    fall = death_fall(e, 0.7)
    kneel = 1.0 if e.state == "idle" else 0.0
    swing = walk_cycle(e, t) * 0.55 * (1 - kneel)
    skin = hit_tint((236, 226, 214)) if e.flashing else INMATE_SKIN
    shade = _dim(skin, 0.72)
    rags = INMATE_RAGS
    rock = math.sin(t * 1.3) * 0.06 * kneel  # rocking at its prayers
    hip = 0.88 - 0.36 * kneel
    lean = 0.35 + 0.35 * kneel + rock + 1.1 * fall
    with r.at(0, -0.42 * fall, 0), r.at(0, hip, 0, rz=-lean), r.at(0, -hip, 0):
        # Legs: bare and knobbed; kneeling, the thighs stand under it and the shins lie flat behind.
        for i, (side, a) in enumerate(((-0.12, swing), (0.12, -swing))):
            thigh = a + 0.15 * kneel + lean * kneel + 1.3 * fall
            with r.at(0, hip, side, rz=thigh):
                r.part("cube", 0, -0.22, 0, 0.12, 0.44, 0.12, skin)
                r.part("cube", 0, -0.08, 0, 0.17, 0.18, 0.16, rags)  # the smock's ragged hem
                r.part("sphere", 0.02, -0.44, 0, 0.13, 0.11, 0.13, shade)  # the knee
                with r.at(0, -0.44, 0, rz=-0.2 - 1.72 * kneel - 1.8 * fall):
                    r.part("cube", 0, -0.2, 0, 0.1, 0.42, 0.1, skin)
                    r.part("cube", 0.06, -0.41, 0, 0.22, 0.05, 0.1, shade)  # the bare foot
                    if i == 0:  # an iron cuff on its left ankle, a few links trailing from it
                        with r.at(0, -0.34, 0):
                            _cuff(r)
                        _links(r, (-0.04, -0.36, 0.06), (-0.4, -0.42, 0.12), 0.06, 4)
        # Hips and the torn smock.
        r.part("cube", 0, 0.94, 0, 0.22, 0.18, 0.32, rags)
        r.part("cube", 0, 0.86, 0, 0.24, 0.05, 0.34, RAGS_DARK)  # a rope belt
        for j, z in enumerate((-0.13, -0.04, 0.05, 0.14)):  # strips of it hanging
            r.part("cube", 0.1, 0.72 - 0.03 * (j % 2), z, 0.02, 0.24 + 0.05 * (j % 3), 0.07, _dim(rags, 0.9))
        with r.at(0, 0.98, 0):
            # A chest of skin over bone, the smock torn open down its front.
            r.part("cube", -0.02, 0.28, 0, 0.2, 0.54, 0.32, skin)
            with r.at(0.06, 0.48, 0):
                ribcage(r, _dim(skin, 1.08), ribs=4, width=0.3, spacing=0.07, depth=0.08)
            r.part("cube", -0.04, 0.28, -0.13, 0.22, 0.5, 0.08, rags)  # the smock's two flaps
            r.part("cube", -0.04, 0.28, 0.13, 0.22, 0.5, 0.08, rags)
            r.part("cube", -0.1, 0.33, 0, 0.06, 0.46, 0.3, RAGS_DARK)  # its back
            r.part("cube", 0.09, 0.06, 0, 0.04, 0.12, 0.2, GRIME)  # the sunken belly
            r.part("cube", -0.12, 0.5, 0, 0.1, 0.06, 0.22, shade)  # the knobs of its spine
            # Neck, iron collar and the head, hung low, hair lank over its face.
            r.part("cube", 0.02, 0.62, 0, 0.08, 0.12, 0.08, skin)
            r.part("cyl", 0.02, 0.62, 0, 0.2, 0.06, 0.2, DARK_IRON)
            r.part("cube", -0.08, 0.6, 0, 0.04, 0.1, 0.04, RUST)  # the collar's ring
            with r.at(0.06, 0.78, 0, rz=-0.4 - 0.3 * kneel):
                r.part("sphere", 0, 0, 0, 0.2, 0.24, 0.19, skin)
                r.part("cube", 0.09, -0.02, 0, 0.04, 0.06, 0.14, GRIME)  # sunken eyes
                r.part("cube", 0.1, -0.1, 0, 0.03, 0.04, 0.08, (40, 26, 24))  # a slack mouth
                r.part("cube", 0.08, -0.12, 0, 0.06, 0.04, 0.1, shade)  # the jaw
                for z in (-0.08, -0.03, 0.03, 0.08):  # lank hair
                    r.part("cube", -0.02, -0.02, z, 0.18, 0.26, 0.03, (52, 46, 40))
            # Arms: thin as sticks, manacled at the wrists with a chain between them. They hang or
            # fold in prayer; roused, they rise overhead and bring the chain down.
            raise_ = _swing_pose(e, 0.35, 2.75, 0.55)
            arm = _mix(raise_, 0.9, kneel) - 0.4 * fall
            fore = 0.5 * kneel + 0.15
            reach = 0.3
            wrists = []
            for side in (-0.2, 0.2):
                with r.at(0, 0.5, side, rz=arm):
                    r.part("sphere", 0, 0, 0, 0.11, 0.11, 0.11, shade)  # the shoulder's bony knob
                    r.part("cube", 0, -0.15, 0, 0.08, 0.3, 0.08, skin)
                    with r.at(0, -reach, 0, rz=fore):
                        r.part("cube", 0, -0.14, 0, 0.07, 0.28, 0.07, skin)
                        with r.at(0, -0.24, 0):
                            _cuff(r)
                        with r.at(0, -0.3, 0):
                            hand(r, skin, 0.1, bony=True, curl=0.9)
                a = arm + fore
                wx = reach * math.sin(arm) + 0.24 * math.sin(a)
                wy = 0.5 - reach * math.cos(arm) - 0.24 * math.cos(a)
                wrists.append((wx, wy, side))
            _links(r, wrists[0], wrists[1], 0.18 * (1 - kneel * 0.5), 6)  # the chain between its hands


PLATE_IRON = (124, 118, 112)  # plain iron, worn bright in the middle by feet
PLATE_RING = (150, 142, 130)  # the prison's dressed stone, a shade paler than the flags round it
PLATE_RUST = (150, 78, 42)
PLATE_RECESS = (8, 6, 6)
PLATE_RING_STONES = 12
# The rust on its face: blotches (x, z, across) and streaks (x, z, length, turn).
PLATE_BLOTCHES = ((0.12, -0.08, 0.16), (-0.16, 0.1, 0.11), (0.02, 0.2, 0.07))
PLATE_STREAKS = ((-0.06, -0.14, 0.26, 0.5), (0.14, 0.12, 0.18, -0.9))


def cage_call_plate(r, sink=0.0):
    """A cage lift's Call Plate (`lift model=cage`), set in the landing's floor just out from the shaft:
    a plain round plate of iron, blotched and streaked with rust, lying in a ring of the prison's stone
    over a dark recess, so it reads at a glance as something to step on. The plate sinks `sink` metres
    into its ring under your weight; the ring and the recess stay."""
    radius = CALL_PLATE / 2
    r.part("cyl", 0, 0.003, 0, CALL_PLATE - 0.04, 0.006, CALL_PLATE - 0.04, PLATE_RECESS)  # the recess
    for i in range(PLATE_RING_STONES):  # the ring of stone round it
        a = i * 2 * math.pi / PLATE_RING_STONES
        r.part("cube", math.cos(a) * radius, 0.012, math.sin(a) * radius, 0.1, 0.025,
               2 * math.pi * radius / PLATE_RING_STONES + 0.02, PLATE_RING, tex="stone_brick",
               ry=-a)  # fmt: skip
    y = 0.035 - sink
    face = CALL_PLATE - 0.14
    r.part("cyl", 0, y, 0, face, 0.02, face, PLATE_IRON)  # the plate
    for x, z, d in PLATE_BLOTCHES:
        r.part("cyl", x, y + 0.011, z, d, 0.003, d * 0.8, PLATE_RUST)
    for x, z, length, turn in PLATE_STREAKS:
        r.part("cube", x, y + 0.011, z, length, 0.003, 0.03, _dim(PLATE_RUST, 0.85), ry=turn)


SCREE_FOOT = 0.5  # how far the tumbled blocks at a heap's foot jut out over the floor below it
SCREE_DARK = (150, 140, 128)


def scree(r, seed, falls):
    """A heap of fallen masonry under a broken rail: where its top falls away to a floor below
    (`falls`, from `TileMap.falls`: {(dx, dz): drop} round the tile), its face is tumbled blocks of
    ashlar and rough stone piled on one another, jutting farther the lower they lie, out to
    `SCREE_FOOT` over the floor below, and the crest broken; on top, ashlar and a length of the rail's
    coping that came down with it. Built on the heap's top, in the world's axes."""
    rng = random.Random(seed)
    for (dx, dz), drop in falls.items():
        corner = dx and dz
        if corner and not (falls.get((dx, 0)) == drop and falls.get((0, dz)) == drop):
            continue  # a corner piles up only where the floor below turns it
        ex, ez = (0, 0) if corner else (abs(dz), abs(dx))  # along the face
        rows = max(math.ceil(drop / 0.42), 1)
        for row in range(rows + 1):
            k = row / rows  # 0 at the foot, 1 at the crest
            y = -drop + k * drop
            per = 1 if corner else 4 + rng.randrange(2)
            for i in range(per):
                s = 0.34 + rng.random() * 0.26 - k * 0.1
                jut = SCREE_FOOT * (1 - k) + rng.random() * 0.1  # how far its face stands out
                e = 0.0 if corner else (i + 0.5) / per * 2 - 1 + (rng.random() - 0.5) * 0.25
                deep = s * 1.2
                if corner:
                    ox, oz = dx * (1 + jut * 0.7 - deep / 2), dz * (1 + jut * 0.7 - deep / 2)
                else:
                    ox = dx * (1 + jut - deep / 2) + ex * e
                    oz = dz * (1 + jut - deep / 2) + ez * e
                r.part("cube", ox, y + s * 0.3, oz, deep if dx else s * 1.3, s * 0.8, deep if dz else s * 1.3,
                       WHITE if rng.random() < 0.55 else SCREE_DARK,
                       tex="stone_brick" if rng.random() < 0.5 else "rough_stone", ry=(rng.random() - 0.5) * 0.6,
                       rx=(rng.random() - 0.5) * 0.4, rz=(rng.random() - 0.5) * 0.4)  # fmt: skip
    for _ in range(4):  # ashlar and loose stones on top
        s = 0.16 + rng.random() * 0.26
        r.part("cube", (rng.random() - 0.5) * 1.3, s * 0.3, (rng.random() - 0.5) * 1.3, s * 1.4, s * 0.7, s,
               WHITE if rng.random() < 0.6 else SCREE_DARK, tex="stone_brick", ry=rng.random() * 3,
               rz=(rng.random() - 0.5) * 0.5)  # fmt: skip
    with r.at((rng.random() - 0.5) * 0.6, 0.14, (rng.random() - 0.5) * 0.6, ry=rng.random() * 3, rz=0.12):
        r.part("cube", 0, 0, 0, 1.3, 0.24, 0.42, WHITE, tex="stone_brick")  # the rail's coping, fallen
    for _ in range(5):  # chips
        s = 0.06 + rng.random() * 0.08
        r.part("cube", (rng.random() - 0.5) * 1.7, s / 2, (rng.random() - 0.5) * 1.7, s, s * 0.7, s,
               SCREE_DARK, ry=rng.random() * 3)  # fmt: skip


def prisoner_remains(r, seed):
    """A prisoner who died in their chains and was left to hang: a skeleton slumped against the wall
    behind (-X), its wrists still held up in iron rings on short chains, its rags rotted to shreds and
    its head fallen on its chest; the shin bones lie spilled on the floor before it."""
    lean = 0.08 * ((seed % 3) - 1)
    r.part("cube", -0.96, 1.85, 0, 0.06, 0.2, 1.0, DARK_IRON)  # the iron bar the chains hang from
    for side in (-1, 1):
        r.part("cube", -0.93, 1.85, side * 0.38, 0.04, 0.06, 0.06, RUST)  # its staples
        _links(r, (-0.9, 1.82, side * 0.38), (-0.72, 1.45, side * 0.32), 0.03, 3)
        with r.at(-0.72, 1.42, side * 0.32):
            _cuff(r)
    with r.at(-0.72, 0.0, 0, rx=lean):
        # Sat on the floor, its back to the wall, its knees drawn up.
        r.part("cube", 0.0, 0.12, 0, 0.18, 0.1, 0.3, BONE)  # the pelvis
        r.part("cube", 0.06, 0.18, 0, 0.12, 0.14, 0.34, INMATE_RAGS)  # the rag about its hips
        _bar(r, (0.0, 0.18, 0), (0.0, 0.66, 0), 0.05, _dim(BONE, 0.85))  # the spine
        with r.at(0.04, 0.6, 0):
            ribcage(r, BONE, ribs=4, width=0.3, spacing=0.07, depth=0.12)
        r.part("cube", 0.0, 0.66, 0, 0.08, 0.04, 0.36, BONE)  # the collarbones
        for side in (-1, 1):  # the arms, held up to the cuffs above
            sh = (0.0, 0.66, side * 0.18)
            el = (0.02, 1.05, side * 0.3)
            _bar(r, sh, el, 0.045, BONE)
            _bar(r, el, (0.0, 1.38, side * 0.32), 0.04, BONE)
            knee = (0.38, 0.42, side * 0.12)  # the legs, drawn up
            _bar(r, (0.04, 0.12, side * 0.1), knee, 0.05, BONE)
            _bar(r, knee, (0.62, 0.05, side * 0.14), 0.045, BONE)
        with r.at(0.1, 0.76, 0.02 * (seed % 2), rz=-0.7):  # the skull, fallen on its chest
            skull(r, BONE)
    for i in range(2 + seed % 2):  # bones fallen to the floor before it
        a = seed * 1.7 + i * 2.1
        r.part("cube", 0.2 + 0.25 * i, 0.03, math.sin(a) * 0.4, 0.38, 0.05, 0.05, _dim(BONE, 0.9), ry=a)


# The Lost Watch: the town watch's gear (as Aldous and Tobin wear it) gone dull and faded in the dark.
WATCH_TABARD = (96, 42, 38)  # the realm's red, faded
WATCH_MAIL = (86, 84, 82)
WATCH_HELM = (104, 104, 108)
WATCH_SHIELD_PAINT = (56, 62, 80)
HAFT_WOOD = (84, 62, 40)
SPLINTER_WOOD = (132, 104, 70)  # the pale wood where a haft snapped
WATCH_POSES = ("slumped", "face_down", "sat")


def watch_pose(seed):
    """Which way a watchman of the Lost Watch fell, by its tile's seed."""
    return WATCH_POSES[seed % len(WATCH_POSES)]


def _turned(origin, lean, p):
    """Point p of a frame at `origin` turned `lean` radians about Z, in the frame around it."""
    c, s = math.cos(lean), math.sin(lean)
    return (origin[0] + p[0] * c - p[1] * s, origin[1] + p[0] * s + p[1] * c, origin[2] + p[2])


def _watch_head(r, helmed=True):
    """A skull facing +X under the watch's kettle helm, its mail coif fallen over the back of the neck;
    unless the helm was knocked off (`_kettle_helm` draws it where it rolled)."""
    skull(r, BONE)
    if helmed:
        r.part("cube", -0.06, -0.05, 0, 0.18, 0.2, 0.3, WATCH_MAIL)  # the coif behind the jaw
        _kettle_helm(r)


def _kettle_helm(r):
    """The watch's kettle helm, crown up, its brim 0.075 m over the origin: a crown, a comb, a broad
    brim and a band, rust eating at it."""
    r.part("frustum", -0.01, 0.15, 0, 0.3, 0.16, 0.3, WATCH_HELM)  # the crown
    r.part("cube", -0.01, 0.235, 0, 0.2, 0.025, 0.035, _dim(WATCH_HELM, 1.15))  # its comb
    r.part("frustum", -0.01, 0.075, 0, 0.46, 0.035, 0.46, _dim(WATCH_HELM, 0.9))  # the brim
    r.part("cube", -0.01, 0.1, 0, 0.31, 0.03, 0.31, _dim(WATCH_HELM, 0.65))  # the band
    r.part("cube", 0.12, 0.08, 0.1, 0.08, 0.02, 0.1, RUST)  # rust eating the brim


def _watch_torso(r, seed):
    """The trunk in a frame at the pelvis, the spine up +Y and the breast to +X: a mail coat over the
    bones, the faded red tabard over it with the realm's crest on the breast, belted, torn here and
    there, the collarbones and the neck's bones bare above it."""
    r.part("cube", 0, 0, 0, 0.16, 0.1, 0.3, BONE)  # the pelvis
    r.part("cube", 0, -0.02, 0, 0.24, 0.14, 0.4, _dim(WATCH_MAIL, 0.9))  # the coat's skirt
    r.part("cube", 0, 0.31, 0, 0.24, 0.44, 0.38, WATCH_MAIL)  # the mail coat, hollow but for bone
    r.part("cube", 0, 0.53, 0, 0.22, 0.05, 0.44, _dim(WATCH_MAIL, 0.8))  # its shoulders
    r.part("cube", 0.121, 0.22 + 0.04 * (seed // 3 % 3), 0.12, 0.01, 0.1, 0.08, RUST)
    for side in (1, -1):  # the tabard, front and back
        r.part("cube", side * 0.128, 0.26, 0, 0.012, 0.5, 0.24, WATCH_TABARD)
        r.part("cube", side * 0.13, -0.04, 0.02 * side, 0.012, 0.14, 0.2, _dim(WATCH_TABARD, 0.85),
               rz=side * 0.12)  # fmt: skip
        for dz in (-1, 1):  # its dark hemmed edges
            r.part("cube", side * 0.134, 0.26, dz * 0.12, 0.012, 0.5, 0.02, _dim(WATCH_TABARD, 0.6))
    r.part("cube", 0, 0.545, 0, 0.26, 0.02, 0.24, WATCH_TABARD)  # over the shoulders
    r.part("cube", 0.137, 0.17, -0.06, 0.006, 0.16, 0.035, _dim(WATCH_MAIL, 0.7), rz=0.3)  # a rent
    r.part("cube", 0, 0.09, 0, 0.27, 0.05, 0.41, LEATHER)  # the belt
    r.part("cube", 0.138, 0.09, 0, 0.02, 0.05, 0.05, (150, 132, 84))  # its buckle
    crest_badge(r, 0.137, 0.36)
    r.part("cube", 0.02, 0.57, 0, 0.06, 0.03, 0.34, BONE)  # the collarbones
    _bar(r, (0.0, 0.55, 0), (0.02, 0.68, 0), 0.045, _dim(BONE, 0.9))  # the neck


def _watch_limb(r, a, b, c, sleeve=None):
    """An arm or a leg from a to b to c: bone, the upper part in a mail sleeve when it has one."""
    _bar(r, a, b, 0.09 if sleeve else 0.055, sleeve or BONE)
    _bar(r, b, c, 0.045, BONE)
    r.part("cube", *b, 0.06, 0.06, 0.06, _dim(BONE, 0.9))  # the joint


def _watch_hand(r, p, seed):
    """The small bones of a hand lying at p."""
    r.part("cube", p[0], p[1], p[2], 0.08, 0.025, 0.07, BONE, ry=seed * 0.7)


def _watch_boot(r, p, yaw=0.0):
    """A rotted boot still on the foot's bones at p."""
    r.part("cube", p[0] + 0.05 * math.cos(yaw), p[1], p[2] - 0.05 * math.sin(yaw), 0.2, 0.09, 0.09, LEATHER,
           ry=yaw)  # fmt: skip


def _watch_shield(r, face=1):
    """The watch's kite shield laid in the XZ plane, its point at -X and its boss on the `face` Y side:
    a faded painted board in a rim, a pale stripe down it and an iron boss."""
    rim = (78, 72, 66)
    r.part("cube", 0.06, 0, 0, 0.4, 0.03, 0.36, WATCH_SHIELD_PAINT)  # the board
    r.part("cube", -0.17, 0, 0, 0.2, 0.03, 0.2, WATCH_SHIELD_PAINT, ry=math.pi / 4)  # its pointed foot
    r.part("cube", 0.27, 0, 0, 0.03, 0.04, 0.38, rim)  # the rim along its top
    for dz in (-1, 1):
        r.part("cube", 0.08, 0, dz * 0.185, 0.38, 0.04, 0.025, rim)
        r.part("cube", -0.2, 0, dz * 0.09, 0.24, 0.04, 0.025, rim, ry=dz * math.pi / 4)
    r.part("cube", 0.02, face * 0.018, 0, 0.5, 0.01, 0.06, _dim(CREST_GOLD, 0.75))  # the stripe
    r.part("frustum", 0.08, face * 0.03, 0, 0.09, 0.04, 0.09, IRON, rx=0 if face > 0 else math.pi)  # the boss
    r.part("cube", 0.2, face * 0.018, -0.1, 0.06, 0.01, 0.08, RUST)


def _halberd_head(r):
    """The top of a halberd snapped off its haft, lying flat along +X: the splintered stub, the socket,
    the axe blade, the back hook, the spike and the red tassel's knot."""
    r.part("cube", 0, 0, 0, 0.6, 0.04, 0.04, HAFT_WOOD)
    r.part("cube", -0.32, 0, 0.01, 0.07, 0.025, 0.02, SPLINTER_WOOD, ry=0.3)  # the snapped end
    r.part("cube", 0.36, 0, 0, 0.3, 0.06, 0.06, _dim(IRON, 0.85))  # the socket and langets
    with r.at(0.66, 0, 0, rz=-math.pi / 2):
        r.part("lozenge", 0, 0, 0, 0.06, 0.34, 0.025, IRON)  # the spike
    r.part("cube", 0.42, 0, 0.12, 0.22, 0.016, 0.2, IRON)  # the axe blade
    r.part("cube", 0.42, 0, 0.225, 0.3, 0.012, 0.03, _dim(IRON, 1.25))  # its edge
    r.part("cube", 0.44, 0, -0.08, 0.035, 0.016, 0.14, IRON, ry=0.35)  # the back hook
    r.part("cube", 0.17, 0, 0, 0.07, 0.07, 0.07, _dim(WATCH_TABARD, 0.9))  # the tassel's knot


def _halberd_butt(r):
    """The rest of the broken haft lying along +X: its iron butt and its splintered top."""
    r.part("cube", 0, 0, 0, 0.9, 0.04, 0.04, HAFT_WOOD)
    r.part("cube", -0.46, 0, 0, 0.06, 0.05, 0.05, IRON)  # the butt
    r.part("cube", 0.47, 0, -0.01, 0.07, 0.025, 0.02, SPLINTER_WOOD, ry=-0.4)


def _watch_gear(r, pose, scatter):
    """The watchman's kite shield and broken halberd, fallen where it fell in `pose`."""
    if pose == "slumped":
        with r.at(-0.86, 0.3, -0.62, rz=math.pi / 2 + 0.2, ry=scatter):
            _watch_shield(r, -1)
        with r.at(-0.3, 0.26, 0.02, ry=0.9 + scatter):
            _halberd_head(r)
        with r.at(0.45, 0.03, 0.5, ry=0.4 - scatter):
            _halberd_butt(r)
    elif pose == "face_down":
        with r.at(-0.2, 0.02, -0.66, ry=0.3 + scatter):
            _watch_shield(r, 1)
        with r.at(0.1, 0.03, 0.72, ry=0.15 - scatter):
            _halberd_head(r)
        with r.at(0.62, 0.0, -0.55, rx=0.25 + scatter, ry=scatter):
            _kettle_helm(r)
        with r.at(-0.42, 0.03, 0.62, ry=-0.2 + scatter):
            _halberd_butt(r)
    elif pose == "sprawled":
        with r.at(0.55, 0.02, -0.7, ry=-0.4 + scatter):
            _watch_shield(r, 1)
        with r.at(-0.2, 0.03, 0.82, ry=0.1 - scatter):
            _halberd_head(r)
        with r.at(0.5, 0.03, 0.78, ry=0.3):
            _halberd_butt(r)
    else:
        with r.at(-0.66, 0.31, 0.5, rz=math.pi / 2 - 0.25, ry=-0.2 + scatter):
            _watch_shield(r, 1)
        with r.at(0.15, 0.03, -0.3 + scatter, ry=-0.5):
            _halberd_head(r)
        with r.at(0.2, 0.03, 0.55, ry=0.25):
            _halberd_butt(r)


# A gaoler the Butcher caught: the prison's own turnkeys and warders, each dressed as he was when the
# Butcher found him (`gaoler_dress`): a coat of one cut and one colour, something on his head or nothing,
# hacked open across the breast and left where he fell. The first dress is the living gaolers' own: the
# riveted leather jerkin and the sackcloth hood (`models.gaoler`).
GAOLER_JERKIN = LEATHER
SACKCLOTH = (110, 96, 72)
GAOLER_KEYS = (150, 130, 80)  # brass, as on the living gaolers' rings
GASH = (38, 30, 24)  # the coat split open, dark inside
GAOLER_COATS = ("jerkin", "gambeson", "long_coat", "tabard")
GAOLER_CLOTHS = (
    GAOLER_JERKIN,
    (88, 44, 36),  # oxblood
    (72, 78, 60),  # a faded green
    (120, 100, 68),  # dun
    (56, 54, 58),  # charcoal
    (64, 70, 86),  # a washed-out blue
)
GAOLER_HEADS = ("sack_hood", "skullcap", "coif", "bare")
GAOLER_HEADCLOTHS = (SACKCLOTH, (76, 60, 44), (98, 92, 82), (70, 46, 40))
SHIRT = (150, 138, 112)  # the undyed linen under a tabard


class GaolerDress(NamedTuple):
    """What a dead gaoler wears: his coat's cut (one of GAOLER_COATS) and colour, the thing on his head
    (one of GAOLER_HEADS) and its colour."""

    coat: str
    cloth: tuple
    head: str
    headcloth: tuple


def gaoler_dress(seed):
    """How the gaoler at `seed` is dressed: seed 0 in the living gaolers' jerkin and hood, any other
    in a coat, a colour and headgear of its own."""
    if seed == 0:
        return GaolerDress("jerkin", GAOLER_JERKIN, "sack_hood", SACKCLOTH)
    rng = random.Random(seed * 7919 + 406)  # salted so the prison's ten dead gaolers all differ
    return GaolerDress(
        rng.choice(GAOLER_COATS),
        rng.choice(GAOLER_CLOTHS),
        rng.choice(GAOLER_HEADS),
        rng.choice(GAOLER_HEADCLOTHS),
    )


def _coat(r, dress):
    """The coat's body in a frame at the pelvis, the spine up +Y and the breast to +X, by its cut: the
    riveted jerkin, the quilted gambeson with its stand collar, the long coat buttoned down its front
    with its skirts flared over the hips, or the linen shirt under a sleeveless tabard and a baldric.
    Returns how far its breast stands out of the spine, for the gash cut across it."""
    cloth = dress.cloth
    if dress.coat == "jerkin":
        r.part("cube", 0, 0.3, 0, 0.26, 0.5, 0.4, cloth)  # hollow but for bone
        for y in (0.16, 0.32, 0.46):  # its rivets
            for dz in (-0.12, 0.12):
                r.part("cube", 0.132, y, dz, 0.02, 0.03, 0.03, _dim(IRON, 0.8))
        return 0.134
    if dress.coat == "gambeson":
        r.part("cube", 0, 0.29, 0, 0.3, 0.54, 0.44, cloth)  # thick with padding
        for y in (0.08, 0.2, 0.32, 0.44):  # the quilting sewn across it
            r.part("cube", 0.151, y, 0, 0.01, 0.018, 0.42, _dim(cloth, 0.62))
        r.part("cube", 0, 0.58, 0, 0.22, 0.07, 0.3, _dim(cloth, 0.9))  # the stand collar
        r.part("cube", 0, -0.04, 0, 0.3, 0.1, 0.44, _dim(cloth, 0.85))  # its skirt
        return 0.156
    if dress.coat == "long_coat":
        r.part("cube", 0, 0.3, 0, 0.25, 0.52, 0.4, cloth)
        for side in (-1, 1):  # the lapels, turned back, and the skirts flaring over the hips
            r.part("cube", 0.13, 0.46, side * 0.07, 0.02, 0.16, 0.08, _dim(cloth, 1.18), rx=side * 0.3)
            r.part("cube", 0.02, -0.06, side * 0.2, 0.3, 0.14, 0.1, _dim(cloth, 0.86), rx=side * 0.35)
        for y in (0.1, 0.2, 0.3):  # the buttons down its front
            r.part("cube", 0.132, y, 0, 0.02, 0.03, 0.03, GAOLER_KEYS)
        r.part("cube", 0, 0.57, 0, 0.27, 0.05, 0.42, _dim(cloth, 0.8))  # the collar round the shoulders
        return 0.13
    r.part("cube", 0, 0.3, 0, 0.24, 0.5, 0.38, SHIRT)  # the shirt
    for side in (1, -1):  # the tabard, front and back, open at the sides
        r.part("cube", side * 0.126, 0.24, 0, 0.012, 0.56, 0.26, cloth)
    r.part("cube", 0, 0.545, 0, 0.26, 0.02, 0.26, cloth)  # over the shoulders
    r.part("cube", 0.14, 0.32, 0, 0.012, 0.06, 0.5, _dim(LEATHER, 0.8), rx=-0.7)  # the baldric
    return 0.134


def _gaoler_torso(r, seed, dress):
    """The trunk in a frame at the pelvis, the spine up +Y and the breast to +X: his coat over the bones,
    split by a great cleaver's wound across it, belted with the ring of keys still at the hip, the
    collarbones and neck bare above it."""
    r.part("cube", 0, 0, 0, 0.16, 0.1, 0.3, BONE)  # the pelvis
    front = _coat(r, dress)
    tilt = 0.5 + 0.1 * (seed % 3)
    r.part("cube", front, 0.3, 0, 0.02, 0.06, 0.44, GASH, rx=tilt)  # the gash, hacked across it
    r.part("cube", front + 0.002, 0.3, 0.02, 0.012, 0.03, 0.3, _dim(BONE, 0.8), rx=tilt)  # ribs laid bare
    r.part("cube", 0, 0.07, 0, 2 * front + 0.03, 0.06, 0.42, _dim(LEATHER, 0.7))  # the belt
    r.part("cyl", 0.08, 0.02, -0.22, 0.14, 0.02, 0.14, GAOLER_KEYS, rx=math.pi / 2)  # the ring of keys
    for i in range(3):
        r.part("cube", 0.08 - 0.04 * (i - 1), -0.06, -0.23, 0.025, 0.12, 0.02, GAOLER_KEYS, rz=0.2 * (i - 1))
    r.part("cube", 0.02, 0.57, 0, 0.06, 0.03, 0.34, BONE)  # the collarbones
    _bar(r, (0.0, 0.55, 0), (0.02, 0.68, 0), 0.045, _dim(BONE, 0.9))  # the neck


def _headgear(r, dress):
    """What he wore on his head, its crown 0.3 m over the origin and its face turned to +X: the peaked
    sackcloth hood with its cape, a leather skullcap with flaps over the ears, a cloth coif close round
    the skull and down over the neck, or nothing."""
    cloth = dress.headcloth
    if dress.head == "sack_hood":
        r.part("sphere", -0.05, 0.06, 0, 0.3, 0.3, 0.3, cloth)  # over the crown and the back
        r.part("cone", -0.1, 0.24, 0, 0.16, 0.16, 0.16, cloth, rz=0.5)  # its peak, flopped back
        r.part("cube", -0.12, -0.16, 0, 0.12, 0.18, 0.34, _dim(cloth, 0.85))  # the cape
    elif dress.head == "skullcap":
        r.part("sphere", -0.02, 0.1, 0, 0.27, 0.16, 0.26, cloth)  # the cap over the crown
        r.part("cube", -0.02, 0.07, 0, 0.27, 0.03, 0.27, _dim(cloth, 0.75))  # its stitched band
        for side in (-1, 1):  # the ear flaps
            r.part("cube", -0.03, -0.02, side * 0.12, 0.1, 0.14, 0.03, _dim(cloth, 0.9))
    elif dress.head == "coif":
        r.part("sphere", -0.04, 0.04, 0, 0.28, 0.28, 0.28, cloth)
        r.part("cube", -0.08, -0.14, 0, 0.18, 0.16, 0.3, _dim(cloth, 0.88))  # down over the neck
        r.part("cube", 0.0, -0.21, 0, 0.26, 0.04, 0.34, _dim(cloth, 0.8))  # its hem on the shoulders


def _gaoler_head(dress):
    """`head(r, helmed)` for a gaoler in `dress`: a skull facing +X, his headgear still on it unless it
    was knocked off (`_gaoler_gear` lays it where it fell)."""

    def head(r, helmed=True):
        skull(r, BONE, jaw=0.2)
        if helmed:
            _headgear(r, dress)

    return head


def _cudgel(r):
    """A gaoler's cudgel lying along +X: a haft of dark wood, a head bound in iron studded with nails."""
    r.part("cube", 0, 0, 0, 0.5, 0.05, 0.05, HAFT_WOOD)
    r.part("cube", 0.32, 0, 0, 0.2, 0.09, 0.09, _dim(HAFT_WOOD, 0.8))  # its swelling head
    for dx in (0.26, 0.38):
        r.part("cube", dx, 0, 0, 0.03, 0.11, 0.11, _dim(IRON, 0.8))  # its iron bands
    r.part("cube", 0.42, 0.06, 0, 0.03, 0.03, 0.03, RUST)  # a nail's head


def _gaoler_gear(dress):
    """`gear(r, pose, scatter)` for a gaoler in `dress`: his cudgel dropped by him, and his headgear
    too when it was knocked off."""
    spots = {
        "slumped": (0.35, 0.03, -0.55, 0.6),
        "face_down": (0.1, 0.03, 0.7, -0.2),
        "sprawled": (0.45, 0.03, -0.62, 0.3),
        "sat": (0.3, 0.03, 0.55, -0.4),
    }

    def gear(r, pose, scatter):
        x, y, z, yaw = spots[pose]
        with r.at(x, y, z, ry=yaw + scatter):
            _cudgel(r)
        if pose == "face_down":
            with r.at(0.55, 0.15, -0.55, rz=-1.4, ry=scatter):
                _headgear(r, dress)

    return gear


def _bare_torso(r, seed):
    """A bare skeleton's trunk in a frame at the pelvis, the spine up +Y and the breast to +X: the pelvis,
    the spine and the ribs, the collarbones and the neck."""
    r.part("cube", 0, 0, 0, 0.16, 0.12, 0.3, BONE)  # the pelvis
    for side in (-1, 1):
        r.part("cube", -0.02, 0.06, side * 0.1, 0.12, 0.12, 0.1, _dim(BONE, 0.92))  # its wings
    _bar(r, (-0.04, 0.04, 0), (-0.04, 0.62, 0), 0.045, _dim(BONE, 0.9))  # the spine
    with r.at(-0.02, 0.5, 0):
        ribcage(r, BONE, ribs=4 - seed % 2, width=0.32)
    r.part("cube", 0.02, 0.57, 0, 0.06, 0.03, 0.34, BONE)  # the collarbones
    _bar(r, (-0.03, 0.6, 0), (0.0, 0.68, 0), 0.045, _dim(BONE, 0.9))  # the neck


def _bare_head(r, helmed=True):
    """A bare skull facing +X, its jaw fallen open."""
    skull(r, BONE, jaw=0.35)


def _bare_foot(r, p, yaw=0.0):
    """The small bones of a foot at p."""
    r.part("cube", p[0] + 0.04 * math.cos(yaw), p[1], p[2] - 0.04 * math.sin(yaw), 0.16, 0.04, 0.07, BONE,
           ry=yaw)  # fmt: skip


def _bare_gear(r, pose, scatter):
    """A few bones gone astray from the body: a rib, a finger's bones, a long bone dragged off."""
    for i in range(3):
        a = 2.4 * i + scatter * 9 + len(pose)
        x, z = 0.55 * math.cos(a), 0.62 * math.sin(a)
        r.part("cube", x, 0.025, z, 0.3 - 0.07 * i, 0.04, 0.04, _dim(BONE, 0.92), ry=a * 1.3)


class _Kit(NamedTuple):
    """What a body on the floor wears and dropped: its trunk (`torso(r, seed)`), its head (`head(r,
    helmed)`), the sleeves on its upper arms (a colour, or None for bare bone), its feet (`foot(r, p,
    yaw)`) and the things fallen round it (`gear(r, pose, scatter)`)."""

    torso: Callable
    head: Callable
    sleeve: tuple | None
    foot: Callable
    gear: Callable


WATCH_KIT = _Kit(_watch_torso, _watch_head, WATCH_MAIL, _watch_boot, _watch_gear)


def gaoler_kit(seed):
    """The `_Kit` of the gaoler at `seed`, dressed as `gaoler_dress` has him: his coat's sleeves on his
    arms (the tabard's linen shirt under it)."""
    dress = gaoler_dress(seed)
    sleeve = SHIRT if dress.coat == "tabard" else dress.cloth
    return _Kit(
        lambda r, s: _gaoler_torso(r, s, dress), _gaoler_head(dress), sleeve, _watch_boot, _gaoler_gear(dress)
    )


BARE_KIT = _Kit(_bare_torso, _bare_head, None, _bare_foot, _bare_gear)


def _layout(pose, scatter):
    """How a body lies in `pose`: its pelvis (`origin`) and the spine's `lean` about Z, its head (where,
    its tilt about Z and its roll about X), and each side's arm (elbow, wrist) and leg (knee, ankle)."""
    if pose == "slumped":  # slid down the wall, legs out, its head fallen to one side
        origin, lean = (-0.52, 0.16, 0.0), 0.3
        head = (_turned(origin, lean, (0.04, 0.8, 0)), lean - 0.45, 0.35)
        arms = (
            ((-0.6, 0.18, -0.36), (-0.36, 0.04, -0.44)),
            ((-0.5, 0.24, 0.34), (-0.3, 0.22, 0.12 + scatter)),
        )
        legs = (((-0.28, 0.2, -0.14), (0.1, 0.06, -0.24)), ((-0.26, 0.12, 0.16), (0.14, 0.06, 0.24)))
    elif pose == "face_down":  # fallen headlong away from the wall, one arm still reaching on
        origin, lean = (-0.2, 0.13, 0.0), -math.pi / 2
        head = ((0.6, 0.15, 0.06), -math.pi / 2, 1.2)  # on its cheek, its hood or helm knocked off
        arms = (((0.08, 0.05, -0.36), (0.3, 0.04, -0.44)), ((0.42, 0.05, 0.36), (0.66, 0.04, 0.3 + scatter)))
        legs = (((-0.58, 0.07, -0.14), (-0.8, 0.05, -0.2)), ((-0.5, 0.06, 0.24), (-0.74, 0.05, 0.42)))
    elif pose == "sprawled":  # flung on its back, arms and legs thrown wide, its skull rolled aside
        origin, lean = (0.24, 0.13, 0.0), math.pi / 2
        head = ((-0.6, 0.2, 0.04 + scatter), math.pi / 2, 0.6 + scatter)  # on its hood, if it has one
        arms = (
            ((-0.34, 0.06, -0.5), (-0.14, 0.04, -0.76 - scatter)),
            ((-0.4, 0.06, 0.48), (-0.62, 0.04, 0.72 + scatter)),
        )
        legs = (((0.6, 0.07, -0.24), (0.82, 0.05, -0.44)), ((0.58, 0.07, 0.22), (0.84, 0.05, 0.4 + scatter)))
    else:  # sat against the wall, knees drawn up, arms folded over them and its head bowed on them
        origin, lean = (-0.62, 0.16, 0.0), -0.42
        head = (_turned(origin, lean, (0.06, 0.74, 0)), lean - 1.0, 0.0)
        arms = (
            ((-0.2, 0.5, -0.24), (-0.12, 0.5, 0.06)),
            ((-0.22, 0.46, 0.24), (-0.1, 0.48, -0.08 + scatter)),
        )
        legs = (((-0.2, 0.44, -0.14), (0.1, 0.07, -0.18)), ((-0.2, 0.44, 0.14), (0.1, 0.07, 0.18)))
    return origin, lean, head, arms, legs


def _remains(r, seed, kit, pose):
    """A dead body lying in `pose`, its back (if it sits or slumps) to the wall behind (-X), dressed in
    `kit` (a `_Kit`)."""
    scatter = ((seed * 7) % 5 - 2) * 0.05  # how its arms lie and its gear fell, a little different each time
    origin, lean, head, arms, legs = _layout(pose, scatter)
    kit.gear(r, pose, scatter)
    with r.at(*origin, rz=lean):
        kit.torso(r, seed)
    for side, (el, wr) in zip((-1, 1), arms, strict=True):
        _watch_limb(r, _turned(origin, lean, (0.0, 0.5, side * 0.2)), el, wr, kit.sleeve)
        _watch_hand(r, wr, seed + side)
    for side, (kn, an) in zip((-1, 1), legs, strict=True):
        hip = _turned(origin, lean, (0.02, -0.03, side * 0.1))
        _watch_limb(r, hip, kn, an)
        kit.foot(r, an, math.pi if pose == "face_down" else 0.0)
    (hx, hy, hz), tilt, roll = head
    with r.at(hx, hy, hz, rz=tilt, rx=roll):
        kit.head(r, helmed=pose != "face_down")


def watchman_remains(r, seed):
    """One of the Lost Watch, the squad the town watch sent down after the prison was shut: dry bone in
    the watch's intact gear (kettle helm, mail, faded red tabard, kite shield), its halberd broken
    beside it. It fell slumped against the wall behind (-X), on its face, or sat with its head on its
    knees, by `seed` (`watch_pose`)."""
    _remains(r, seed, WATCH_KIT, watch_pose(seed))


REMAINS_POSES = (*WATCH_POSES, "sprawled")


def gaoler_remains(r, seed, pose=None):
    """One of the prison's gaolers, cut down by the Butcher: bone in the coat he wore (`gaoler_dress`:
    each dressed his own way) hacked open across the breast, the ring of keys still at his belt, his
    hood or cap on his skull if he had one, his cudgel dropped beside him. He lies in `pose` (one of REMAINS_POSES), or as
    `seed` has a watchman lie (`watch_pose`); slumped or sat, his back is to the wall behind (-X)."""
    _remains(r, seed, gaoler_kit(seed), pose or watch_pose(seed))


def skeleton(r, seed, pose="sprawled"):
    """A whole bare skeleton lying on the floor, by default flung on its back with its arms and legs
    thrown wide (`pose`, one of REMAINS_POSES), a few of its bones strayed from it."""
    _remains(r, seed, BARE_KIT, pose)


CARCASS_CUTS = ("side", "joints")


def carcass_cut(seed):
    """What the Butcher left on the floor at `seed`: a split side of ribs, or a heap of hacked joints."""
    return CARCASS_CUTS[seed % len(CARCASS_CUTS)]


MEAT = (138, 44, 38)  # raw meat, darkening at the cut
MEAT_DARK = (90, 26, 22)
FAT = (198, 178, 142)


def carcass(r, seed):
    """The Butcher's leavings on the floor: a side of ribs split down its spine (a
    slab of raw meat, a rind of fat along one edge, the white ribs across it), or joints hacked off and
    dropped in a heap, each a haunch round the white end of its bone, by `seed` (`carcass_cut`)."""
    with r.at(0, 0, 0, ry=seed * 1.3):
        if carcass_cut(seed) == "side":
            with r.at(0, 0.07, 0, ry=0.2):
                r.part("cube", 0, 0, 0, 1.0, 0.12, 0.5, MEAT)  # the slab
                r.part("cube", 0, 0.01, 0.27, 1.0, 0.1, 0.06, FAT)  # its rind
                r.part("cube", 0, 0.0, -0.26, 1.02, 0.1, 0.05, BONE)  # the spine, split
                for i in range(7):  # the ribs
                    r.part("cube", -0.42 + i * 0.14, 0.065, 0, 0.035, 0.02, 0.46, _dim(BONE, 0.95))
                r.part("cube", 0.2, 0.065, 0.1, 0.18, 0.01, 0.12, MEAT_DARK)  # a clot
            return
        for i in range(3 + seed % 2):
            a = seed * 0.9 + i * 2.2
            with r.at(math.cos(a) * 0.35, 0.12, math.sin(a) * 0.3, ry=a * 1.3, rz=math.pi / 2):
                r.part("frustum", 0, 0, 0, 0.26, 0.34, 0.22, MEAT)  # the haunch, on its side
                r.part("cyl", 0, 0.17, 0, 0.17, 0.02, 0.15, MEAT_DARK)  # its cut face
                r.part("cube", 0, 0.26, 0, 0.05, 0.18, 0.05, BONE)  # the bone's end
                r.part("sphere", 0, 0.35, 0, 0.08, 0.07, 0.08, BONE)  # its knuckle


def old_idol(r, seed):
    """An idol of Lyra the Embracer, the old god the prison's chapel made its inmates kneel to: a squat,
    faceless figure of dark stone on a stepped plinth, its smooth blank head bowed a little toward
    whoever kneels before it, six long arms reaching out from its shoulders with their palms turned up,
    a bowl in its lap still black with old offerings, and its plinth carved with a ring of eyes all
    closed."""
    stone, dark = IDOL_STONE, IDOL_DARK
    r.part("cube", 0, 0.2, 0, 1.5, 0.4, 1.5, WHITE, tex="rough_stone")  # the stepped plinth
    r.part("cube", 0, 0.55, 0, 1.2, 0.3, 1.2, WHITE, tex="stone_brick")
    for i in range(5):  # the closed eyes carved round its face
        z = -0.44 + i * 0.22
        r.part("cube", 0.61, 0.55, z, 0.02, 0.04, 0.12, dark)
        r.part("cube", 0.615, 0.58, z, 0.02, 0.02, 0.14, _dim(stone, 1.1))  # the lid's crease
    with r.at(0, 0.7, 0, ry=(seed % 3 - 1) * 0.06):
        r.part("cube", -0.05, 0.3, 0, 0.8, 0.6, 0.9, stone, tex="rough_stone")  # crossed legs
        r.part("cone", -0.05, 0.95, 0, 0.75, 1.0, 0.8, stone, tex="rough_stone")  # the robed body
        r.part("cube", 0.1, 1.45, 0, 0.5, 0.5, 0.7, stone, tex="rough_stone")  # the shoulders
        with r.at(0.25, 0.65, 0):  # the bowl in its lap
            r.part("cyl", 0, 0, 0, 0.45, 0.14, 0.45, dark)
            r.part("cyl", 0, 0.05, 0, 0.36, 0.06, 0.36, OFFERING)
        with r.at(0.18, 1.95, 0, rz=-0.25):  # the blank head, bowed
            r.part("sphere", 0, 0, 0, 0.4, 0.5, 0.4, stone)
            r.part("cube", 0.12, -0.05, 0, 0.12, 0.3, 0.26, _dim(stone, 1.06))  # a smooth, faceless face
            r.part("cone", -0.04, 0.32, 0, 0.3, 0.3, 0.3, dark)  # a peaked crown
        for k, y in enumerate((1.6, 1.4, 1.2)):  # six arms, three to a side, palms up
            for side in (-1, 1):
                sh = (0.1, y, side * 0.3)
                el = (0.4 + 0.05 * k, y - 0.1, side * (0.62 + 0.08 * k))
                wr = (0.72 + 0.04 * k, y + 0.05 - 0.05 * k, side * (0.75 + 0.1 * k))
                _bar(r, sh, el, 0.13, stone)
                _bar(r, el, wr, 0.11, stone)
                r.part(
                    "cube", wr[0] + 0.06, wr[1] + 0.02, wr[2], 0.2, 0.05, 0.16, _dim(stone, 1.05)
                )  # a palm
        r.part("cube", 0.3, 1.3, 0, 0.04, 0.5, 0.06, dark)  # a crack down its breast


def altar_idol(r):
    """The old god behind the prison chapel's altar (`altar model=idol`): a tall faceless figure of dark
    stone standing at the back of the tile (-X), its blank head tipped back and four arms raised with
    their palms up toward the key floating over the altar."""
    stone, dark = IDOL_STONE, IDOL_DARK
    with r.at(-0.6, 0.32, 0):
        r.part("cube", 0, 0.12, 0, 0.7, 0.24, 0.9, dark)  # its plinth
        r.part("cone", 0, 0.95, 0, 0.62, 1.5, 0.7, stone, tex="rough_stone")  # the robed body
        r.part("cube", 0.02, 1.62, 0, 0.36, 0.34, 0.62, stone, tex="rough_stone")  # the shoulders
        with r.at(0.04, 2.02, 0, rz=0.3):  # the blank head, tipped back to the key
            r.part("sphere", 0, 0, 0, 0.34, 0.42, 0.34, stone)
            r.part("cube", 0.11, -0.03, 0, 0.1, 0.24, 0.22, _dim(stone, 1.06))  # its faceless face
            r.part("cone", -0.04, 0.28, 0, 0.26, 0.26, 0.26, dark)  # a peaked crown
        for k, y in enumerate((1.7, 1.5)):  # four arms raised, palms up beneath the key
            for side in (-1, 1):
                sh = (0.05, y, side * 0.26)
                el = (0.35, y + 0.05 + 0.08 * k, side * (0.42 + 0.12 * k))
                wr = (0.72, y + 0.35 - 0.1 * k, side * (0.28 + 0.14 * k))
                _bar(r, sh, el, 0.11, stone)
                _bar(r, el, wr, 0.09, stone)
                r.part("cube", wr[0] + 0.05, wr[1] + 0.02, wr[2], 0.18, 0.04, 0.14, _dim(stone, 1.05))
        for z in (-0.2, 0.0, 0.2):  # closed eyes carved down its robe
            r.part("cube", 0.33, 0.7 + abs(z), z, 0.02, 0.03, 0.1, dark)


LYRA_STONE = (156, 142, 120)  # the first city's sandstone, greyed by the cavern's damp
LYRA_DARK = (104, 92, 76)
LYRA_CRACK = (38, 32, 26)
LYRA_MOSS = (78, 96, 54)
LYRA_SCALE = 2.4  # how many times a chapel idol's girth she has
LYRA_STRETCH = 1.35  # and how much taller again she stands, for her tile's sake
LYRA_PLINTH = 1.76  # the height of her two-stepped plinth, in metres
LYRA_WHOLE, LYRA_ELBOWED = 0.22, 0.6  # rolls under these leave an arm whole, or snapped below the elbow
LYRA_ARMS = (1.6, 1.4, 1.2)  # the shoulder height of each pair of arms, as on `old_idol`


def _lyra_roll(seed, i):
    """A fixed roll in 0..1 for the i-th choice made about the statue at `seed`."""
    h = (seed * 374761393 + i * 668265263) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 4294967296


def _fracture(r, x, y, z, size, rgb, roll):
    """The raw, broken face where stone snapped off at (x, y, z): two blocks set askew."""
    r.part("cube", x, y, z, size, size * 0.8, size, rgb, rx=roll * 2.1, ry=roll * 3.7, rz=roll * 1.3)
    r.part("cube", x, y, z, size * 0.7, size, size * 0.7, _dim(rgb, 0.85), rx=roll * 4.3, rz=roll * 2.9)


def _lyra_arm(k, side):
    """Shoulder, elbow and wrist of one of her six arms, in the figure's frame (as `old_idol` holds them)."""
    y = LYRA_ARMS[k]
    sh = (0.1, y, side * 0.3)
    el = (0.4 + 0.05 * k, y - 0.1, side * (0.62 + 0.08 * k))
    wr = (0.72 + 0.04 * k, y + 0.05 - 0.05 * k, side * (0.75 + 0.1 * k))
    return sh, el, wr


def _lyra_fallen_arm(r, seed, i, side, pieces, stone, dark):
    """A lost arm lying on the floor at her side, snapped where it broke: `pieces` are its lengths in the
    figure's units, the last ending in an upturned palm."""
    s = LYRA_SCALE
    th = 0.12 * s
    x = 0.1 + _lyra_roll(seed, 40 + i) * 1.1
    z = side * (1.45 + _lyra_roll(seed, 50 + i) * 0.45)
    with r.at(x, 0, z, ry=(_lyra_roll(seed, 60 + i) - 0.5) * 2.4, rz=0.05):
        px, bend = 0.0, 0.0
        for n, length in enumerate(pieces):
            end = (px + math.cos(bend) * length * s, th / 2, math.sin(bend) * length * s * 0.6)
            _bar(r, (px, th / 2, 0), end, th, stone)
            px = end[0]
            bend = 0.6 * side
            if n == 0:
                _fracture(r, 0, th / 2, 0, th * 1.1, dark, _lyra_roll(seed, 70 + i))  # where it snapped
        r.part("cube", px + 0.1 * s, th * 0.3, 0, 0.2 * s, 0.05 * s, 0.16 * s, _dim(stone, 1.05))  # its palm


def lyra_arm_at(k, side):
    """Shoulder, elbow and wrist of one of a colossus's arms, in metres on her own tile (`lyra_ruin`)."""
    s = LYRA_SCALE
    return tuple((x * s, LYRA_PLINTH + y * LYRA_STRETCH * s, z * s) for x, y, z in _lyra_arm(k, side))


def lyra_arm_whole(seed, k, side, elbow=False):
    """Whether that arm of the colossus at `seed` still reaches its palm, or its `elbow` at least."""
    return _lyra_roll(seed, 10 + k * 2 + (side > 0)) < (LYRA_ELBOWED if elbow else LYRA_WHOLE)


def lyra_ruin(r, seed):
    """A colossus of Lyra the Embracer, the faceless old god the prison chapel's idols were carved after,
    raised by the first city and broken when it sank: the same squat, robed figure on a stepped plinth
    ringed with closed eyes, but some eight metres tall, deep cracks running through her, moss in her lap.
    Each one broke its own way (`seed`): of her six arms reaching out palms up, most are snapped at the
    elbow or the shoulder, and some of what broke off lies on the floor at her sides; her blank, bowed
    head still stands on some, is gone from others, and on some lies toppled in front of her. Nothing
    lies behind her, so she can stand with her back to a drop or a wall."""
    stone, dark = LYRA_STONE, LYRA_DARK
    s = LYRA_SCALE
    # The plinth: a broad, chipped lower step and an upper one carved with a ring of closed eyes.
    r.part("cube", 0, 0.4, 0, 2.3, 0.8, 2.3, WHITE, tex="rough_stone")
    r.part("cube", 0, 1.25, 0, 2.0, 0.9, 2.0, (236, 226, 210), tex="sunken_brick")
    r.part("cube", 0, 1.73, 0, 2.06, 0.06, 2.06, dark)  # its worn coping
    for face in range(4):
        with r.at(0, 1.25, 0, ry=face * math.pi / 2):
            for i in range(5):
                if _lyra_roll(seed, 100 + face * 5 + i) < 0.18:  # an eye chipped away
                    _fracture(r, 1.0, 0.05, -0.72 + i * 0.36, 0.18, dark, _lyra_roll(seed, 120 + i))
                    continue
                r.part("cube", 1.01, 0, -0.72 + i * 0.36, 0.03, 0.06, 0.2, LYRA_CRACK)  # the shut eye
                r.part("cube", 1.015, 0.05, -0.72 + i * 0.36, 0.03, 0.04, 0.24, _dim(stone, 1.12))  # its lid
    corner = 1 if _lyra_roll(seed, 1) < 0.5 else -1  # a corner of the lower step broken off
    _fracture(r, 0.95, 0.65, corner * 0.95, 0.5, _dim(stone, 0.8), _lyra_roll(seed, 2))
    r.part("cube", 1.35, 0.17, corner * 1.5, 0.45, 0.34, 0.4, WHITE, tex="rough_stone", ry=0.6)
    r.part("cube", 0.35, 0.82, corner * -0.3, 0.04, 0.05, 1.5, LYRA_CRACK, ry=0.4)  # a crack across a step
    r.part("cube", 0.6, 1.77, corner * 0.5, 0.7, 0.05, 0.6, LYRA_MOSS)  # moss on the coping

    head = _lyra_roll(seed, 3)  # < 0.45 standing, < 0.75 gone, else toppled before her
    lean = (_lyra_roll(seed, 4) - 0.5) * 0.08
    fallen = []
    with r.at(0, LYRA_PLINTH, 0, ry=(seed % 3 - 1) * 0.06, rx=lean, s=s):  # the figure, in idol units
        r.apply(scale(1, LYRA_STRETCH, 1))
        r.part("cube", -0.05, 0.3, 0, 0.8, 0.6, 0.8, stone)  # crossed legs
        r.part("cone", -0.05, 0.95, 0, 0.75, 1.0, 0.8, stone)  # the robed body
        r.part("cube", 0.1, 1.45, 0, 0.5, 0.5, 0.7, stone)  # the shoulders
        with r.at(0.25, 0.65, 0, rz=0.12 * corner):  # the bowl in her lap, cracked and full of moss
            r.part("cyl", 0, 0, 0, 0.45, 0.14, 0.45, dark)
            r.part("cyl", 0, 0.05, 0, 0.36, 0.06, 0.36, LYRA_MOSS)
            r.part("cube", 0.18, 0.02, 0, 0.12, 0.16, 0.02, LYRA_CRACK, ry=0.3)
        if head < 0.45:  # the blank head, bowed
            with r.at(0.18, 1.95, 0, rz=-0.25):
                r.part("sphere", 0, 0, 0, 0.4, 0.5, 0.4, stone)
                r.part("cube", 0.12, -0.05, 0, 0.12, 0.3, 0.26, _dim(stone, 1.06))  # a smooth, faceless face
                r.part("cone", -0.04, 0.32, 0, 0.3, 0.3, 0.3, dark)  # a peaked crown
                r.part("cube", 0.15, 0.1, 0.08, 0.02, 0.36, 0.02, LYRA_CRACK, rx=0.4)  # a crack over the face
        else:  # snapped at the neck
            r.part("cyl", 0.12, 1.76, 0, 0.26, 0.14, 0.26, stone)
            _fracture(r, 0.12, 1.84, 0, 0.24, dark, head)
        for j, (k, side) in enumerate((k, side) for k in range(3) for side in (-1, 1)):
            sh, el, wr = _lyra_arm(k, side)
            roll = _lyra_roll(seed, 10 + j)
            if roll < LYRA_WHOLE:  # still whole, reaching out with its palm up
                _bar(r, sh, el, 0.13, stone)
                _bar(r, el, wr, 0.11, stone)
                r.part("cube", wr[0] + 0.06, wr[1] + 0.02, wr[2], 0.2, 0.05, 0.16, _dim(stone, 1.05))
                continue
            if roll < LYRA_ELBOWED:  # snapped below the elbow
                cut = 0.2 + 0.25 * _lyra_roll(seed, 20 + j)
                bp = tuple(_mix(a, b, cut) for a, b in zip(el, wr, strict=True))
                _bar(r, sh, el, 0.13, stone)
                _bar(r, el, bp, 0.11, stone)
                lost = (math.dist(bp, wr),)
            else:  # snapped off at the shoulder
                cut = 0.3 + 0.3 * _lyra_roll(seed, 20 + j)
                bp = tuple(_mix(a, b, cut) for a, b in zip(sh, el, strict=True))
                _bar(r, sh, bp, 0.13, stone)
                lost = (math.dist(bp, el), math.dist(el, wr))
            _fracture(r, *bp, 0.14, dark, roll)
            fallen.append((side, lost))
        r.part("cube", 0.3, 1.3, 0, 0.04, 0.5, 0.06, LYRA_CRACK)  # a crack down her breast
        r.part("cube", 0.27, 0.9, 0.12, 0.04, 0.7, 0.05, LYRA_CRACK, rx=0.5)  # running on down her robe
        r.part("cube", 0.0, 1.71, -0.2 * corner, 0.4, 0.03, 0.4, LYRA_MOSS)  # moss on a shoulder
    # What broke off: the first lost arms lie whole at her sides, the rest shattered into chunks.
    for i, (side, lost) in enumerate(fallen[:3]):
        _lyra_fallen_arm(r, seed, i, side, lost, stone, dark)
    for i in range(len(fallen) - 3):
        a = _lyra_roll(seed, 80 + i) * 2.6 - 1.3
        size = 0.3 + 0.2 * _lyra_roll(seed, 90 + i)
        r.part("cube", 1.2 + math.cos(a) * 0.5, size / 2, math.sin(a) * 1.6, size, size * 0.8, size * 1.2,
               _dim(stone, 0.9), ry=a * 2, rx=0.3)  # fmt: skip
    if head >= 0.75:  # her head, toppled and lying on its side before her
        side = 1 if _lyra_roll(seed, 5) < 0.5 else -1
        with r.at(1.6, 0.48 * s * 0.85, side * 1.1, rx=side * 1.45, ry=0.5 * side, s=s):
            r.part("sphere", 0, 0, 0, 0.4, 0.5, 0.4, stone)
            r.part("cube", 0.12, -0.05, 0, 0.12, 0.3, 0.26, _dim(stone, 1.06))
            r.part("cone", -0.04, 0.32, 0, 0.3, 0.3, 0.3, dark)
            _fracture(r, 0, -0.22, 0, 0.2, dark, head)


# --- the iron stair -------------------------------------------------------------------------------

STAIR_IRON = (78, 74, 76)  # black iron, a shade warm with rust
STAIR_WORN = (112, 104, 98)  # a tread's nosing, worn bright by the gaolers' boots
STAIR_FOOT = 0.8  # where its flight starts, out along +X from its tile's middle
STAIR_HEAD = -2.6  # where its flight goes up through the roof, back toward the wall behind
STAIR_WALL = -3.0  # the face of the wall behind: the far side of the tile behind its own
STAIR_HATCH = -1.3  # the hatch's near edge: it runs from here back to the wall, two metres of headroom in
STAIR_HALF = 0.55  # half the flight's width
STAIR_RAIL = 0.95  # the handrail's height over the stringers
STAIR_STEP = 0.27  # each tread's rise


def iron_stair(r, height=5.4):
    """The way back up to the gaol yard: a plain, steep flight of iron from the floor at its tile's +X
    side back over the tile behind it (-X) up through a square hatch in the roof against the wall,
    black with the dark of the climb beyond. Plate treads between two stringers, a handrail on
    balusters either side, a pair of braced legs under its middle and two hangers up into the hatch's
    iron frame. `height` is the roof's height over the floor. It fills its own tile and the one behind
    (`world.iron_stair_footprint`)."""
    span = STAIR_FOOT - STAIR_HEAD
    treads = max(int(height / STAIR_STEP) - 1, 4)

    def at(y):  # how far along the flight is at a height
        return STAIR_FOOT - y / height * span

    for z in (-STAIR_HALF, STAIR_HALF):
        _bar(r, (STAIR_FOOT, 0.05, z), (STAIR_HEAD, height, z), 0.1, STAIR_IRON)  # the stringer
        _bar(r, (STAIR_FOOT, 0.05 + STAIR_RAIL, z * 1.05), (at(height - 0.3), height - 0.3 + STAIR_RAIL, z * 1.05),
             0.05, _dim(STAIR_IRON, 1.12))  # fmt: skip
        r.part("cube", STAIR_FOOT, 0.03, z, 0.26, 0.06, 0.2, STAIR_IRON)  # its foot plate
        for y in (0.0, height * 0.25, height * 0.5):  # balusters up the flight, below the hatch
            r.part("cube", at(y), y + STAIR_RAIL / 2 + 0.05, z * 1.05, 0.035, STAIR_RAIL, 0.035, STAIR_IRON)
        leg = at(height * 0.45)  # its legs down to the floor
        r.part("cube", leg, height * 0.225, z, 0.09, height * 0.45, 0.09, _dim(STAIR_IRON, 0.85))
        r.part("cube", leg, 0.04, z, 0.22, 0.08, 0.22, STAIR_IRON)
        _bar(
            r, (STAIR_HEAD + 0.1, height, z), (STAIR_HEAD + 0.1, height - 0.7, z), 0.04, STAIR_IRON
        )  # hanger
    _bar(r, (at(height * 0.45), 0.4, -STAIR_HALF), (at(height * 0.45), height * 0.45 - 0.3, STAIR_HALF), 0.05,
         _dim(STAIR_IRON, 0.85))  # fmt: skip
    for k in range(1, treads + 1):
        y = k * height / (treads + 1)
        r.part("cube", at(y), y, 0, 0.26, 0.05, STAIR_HALF * 2 - 0.08, STAIR_IRON)  # the tread
        r.part(
            "cube", at(y) + 0.11, y + 0.028, 0, 0.04, 0.012, STAIR_HALF * 2 - 0.1, STAIR_WORN
        )  # its nosing
    hatch = (STAIR_HATCH + STAIR_WALL) / 2, STAIR_HATCH - STAIR_WALL
    r.part("cube", hatch[0], height - 0.02, 0, hatch[1], 0.03, 1.5, PASSAGE_DARK)  # the black of the climb
    for z in (-1, 1):  # its iron frame, set into the rock
        r.part("cube", hatch[0], height - 0.06, z * 0.78, hatch[1] + 0.12, 0.08, 0.1, STAIR_IRON)
    r.part("cube", STAIR_HATCH, height - 0.06, 0, 0.1, 0.08, 1.66, STAIR_IRON)
