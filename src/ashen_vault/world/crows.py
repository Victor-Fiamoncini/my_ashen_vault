"""The crows of the Cemetery of Ashes, perched over it: on the merlons of its crenellated walls (a `crow`
marker on the ground beside a wall: it sits on a whole merlon of the parapet over that face) and on the
bare limbs of its dead trees (`tree kind=dead crows=<n>`). Each idles out of step with the others
(`cemetery_models.crow`: its head jerking round, now and then a hop or a ruffle of its wings).

Come within `SCARE` of one and it takes flight, startling any others within `FLOCK` of it into the air
too: they climb away from you and are gone. Nothing saves them: they are back only when the area is
loaded again.

Pure: `World` keeps the crows and moves them; `WorldView` draws them."""

import math
from dataclasses import dataclass

from ashen_vault.world import crenels
from ashen_vault.world.tile_map import TileMap

CROW = "crow"
SCARE = 4.5  # metres across the ground within which a crow takes fright
FLOCK = 3.5  # metres within which one taking flight startles another into the air
CLIMB = 3.2  # metres a second it climbs as it flaps off, for its first `CLIMB_TIME`
CLIMB_TIME = 2.0
SOAR = 1.4  # metres a second it climbs after that
FLUSH = 0.6  # metres a second it moves off at as it leaps up
CRUISE = 4.5  # metres a second it flies away at, once clear
GATHER = (0.3, 1.5)  # seconds after taking off between which it gathers speed from `FLUSH` to `CRUISE`
GONE = 6.0  # seconds after taking off it is lost to sight, for good
PERCH_TURN = 0.7  # radians either way a perched crow may sit turned from facing out over the ground
LIMB_SEAT = 0.06  # metres over a dead tree's limb (its middle) that a crow's feet grip it

# A dead tree (`town_models.dead_tree`): its height, the lean of its trunk and its bare limbs.
DEAD_HEIGHT = 3.6
DEAD_LEAN = 0.35


def dead_tree_limbs(seed, near=True):
    """(h, top, limbs) of a dead tree with this seed: its height, the head of its leaning trunk and,
    for each of its crooked limbs, the (start, middle, tip) it is drawn through. Far trees keep two."""
    h = DEAD_HEIGHT + (seed % 3) * 0.4
    yaw = seed * 1.3
    top = (math.cos(yaw) * DEAD_LEAN, h * 0.62, math.sin(yaw) * DEAD_LEAN)
    count = 4 if near else 2
    limbs = []
    for k in range(count):
        a = yaw + k * math.tau / count + 0.4
        bend = a + (0.8 if k % 2 else -0.8)
        y0 = h * (0.45 + 0.08 * k)
        mid = (top[0] + math.cos(a) * 0.8, y0 + 0.7, top[2] + math.sin(a) * 0.8)
        tip = (mid[0] + math.cos(bend) * 0.7, mid[1] + 0.5 + 0.2 * (k % 2), mid[2] + math.sin(bend) * 0.7)
        limbs.append(((top[0], y0, top[2]), mid, tip))
    return h, top, limbs


@dataclass(eq=False)
class Crow:
    x: float  # where it perches, its feet on the stone or the limb
    y: float
    z: float
    yaw: float  # the way it faces (0: +X)
    seed: int
    flown: float = -1.0  # seconds since it took flight; below 0 while it sits
    hx: float = 0.0  # the way it flies off, across the ground (a unit vector)
    hz: float = 0.0

    @property
    def perched(self):
        return self.flown < 0

    @property
    def gone(self):
        return self.flown >= GONE

    def _away(self):
        """Metres it has flown across the ground since taking off."""
        f = self.flown
        a, b = GATHER
        gather = CRUISE - FLUSH
        if f <= a:
            return FLUSH * f
        if f <= b:
            return FLUSH * f + gather * (f - a) ** 2 / (2 * (b - a))
        return FLUSH * f + gather * ((b - a) / 2 + (f - b))

    def at(self):
        """(x, y, z, yaw) where it is now: on its perch, or flying off."""
        if self.perched:
            return self.x, self.y, self.z, self.yaw
        d = self._away()
        rise = CLIMB * min(self.flown, CLIMB_TIME) + SOAR * max(self.flown - CLIMB_TIME, 0.0)
        return self.x + self.hx * d, self.y + rise, self.z + self.hz * d, math.atan2(self.hz, self.hx)

    def take_flight(self, px, pz):
        """Off it goes, away from (px, pz) and a little aside, by its seed."""
        dx, dz = self.x - px, self.z - pz
        n = math.hypot(dx, dz)
        away = math.atan2(dz, dx) if n > 1e-6 else self.yaw
        away += ((self.seed * 37) % 11 - 5) * 0.08
        self.hx, self.hz = math.cos(away), math.sin(away)
        self.flown = 0.0


def _turn(seed):
    """A perched crow's own turn from facing straight out, by its seed."""
    return ((seed * 53) % 15 - 7) / 7 * PERCH_TURN


def on_walls(map_, runs):
    """A crow on the parapet over each `crow` marker: on a whole merlon of the run along the wall
    face it stands before, the one nearer its own side of the tile by its seed."""
    faces = {(r.tx + r.dx, r.tz + r.dz): r for r in runs}
    out = []
    for e in map_.entities:
        if e.kind != CROW:
            continue
        run = faces.get((e.tx, e.tz))
        if run is None:
            raise ValueError(f"a {CROW} at {e.tx},{e.tz} stands before no crenellated wall")
        tops = crenels.merlons(run)
        seed = e.tx * 7 + e.tz * 3
        if tops:
            x, y, z = tops[seed % len(tops)]
        else:  # no merlon whole on it: it sits on the coping
            x, y, z = (
                run.x + run.dx * crenels.MERLON_X,
                run.y + crenels.COPING_TOP,
                run.z + run.dz * crenels.MERLON_X,
            )
        out.append(Crow(x, y, z, run.yaw + _turn(seed), seed))
    return out


def in_trees(map_):
    """The crows on the dead trees' limbs: `crows=<n>` on a `tree kind=dead` (each on its own limb)."""
    out = []
    for e in map_.entities:
        if e.kind != "tree" or e.props.get("kind") != "dead":
            continue
        count = int(e.props.get("crows", "0"))
        if not count:
            continue
        seed = e.tx * 7 + e.tz  # as `world_view._draw_tree` seeds the tree
        cx, cz = TileMap.center(e.tx, e.tz)
        floor = map_[e.tx, e.tz].floor
        _, _, limbs = dead_tree_limbs(seed)
        for k in range(min(count, len(limbs))):
            limb = (seed + k * 2) % len(limbs)
            (sx, _, sz), (mx, my, mz), _ = limbs[limb]
            along = math.atan2(mz - sz, mx - sx)  # sideways on the limb, facing across it
            out.append(
                Crow(
                    cx + mx, floor + my + LIMB_SEAT, cz + mz, along + math.pi / 2 + _turn(seed + k), seed + k
                )
            )
    return out


def update(crows, dt, px, pz):
    """Moves the flying crows on and puts to flight the perched ones you come within `SCARE` of, and
    those within `FLOCK` of one that rises. Returns the crows that took flight this tick."""
    risen = []
    for c in crows:
        if not c.perched:
            c.flown += dt
        elif math.hypot(c.x - px, c.z - pz) < SCARE:
            c.take_flight(px, pz)
            risen.append(c)
    startled = list(risen)
    while startled:
        r = startled.pop()
        for c in crows:
            if c.perched and math.dist((c.x, c.y, c.z), (r.x, r.y, r.z)) < FLOCK:
                c.take_flight(px, pz)
                risen.append(c)
                startled.append(c)
    return risen
