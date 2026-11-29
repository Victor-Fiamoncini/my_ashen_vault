"""Models for the Cemetery of Ashes, where the Ashen wake: the Ashen Sexton that keeps its gate,
the husks of the Ashen who failed before you, its Shrouded Mourners, its risen dead (the
Bone Walkers dressed as `grave_walker`), and its dressing (gravestones, the open grave you
climb out of, the cemetery's wrought-iron gate). Original low-poly models assembled from primitives;
like everything in `models`, they face +X."""

import math

from ashen_vault.ai.enemy import KNELL_GAP
from ashen_vault.render.parts import (
    BLADE_LANDED,
    BLADE_REST,
    CHOP_LANDED,
    CHOP_RAISED,
    ELBOW_REST,
    ELBOW_STRIKE,
    EMBER,
    PASSAGE_DARK,
    _bar,
    _dim,
    _ease,
    _flame,
    _mix,
    _spider_move,
    _warden_arms,
    aim_wrist,
    blade_angle,
    chop_angle,
    death_fall,
    elbow_bend,
    hand,
    held,
    hit_tint,
    ribcage,
    skull,
    strike_angle,
    walk_cycle,
)
from ashen_vault.util import rround

ASH_BODY = (104, 100, 98)  # the Ashen's grey, a shade paler than the player's own arms
ASH_DARK = (70, 67, 66)
SHROUD = (128, 120, 104)  # a burial shroud, yellowed and grimed
SHROUD_DARK = (92, 86, 74)
COAL = (46, 34, 30)  # the cold heart of an Ashen that has not kindled
COLD = (40, 30, 26)  # an ember gone out
GRAVE_IRON = (58, 56, 60)
RUST = (112, 66, 42)
CLAY = (132, 104, 80)
HEADSTONE = (126, 124, 118)
MOSS = (70, 96, 56)
EARTH = (74, 58, 44)
PIT = (22, 18, 16)
BONE_ASH = (190, 180, 160)  # a bone half burnt
GATE_SPRING = 3.2  # the height where the cemetery gate's pointed arch springs from its piers
GATE_HALF = 0.8  # half the width of its doorway
SENTINEL_OUT = 1.8  # how far out from its middle the stone wardens beside it stand


def sexton(r, e, t):
    """The Ashen Sexton: a hulking Ashen of long ago, hunched under a burial shroud, its ash
    cracked like dry clay, three urns of others' ashes strapped to its back and a rusted grave-spade
    on a long haft in its fist. Through the ribs a cold coal sits in its chest; at half HP the bell's
    note kindles it, and the cracks, the eyes and the spade's edge burn. Slain, it sinks to its knees,
    leaning on the spade, and slumps forward; every fire goes out."""
    swing = walk_cycle(e, t) * 0.6
    kneel = death_fall(e, 0.6)
    slump = death_fall(e, 1.6)
    dead = e.state == "dead"
    lift, spin, _, _ = _spider_move(e, t, 0.0, 1.0)
    hit, free, blade, elbow, twist, crouch = sexton_arms(e, t)
    lit = e.phase2 and not dead
    body = hit_tint((236, 232, 226)) if e.flashing else ASH_BODY
    dark = _dim(body, 0.68)
    heart = EMBER if lit else (COLD if dead else COAL)
    cloth = math.sin(t * 1.8) * 0.08 + swing * 0.12
    with (
        r.at(0, lift * 0.8 + crouch - 0.36 * kneel, 0, s=1.2, ry=spin + twist),
        r.at(0, 0.95, 0, rz=-0.5 * slump),
        r.at(0, -0.95, 0),
    ):
        # Legs: thick, cracked ash wound in strips of grave-cloth; kneeling, the shins fold under.
        for side, a in ((-0.2, swing), (0.2, -swing)):
            with r.at(0, 0.95, side, rz=a + 1.4 * kneel):
                r.part("cube", 0, -0.22, 0, 0.24, 0.46, 0.22, body, tex="ash_skin")
                for i in range(2):
                    r.part("cube", 0, -0.12 - i * 0.18, 0, 0.26, 0.05, 0.24, SHROUD_DARK, rx=0.2 * (-1) ** i)
                r.part("sphere", 0.04, -0.46, 0, 0.2, 0.18, 0.2, dark)  # knee
                with r.at(0, -0.46, 0, rz=-0.1 * max(0.0, a) - 2.3 * kneel):
                    r.part("cube", 0, -0.21, 0, 0.2, 0.44, 0.19, body, tex="ash_skin")
                    r.part("cube", 0.08, -0.43, 0, 0.36, 0.08, 0.22, dark)  # a broad, bare foot
                    if lit:
                        r.part("cube", 0.105, -0.2, 0, 0.02, 0.26, 0.03, EMBER, rx=0.4, glow=True)
        # The shroud's skirt, hanging in torn strips, and a rope belt hung with little urns.
        r.part("cube", 0, 1.0, 0, 0.4, 0.22, 0.56, SHROUD)
        for i, z in enumerate((-0.22, -0.08, 0.08, 0.22)):
            drop = 0.5 + 0.08 * ((i * 3) % 4)
            with r.at(0.17, 0.98, z, rz=cloth * (1 + 0.15 * i)):
                r.part("cube", 0, -drop / 2, 0, 0.03, drop, 0.13, SHROUD if i % 2 else SHROUD_DARK)
        r.part("cyl", 0, 1.1, 0, 0.46, 0.05, 0.6, (84, 70, 52))  # the rope belt
        for i, z in enumerate((-0.26, 0.04, 0.27)):
            with r.at(0.2, 1.0, z, rx=math.sin(t * 2 + i) * 0.15):
                r.part("cube", 0, 0.06, 0, 0.02, 0.1, 0.02, (84, 70, 52))
                r.part("sphere", 0, -0.04, 0, 0.11, 0.13, 0.11, CLAY)
                r.part("cyl", 0, 0.03, 0, 0.06, 0.04, 0.06, _dim(CLAY, 0.7))  # its stopper
        # The chest: a barrel of ash with its ribs showing through the cracks, and the heart behind them.
        r.part("cube", 0, 1.38, 0, 0.44, 0.58, 0.62, body, tex="ash_skin")
        r.part("sphere", -0.12, 1.55, 0, 0.5, 0.5, 0.66, dark)  # the hunched back
        r.part("sphere", 0.2, 1.42, 0, 0.12, 0.16, 0.14, heart, glow=lit)  # the heart in its hollow
        r.part("cube", 0.215, 1.42, 0, 0.02, 0.3, 0.26, (30, 26, 24))  # the hollow round it
        for i in range(4):  # ribs bared over it
            y = 1.56 - i * 0.09
            for side in (-1, 1):
                r.part("cube", 0.225, y, side * 0.12, 0.03, 0.035, 0.18, _dim(body, 1.15), ry=side * 0.25)
        cracks = ((1.25, -0.2, 0.6), (1.5, 0.24, -0.5), (1.2, 0.15, 1.1), (1.62, -0.26, 0.3))
        for y, z, a in cracks:  # the ash split like dry clay; kindled, the fire shows through
            r.part("cube", 0.225, y, z, 0.01, 0.2, 0.025, EMBER if lit else dark, rx=a, glow=lit)
        # Three big urns of other Ashen's ashes, chained across its back.
        for i, (y, z) in enumerate(((1.55, -0.2), (1.62, 0.18), (1.25, 0.0))):
            with r.at(-0.34, y, z, rz=0.15):
                r.part("sphere", 0, 0, 0, 0.22, 0.28, 0.22, _dim(CLAY, 1 - 0.08 * i))
                r.part("cyl", 0, 0.15, 0, 0.12, 0.06, 0.12, _dim(CLAY, 0.75))  # the neck
                r.part("cube", 0, 0.19, 0, 0.13, 0.03, 0.13, (58, 50, 44))  # its lid
        for side in (-1, 1):
            r.part("cube", 0, 1.48, side * 0.2, 0.62, 0.04, 0.04, GRAVE_IRON, rz=side * 0.6)  # the chains
        # The shroud over its shoulders: five strips down its back, and a hood.
        for i, z in enumerate((-0.28, -0.14, 0.0, 0.14, 0.28)):
            drop = 0.9 + 0.12 * ((i * 2) % 3)
            with r.at(-0.28, 1.72, z, rz=-cloth * (1 + 0.2 * i) - 0.12 - 1.0 * kneel):
                r.part("cube", 0, -drop / 2, 0, 0.03, drop, 0.13, SHROUD if i % 2 == 0 else SHROUD_DARK)
        # Head, thrust low and forward: a hood over a cracked ash face, two deep eye-holes and a jaw.
        with r.at(0.16, 1.82, 0, rz=-0.2):
            r.part("sphere", 0, 0.05, 0, 0.42, 0.44, 0.4, SHROUD)  # the hood
            r.part("cube", -0.04, 0.22, 0, 0.3, 0.06, 0.34, SHROUD_DARK)  # its fold
            r.part("cube", 0.1, -0.02, 0, 0.18, 0.26, 0.24, body, tex="ash_skin")  # face
            for z in (-0.06, 0.06):
                eye = EMBER if lit else (24, 20, 20)
                r.part("cube", 0.19, 0.04, z, 0.02, 0.05, 0.05, eye, glow=lit)
            r.part("cube", 0.18, -0.1, 0, 0.04, 0.06, 0.16, dark)  # a slack jaw
        # The free arm: a long ash arm ending in a grasping hand; it rises with the other for a slam.
        with r.at(0, 1.66, -0.44, rz=free + swing * 0.3 - 0.3 * kneel):
            r.part("sphere", 0, 0, 0, 0.26, 0.24, 0.26, dark)  # shoulder
            r.part("cube", 0, -0.2, 0, 0.17, 0.4, 0.17, body, tex="ash_skin")
            with r.at(0, -0.4, 0, rz=0.3):
                r.part("cube", 0, -0.18, 0, 0.15, 0.36, 0.15, body, tex="ash_skin")
                r.part("cube", 0, -0.08, 0, 0.17, 0.06, 0.17, SHROUD_DARK)  # a wrapping
                with r.at(0, -0.38, 0):
                    urn = (
                        e.attack_kind == "ashfall" and e.state == "windup" and e.state_t > 0.3 * e.windup_time
                    )
                    hand(r, body, 0.15, curl=0.9 if urn else 0.5)
                    if urn:  # an urn of others' ashes, torn from its back, about to be dashed down
                        r.part("sphere", 0.02, -0.26, 0, 0.26, 0.32, 0.26, CLAY)
                        r.part("cyl", 0.02, -0.08, 0, 0.14, 0.06, 0.14, _dim(CLAY, 0.75))
                        r.part("cube", 0.02, -0.04, 0, 0.15, 0.03, 0.15, (58, 50, 44))
        # The spade arm: shoulder, elbow, and the grave-spade on its long haft turned at the wrist.
        # Slain, it leans on the spade, the blade on the ground ahead.
        with r.at(0, 1.66, 0.44, rz=hit - 0.5 * kneel):
            r.part("sphere", 0, 0, 0, 0.26, 0.24, 0.26, dark)
            r.part("cube", 0, -0.2, 0, 0.17, 0.4, 0.17, body, tex="ash_skin")
            bend = _mix(elbow, 0.2, kneel)
            with r.at(0, -0.4, 0, rz=bend):
                r.part("cube", 0, -0.18, 0, 0.15, 0.36, 0.15, body, tex="ash_skin")
                r.part("cube", 0, -0.3, 0, 0.17, 0.06, 0.17, SHROUD_DARK)
                point = _mix(blade, -0.25 + 0.5 * slump, kneel)
                wrist = aim_wrist(point, hit - 0.5 * kneel + bend)
                with r.at(0, -0.38, 0), held(r, wrist, body, size=0.17, splay=0.3):
                    grave_spade(r, lit, t)


OWN_POSES = ("exhale", "ashfall", "dust_devil", "spadeful", "grasp", "knell")


def sexton_arms(e, t):
    """(spade arm, free arm, spade direction, elbow, twist, crouch) for the Sexton's moves, in the
    terms of `parts._warden_arms` (which gives its plain chop). Exhale: it rears up, both arms
    thrown wide, then hunches forward as the dust pours out. Ashfall: the free hand reaches back over
    its shoulder for an urn and dashes it down in front. Dust devil: the spade raised overhead and
    whirled round, then swept low. Spadeful: the spade dips low and scoops back, then flings up and
    forward. Grasp: raised, then driven blade-down into the ground. Knell: held straight up,
    trembling, then brought down like a clapper, twice."""
    hit, free, blade, elbow, twist, crouch, _ = _warden_arms(e, t)
    kind = e.attack_kind
    if e.state not in ("windup", "attack") or kind not in OWN_POSES:
        return hit, free, blade, elbow, twist, crouch
    k = _ease(min(e.state_t / max(e.windup_time, 1e-3), 1)) if e.state == "windup" else 1.0
    d = _ease(min(e.state_t / 0.15, 1))
    if kind == "exhale":
        if e.state == "windup":
            return (
                _mix(0.0, -0.6, k),
                _mix(0.0, -0.6, k),
                _mix(BLADE_REST, -0.8, k),
                ELBOW_REST,
                0.0,
                0.08 * k,
            )
        return _mix(-0.6, 0.5, d), _mix(-0.6, 0.9, d), _mix(-0.8, -0.4, d), 0.4, 0.0, _mix(0.08, -0.18, d)
    if kind == "ashfall":
        if e.state == "windup":
            return 0.2 * k, _mix(0.0, math.pi - 0.4, k), BLADE_REST, ELBOW_REST, -0.15 * k, 0.0
        return 0.2, _mix(math.pi - 0.4, 1.3, d), BLADE_REST, ELBOW_REST, _mix(-0.15, 0.1, d), -0.3 * d
    if kind == "dust_devil":
        if e.state == "windup":
            whirl = math.sin(e.state_t * 9) * 0.5 * k
            return _mix(0.0, math.pi - 0.3, k), 0.5 * k, _mix(BLADE_REST, math.pi / 2, k), 0.2, whirl, 0.0
        return _mix(math.pi - 0.3, 1.2, d), 0.5, _mix(math.pi / 2, -0.6, d), 0.2, _mix(0.4, -0.3, d), -0.2 * d
    if kind == "spadeful":
        if e.state == "windup":
            return (
                _mix(0.0, -0.5, k),
                0.3 * k,
                _mix(BLADE_REST, -1.0, k),
                _mix(ELBOW_REST, 0.2, k),
                0.3 * k,
                -0.2 * k,
            )
        return _mix(-0.5, 2.0, d), 0.3, _mix(-1.0, 1.0, d), 0.1, _mix(0.3, -0.2, d), _mix(-0.2, 0.0, d)
    if kind == "grasp":
        if e.state == "windup":
            return (
                _mix(0.0, CHOP_RAISED - 0.4, k),
                0.6 * k,
                _mix(BLADE_REST, 2.4, k),
                _mix(ELBOW_REST, 0.6, k),
                0,
                0,
            )
        return 1.5, 1.2, -math.pi / 2 + 0.35, 0.1, 0.0, -0.25
    # The knell: up on the windup, then two strokes, raised again between them.
    if e.state == "windup":
        up = k
    else:
        s = e.state_t % KNELL_GAP if e.state_t < 2 * KNELL_GAP else KNELL_GAP
        down = _ease(min(s / 0.12, 1))
        back = _ease(min(max((s - 0.25) / 0.25, 0), 1)) if e.state_t < KNELL_GAP else 0.0
        up = 1 - down * (1 - back)
    struck = e.state == "attack"
    hit = _mix(CHOP_LANDED if struck else 0.0, math.pi - 0.1, up) + math.sin(t * 40) * 0.05 * up
    blade = _mix(BLADE_LANDED if struck else BLADE_REST, math.pi / 2, up)
    elbow = _mix(ELBOW_STRIKE if struck else ELBOW_REST, 0.15, up)
    crouch = -0.25 * (1 - up) if struck else 0.0
    return hit, hit * 0.8, blade, elbow, 0.0, crouch


def grave_spade(r, lit, t):
    """A gravedigger's spade forged into a polearm, in a `held` frame (the haft along +X through the
    fist): an iron-shod butt, a long ash-wood haft bound in rags, a socket, and a broad rusted blade
    with a hook behind it. Kindled, its edge glows and it smoulders."""
    wood = (92, 72, 52)
    r.part("cube", 0.55, 0, 0, 2.1, 0.07, 0.07, wood)  # the haft
    r.part("cube", -0.5, 0, 0, 0.12, 0.09, 0.09, GRAVE_IRON)  # the shod butt
    for x in (-0.12, 0.12):
        r.part("cube", x, 0, 0, 0.08, 0.09, 0.09, (100, 90, 72))  # rag bindings round the grip
    r.part("cube", 1.6, 0, 0, 0.16, 0.1, 0.1, GRAVE_IRON)  # the socket
    r.part("cube", 1.86, 0, 0, 0.4, 0.4, 0.04, RUST)  # the spade's blade, flat to the sides
    r.part("cube", 2.07, 0, 0, 0.04, 0.42, 0.05, EMBER if lit else (150, 136, 120), glow=lit)  # its edge
    r.part("wedge", 1.62, -0.16, 0, 0.18, 0.16, 0.04, GRAVE_IRON, rz=math.pi)  # the hook behind it
    if lit:
        _flame(r, 1.9, 0.18, 0, 0.12, t)


HUSK = (98, 95, 94)
HUSK_CRUST = (150, 146, 140)  # pale ash caked on its shoulders and crown
HUSK_SEAM = (170, 70, 30)  # the last heat smouldering in its cracks
RAG = (82, 74, 62)


def ashen_husk(r, e, t):
    """One of the Ashen who woke before you and failed: a gaunt, hunched figure burned down to ash,
    pale crust caked on its shoulders and crown, charred grey beneath, its last heat smouldering in
    the cracks that split it and in the hollow where its heart burned out. The winding sheet it was
    buried in hangs off it in strips. Its head hangs low, the face crumbled to a skull's sockets and a
    slack jaw; its arms hang long to its knees, ending in cracked claws, and flakes of ash fall from
    it as it drags one foot. It claws with both hands. Slain, its knees give, it folds forward onto the
    ground, and its embers go out."""
    swing = walk_cycle(e, t) * 0.6
    fall = death_fall(e, 0.7)
    alive = fall < 0.5
    arm = strike_angle(e)
    body = hit_tint((236, 232, 226)) if e.flashing else HUSK
    crust = hit_tint((246, 244, 240)) if e.flashing else HUSK_CRUST
    char = _dim(body, 0.55)
    heat = 0.6 + 0.4 * math.sin(t * 2.3) if alive else 0.0
    seam = _dim(HUSK_SEAM, 0.55 + 0.45 * heat) if alive else COLD
    lurch = math.sin(t * 3.5) * 0.06 if e.state == "chase" else 0.0
    with r.at(0, -0.3 * fall, 0), r.at(0, 0.9, 0, rz=-0.42 - lurch - 1.0 * fall), r.at(0, -0.9, 0):
        # Legs, thin and knobbed at the knee; the left drags behind, its foot turned in.
        for side, a, drag in ((-0.12, swing, 0.25), (0.12, -swing * 0.5, 0.0)):
            with r.at(0, 0.88, side, rz=a + 1.3 * fall - drag * 0.4):
                r.part("cube", 0, -0.22, 0, 0.11, 0.44, 0.11, body, tex="ash_skin")
                r.part("sphere", 0.02, -0.44, 0, 0.13, 0.11, 0.13, char)  # the knee
                with r.at(0, -0.44, 0, rz=-0.25 - 1.8 * fall + drag):
                    r.part("cube", 0, -0.2, 0, 0.09, 0.42, 0.09, char, tex="ash_skin")
                    r.part("cube", 0.05, -0.18, 0, 0.012, 0.22, 0.03, seam, glow=alive)  # a smouldering split
                    r.part("cube", 0.06, -0.41, 0, 0.2, 0.05, 0.1, char, ry=drag * 1.2)  # the foot
        # Its hips, and the winding sheet hanging from them in strips that sway as it lurches.
        r.part("cube", 0, 0.93, 0, 0.2, 0.16, 0.3, char, tex="ash_skin")
        for i, z in enumerate((-0.14, -0.04, 0.06, 0.15)):
            drop = 0.3 + 0.08 * (i % 3)
            with r.at(0.09 - 0.18 * (i % 2), 0.98, z, rz=0.12 + swing * 0.3 * (i % 2 * 2 - 1)):
                r.part("cube", 0, -drop / 2, 0, 0.02, drop, 0.09, _dim(RAG, 0.8 + 0.1 * (i % 2)))
        # A gaunt chest, its ribs pressing out, and the hollow where its heart burned out.
        r.part("cube", -0.02, 1.2, 0, 0.2, 0.4, 0.3, body, tex="ash_skin")
        for i in range(3):
            for z in (-0.09, 0.09):
                r.part("cube", 0.09, 1.31 - i * 0.075, z, 0.03, 0.025, 0.1, _dim(body, 1.15), ry=z * 3)
        r.part("cube", 0.085, 1.12, 0.04, 0.03, 0.15, 0.1, PIT)  # the hollow
        r.part("sphere", 0.08, 1.11, 0.04, 0.05 + 0.02 * heat, 0.05 + 0.02 * heat, 0.05, seam, glow=alive)
        r.part("cube", 0.11, 1.25, -0.08, 0.012, 0.2, 0.025, seam, rx=0.5, glow=alive)  # a crack
        r.part("cube", 0.11, 1.02, 0.11, 0.012, 0.14, 0.02, seam, rx=-0.6, glow=alive)
        # The hunched back, crusted pale, a spine of knuckled bone down it, and the sheet's last
        # band wound round its chest over one shoulder.
        r.part("sphere", -0.08, 1.36, 0, 0.3, 0.3, 0.38, crust, tex="ash_skin")
        for i in range(4):
            r.part("cube", -0.21 + i * 0.01, 1.42 - i * 0.09, 0, 0.05, 0.05, 0.06, _dim(crust, 0.85))
        r.part("cube", 0, 1.24, 0, 0.24, 0.07, 0.34, RAG, rx=0.55)  # the band of sheet
        r.part("cube", -0.14, 1.12, -0.12, 0.02, 0.3, 0.1, _dim(RAG, 0.85), rz=0.15)  # its loose end
        # The head, hung low and forward on a thin neck: a crumbled face, deep sockets with a spark
        # left in each, a slack jaw, and the crust heaped on its crown.
        with r.at(0.08, 1.46, 0, rz=-0.55 + math.sin(t * 1.7) * 0.06 * (1 - fall)):
            r.part("cube", 0.02, 0.05, 0, 0.07, 0.12, 0.07, char)  # the neck
            with r.at(0.06, 0.18, 0):
                r.part("sphere", -0.02, 0.03, 0, 0.24, 0.24, 0.22, body, tex="ash_skin")
                r.part("sphere", -0.05, 0.1, 0, 0.22, 0.12, 0.2, crust)  # the crust on its crown
                r.part("cube", 0.09, 0.03, 0, 0.04, 0.035, 0.17, _dim(crust, 0.9))  # its brow
                for z in (-0.045, 0.045):
                    r.part("cube", 0.1, -0.01, z, 0.03, 0.05, 0.05, PIT)  # a socket
                    r.part("cube", 0.11, -0.01, z, 0.012, 0.015, 0.015, seam, glow=alive)  # its spark
                r.part("cube", 0.11, -0.05, 0, 0.02, 0.03, 0.025, PIT)  # where the nose was
                with r.at(0.02, -0.08, 0, rz=-0.35 - 0.3 * (e.state == "windup")):
                    r.part("cube", 0.05, -0.02, 0, 0.11, 0.04, 0.13, char)  # the slack jaw
                    r.part("cube", 0.1, 0.0, 0, 0.02, 0.02, 0.1, _dim(BONE_PALE, 0.8))  # a few teeth
        # Both arms hang long and reach and claw together, a shoulder knob crusted pale.
        for side in (-1, 1):
            reach = arm + swing * 0.3 * side + 0.75
            with r.at(0, 1.38, side * 0.2, rz=reach * (1 - fall) + 0.2 * fall):
                r.part("sphere", 0, 0.0, 0, 0.14, 0.13, 0.14, crust)
                r.part("cube", 0, -0.2, 0, 0.08, 0.4, 0.08, body, tex="ash_skin")
                with r.at(0, -0.4, 0, rz=0.35):
                    r.part("cube", 0, -0.19, 0, 0.07, 0.38, 0.07, char, tex="ash_skin")
                    r.part("cube", 0.04, -0.2, 0, 0.01, 0.16, 0.02, seam, glow=alive)
                    with r.at(0, -0.39, 0):
                        hand(r, char, 0.12, bony=True, curl=0.8 if e.state == "attack" else 0.55)
    if alive:  # flakes of ash drift down off it
        for i in range(3):
            k = (t * 0.45 + i / 3) % 1
            x = -0.05 + 0.1 * math.sin(i * 2.1 + t * 0.7)
            z = 0.12 * math.sin(i * 3.7 + t)
            r.part("cube", x, 1.45 - 1.3 * k, z, 0.025, 0.025, 0.025, crust, rx=t * 3 + i, ry=t * 2)


HEAP_ASH = (150, 144, 138)  # a boss's heap: pale, fresh-burnt ash


def ash_heap(r, t, k=0.0, scale=1.0):
    """The smouldering heap a boss of ash waits in (`Enemy` state "ashes"): a mound of pale ash
    with a charred bone or two in it, ember cracks breathing across its crust and sparks lifting off.
    `k`, its rise, sinks the heap as the body forms out of it, and the embers flare as it goes."""
    sink = 1.0 - min(k / 0.85, 1.0)
    if sink <= 0.0:
        return
    breathe = 0.5 + 0.5 * math.sin(t * 2.1)
    w, h = 1.0, 0.75 * sink  # half-width and height of the mound
    with r.at(0, 0, 0, s=scale):
        r.part("sphere", 0, 0, 0, w * 2, h * 2, w * 1.8, HEAP_ASH)
        r.part("sphere", 0.15, 0, -0.1, w * 1.2, h * 2.5, w * 1.1, _dim(HEAP_ASH, 0.9))  # its crown
        r.part("sphere", -0.7, 0, 0.55, 0.9, h * 0.9, 0.8, _dim(HEAP_ASH, 0.8))  # a spill at its foot
        r.part("cube", 0.55, h * 0.55, 0.45, 0.5, 0.06, 0.07, _dim(BONE_ASH, sink), ry=0.7, rz=0.3)
        for i in range(6):  # cracks in the crust, embers breathing under it
            a = i * 1.047 + 0.3
            f = 0.35 + 0.15 * (i % 2)
            heat = _mix_rgb(COLD, EMBER, min(0.35 + 0.65 * (breathe if i % 2 else 1 - breathe) + k, 1.0))
            y = h * math.sqrt(1 - f * f) * (1.0 if f > 0.4 else 1.1)
            r.part(
                "cube",
                math.cos(a) * f * w,
                y,
                math.sin(a) * f * w * 0.9,
                0.4,
                0.04,
                0.05,
                heat,
                ry=a,
                glow=True,
            )
        for i in range(4):  # sparks lifting off it
            rise = (t * 0.6 + i / 4) % 1
            r.part(
                "cube",
                0.3 * math.sin(i * 2.3 + t),
                h + rise * 1.4,
                0.3 * math.cos(i * 1.7 + t),
                0.04,
                0.04,
                0.04,
                EMBER,
                rx=t * 3 + i,
                glow=True,
            )


def ash_spread(r, t, k=0.0, radius=4.0):
    """The ash a giant of ash (`EnemyType.ash_spread`) lies spread in, wide over the floor round its
    heap out to `radius` metres: low drifts of pale ash, charred stones and bones in it, and many ember
    cracks breathing across it. As it rises (`k`) the spread is drawn in toward its feet and thins
    away, its embers flaring as they go."""
    sink = 1.0 - min(k / 0.85, 1.0)
    if sink <= 0.0:
        return
    breathe = 0.5 + 0.5 * math.sin(t * 1.7)
    reach = radius * (0.3 + 0.7 * sink)  # drawn in under it
    lift = 0.02 + 0.03 * sink
    r.part("cyl", 0, lift / 2, 0, reach * 2, lift, reach * 2, _dim(HEAP_ASH, 0.82))  # the bed of ash
    for i in range(9):  # drifts heaped round it, lower toward the edge
        a = i * 0.698 + 0.4
        d = reach * (0.45 + 0.35 * (i % 3) / 2)
        w = 0.5 + 0.25 * (i % 3)
        r.part("sphere", math.cos(a) * d, 0, math.sin(a) * d, w * 2.2 * sink + 0.3, 0.5 * sink, w * 1.6 * sink + 0.2,
               _dim(HEAP_ASH, 0.85 + 0.05 * (i % 3)), ry=a)  # fmt: skip
    for i in range(5):  # charred stones and bones lying in it
        a = i * 1.26 + 1.0
        d = reach * (0.5 + 0.1 * i)
        rgb = BONE_ASH if i % 2 else (70, 64, 58)
        r.part("cube", math.cos(a) * d, 0.08 * sink, math.sin(a) * d, 0.5, 0.12, 0.16, _dim(rgb, 0.5 + 0.5 * sink),
               ry=a * 2, rz=0.2)  # fmt: skip
    for i in range(18):  # ember cracks across it, flaring as it rises
        a = i * 2.4 + 0.2
        d = reach * (0.25 + 0.7 * ((i * 7) % 18) / 18)
        pulse = breathe if i % 2 else 1 - breathe
        heat = _mix_rgb(COLD, EMBER, min(0.3 + 0.7 * pulse + 1.5 * k, 1.0))
        r.part("cube", math.cos(a) * d, lift + 0.02, math.sin(a) * d, 0.5 + 0.3 * (i % 3), 0.03, 0.06, heat,
               ry=a + 0.6 * (i % 2), glow=True)  # fmt: skip
    for i in range(8):  # sparks lifting off it
        rise = (t * 0.5 + i / 8) % 1
        a = i * 0.785 + t * 0.2
        d = reach * (0.3 + 0.08 * i)
        r.part("cube", math.cos(a) * d, rise * 1.8, math.sin(a) * d, 0.05, 0.05, 0.05, EMBER, rx=t * 3 + i,
               glow=True)  # fmt: skip


REMNANT_SCALE = 0.42  # the heap of your own ashes, a small one beside a boss's


def remnant(r, t):
    """The heap of your own ashes left where you died (`player/remnant.py`), your gold in it: a
    small smouldering mound like a boss's heap, a coin or two glinting in it and a thread of embers
    rising from it, bright enough to find again in the dark."""
    ash_heap(r, t, scale=REMNANT_SCALE)
    pulse = 0.5 + 0.5 * math.sin(t * 3.0)
    for i in range(3):  # coins half buried in the ash
        a = i * 2.1 + 0.4
        r.part(
            "cyl", math.cos(a) * 0.18, 0.2, math.sin(a) * 0.16, 0.09, 0.02, 0.09, (210, 170, 60), rx=0.4, rz=a
        )
    r.part(
        "sphere", 0, 0.32, 0, 0.12, 0.12, 0.12, _mix_rgb(COLD, EMBER, 0.6 + 0.4 * pulse), glow=True
    )  # its heart
    for i in range(5):  # a thread of embers, a beacon you can find again
        rise = (t * 0.45 + i / 5) % 1
        sway = math.sin(t * 1.7 + i * 1.3) * 0.12 * rise
        r.part(
            "cube",
            sway,
            0.35 + rise * 2.2,
            sway * 0.6,
            0.05,
            0.05,
            0.05,
            _dim(EMBER, 1.0 - rise * 0.6),
            rx=t * 2 + i,
            glow=True,
        )


def gravestone(r, seed):
    """A weathered headstone, one of a few shapes picked by `seed`: a round-topped slab, a cross or a
    small obelisk, leaning a little, chipped and furred with moss, a mound of earth before it."""
    shape = seed % 3
    lean = ((seed * 7) % 5 - 2) * 0.05
    stone = _dim(HEADSTONE, 0.9 + 0.05 * (seed % 3))
    r.part("cube", 0.45, 0.06, 0, 0.9, 0.14, 0.7, EARTH)  # the grave's mound
    r.part("cube", 0.45, 0.14, 0, 0.7, 0.06, 0.5, _dim(EARTH, 0.85))
    with r.at(0, 0, 0, rz=lean, ry=((seed * 3) % 5 - 2) * 0.08):
        r.part("cube", 0, 0.06, 0, 0.3, 0.12, 0.8, _dim(stone, 0.8), tex="rough_stone")  # its footing
        if shape == 0:  # a slab with a rounded top
            r.part("cube", 0, 0.55, 0, 0.16, 0.9, 0.62, stone, tex="rough_stone")
            r.part("cyl", 0, 1.0, 0, 0.62, 0.16, 0.62, stone, tex="rough_stone", rz=math.pi / 2)
            r.part("cube", 0.085, 0.7, 0, 0.01, 0.04, 0.34, _dim(stone, 0.6))  # a worn line of letters
            r.part("cube", 0.085, 0.6, 0, 0.01, 0.04, 0.26, _dim(stone, 0.6))
        elif shape == 1:  # a cross
            r.part("cube", 0, 0.65, 0, 0.16, 1.2, 0.18, stone, tex="rough_stone")
            r.part("cube", 0, 0.92, 0, 0.16, 0.16, 0.64, stone, tex="rough_stone")
            r.part("cube", 0.02, 0.92, 0.0, 0.14, 0.2, 0.2, _dim(stone, 1.1), rx=math.pi / 4)  # its boss
        else:  # a small obelisk
            r.part("cube", 0, 0.3, 0, 0.34, 0.36, 0.34, stone, tex="rough_stone")
            r.part("cube", 0, 0.85, 0, 0.24, 0.8, 0.24, stone, tex="rough_stone")
            r.part("cone", 0, 1.35, 0, 0.24, 0.24, 0.24, stone, tex="rough_stone")
        r.part("cube", 0.02, 0.18, 0.2, 0.18, 0.14, 0.2, MOSS)  # moss creeping up from the ground
        r.part("cube", -0.04, 0.4, -0.18, 0.16, 0.2, 0.14, _dim(MOSS, 0.8))


def mourning_statue(r, seed):
    """A stone mourner on a plinth, facing +X: a hooded figure in a long robe, its head bowed over a
    funeral urn held in both hands, the stone streaked and chipped, moss at its feet."""
    stone = _dim(HEADSTONE, 0.92 + 0.04 * (seed % 3))
    dark = _dim(stone, 0.72)
    r.part("cube", 0, 0.25, 0, 1.0, 0.5, 1.0, dark, tex="rough_stone")  # the plinth
    r.part("cube", 0, 0.53, 0, 0.86, 0.08, 0.86, stone, tex="rough_stone")  # its moulding
    r.part("cube", 0.505, 0.28, 0, 0.01, 0.12, 0.5, _dim(stone, 0.55))  # a worn inscription
    r.part("cube", 0.2, 0.08, 0.3, 0.26, 0.16, 0.3, MOSS)
    with r.at(0, 0.57, 0):
        r.part("cone", 0, 0.75, 0, 0.62, 1.5, 0.58, stone, tex="rough_stone")  # the robe, falling wide
        r.part("cube", 0, 0.08, 0, 0.66, 0.16, 0.62, dark, tex="rough_stone")  # its hem in folds
        r.part("cube", -0.08, 1.15, 0, 0.36, 0.5, 0.42, stone, tex="rough_stone")  # shoulders
        with r.at(0.08, 1.48, 0, rz=-0.5):  # the hooded head, bowed toward the urn
            r.part("sphere", 0, 0, 0, 0.32, 0.36, 0.3, stone, tex="rough_stone")
            r.part("cube", 0.13, -0.02, 0, 0.08, 0.26, 0.2, PIT)  # the shadow inside the hood
            r.part("cone", -0.06, 0.16, 0, 0.26, 0.24, 0.26, stone, tex="rough_stone", rz=0.4)  # its peak
        for side in (-1, 1):  # arms in their sleeves, folded forward to the urn
            r.part("cube", 0.12, 1.02, side * 0.2, 0.34, 0.12, 0.13, stone, tex="rough_stone", rz=-0.5)
        r.part("sphere", 0.3, 0.92, 0, 0.24, 0.26, 0.24, _dim(stone, 1.06), tex="rough_stone")  # the urn
        r.part("cyl", 0.3, 1.07, 0, 0.13, 0.06, 0.13, dark, tex="rough_stone")  # its neck
        r.part("cube", 0.33, 0.9, 0, 0.12, 0.1, 0.32, stone, tex="rough_stone")  # hands about it
        r.part("cube", 0.25, 0.4, 0.18, 0.02, 0.5, 0.03, _dim(stone, 0.6))  # a streak of weathering
        r.part("cube", -0.2, 0.5, -0.24, 0.12, 0.3, 0.06, MOSS)


def crypt_front(r, seed):
    """A small crypt's face built out of the wall at local -X: a stepped threshold, two columns
    under a pediment, a sealed iron door with a ring, and a blank plate where a name was."""
    stone = _dim(HEADSTONE, 0.88 + 0.05 * (seed % 2))
    dark = _dim(stone, 0.7)
    r.part("cube", -0.88, 1.6, 0, 0.24, 3.2, 1.9, dark, tex="rough_stone")  # the face against the wall
    r.part("cube", -0.74, 0.08, 0, 0.5, 0.16, 1.6, stone, tex="rough_stone")  # the step
    r.part("cube", -0.76, 1.15, 0, 0.06, 2.0, 1.0, GRAVE_IRON)  # the door, sealed
    for z in (-0.25, 0.25):
        r.part("cube", -0.725, 1.15, z, 0.02, 1.9, 0.04, _dim(GRAVE_IRON, 1.3))  # its straps
    r.part("cyl", -0.71, 1.1, 0.15, 0.12, 0.03, 0.12, RUST, rz=math.pi / 2)  # a ring for a handle
    for z in (-0.7, 0.7):  # columns, each on a base under a capital
        r.part("cube", -0.68, 0.24, z, 0.32, 0.16, 0.32, stone, tex="rough_stone")
        r.part("cyl", -0.68, 1.3, z, 0.22, 2.0, 0.22, stone, tex="rough_stone")
        r.part("cube", -0.68, 2.36, z, 0.32, 0.14, 0.32, stone, tex="rough_stone")
    r.part("cube", -0.7, 2.52, 0, 0.4, 0.2, 1.9, stone, tex="rough_stone")  # the lintel
    r.part("wedge", -0.72, 2.86, 0, 0.34, 0.5, 2.0, dark, tex="rough_stone", rx=math.pi / 2)  # pediment
    r.part("cube", -0.5, 2.52, 0, 0.02, 0.12, 0.7, _dim(stone, 1.15))  # a blank name plate
    r.part("cube", -0.62, 0.5, -0.5, 0.1, 0.2, 0.2, MOSS)


def grave_railing(r, seed):
    """A family plot fenced in wrought iron: a low stone kerb round a grass-grown grave and a small
    cross at its head, behind spiked iron bars, one of them bent where something forced it."""
    r.part("cube", 0, 0.08, 0, 1.6, 0.16, 1.6, _dim(HEADSTONE, 0.75), tex="rough_stone")  # the kerb
    r.part("cube", 0, 0.12, 0, 1.3, 0.12, 1.3, EARTH)
    r.part("cube", 0.1, 0.2, 0, 0.9, 0.06, 0.6, MOSS)  # the grave, grown over
    r.part("cube", -0.45, 0.6, 0, 0.12, 0.9, 0.12, HEADSTONE, tex="rough_stone")  # the cross
    r.part("cube", -0.45, 0.82, 0, 0.12, 0.12, 0.46, HEADSTONE, tex="rough_stone")
    for side in range(4):  # four sides of bars, each with a rail and spikes
        with r.at(0, 0, 0, ry=side * math.pi / 2):
            r.part("cube", 0.76, 1.0, 0, 0.04, 0.05, 1.56, GRAVE_IRON)  # the top rail
            r.part("cube", 0.76, 0.35, 0, 0.04, 0.05, 1.56, GRAVE_IRON)
            for i in range(6):
                z = -0.7 + i * 0.28
                bent = side == seed % 4 and i == 2
                r.part("cube", 0.76, 0.6, z, 0.035, 0.9, 0.035, GRAVE_IRON, rz=0.35 if bent else 0.0)
                r.part("cone", 0.76 + (0.16 if bent else 0.0), 1.1, z, 0.06, 0.12, 0.06, GRAVE_IRON)
        r.part("sphere", 0.76, 1.1, 0.76, 0.1, 0.1, 0.1, RUST)  # finials at the corners


def ash_mound(r, seed):
    """A heap of grey ash shovelled out of the Sexton's pyres, cold: a low drift with a bone or two
    showing through, a spade's cut in its side."""
    with r.at(0, 0, 0, ry=seed * 0.7):
        r.part("sphere", 0, 0, 0, 1.3, 0.42, 1.0, ASH_BODY, tex="rough_stone")
        r.part("sphere", 0.35, 0, 0.3, 0.8, 0.3, 0.7, _dim(ASH_BODY, 0.88), tex="rough_stone")
        r.part("cube", -0.35, 0.12, 0.0, 0.3, 0.2, 0.06, ASH_DARK, ry=0.4)  # the spade's cut
        r.part("cube", 0.1, 0.17, -0.2, 0.4, 0.05, 0.05, (200, 192, 170), ry=seed)  # a bone, showing
        if seed % 2:
            r.part("sphere", -0.15, 0.16, 0.25, 0.14, 0.12, 0.13, (200, 192, 170))  # a skull's crown


def open_grave(r, seed):
    """The grave you wake in: a dark pit dug in the earth, the spoil heaped beside it, a cracked
    headstone toppled at its head and a scatter of grey ash over the lip."""
    r.part("cube", 0, 0.01, 0, 1.0, 0.02, 1.7, PIT)  # the pit, black against the ground
    for side in (-1, 1):
        r.part("cube", side * 0.56, 0.04, 0, 0.12, 0.08, 1.8, EARTH)  # its lips
    r.part("cube", 0, 0.04, -0.92, 1.1, 0.08, 0.12, EARTH)
    r.part("cube", 0, 0.04, 0.92, 1.1, 0.08, 0.12, EARTH)
    for i in range(3):  # the spoil heaped along one side
        r.part("sphere", 0.85, 0.08, -0.5 + i * 0.5, 0.5, 0.26 - 0.04 * i, 0.55, _dim(EARTH, 1 - 0.08 * i))
    with r.at(-0.9, 0.12, 0.1, rz=1.3):  # the headstone, fallen
        r.part("cube", 0, 0, 0, 0.14, 0.7, 0.55, HEADSTONE, tex="rough_stone")
        r.part("cube", 0.075, 0.1, 0, 0.01, 0.04, 0.3, _dim(HEADSTONE, 0.6))
    for i in range(4):  # ash spilled over the lip
        a = seed + i * 1.7
        r.part("cube", math.cos(a) * 0.4, 0.05, 0.9 * math.sin(a), 0.22, 0.02, 0.18, ASH_BODY, ry=a)


def cemetery_gate(r, open_t=0.0, sentinels=True):
    """The Cemetery of Ashes' gate, built out of the wall behind its tile (-X) and facing +X: a pointed
    arch of grave-stone on two piers, black passage behind it so whatever lies beyond stays unseen, a
    pair of wrought-iron leaves in it, barred and spiked, a hooded mourner praying in a niche over the
    lintel, and (`sentinels`) a hooded stone warden on a stepped plinth either side, a sword grounded
    before it. It spans past its tile along Z. `open_t` swings the leaves out toward +X."""
    stone, dark = _dim(HEADSTONE, 1.4), _dim(HEADSTONE, 1.0)
    spring, half = GATE_SPRING, GATE_HALF  # where the arch springs, and half the doorway's width
    radius = 2 * half  # an equilateral arch: each side's arc is centred on the far jamb
    mid = radius + 0.18  # the middle of the ring of voussoirs
    r.part("cube", -0.97, (spring + 0.2) / 2, 0, 0.04, spring + 0.2, 2 * half + 0.04, PASSAGE_DARK)
    for side in (-1, 1):
        z = side * (half + 0.18)
        # the reveal, falling into shadow
        r.part("cube", -0.86, (spring + 0.1) / 2, side * (half - 0.01), 0.22, spring + 0.1, 0.02,
               _dim(dark, 0.45))  # fmt: skip
        r.part("cube", -0.68, 0.22, z, 0.72, 0.44, 0.5, dark, tex="rough_stone")  # the pier's base
        r.part("cube", -0.7, spring / 2, z, 0.6, spring, 0.36, stone, tex="rough_stone")  # the pier
        r.part("cube", -0.68, spring - 0.08, z, 0.7, 0.16, 0.46, dark, tex="rough_stone")  # its capital
        span = math.pi - math.acos(-half / mid)
        for i in range(5):  # the arch's voussoirs, an arc centred on the far jamb
            a = math.pi - (i + 0.5) * span / 5
            vz, vy = half + mid * math.cos(a), spring + mid * math.sin(a)
            rgb = stone if i % 2 else _dim(stone, 0.9)
            r.part("cube", -0.7, vy, side * vz, 0.6, 0.36, 0.42, rgb, tex="rough_stone",
                   rx=side * (math.pi / 2 - a))  # fmt: skip
    apex = spring + math.sqrt(mid * mid - half * half)
    r.part("cube", -0.66, apex, 0, 0.7, 0.56, 0.36, _dim(stone, 1.08), tex="rough_stone")  # the keystone
    r.part("cube", -0.72, spring + 0.08, 0, 0.5, 0.16, 2 * half + 0.04, dark, tex="rough_stone")  # lintel
    for k in range(6):  # the tympanum, walled in between the lintel and the arch
        h = 0.16 + k * 0.21
        w = math.sqrt(radius * radius - h * h) - half + 0.05
        r.part("cube", -0.86, spring + h + 0.105, 0, 0.2, 0.21, 2 * w, stone, tex="rough_stone")
    with r.at(-0.74, spring + 0.32, 0):  # its niche, and the hooded mourner praying in it
        r.part("cube", 0, 0.4, 0, 0.04, 0.8, 0.5, PIT)
        r.part("cube", 0, 0.8, 0, 0.04, 0.36, 0.36, PIT, rx=math.pi / 4)
        r.part("cube", 0.06, 0.02, 0, 0.2, 0.06, 0.6, dark, tex="rough_stone")  # its sill
        r.part("cone", 0.08, 0.32, 0, 0.18, 0.56, 0.18, stone, tex="rough_stone")  # the robe
        r.part("sphere", 0.09, 0.66, 0, 0.13, 0.15, 0.13, stone, tex="rough_stone")  # the hood
        r.part("cube", 0.17, 0.64, 0, 0.04, 0.1, 0.08, PIT)  # the dark under it
        r.part("cube", 0.17, 0.44, 0, 0.06, 0.14, 0.06, _dim(stone, 1.1))  # hands pressed in prayer
    swing = min(max(open_t, 0.0), 1.0) * 1.4
    for side in (-1, 1):  # the leaves, hung on the jambs and swinging out
        with r.at(-0.62, 0, side * half, ry=-side * swing), r.at(0, 0, -side * half / 2):
            for k in range(4):  # upright bars, each spiked
                z = -0.3 + k * 0.2
                r.part("cube", 0, 1.45, z, 0.04, 2.7, 0.04, GRAVE_IRON)
                r.part("cone", 0, 2.86, z, 0.06, 0.14, 0.06, GRAVE_IRON)
            for y in (0.25, 1.3, 2.65):  # rails across them
                r.part("cube", 0, y, 0, 0.05, 0.06, half - 0.02, GRAVE_IRON)
            r.part("cube", 0, 1.9, 0, 0.03, 0.46, 0.46, GRAVE_IRON, rx=math.pi / 4)  # a diamond of scrollwork
            r.part("cube", 0.03, 1.9, 0, 0.03, 0.28, 0.28, _dim(GRAVE_IRON, 1.3), rx=math.pi / 4)
    if open_t <= 0.0:  # the lock's ring, where the leaves meet
        r.part("cyl", -0.56, 1.3, 0, 0.14, 0.03, 0.14, (120, 100, 70), rz=math.pi / 2)
    r.part("cube", -0.45, 0.04, 0, 0.9, 0.08, 2 * half + 0.6, dark, tex="rough_stone")  # the threshold
    for i in range(4):  # flagstones heaved and broken before it
        a = i * 1.9 + 0.4
        r.part("cube", 0.25 + 0.2 * (i % 2), 0.03, -0.9 + i * 0.6, 0.42, 0.06, 0.34, _dim(dark, 0.9 + 0.06 * i),
               tex="rough_stone", ry=a)  # fmt: skip
    if sentinels:
        for side in (-1, 1):
            with r.at(-0.62, 0, side * SENTINEL_OUT, s=1.15):
                _gate_sentinel(r, side, stone, dark)


def _gate_sentinel(r, side, stone, dark):
    """A hooded stone warden on a stepped plinth beside the cemetery's gate, facing +X: a tall robed
    figure, its face lost in its hood, both hands folded on the pommel of a sword grounded before it.
    `side` is which side of the gate it stands, the steps climbing away from the doorway."""
    r.part("cube", 0, 0.4, 0, 0.62, 0.8, 0.62, dark, tex="rough_stone")  # the plinth
    r.part("cube", 0, 0.84, 0, 0.7, 0.08, 0.7, stone, tex="rough_stone")  # its moulding
    r.part("cube", -0.05, 0.45, side * 0.48, 0.5, 0.9, 0.36, _dim(dark, 0.9), tex="rough_stone")  # steps
    r.part("cube", -0.12, 1.15, side * 0.5, 0.36, 0.5, 0.3, _dim(dark, 0.8), tex="rough_stone")
    with r.at(0, 0.88, 0):
        r.part("cone", 0, 0.9, 0, 0.58, 1.8, 0.56, stone, tex="rough_stone")  # the robe
        r.part("cube", 0, 0.07, 0, 0.58, 0.14, 0.58, dark, tex="rough_stone")  # its hem
        r.part("cube", -0.04, 1.5, 0, 0.34, 0.38, 0.56, stone, tex="rough_stone")  # the shoulders
        with r.at(0.03, 1.86, 0, rz=-0.2):  # the hood, its head a little bowed
            r.part("sphere", 0, 0, 0, 0.26, 0.32, 0.26, stone, tex="rough_stone")
            r.part("cone", -0.04, 0.2, 0, 0.2, 0.2, 0.2, stone, tex="rough_stone", rz=0.35)  # its peak
            r.part("cube", 0.11, -0.03, 0, 0.06, 0.22, 0.16, PIT)  # nothing inside it
        for s in (-1, 1):  # the sleeves, bent forward to the pommel
            r.part("cube", 0.1, 1.28, s * 0.17, 0.32, 0.14, 0.14, stone, tex="rough_stone", rz=-0.6)
        r.part("cube", 0.27, 1.12, 0, 0.14, 0.16, 0.26, _dim(stone, 1.05))  # the hands, folded
        r.part("sphere", 0.28, 1.24, 0, 0.08, 0.08, 0.08, dark)  # the pommel
        r.part("cube", 0.28, 1.0, 0, 0.05, 0.24, 0.05, dark)  # the grip
        r.part("cube", 0.28, 0.86, 0, 0.06, 0.06, 0.4, dark)  # the crossguard
        r.part("blade", 0.28, 0.38, 0, 0.03, 0.9, 0.12, _dim(stone, 0.95), rz=math.pi)  # the blade, grounded
        r.part("cube", 0.24, 0.6, side * 0.2, 0.02, 0.5, 0.03, _dim(stone, 0.6))  # a streak of weathering


GRILLE_HALF = 0.76  # half the width of a grille door's opening, jamb to jamb
GRILLE_TOP = 2.6  # its lintel's underside
GRILLE_SWING = 1.62  # how far its leaf swings open (radians), back against the passage's wall
GRILLE_BAR_LIFT = 0.3  # the part of `open_t` spent lifting the drop-bar before the leaf moves
GRILLE_WORN = (80, 61, 52)  # wrought iron gone half to rust


def grille_door(r, open_t, frame, bar=0, capped=False):
    """The cemetery's plain door (`door model=grille`): one wrought-iron leaf of spiked uprights
    between rails, a band of scrollwork and a ring, hung on pintles in a frame of grave-stone (piers on
    plinths, a lintel and its masonry filling up to `frame`, coped when `capped`, out under the sky).
    It blocks movement along X. A one-way door (`bar` +1 or -1: the side, along X, its bar is on) has a
    heavy drop-bar there across the doorway in two brackets; opening, the bar first swings up on its pin
    and then the leaf swings away from that side on its hinges, back against the wall."""
    stone, dark = _dim(HEADSTONE, 1.3), _dim(HEADSTONE, 0.95)
    half, top = GRILLE_HALF, GRILLE_TOP
    frame = max(frame, top + 0.5)
    for z in (-1, 1):  # the piers, their plinths and the imposts under the lintel
        r.part("cube", 0, frame / 2, z * (half + 0.13), 0.56, frame, 0.26, stone, tex="rough_stone")
        r.part("cube", 0, 0.24, z * (half + 0.15), 0.64, 0.48, 0.32, dark, tex="rough_stone")
        r.part("cube", 0, top - 0.06, z * (half + 0.15), 0.62, 0.12, 0.32, dark, tex="rough_stone")
    r.part("cube", 0, top + 0.17, 0, 0.6, 0.34, 2 * half + 0.1, dark, tex="rough_stone")  # the lintel
    r.part("cube", 0, top + 0.2, 0, 0.64, 0.42, 0.34, stone, tex="rough_stone")  # its keystone
    if frame > top + 0.34:
        r.part("cube", 0, (top + 0.34 + frame) / 2, 0, 0.5, frame - top - 0.34, 2 * half, stone,
               tex="rough_stone")  # fmt: skip
    if capped:  # the coping over it all
        r.part("cube", 0, frame + 0.06, 0, 0.66, 0.12, 2 * half + 0.62, dark, tex="rough_stone")
    r.part("cube", 0, 0.02, 0, 0.62, 0.04, 2 * half, dark, tex="rough_stone")  # the worn sill
    k = min(max(open_t, 0.0), 1.0)
    lift = min(k / GRILLE_BAR_LIFT, 1.0)
    swing = _ease(max(k - GRILLE_BAR_LIFT, 0.0) / (1 - GRILLE_BAR_LIFT))
    away = -1 if bar > 0 else 1  # the leaf swings away from the bar, into the far side's passage
    for y in (0.5, 2.1):  # the pintles it hangs on
        r.part("cube", 0, y, -half + 0.02, 0.1, 0.08, 0.08, RUST)
    with r.at(0, 0, -half + 0.04, ry=away * swing * GRILLE_SWING):
        _grille_leaf(r, 2 * half - 0.08, top - 0.08, open_t <= 0.0)
    if bar:  # the drop-bar, pinned to the hinge-side bracket, swinging up off the latch-side one
        x = bar * 0.16
        for z in (-1, 1):
            r.part("cube", x, 1.18, z * (half - 0.02), 0.14, 0.2, 0.1, _dim(GRAVE_IRON, 0.8))  # a bracket
        with r.at(x + bar * 0.02, 1.24, -half + 0.06, rx=-lift * 1.35):
            r.part("cube", 0, 0, half - 0.04, 0.08, 0.12, 2 * half - 0.04, _dim(RUST, 0.8), tex="wood_plank")
            for dz in (0.3, 2 * half - 0.4):  # its iron straps
                r.part("cube", 0, 0, dz, 0.09, 0.13, 0.06, GRAVE_IRON)


def _grille_leaf(r, width, height, shut):
    """A grille door's wrought-iron leaf, hung at z = 0 and reaching out to +Z by `width`: a frame of
    stiles and rails, spiked uprights running up through it, a band of rings between the top rails,
    dog bars low down and the ring it is pulled by, its latch on the far stile (`shut` locks it)."""
    iron, worn = GRAVE_IRON, GRILLE_WORN
    for z in (0.02, width - 0.02):  # the stiles
        r.part("cube", 0, height / 2, z, 0.06, height, 0.06, iron)
    for y, h in ((0.12, 0.08), (1.18, 0.06), (height - 0.5, 0.06), (height - 0.18, 0.07)):  # the rails
        r.part("cube", 0, y, width / 2, 0.05, h, width, iron if y > 1 else worn)
    n = 7
    for i in range(n):  # the uprights, each spiked over the top rail
        z = (i + 1) * width / (n + 1)
        r.part("cube", 0, height / 2 - 0.02, z, 0.03, height - 0.08, 0.03, worn if i % 3 == 1 else iron)
        r.part("cone", 0, height - 0.06, z, 0.06, 0.13, 0.06, iron)
        if i < n - 1:  # a ring between each pair, under the spikes
            r.part("cyl", 0, height - 0.34, z + width / (n + 1) / 2, 0.15, 0.02, 0.15, iron, rz=math.pi / 2)
    for i in range(2 * n + 1):  # the dog bars, closer set, low down
        r.part("cube", 0, 0.42, (i + 0.5) * width / (2 * n + 1), 0.02, 0.52, 0.02, worn)
    r.part("cube", 0, 1.7, width / 2, 0.03, 0.5, 0.5, iron, rx=math.pi / 4)  # a diamond of scrollwork
    r.part("cube", 0, 1.7, width / 2, 0.035, 0.26, 0.26, _dim(iron, 1.4), rx=math.pi / 4)
    for side in (-1, 1):  # the ring, a face each side, and the latch plate
        r.part("cyl", side * 0.05, 1.08, width - 0.2, 0.16, 0.025, 0.16, RUST, rz=math.pi / 2)
    r.part("cube", 0, 1.18, width - 0.12, 0.08, 0.2, 0.14, _dim(iron, 0.8))
    if shut:  # the latch, dropped into its keeper
        r.part("cube", 0, 1.18, width + 0.04, 0.04, 0.05, 0.12, iron)


def ash_hands(r, glow, rise, t):
    """The Sexton's grasping ash, where it will burst (`hazards.Eruption` style "hands"): first the
    ground stirs, a ring of grey ash heaving and cracking (`glow` 0..1), then three long ash arms claw
    up out of it (`rise` 0..1) and sink again."""
    if glow > 0:
        r.part("cyl", 0, 0.015, 0, 1.5 * glow, 0.02, 1.5 * glow, (40, 36, 34))  # the ground opening
        for i in range(6):
            a = i * math.pi / 3 + t * 0.3
            heave = 0.06 + 0.08 * glow * (0.5 + 0.5 * math.sin(t * 9 + i))
            r.part(
                "cube", math.cos(a) * 0.75, heave / 2, math.sin(a) * 0.75, 0.36, heave, 0.2, ASH_BODY, ry=-a
            )
    if rise <= 0:
        return
    for i in range(3):
        a = i * 2.1 + 0.5
        x, z = math.cos(a) * 0.35, math.sin(a) * 0.35
        length = (0.9 + 0.25 * i) * rise
        with r.at(x, 0, z, rx=math.sin(a) * 0.35, rz=-math.cos(a) * 0.35):
            r.part("cube", 0, length / 2, 0, 0.13, length, 0.13, ASH_BODY, tex="ash_skin")
            r.part("cube", 0, 0.08, 0, 0.2, 0.16, 0.2, ASH_DARK)  # ash heaped round the wrist
            with r.at(0, length, 0, rz=math.pi):
                hand(r, ASH_BODY, 0.2, bony=True, curl=1.2 - 0.8 * rise + 0.15 * math.sin(t * 12 + i))


def dust_puff(r, size, heat, t, seed=0.0):
    """One roiling ball of the Sexton's breath of grave dust (a `Gout` of style "ash"): dark and dense
    where it leaves its hood (`heat` 1), paler and thinning at the front, a few motes tumbling in it."""
    if size <= 0.02:
        return
    roil = 1 + 0.15 * math.sin(t * 17 + seed * 3)
    grey = _mix_rgb((110, 106, 102), (176, 170, 162), 1 - heat)
    s = size * roil * 0.55
    for i in range(4):  # a cluster of smaller billows, not one ball
        a = seed * 2.3 + i * math.tau / 4 + t * 1.5
        k = 0.55 + 0.15 * (i % 2)
        x, y, z = math.cos(a) * s * 0.35, (i - 1.5) * s * 0.12, math.sin(a) * s * 0.35
        r.part("sphere", x, y, z, s * k, s * k * 0.8, s * k, _dim(grey, 0.9 + 0.08 * i))
    for i in range(2):
        a = t * 6 + seed + i * 3.1
        r.part(
            "cube",
            math.cos(a) * s * 0.6,
            math.sin(a * 1.3) * s * 0.4,
            math.sin(a) * s * 0.6,
            0.05,
            0.05,
            0.05,
            ASH_DARK,
            rx=a,
            ry=a,
        )


def ash_billow(r, k, radius, t):
    """The ash of an urn the Sexton dashes down (a `Shockwave` of style "ash"), `k` 0..1 through its
    life: a ring of grey clouds rolls out to `radius`, swelling and rising, then thins and settles,
    shards of the urn skittering out before it."""
    out = radius * min(k / 0.45, 1.0)
    fade = 1.0 - max(0.0, (k - 0.55) / 0.45)
    for i in range(12):
        a = i * math.tau / 12 + 0.3 * math.sin(i * 1.7)
        size = (0.5 + 0.7 * min(k / 0.45, 1.0)) * fade * (0.85 + 0.15 * math.sin(i * 2.3))
        if size <= 0.03:
            continue
        rise = 0.35 + 0.6 * k
        grey = (184, 178, 170) if i % 2 else (150, 144, 138)
        r.part("sphere", math.cos(a) * out, rise, math.sin(a) * out, size, size * 0.7, size, grey)
        if i % 3 == 0:  # a shard of the urn, ahead of the cloud
            d = min(radius * 1.05, out + 0.4)
            r.part("cube", math.cos(a) * d, 0.04, math.sin(a) * d, 0.12, 0.05, 0.09, CLAY, ry=a + t)
    if k < 0.5:  # where the urn broke, a heap of ash still smoking
        r.part("sphere", 0, 0.1, 0, 0.7 * (1 - k), 0.25, 0.7 * (1 - k), ASH_DARK)


def dust_devil(r, strength, t):
    """A whirlwind of grave ash (`hazards.DustDevil`): a funnel of grey bands spinning, narrow at its
    foot and wide at its crown, ash and grit flung round it; `strength` 0..1 as it rises and dies."""
    if strength <= 0.02:
        return
    h = 2.4 * strength
    for i in range(6):
        k = i / 5
        y = h * (0.08 + 0.85 * k)
        w = (0.25 + 0.75 * k) * strength
        spin = t * (7 - 2 * k) + i * 0.9
        grey = (184, 178, 170) if i % 2 else (148, 142, 136)
        for j in range(3):
            a = spin + j * math.tau / 3
            r.part("cube", math.cos(a) * w * 0.5, y, math.sin(a) * w * 0.5, w * 0.9, 0.2, 0.16, grey, ry=-a)
    r.part(
        "cyl", 0, h * 0.45, 0, 0.35 * strength, h * 0.9, 0.35 * strength, (120, 116, 110)
    )  # its dense core
    for i in range(4):  # grit flung round it, and embers still alight in it
        a = t * 9 + i * 1.6
        y = h * ((t * 0.7 + i * 0.25) % 1)
        ember = i % 2 == 0
        r.part(
            "cube",
            math.cos(a) * 0.8 * strength,
            y,
            math.sin(a) * 0.8 * strength,
            0.06,
            0.06,
            0.06,
            EMBER if ember else ASH_DARK,
            rx=a,
            ry=a,
            glow=ember,
        )
    r.part("cyl", 0, 0.02, 0, 1.3 * strength, 0.03, 1.3 * strength, (62, 58, 56))  # the ash it scours up


def _mix_rgb(a, b, k):
    return tuple(rround(x + (y - x) * k) for x, y in zip(a, b, strict=True))


def ash_clod(r, t):
    """A clod of grave ash from the Sexton's spadeful, shedding dust as it flies."""
    clod = _dim(ASH_BODY, 0.75)
    r.part("sphere", 0, 0, 0, 0.18, 0.15, 0.17, clod)
    r.part("sphere", 0.06, 0.04, 0.03, 0.11, 0.1, 0.11, ASH_BODY)
    r.part("sphere", -0.04, -0.03, -0.05, 0.1, 0.08, 0.1, ASH_DARK)
    for i in range(3):
        a = t * 5 + i * 2.1
        r.part("cube", -0.2 - 0.06 * i, math.sin(a) * 0.08, math.cos(a) * 0.08, 0.05, 0.05, 0.05, ASH_DARK)


ROBE = (44, 48, 60)  # the mourner's robes, a dark slate blue
ROBE_DARK = (30, 32, 42)
BONE_PALE = (196, 190, 176)
HOLLOW = (10, 9, 12)
KNIFE = (120, 118, 112)


def _mourner_arm(e, lurking):
    """(shoulder, elbow, knife direction) for the mourner's knife arm: folded down before it while it
    lurks, drawn back low on the windup, thrust straight out on the attack."""
    if lurking:
        return 0.55, 0.9, -1.2
    if e.attack_kind == "fireball" and e.state in ("windup", "attack", "recover"):
        return 0.3, 0.6, -0.6  # the free hand throws; the knife waits
    if e.state == "windup":
        k = _ease(min(e.state_t / max(e.type.windup, 1e-3), 1))
        return _mix(0.3, -0.5, k), _mix(0.6, 1.3, k), _mix(-0.6, 0.0, k)
    if e.state == "attack":
        d = _ease(min(e.state_t / 0.12, 1))
        return _mix(-0.5, 1.45, d), _mix(1.3, 0.05, d), 0.0
    if e.state == "recover":
        k = _ease(min(e.state_t / max(e.type.recover, 1e-3), 1))
        return _mix(1.45, 0.3, k), _mix(0.05, 0.6, k), _mix(0.0, -0.6, k)
    return 0.3, 0.6, -0.6


def _mourner_cast(e):
    """((shoulder, elbow), fire) for the mourner's free arm while it throws a fireball: the arm draws
    back as the fire swells (fire 0..1), then flings forward and lets it go. (None, 0) otherwise."""
    if e.attack_kind != "fireball" or e.state not in ("windup", "attack"):
        return None, 0.0
    if e.state == "windup":
        k = _ease(min(e.state_t / max(e.windup_time, 1e-3), 1))
        return (_mix(0.2, -0.7, k), _mix(0.4, 1.6, k)), 0.3 + 0.7 * k
    d = _ease(min(e.state_t / 0.12, 1))
    return (_mix(-0.7, 1.5, d), _mix(1.6, 0.1, d)), 0.0


def mourner(r, e, t):
    """The Shrouded Mourner, found only in the cemetery: a tall, narrow figure in long robes of dark
    slate, a hood drawn into a peak over a hollow where a face should be (one pale gap in it, as of
    bone), a cowl spilling over its shoulders, and a robe whose hem hangs in uneven strips over bare,
    bony feet. Lurking, it stands bowed over a grave, hands folded; awake, it glides, hem swaying, and
    stabs with a crooked knife, or draws back its free hand as grave-fire swells in the palm and
    throws it. Slain, it folds forward and its robes settle in a heap."""
    fall = death_fall(e, 0.8)
    lurking = e.state == "idle"
    cloth = hit_tint((236, 232, 226)) if e.flashing else ROBE
    dark = hit_tint((210, 206, 200)) if e.flashing else ROBE_DARK
    bone = hit_tint((250, 248, 244)) if e.flashing else BONE_PALE
    bob = math.sin(t * 2.6) * 0.03 if e.state == "chase" else 0.0
    bow = 0.45 if lurking else 0.15
    sway = math.sin(t * 3.2) * (0.12 if e.state == "chase" else 0.04)
    with r.at(0, bob + 0.45 * fall, 0, rz=-1.4 * fall):
        for side in (-0.11, 0.11):  # bare, bony feet under the hem
            r.part("cube", 0.12, 0.03, side, 0.24, 0.05, 0.08, bone)
            r.part("cube", 0.25, 0.025, side, 0.05, 0.035, 0.09, _dim(bone, 0.85))  # the toes
        r.part("cone", 0, 0.78, 0, 0.62, 1.4, 0.62, cloth)  # the robe, falling wide from the chest
        for i in range(8):  # its hem, torn into strips of uneven length
            a = i * math.pi / 4 + 0.2
            drop = 0.22 + 0.1 * ((i * 5) % 3)
            turn = sway * (1 + 0.2 * i) * (i % 2 * 2 - 1)
            with r.at(math.cos(a) * 0.3, 0.06 + drop, math.sin(a) * 0.3, ry=-a, rz=turn):
                r.part("cube", 0, -drop / 2, 0, 0.03, drop, 0.16, dark if i % 2 else cloth)
        with r.at(0, 0.95, 0, rz=-bow):  # bowed at the waist over its grave
            r.part("cube", 0, 0.32, 0, 0.32, 0.5, 0.42, dark)  # the chest
            r.part("sphere", 0, 0.58, 0, 0.42, 0.24, 0.56, cloth)  # the shoulders
            for i, z in enumerate((-0.24, -0.08, 0.08, 0.24)):  # the cowl, spilling down its back
                drop = 0.5 + 0.12 * (i % 2)
                with r.at(-0.14, 0.62, z, rz=-0.15 - sway * 0.5):
                    r.part("cube", 0, -drop / 2, 0, 0.04, drop, 0.17, dark if i % 2 else cloth)
            with r.at(0.06, 0.74, 0, rz=-0.25 if lurking else -0.05):  # the hood, its peak bent back
                r.part("sphere", 0, 0.16, 0, 0.36, 0.5, 0.34, cloth)
                r.part("cone", -0.07, 0.48, 0, 0.18, 0.3, 0.18, cloth, rz=0.45)
                r.part("cube", 0.15, 0.12, 0, 0.05, 0.3, 0.2, HOLLOW)  # the hollow
                r.part(
                    "cube", 0.175, 0.13, 0.02, 0.01, 0.11, 0.045, _dim(bone, 0.8)
                )  # a pale gap, as of bone
                for z in (-0.12, 0.12):
                    r.part("cube", 0.15, 0.12, z, 0.07, 0.36, 0.05, dark)  # the hood's rim
            hit, elbow, point = _mourner_arm(e, lurking)
            # The free arm: folded across the body (lurking), held out a little (awake), or drawn
            # back while grave-fire swells in its palm, then flung forward (its fireball).
            cast, fire = _mourner_cast(e)
            shoulder, bend = (0.6, 1.0) if lurking else cast or (0.2 + sway, 0.4)
            with r.at(0.02, 0.5, -0.24, rz=shoulder):
                r.part("cube", 0, -0.16, 0, 0.14, 0.32, 0.14, cloth)  # the sleeve
                with r.at(0, -0.32, 0, rz=bend):
                    r.part("cube", 0, -0.06, 0, 0.18, 0.14, 0.18, dark)  # its wide cuff
                    r.part("cube", 0, -0.18, 0, 0.05, 0.24, 0.05, bone)  # the forearm, all bone
                    with r.at(0, -0.3, 0):
                        hand(r, bone, 0.11, bony=True, curl=0.25 if fire else 0.5)
                        if fire:  # the fire it kindles, cupped in its palm
                            size = 0.05 + 0.1 * fire
                            r.part(
                                "sphere",
                                0.02,
                                -0.14,
                                0,
                                size * 1.6,
                                size * 1.6,
                                size * 1.6,
                                (255, 150, 60),
                                glow=True,
                            )
                            r.part(
                                "sphere",
                                0.02,
                                -0.14,
                                0,
                                size * 0.8,
                                size * 0.8,
                                size * 0.8,
                                (255, 236, 180),
                                glow=True,
                            )
                            _flame(r, 0.02, -0.06, 0, size * 0.9, t)
            # The knife arm.
            with r.at(0.02, 0.5, 0.24, rz=hit):
                r.part("cube", 0, -0.16, 0, 0.14, 0.32, 0.14, cloth)
                with r.at(0, -0.32, 0, rz=elbow):
                    r.part("cube", 0, -0.06, 0, 0.18, 0.14, 0.18, dark)
                    r.part("cube", 0, -0.18, 0, 0.05, 0.24, 0.05, bone)
                    wrist = aim_wrist(point, hit + elbow)
                    with r.at(0, -0.32, 0), held(r, wrist, bone, size=0.08, splay=0.2):
                        r.part("cube", -0.02, 0, 0, 0.14, 0.04, 0.04, (54, 40, 30))  # the grip
                        r.part("cube", 0.07, 0, 0, 0.02, 0.1, 0.05, (70, 66, 60))  # a crossbar
                        r.part("cube", 0.2, 0.01, 0, 0.24, 0.05, 0.015, KNIFE)  # the blade
                        r.part("cube", 0.36, 0.04, 0, 0.12, 0.04, 0.015, KNIFE, rz=0.5)  # its crooked tip


GRAVE_BONE = (190, 182, 162)  # bone grimed grey with grave ash
WINDING = (112, 98, 78)  # a burial winding sheet, gone brown with the grave
HEADSTONE_SHARD = (112, 110, 104)


def grave_walker(r, e, t):
    """The cemetery's own Bone Walkers (`bone_walker model=grave`): the long-buried dead, risen in what
    they were buried in. Bones grimed grey with grave ash; the strip of winding sheet that bound the
    jaw shut still knotted over the crown; the rest of the sheet hanging off the shoulders in shreds
    and wound round the hips; a shard of its own headstone lashed to the free forearm as a
    shield; and for a weapon a length of the cemetery's iron railing, pulled up spike and all. Embers
    smoulder in the sockets. Slain, its knees give and it topples onto its back, and the embers go out."""
    swing = walk_cycle(e, t)
    fall = death_fall(e, 0.7)
    lean = (-0.3 if e.state == "hurt" else 0) + 1.35 * fall
    alive = fall < 0.5
    bone = hit_tint((255, 240, 220)) if e.flashing else GRAVE_BONE
    shade = _dim(bone, 0.72)
    sheet = hit_tint((240, 236, 228)) if e.flashing else WINDING
    flap = math.sin(t * 2.7) * 0.1 + swing * 0.15
    with r.at(-0.2 * fall, 0.12 * fall, 0, rz=lean):
        for side, a in ((-0.13, swing), (0.13, -swing)):
            knee = 0.1 + 0.45 * max(0.0, a) + 0.4 * fall
            with r.at(0, 0.9, side, rz=a + 0.35 * fall):
                r.part("cube", 0, -0.22, 0, 0.065, 0.42, 0.065, bone)  # thigh bone
                r.part("sphere", 0.01, -0.44, 0, 0.09, 0.08, 0.09, shade)  # knee
                with r.at(0, -0.44, 0, rz=-knee):
                    r.part("cube", 0, -0.21, 0.015, 0.05, 0.42, 0.04, bone)  # shin and calf bone
                    r.part("cube", 0, -0.21, -0.02, 0.032, 0.4, 0.03, shade)
                    r.part("cube", 0, -0.08, 0, 0.08, 0.06, 0.08, _dim(sheet, 0.8))  # a rag bound round it
                    with r.at(0, -0.44, 0, rz=knee * 0.8):
                        r.part("cube", 0.06, -0.01, 0, 0.18, 0.04, 0.09, bone)  # foot
                        r.part("cube", 0.15, -0.01, 0, 0.04, 0.03, 0.1, shade)  # toes
        # Pelvis, wound round with the winding sheet, its ends hanging.
        r.part("cube", 0, 0.94, 0, 0.14, 0.1, 0.24, bone)
        r.part("cube", 0, 0.97, 0, 0.17, 0.07, 0.29, sheet, rx=0.15)
        for x, z, k in ((0.1, 0.06, 1), (-0.1, -0.08, -1), (0.1, -0.1, -1)):
            with r.at(x, 0.92, z, rz=flap * k):
                r.part("cube", 0, -0.17, 0, 0.02, 0.34, 0.08, _dim(sheet, 0.85))
        for i in range(5):  # the spine
            r.part("cube", -0.05, 1.03 + i * 0.075, 0, 0.06, 0.05, 0.06, shade if i % 2 else bone)
        ribcage(r, bone, ribs=4, width=0.36, top=1.35, depth=0.18)
        r.part("cube", 0.02, 1.2, 0, 0.16, 0.05, 0.38, _dim(sheet, 0.9), rx=-0.45)  # a band across the ribs
        _bar(r, (0.03, 1.42, -0.27), (0.03, 1.42, 0.27), 0.05, bone)  # collarbones
        # The rest of the sheet, hanging in shreds off its shoulders down its back.
        r.part("cube", -0.12, 1.44, 0, 0.14, 0.06, 0.46, _dim(sheet, 0.8))
        for i, z in enumerate((-0.2, -0.07, 0.07, 0.2)):
            drop = 0.42 + 0.12 * ((i * 2) % 3)
            with r.at(-0.17, 1.45, z, rz=-0.12 - flap * 0.6):
                r.part("cube", 0, -drop / 2, 0, 0.025, drop, 0.07, _dim(sheet, 0.75 if i % 2 else 0.6))
        with r.at(0.02, 1.62, 0, rz=math.sin(t * 2) * 0.1 * (1 - fall) - 0.5 * fall):
            r.part("cube", -0.03, -0.08, 0, 0.05, 0.08, 0.05, shade)  # neck
            skull(r, bone, EMBER if alive else COLD, glow=alive, jaw=0.04 + 0.08 * (e.state == "windup"))
            # The strip that bound its jaw, knotted on the crown, and the hood fallen back behind it.
            for z in (-0.118, 0.118):  # up the cheeks
                r.part("cube", 0.05, -0.03, z, 0.05, 0.24, 0.02, sheet, rz=0.3)
            r.part("cube", 0.09, -0.15, 0, 0.06, 0.03, 0.24, sheet)  # under the chin
            r.part("cube", -0.01, 0.15, 0.0, 0.07, 0.05, 0.07, _dim(sheet, 0.85))  # the knot
            r.part("cube", -0.05, 0.17, 0.02, 0.03, 0.1, 0.03, _dim(sheet, 0.85), rz=-0.7)  # its loose end
        # The free arm, a shard of its own headstone lashed to the forearm, carved face out.
        with r.at(0, 1.4, -0.27, rz=swing * 0.5 - 0.3 * fall + 0.4 * (e.state == "windup")):
            r.part("cube", 0, -0.15, 0, 0.05, 0.3, 0.05, bone)
            with r.at(0, -0.3, 0, rz=0.9 + 0.2 * swing):
                r.part("cube", 0, -0.14, 0, 0.042, 0.28, 0.042, bone)
                with r.at(0.02, -0.15, -0.07):
                    r.part("cube", 0, 0, 0, 0.36, 0.42, 0.06, HEADSTONE_SHARD)
                    r.part("wedge", 0.03, 0.25, 0, 0.3, 0.08, 0.06, HEADSTONE_SHARD)  # its broken top
                    r.part(
                        "cube", 0.0, 0.05, -0.035, 0.03, 0.22, 0.01, _dim(HEADSTONE_SHARD, 0.6)
                    )  # the carved cross
                    r.part("cube", 0.0, 0.1, -0.035, 0.14, 0.03, 0.01, _dim(HEADSTONE_SHARD, 0.6))
                    for y in (-0.1, 0.1):
                        r.part("cube", 0, y, 0.03, 0.38, 0.04, 0.03, _dim(sheet, 0.75))  # its lashings
                with r.at(0, -0.29, 0):
                    hand(r, bone, 0.09, bony=True, curl=0.6)
        # The weapon arm swings a length of iron railing, its spike leading.
        shoulder, elbow = chop_angle(e) - 0.5 * fall, elbow_bend(e) * (1 - fall)
        wrist = aim_wrist(_mix(blade_angle(e), -lean, fall), shoulder + elbow)
        with r.at(0, 1.4, 0.27, rz=shoulder):
            r.part("cube", 0, -0.15, 0, 0.05, 0.3, 0.05, bone)
            with r.at(0, -0.3, 0, rz=elbow):
                r.part("cube", 0, -0.15, 0, 0.042, 0.3, 0.042, bone)
                with r.at(0, -0.32, 0), held(r, wrist, bone, size=0.08, splay=0.45):
                    railing(r)


def railing(r):
    """A length of the cemetery's wrought-iron railing, torn up and swung like a mace, in a `held`
    frame: the bar along +X, a spear-head finial at its end, a collar and a stub of the cross-rail."""
    r.part("cube", 0.32, 0, 0, 0.95, 0.045, 0.045, GRAVE_IRON)  # the bar
    r.part("cube", -0.15, 0, 0, 0.06, 0.07, 0.07, RUST)  # its broken foot
    r.part("cube", 0.55, 0, 0, 0.06, 0.08, 0.08, RUST)  # a collar
    r.part("cube", 0.55, 0.0, 0, 0.04, 0.04, 0.22, GRAVE_IRON)  # the cross-rail's stub
    r.part("cube", 0.8, 0, 0, 0.08, 0.09, 0.09, GRAVE_IRON)  # the finial's knob
    r.part("wedge", 0.97, 0, 0, 0.13, 0.26, 0.03, GRAVE_IRON, rz=-math.pi / 2)  # its spear head


# --- The crenellated tops of the cemetery's walls (`world/crenels.py`). Each run sits on its wall's top
# (y=0) along the face (the plane x=0, facing +X), the wall's body behind it at -X; it reaches back
# `crenels.DEPTH` over the top and stands out `crenels.OVERHANG` past the face on a corbel table.

CRENEL_DEPTH = 0.4  # as `crenels.DEPTH`: kept here so the model needs nothing from the world
CRENEL_OVERHANG = 0.18
CRENEL_BRICK = (214, 208, 204)  # the parapet, in the wall's own ash brick
CRENEL_STONE = (150, 146, 140)  # its coping and corbels, in paler dressed stone
CRENEL_SLIT = (16, 14, 14)  # an arrow slit's dark
CRENEL_STAIN = (92, 88, 86)  # rain-streaks run down from the corbels, a shade under the brick
CRENEL_TOP = 0.5  # the parapet's top, where its coping lies
MERLON_HIGH = 0.56
MERLON_WIDE = 0.56


def crenels(r, seed, lo=1.0, hi=1.0, wall_tex="ash_brick"):
    """One tile's run of crenellated parapet on the wall's top, from `-lo` to `hi` along local Z (1.0
    is the tile's edge; more runs out over an outer corner, less stops short of the run crossing it):
    a corbel table under an overhanging parapet, a coping of pale stone, and two merlons, some pierced
    by an arrow slit and a few broken down by the years. An end past the tile's edge carries a square
    corner merlon instead of its own; an end stopped short leaves its merlon to the crossing run."""
    back, out = -CRENEL_DEPTH, CRENEL_OVERHANG
    mid_x, deep = (back + out) / 2, out - back
    mid_z, length = (hi - lo) / 2, lo + hi
    stone = _dim(CRENEL_STONE, 0.94 + 0.03 * (seed % 3))
    for z in (-0.66, 0.0, 0.66):  # the corbel table
        if -lo + 0.15 < z < hi - 0.15:
            r.part("cube", out / 2, -0.4, z, out, 0.2, 0.2, stone, tex="ash_stone")
            r.part("cube", out / 4, -0.58, z, out / 2, 0.16, 0.14, _dim(stone, 0.8), tex="ash_stone")
            if (seed + int(z * 3)) % 4 == 0:  # a streak of soot washed down the wall below it
                r.part("cube", 0.006, -0.95, z + 0.04, 0.01, 0.6, 0.12, CRENEL_STAIN)
    r.part("cube", mid_x, 0.1, mid_z, deep, 0.8, length, CRENEL_BRICK, tex=wall_tex)  # the parapet
    r.part("cube", out - 0.005, -0.27, mid_z, 0.02, 0.06, length, _dim(stone, 0.7))  # its drip line
    r.part(
        "cube", mid_x + 0.01, CRENEL_TOP + 0.04, mid_z, deep + 0.06, 0.08, length, stone, tex="ash_stone"
    )  # the coping
    for i, s in enumerate((-1, 1)):
        reach = lo if s < 0 else hi
        if reach > 1.0:  # out over an outer corner: a square merlon caps it
            _merlon(r, mid_x, s * (reach - deep / 2), deep, deep, seed + i, slit=False)
        elif reach >= 1.0:
            _merlon(r, mid_x, s * 0.5, deep - 0.04, MERLON_WIDE, seed + i, slit=(seed + i) % 3 == 0)


def crenel_corner(r, seed, wall_tex="ash_brick"):
    """The square merlon filling an inner corner between two runs of `crenels`, centred on its square
    of wall top (`crenels.DEPTH` across)."""
    d = CRENEL_DEPTH
    r.part("cube", 0, 0.1, 0, d, 0.8, d, CRENEL_BRICK, tex=wall_tex)
    r.part("cube", 0, CRENEL_TOP + 0.04, 0, d + 0.04, 0.08, d + 0.04, CRENEL_STONE, tex="ash_stone")
    _merlon(r, 0, 0, d - 0.02, d - 0.02, seed * 2, slit=False)


def _merlon(r, x, z, deep, wide, seed, slit):
    """A merlon on the coping: brick under a thin stone cap, or one in seven broken to a stump."""
    base = CRENEL_TOP + 0.08
    if seed % 7 == 3:  # crumbled: a low stump, its rubble lying on the coping
        r.part("cube", x, base + 0.13, z, deep, 0.26, wide, CRENEL_BRICK, tex="ash_brick", rx=0.06)
        r.part("cube", x - 0.06, base + 0.05, z + wide * 0.35, 0.16, 0.1, 0.14, CRENEL_STONE, ry=0.5)
        return
    r.part("cube", x, base + MERLON_HIGH / 2, z, deep, MERLON_HIGH, wide, CRENEL_BRICK, tex="ash_brick")
    r.part(
        "cube", x, base + MERLON_HIGH + 0.03, z, deep + 0.04, 0.06, wide + 0.04, CRENEL_STONE, tex="ash_stone"
    )  # its cap
    if slit:
        r.part("cube", x + deep / 2 + 0.004, base + 0.3, z, 0.01, 0.3, 0.07, CRENEL_SLIT)


# --- The ash chapel's altar (`altar model=ash`), where the Flame Bolt's scroll is laid. It stands
# against the wall at local -X and faces +X into the chapel.

ALTAR_STONE = (150, 146, 140)
ALTAR_CLOTH = (74, 30, 28)  # an altar cloth gone the brown of old blood
ALTAR_WAX = (218, 206, 176)


def scroll_altar(r, taken, t, offering=None):
    """A stepped stone altar before a tall reredos carved with the ash flame, its ring smouldering
    while the scroll lies there and cold once it is lifted. A brown cloth runs over the altar and down
    its front, candles have melted into clusters at both ends, and the scroll rests in a stone cradle
    in the middle, drawn by `offering(r)` in a frame laid along Z, while a faint ember glow hangs
    over it."""
    stone, dark = ALTAR_STONE, _dim(ALTAR_STONE, 0.7)
    r.part("cube", 0.05, 0.07, 0, 1.85, 0.14, 1.95, dark, tex="ash_flagstone")  # the dais
    r.part("cube", -0.1, 0.2, 0, 1.45, 0.12, 1.7, stone, tex="ash_flagstone")  # its upper step
    # The reredos against the wall: a tall slab with a pointed head and the carved ring of the flame.
    r.part("cube", -0.86, 1.75, 0, 0.18, 3.1, 1.5, dark, tex="ash_stone")
    r.part("wedge", -0.86, 3.6, 0, 0.18, 0.6, 1.5, dark, tex="ash_stone", rx=math.pi / 2)
    for z in (-0.68, 0.68):  # pilasters either side
        r.part("cube", -0.76, 1.7, z, 0.12, 3.0, 0.16, stone, tex="ash_stone")
    ember = 0.75 + 0.25 * math.sin(t * 2.2)
    glow = COLD if taken else EMBER  # the flame's carving smoulders until the scroll is lifted
    ring = 0.42
    for i in range(12):  # the carved ring
        a = i * math.tau / 12
        r.part("cube", -0.76, 2.55 + math.sin(a) * ring, math.cos(a) * ring, 0.04, 0.1, 0.24, stone, rx=-a)
    r.part("cube", -0.765, 2.55, 0, 0.02, 0.84, 0.84, (24, 20, 18))  # the ring's shadowed field
    for k, (y, h, w) in enumerate(((2.4, 0.36, 0.26), (2.6, 0.3, 0.16), (2.76, 0.18, 0.08))):  # the flame
        lit = _dim(glow, ember - k * 0.08) if not taken else glow
        r.part("cube", -0.75, y, 0, 0.02, h, w, lit, glow=not taken)
    # The altar block: a recessed panel on its front, a slab on top, the cloth over it.
    r.part("cube", -0.15, 0.71, 0, 0.9, 0.9, 1.5, stone, tex="ash_stone")
    r.part("cube", 0.31, 0.7, 0, 0.02, 0.62, 1.2, dark)
    r.part("cube", -0.15, 1.2, 0, 1.02, 0.1, 1.64, _dim(stone, 1.08), tex="ash_stone")
    r.part("cube", -0.12, 1.26, 0, 0.96, 0.02, 0.5, ALTAR_CLOTH)
    r.part("cube", 0.37, 1.0, 0, 0.02, 0.5, 0.5, ALTAR_CLOTH)
    for z in (-0.18, 0.0, 0.18):  # its frayed hem
        r.part("cube", 0.375, 0.72, z, 0.02, 0.08, 0.1, _dim(ALTAR_CLOTH, 0.8))
    # Candles melted down at both ends, a few still burning.
    for side in (-1, 1):
        r.part("cyl", -0.2, 1.265, side * 0.62, 0.34, 0.03, 0.3, ALTAR_WAX)  # the wax pooled under them
        for j, (dx, dz, h) in enumerate(((0.0, 0.0, 0.26), (0.1, -0.08, 0.16), (-0.08, 0.09, 0.2))):
            x, z = -0.2 + dx, side * 0.62 + dz
            r.part("cyl", x, 1.28 + h / 2, z, 0.06, h, 0.06, ALTAR_WAX)
            if j != 1 or side > 0:
                _flame(r, x, 1.3 + h + 0.03, z, 0.035, t + side + j)
    # The stone cradle the scroll lies in, and the scroll itself.
    for z in (-0.2, 0.2):
        r.part("cube", -0.12, 1.31, z, 0.22, 0.1, 0.08, dark, tex="ash_stone")
    if not taken:
        if offering:
            with r.at(-0.12, 1.42, 0):
                offering(r)
        r.part("sphere", -0.12, 1.5, 0, 0.3, 0.2, 0.5, _dim(EMBER, 0.35 * ember), glow=True)


# --- The iron lanterns along the sunken lane (`grave_lantern`): a post of wrought iron on a stone foot,
# a crook at its head holding a small caged lantern out over local +X. The post and cage are baked;
# only the candle's flame in the cage is drawn each frame (`lantern_flame`).

LANTERN_OUT = 0.44  # how far out along +X the crook holds the lantern
LANTERN_HANG = 2.3  # the height of the middle of its cage
LANTERN_WAX = (206, 196, 168)


def grave_lantern(r, seed):
    """A square iron post on a stepped foot of ash stone, banded twice and topped by a finial, its
    crook reaching out on a scrolled brace to a lantern hung from a hook: an iron cage under a pointed
    cap, open between its corner rods, a stub of candle on its floor. Rust has bloomed on the iron."""
    stone = _dim(HEADSTONE, 0.9 + 0.04 * (seed % 3))
    iron = GRAVE_IRON
    r.part("cube", 0, 0.1, 0, 0.52, 0.2, 0.52, _dim(stone, 0.85), tex="ash_stone")  # the foot
    r.part("cube", 0, 0.28, 0, 0.36, 0.16, 0.36, stone, tex="ash_stone")
    r.part("cube", 0, 0.4, 0, 0.16, 0.08, 0.16, iron)  # the post's shoe
    r.part("cube", 0, 1.68, 0, 0.08, 2.56, 0.08, iron)  # the post
    for y in (1.05, 2.5):  # its bands
        r.part("cube", 0, y, 0, 0.12, 0.05, 0.12, _dim(iron, 1.15))
    r.part("cube", 0, 2.99, 0, 0.1, 0.06, 0.1, iron)
    r.part("pyramid", 0, 3.1, 0, 0.07, 0.16, 0.07, iron)  # the finial
    r.part("cube", 0.24, 2.86, 0, 0.5, 0.05, 0.05, iron)  # the crook's arm
    r.part("cube", 0.5, 2.8, 0, 0.05, 0.16, 0.05, iron)  # curling down at its end
    _bar(r, (0.03, 2.48, 0), (0.3, 2.84, 0), 0.035, iron)  # its brace
    r.part("cyl", 0.13, 2.7, 0, 0.12, 0.025, 0.12, iron, rx=math.pi / 2)  # a scroll in the brace
    if seed % 2 == 0:  # a bloom of rust down the post
        r.part("cube", 0.041, 1.4 + 0.1 * (seed % 5), 0, 0.005, 0.5, 0.06, RUST)
    with r.at(LANTERN_OUT, LANTERN_HANG, 0):
        r.part("cube", 0, 0.37, 0, 0.02, 0.14, 0.02, iron)  # the hook
        r.part("cube", 0, -0.19, 0, 0.24, 0.04, 0.24, iron)  # its floor
        r.part("cone", 0, -0.25, 0, 0.12, 0.1, 0.12, iron, rx=math.pi)  # the drip under it
        for dx in (-0.11, 0.11):  # the corner rods
            for dz in (-0.11, 0.11):
                r.part("cube", dx, 0, dz, 0.025, 0.38, 0.025, iron)
        for y in (-0.08, 0.15):  # bands round the cage
            for a in range(4):
                with r.at(0, 0, 0, ry=a * math.pi / 2):
                    r.part("cube", 0.11, y, 0, 0.015, 0.02, 0.22, iron)
        r.part("pyramid", 0, 0.27, 0, 0.32, 0.18, 0.32, iron)  # its pointed cap
        r.part("sphere", 0, 0.38, 0, 0.05, 0.05, 0.05, _dim(iron, 1.2))  # the ring it hangs by
        r.part("cyl", 0, -0.12, 0, 0.06, 0.1, 0.06, LANTERN_WAX)  # the candle, burnt low
        r.part("cyl", 0, -0.16, 0, 0.09, 0.03, 0.09, _dim(LANTERN_WAX, 0.85))  # its melted wax


def lantern_flame(r, t, seed):
    """The candle burning in a `grave_lantern`'s cage, flickering in the draught."""
    _flame(r, LANTERN_OUT, LANTERN_HANG - 0.02, 0, 0.065, t + seed * 1.7)


# --- The crows perched over the cemetery (`world/crows.py`): small and black, facing +X, their feet at
# the origin. Perched, each idles on its own clock (its seed): its head jerking round, now and then a
# hop to face a little aside, or a ruffle of its wings. Flown, it beats its wings, legs tucked.

CROW_BLACK = (50, 50, 60)
CROW_SHEEN = (84, 90, 122)  # the blue sheen on its wings
CROW_BEAK = (22, 22, 24)
CROW_EYE = (120, 116, 96)
CROW_HEAD_TURNS = (0.0, 0.7, -0.5, 1.1, 0.2, -0.9, 0.4, -0.2)
CROW_HOP = 0.35  # seconds a hop lasts
CROW_SIZE = 1.8  # a big carrion crow, so it still reads on a wall top at the screen's low resolution


def crow_idle(t, seed):
    """(head turn, hop lift, body turn, wing lift) of a perched crow at time `t`: its head snaps from
    one way to another every second or two, every few seconds it hops to face a little aside, and
    now and then it shakes out its wings."""
    phase = t + seed * 1.37
    beat = 0.9 + 0.35 * (seed % 3)
    k = int(phase // beat)
    turn = CROW_HEAD_TURNS[(k * 3 + seed) % len(CROW_HEAD_TURNS)]
    last = CROW_HEAD_TURNS[((k - 1) * 3 + seed) % len(CROW_HEAD_TURNS)]
    snap = min((phase - k * beat) / 0.08, 1.0)  # a quick jerk round, then still
    head = last + (turn - last) * snap
    every = 6.0 + seed % 5
    n = int(phase // every)
    u = phase - n * every
    lift = math.sin(u / CROW_HOP * math.pi) * 0.07 if u < CROW_HOP else 0.0
    side = 0.35 if n % 2 else -0.35  # each hop turns it to face the other way aside
    body = side if u >= CROW_HOP else -side + 2 * side * u / CROW_HOP
    every = 4.3 + (seed % 4) * 0.9
    u = (phase + 2.0) % every
    wings = math.sin(u / 0.5 * math.pi) * 0.6 if u < 0.5 else 0.0
    return head, lift, body, wings


def crow(r, t, seed, flown=-1.0, near=True):
    """A crow: a black body tipped up at the breast, a long wedge of tail, wings folded at its sides,
    a heavy beak and a pale glint of eye, a big carrion crow, `CROW_SIZE` times the parts below.
    `flown` >= 0: seconds since it took flight, wings beating."""
    with r.at(0, 0, 0, s=CROW_SIZE):
        _crow(r, t, seed, flown, near)


def _crow(r, t, seed, flown, near):
    if flown >= 0:
        flap = math.sin((t + seed) * 15.0) * 0.9
        with r.at(0, 0.12, 0, rz=0.15):
            r.part("sphere", 0, 0, 0, 0.27, 0.11, 0.12, CROW_BLACK)
            r.part("cube", -0.2, 0, 0, 0.16, 0.02, 0.1, CROW_BLACK)  # the tail, fanned
            r.part("sphere", 0.15, 0.03, 0, 0.09, 0.08, 0.08, CROW_BLACK)
            r.part("cone", 0.22, 0.03, 0, 0.03, 0.08, 0.03, CROW_BEAK, rz=-math.pi / 2)
            for side in (-1, 1):
                with r.at(0.0, 0.03, side * 0.05, rx=side * flap):
                    r.part("cube", 0, 0, side * 0.13, 0.13, 0.015, 0.26, CROW_SHEEN)
                    with r.at(0, 0, side * 0.26, rx=side * flap * 0.5):  # the hand of the wing, flexing
                        r.part("cube", -0.02, 0, side * 0.08, 0.1, 0.012, 0.16, CROW_BLACK)
        return
    head, lift, body, wings = crow_idle(t, seed)
    with r.at(0, lift, 0, ry=body):
        if near:
            for z in (-0.03, 0.03):  # its legs, gripping the stone
                r.part("cube", 0, 0.035, z, 0.015, 0.07, 0.015, CROW_BEAK)
                r.part("cube", 0.02, 0.005, z, 0.06, 0.01, 0.015, CROW_BEAK)
        with r.at(0, 0.13, 0, rz=0.4):  # the body, tipped up at the breast
            r.part("sphere", 0, 0, 0, 0.26, 0.13, 0.13, CROW_BLACK)
            r.part("cube", -0.2, -0.02, 0, 0.18, 0.02, 0.07, CROW_BLACK, rz=-0.15)  # the tail
            for side in (-1, 1):  # the wings, folded, lifting as it ruffles them
                with r.at(0.04, 0.03, side * 0.055, rx=side * wings):
                    r.part("cube", -0.08, 0, side * 0.01, 0.24, 0.07, 0.02, CROW_SHEEN, rz=0.1)
        with r.at(0.11, 0.24, 0, ry=head):  # its head, turning
            r.part("sphere", 0.01, 0.0, 0, 0.1, 0.09, 0.085, CROW_BLACK)
            r.part("cone", 0.085, -0.01, 0, 0.035, 0.09, 0.035, CROW_BEAK, rz=-math.pi / 2)  # the beak
            if near:
                for z in (-0.035, 0.035):
                    r.part("cube", 0.04, 0.015, z, 0.015, 0.015, 0.01, CROW_EYE)


# --- The turrets crowning the corners of the Sexton's yard (`corner_turret`, `world/crenels.py`): y=0
# is the walls' top, at the middle of the drum; local +X points at the corner of the yard it closes.


def corner_turret(r, seed, drop, wall_tex="ash_stone"):
    """A round turret over a corner of the walls: a shaft engaged in the corner rising `drop` metres
    from the ground to the walls' top, corbelled out there into a drum `crenels.TURRET_RISE` high,
    banded by a string course and pierced by arrow slits, under a ring of machicolation corbels
    carrying its crenellated parapet: the walls' own parapet, coping and merlons bent round it."""
    radius, shaft, rise = TURRET_RADIUS, TURRET_SHAFT, TURRET_RISE
    stone = _dim(CRENEL_STONE, 0.94 + 0.03 * (seed % 3))
    _round(r, "cyl", -drop / 2, shaft * 2, drop, CRENEL_BRICK, wall_tex)  # the shaft
    _round(r, "cone", -0.75, radius * 2, 1.5, CRENEL_BRICK, wall_tex, rx=math.pi)  # corbelled out
    for y, w in ((-1.0, 1.0), (-0.55, 1.22)):  # its corbel courses
        _round(r, "cyl", y, w * 2 + 0.1, 0.12, stone, "ash_stone")
    _round(r, "cyl", rise / 2, radius * 2, rise, CRENEL_BRICK, wall_tex)  # the drum
    _round(r, "cyl", 0.05, radius * 2 + 0.12, 0.14, stone, "ash_stone")  # its plinth
    _round(r, "cyl", rise * 0.45, radius * 2 + 0.1, 0.12, stone, "ash_stone")  # a string course
    for k in range(3):  # arrow slits, looking out over the yard and along the walls
        a = (k - 1) * 0.9 + (seed % 3 - 1) * 0.15
        with r.at(
            math.cos(a) * (radius - 0.03), rise * (0.25 + 0.4 * (k % 2)), math.sin(a) * (radius - 0.03), ry=-a
        ):
            r.part("cube", 0, 0, 0, 0.1, 0.75, 0.12, CRENEL_SLIT)
            r.part("cube", 0.01, 0.42, 0, 0.1, 0.08, 0.26, stone, tex="ash_stone")  # its lintel
    n = 12
    for k in range(n):  # the machicolation corbels under the parapet
        a = (k + 0.5) * math.tau / n
        with r.at(math.cos(a) * (radius + 0.06), rise - 0.42, math.sin(a) * (radius + 0.06), ry=-a):
            r.part("cube", 0, 0, 0, 0.26, 0.3, 0.2, stone, tex="ash_stone")
            r.part("cube", -0.03, -0.2, 0, 0.18, 0.12, 0.16, _dim(stone, 0.8), tex="ash_stone")
    with r.at(0, rise, 0):  # the parapet, laid out as a run's is over the walls' top (`crenels`)
        out = radius + CRENEL_OVERHANG
        _round(r, "cyl", -0.2, out * 2 + 0.04, 0.06, _dim(stone, 0.7))  # its drip line
        _round(r, "cyl", 0.1, out * 2, 0.8, CRENEL_BRICK, wall_tex)
        _round(r, "cyl", CRENEL_TOP + 0.04, out * 2 + 0.06, 0.08, stone, "ash_stone")  # its coping
        deep = CRENEL_DEPTH
        for k in range(n // 2 + 2):  # merlons round it, two to every three corbels
            a = k * math.tau / (n // 2 + 2)
            with r.at(0, 0, 0, ry=-a):
                _merlon(r, out - deep / 2, 0, deep - 0.04, MERLON_WIDE, seed + k, slit=(seed + k) % 3 == 0)


TURRET_RADIUS = 1.5  # as `crenels.TURRET_RADIUS`: kept here so the model needs nothing from the world
TURRET_SHAFT = 0.85
TURRET_RISE = 4.0


def _round(r, kind, y, d, h, rgb, tex="white", rx=0.0):
    """A round body `d` across and `h` high centred at height `y`: two of the seven-sided primitives
    turned half a side apart, so it reads round from anywhere (it is baked: the second costs nothing)."""
    for k in range(2):
        r.part(kind, 0, y, 0, d, h, d, rgb, tex=tex, rx=rx, ry=k * math.pi / 7)
