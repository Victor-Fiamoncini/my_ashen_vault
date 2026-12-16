"""The prison's World logic driven without a window: a fake game records messages, sounds and wounds."""

import math
import random
from collections import Counter

import pytest

from ashen_vault.ai.enemy import Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.player.player import Player
from ashen_vault.render.world_view import WorldView
from ashen_vault.world import collision, doors
from ashen_vault.world.hazards import Eruption
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import LIFT_LOCKED, Prop, World, stair_footprint


class _Gpu:
    def upload_batch(self, _batch):
        return None

    def unload_mesh(self, _mesh):
        pass

    def recolor(self, _mesh, _batch, _changed):
        pass


class FakeGame:
    def __init__(self, flags=()):
        self.gpu = _Gpu()
        self.flags = set(flags)
        self.player = Player()
        self.messages = []
        self.sounds = []
        self.volumes = []  # (name, volume) of every sound, in the order played
        self.wounds = []
        self.titles = []  # every area or region name raised over the screen

    def announce_region(self, name):
        self.titles.append(name)

    def message(self, text):
        self.messages.append(text)

    def sfx(self, name, volume=1.0):
        self.sounds.append(name)
        self.volumes.append((name, volume))

    def hurt_player(self, dmg, source):
        self.wounds.append((dmg, source))
        self.player.stats.hp -= dmg

    def blocked(self, _block):
        pass

    def world_view(self, world):
        return WorldView(world, self.gpu)


def prison(flags=(), at=(18, 21)):
    game = FakeGame(flags)
    world = World(game, "abandoned_prison")
    x, z = TileMap.center(*at)
    game.player.place(x, z, 0.0, world.map)
    return game, world


WARDEN_LIFT = (25, 11)  # the shortcut lift: the Warden's Gallery down to the antechamber, fastened at the top
SPINDLE, WARDERS_LIFT, BUTCHERS_LIFT = (22, 27), (36, 28), (9, 12)


def lift(world, at):
    return next(
        p
        for p in world.terrain.platforms
        if p.kind == "lift" and (TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)) == at
    )


def run_terrain(world, game, seconds):
    for _ in range(round(seconds / 0.05)):
        world.update_terrain(0.05)
        game.player.y = world.player_floor()


def stand_on(game, world, plate):
    game.player.x, game.player.z = plate.x, plate.z
    game.player.y = world.player_floor()


def test_the_shortcut_lift_loads_locked_with_no_lever_beside_it():
    _game, world = prison(at=(24, 11))  # the antechamber's landing; its lift waits above, fastened
    assert lift(world, WARDEN_LIFT).locked and lift(world, WARDEN_LIFT).at == "high"
    assert not any(lift(world, at).locked for at in (SPINDLE, WARDERS_LIFT, BUTCHERS_LIFT))
    assert not [p for p in world.props if p.kind == "lift_call"]  # the call plates do the calling


def test_a_fastened_lift_refuses_the_call_plate_on_its_far_landing():
    game, world = prison(at=(24, 11))
    shaft = lift(world, WARDEN_LIFT)
    (plate,) = [c for c in shaft.calls if c.end == "low"]
    stand_on(game, world, plate)
    run_terrain(world, game, 1.0)
    assert plate.pressed and shaft.at == "high" and not shaft.moving
    assert [m for m in game.messages if "fastened from the other end" in m] == [LIFT_LOCKED]


def test_riding_a_shortcut_lift_from_its_open_end_frees_it_for_good():
    game, world = prison(at=(26, 11))  # the Warden's Gallery, beside the lift resting up there
    game.player.y = world.player_floor()
    shaft = lift(world, WARDEN_LIFT)
    game.player.x, game.player.z = shaft.x, shaft.z  # onto the plate
    run_terrain(world, game, 0.7 + (shaft.high - shaft.low) / shaft.speed + 1.0)
    assert shaft.at == "low" and not shaft.locked
    assert f"lift:abandoned_prison:{WARDEN_LIFT[0]},{WARDEN_LIFT[1]}" in game.flags
    assert any("grinds free" in m for m in game.messages)
    # Come back later: it stays free, and the call plate above brings it up.
    again_game, again = prison(game.flags, at=(26, 11))
    freed = lift(again, WARDEN_LIFT)
    assert not freed.locked
    freed.at, freed.deck = "low", freed.low
    (plate,) = [c for c in freed.calls if c.end == "high"]
    stand_on(again_game, again, plate)
    run_terrain(again, again_game, 0.1)
    assert freed.moving and "chain" in again_game.sounds
    run_terrain(again, again_game, (freed.high - freed.low) / freed.speed + 0.5)
    assert freed.at == "high"


def test_every_lift_landing_has_a_call_plate_that_brings_it():
    game, world = prison()
    for p in (p for p in world.terrain.platforms if p.kind == "lift"):
        assert len(p.calls) == len(p.doors) and {c.end for c in p.calls} == {"low", "high"}
        for c in p.calls:
            tile = world.map.tile_at(c.x, c.z)
            assert tile.walkable and not tile.chasm and c.floor == (p.low if c.end == "low" else p.high)
    free = lift(world, WARDERS_LIFT)
    (plate,) = [c for c in free.calls if c.end == "high"]
    stand_on(game, world, plate)
    run_terrain(world, game, 0.1)
    assert free.moving
    run_terrain(world, game, (free.high - free.low) / free.speed + 0.5)
    assert free.at == "high"
    run_terrain(world, game, 2.0)  # standing on the plate calls it only once
    assert free.at == "high"


def test_the_spindle_joins_both_yards_below_and_both_halves_of_the_walk_above():
    """The Spindle hangs in the one gap in the Hanging Walk: its cage opens north and south onto the
    two yards at its foot and west and east onto the walk's two halves at its head."""
    _game, world = prison()
    spindle = lift(world, SPINDLE)
    ends = {}
    for c in spindle.calls:
        ends.setdefault(c.end, set()).add((TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)))
    assert spindle.low == 0.0 and spindle.high == pytest.approx(6.0)
    assert sorted(ends["low"]) == [(22, 26), (22, 28)]  # the north yard and the south yard
    assert sorted(ends["high"]) == [(21, 27), (23, 27)]  # the walk's west and east halves


HEAPS = {(28, 20), (29, 20), (15, 33), (16, 33)}  # the fallen masonry under the two broken rails


def _ground(world, x, z):
    """The tile whose floor you stand on at world point (x, z), a thin wall's margin lent to its owner;
    None inside a wall or a slab."""
    tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
    tile = world.map[tx, tz]
    if tile.thin:
        return world.map.layout(tx, tz).owner_at(x - tx * TileMap.TILE, z - tz * TileMap.TILE)
    return None if tile.solid else (tx, tz)


def test_each_broken_rail_steps_down_its_heap_of_masonry_to_the_yard():
    """Off each broken rail you drop onto the heap's crest, then its lower step, then the yard: the heaps
    are scree, never a prop that blocks a step (the rubble on the lower step once left you stranded on
    the crest between the rails), and each heap's faces fall to the step or the yard below it."""
    _game, world = prison()
    m = world.map
    heaps = (((30, 20), (29, 20), (28, 20), (27, 20)), ((14, 33), (15, 33), (16, 33), (17, 33)))
    for gallery, crest, step, yard in heaps:
        assert [m[t].floor for t in (gallery, crest, step, yard)] == [6.0, 3.6, 1.8, 0.0]
        for t in (crest, step):
            assert not world.blocked_tile(*t)
            assert any(p.kind == "scree" for p in world.props if (p.tx, p.tz) == t)
        dx = step[0] - crest[0]
        sides = {(dx, 0), (0, 1), (0, -1)}
        assert {k: v for k, v in m.falls(*crest, collision.STEP_HEIGHT).items() if k in sides} == {
            (dx, 0): 1.8
        }
        assert m.falls(*step, collision.STEP_HEIGHT) == dict.fromkeys(sides | {(dx, 1), (dx, -1)}, 1.8)


def _walk(game, world, heading, seconds, dt=1 / 30, until=None):
    """Walks the player ahead on `heading` (degrees) for `seconds`, or until `until(floor)` holds."""
    p = game.player
    p.yaw = math.radians(heading)
    for _ in range(round(seconds / dt)):
        if until and until(world.map.floor_at(p.x, p.z)):
            return
        p.walk(
            world.map,
            1,
            0,
            dt,
            blocked=world.player_blocker,
            floating=world.terrain.open_to,
            ground=world.terrain.floor,
        )
        p.settle(world.map, dt)


@pytest.mark.parametrize(
    ("gallery_x", "crest", "row", "headings", "yard_heading"),
    [(61.0, 29, 20, range(100, 251, 10), 180), (29.0, 15, 33, range(-80, 71, 10), 0)],
    ids=["east", "west"],
)
def test_walking_off_a_broken_rail_at_any_angle_never_strands_you_on_its_heap(
    gallery_x, crest, row, headings, yard_heading
):
    """Off a broken rail at a slant, your centre can land on the crest while your body still overlaps
    the gallery 2.4 m above, beside the rail: that once blocked every way you could move. Wherever you
    come down, you can walk on down the heap to the yard, but never back up onto the gallery."""
    game, world = prison()
    starts = [row * TileMap.TILE - 1.5 + 0.25 * i for i in range(20)]  # along the gallery past both rails
    for z in starts:
        for heading in headings:
            game.player.x, game.player.z = gallery_x, z
            game.player.y = world.player_floor()
            _walk(game, world, heading, 3.0)
            if world.map.floor_at(game.player.x, game.player.z) not in (3.6, 1.8):
                continue  # still up on the gallery, the rails holding, or on down in the yard
            where = (game.player.x, game.player.z, heading, z)
            landed = (game.player.x, game.player.z)
            for back in range(yard_heading + 120, yard_heading + 241, 30):  # the heap stays one-way
                game.player.x, game.player.z = landed
                _walk(game, world, back, 1.0, until=lambda floor: floor == 6.0)
                assert world.map.floor_at(game.player.x, game.player.z) < 6.0, (*where, back)
            game.player.x, game.player.z = landed
            game.player.y = world.player_floor()
            cx, cz = TileMap.center(crest, row)  # round the rail's slab: make for the crest's middle
            _walk(game, world, math.degrees(math.atan2(cz - game.player.z, cx - game.player.x)), 0.5)
            _walk(game, world, yard_heading, 4.0, until=lambda floor: floor == 0.0)
            assert world.map.floor_at(game.player.x, game.player.z) == 0.0, where


def test_the_prison_drops_only_into_its_shafts_its_pit_and_off_its_broken_rails():
    """Walking anywhere, every edge you could step off more than a step lies over a lift's shaft, the
    pit or the heaps of masonry under a broken rail: no gap between a rail and a pier, a cage or a
    corner lets you fall off a walkway (the Hanging Walk ran on past its rails beside the Spindle)."""
    _game, world = prison()
    m, step = world.map, 0.1
    cols, rows = round(m.width * TileMap.TILE / step), round(m.depth * TileMap.TILE / step)
    ground = [[_ground(world, (i + 0.5) * step, (j + 0.5) * step) for j in range(rows)] for i in range(cols)]
    drops = set()
    for i in range(cols - 1):
        for j in range(rows - 1):
            a = ground[i][j]
            if a is None:
                continue
            for b in (ground[i + 1][j], ground[i][j + 1]):
                if b is None or abs(m[a].floor - m[b].floor) <= collision.STEP_HEIGHT + collision.STEP_SLACK:
                    continue
                if not any(m[t].chasm or m[t].pit or t in HEAPS for t in (a, b)):
                    drops.add(tuple(sorted((a, b))))
    assert drops == set()


def _reel(world, seconds=0.6, dt=1 / 60):
    for _ in range(round(seconds / dt)):
        world.update(dt)


def test_gaoler_hook_drags_you_toward_him():
    game, world = prison(at=(18, 21))
    g = Enemy(EnemyTypes.get("gaoler"), *TileMap.center(22, 21), rng=random.Random(1))
    before = math.hypot(g.x - game.player.x, g.z - game.player.z)
    world.hook(g, 0.4, 2.5)
    assert game.wounds and world.hooked
    _reel(world)
    after = math.hypot(g.x - game.player.x, g.z - game.player.z)
    assert after == pytest.approx(before - 2.5, abs=0.05)
    assert not world.hooked and g.reel == 0.0
    assert any("hook" in m for m in game.messages)


def test_gaoler_hook_hauls_you_in_smoothly_over_a_moment_not_at_once():
    game, world = prison(at=(18, 21))
    g = Enemy(EnemyTypes.get("gaoler"), *TileMap.center(22, 21), rng=random.Random(1))
    start = game.player.x
    world.hook(g, 0.4, 2.5)
    assert game.player.x == start  # the chain bites first; the haul follows frame by frame
    steps = []
    while world.hooked:
        x = game.player.x
        world.update(1 / 60)
        steps.append(game.player.x - x)
        assert g.reel > 0 or not world.hooked  # the chain stays taut out to you while it hauls
    assert len(steps) >= 20  # a third of a second or more, not a blink
    assert max(steps) < 0.25  # no single frame jumps you
    assert steps[0] > steps[-1]  # a yank that eases off as you come in
    assert game.player.x - start == pytest.approx(2.5, abs=0.05)


def test_a_hooks_haul_lets_go_when_the_gaoler_falls():
    game, world = prison(at=(18, 21))
    g = Enemy(EnemyTypes.get("gaoler"), *TileMap.center(22, 21), rng=random.Random(1))
    world.hook(g, 0.4, 2.5)
    world.update(1 / 60)
    g.state = "dead"
    x = game.player.x
    world.update(1 / 60)
    assert not world.hooked and game.player.x == x


def test_gaoler_hook_never_drags_you_into_him_or_off_a_lift():
    game, world = prison(at=(18, 21))
    g = Enemy(EnemyTypes.get("gaoler"), *TileMap.center(19, 21), rng=random.Random(1))
    world.hook(g, 0.4, 2.5)
    _reel(world)
    gap = math.hypot(g.x - game.player.x, g.z - game.player.z)
    assert gap >= g.radius + Player.RADIUS
    game.player.y += 3.0  # riding a lift above him: the chain only bites
    x = game.player.x
    world.hook(g, 0.4, 2.5)
    assert not world.hooked
    _reel(world)
    assert game.player.x == x


def test_executioner_slam_and_eruptions_burn_where_you_stood():
    game, world = prison(at=(21, 5))
    w = Enemy(EnemyTypes.get("royal_executioner"), *TileMap.center(21, 3), rng=random.Random(1))
    world.slam(w)
    assert world.shockwaves and "quake" in game.sounds
    world.eruption(w)
    assert len(world.eruptions) == 3
    assert all(isinstance(f, Eruption) for f in world.eruptions)
    first = world.eruptions[0]
    assert (first.x, first.z) == (game.player.x, game.player.z)
    for _ in range(round((Eruption.WARN + 0.1) / 0.05)):
        world.update(0.05)
    assert any(src == "The fire" for _, src in game.wounds)
    for _ in range(40):
        world.update(0.05)
    assert world.eruptions == [] and world.shockwaves == []


def test_the_executioners_rage_is_announced():
    game, world = prison()
    w = Enemy(EnemyTypes.get("royal_executioner"), 0, 0)
    world.boss_rage(w)
    assert game.messages == [EnemyTypes.get("royal_executioner").rage]


def test_a_shrine_rest_puts_out_the_fires():
    _game, world = prison(at=(21, 5))
    w = Enemy(EnemyTypes.get("royal_executioner"), *TileMap.center(21, 3))
    world.eruption(w)
    world.slam(w)
    world.respawn_enemies()
    assert world.eruptions == [] and world.shockwaves == []


def test_new_props_block_their_tiles():
    _game, world = prison()
    for kind in ("pillar", "sarcophagus", "headsman_block"):
        p = next(p for p in world.props if p.kind == kind)
        assert world.blocked_tile(p.tx, p.tz), kind
    for kind in ("cage", "roots", "grate", "cobweb", "skull_niche", "winch"):
        p = next(p for p in world.props if p.kind == kind)
        assert not world.blocked_tile(p.tx, p.tz), kind


# The yards' gibbets: over the West Range's cells, by the North Gate, in the north yard's north-east corner
# and over its south end by the Hanging Walk, beside the pit in the south yard and under the Hanging Walk's
# wall at its east end, clear of the drop.
YARD_CAGES = {(16, 18), (20, 14), (26, 14), (19, 24), (21, 31), (26, 30)}
# More round the yards' walls: the north yard's north wall and east parapet, and every side of the south
# yard.
YARD_CAGES |= {(23, 14), (28, 15), (28, 21), (17, 29), (16, 34), (28, 34), (24, 38)}
HALL_CAGES = {
    (3, 2),
    (16, 5),
    (37, 34),
    (31, 31),
    (39, 45),
    (34, 46),
    (41, 42),
}  # the Slaughter and Warden's Halls, the guards' rooms (the Warders' Quarters and the guard hall)


def test_gibbet_cages_hang_from_beams_in_the_open_yards_and_on_chains_under_a_ceiling():
    """Under open sky a cage hangs 6-8 m up from a short iron beam set into the wall beside it (on a post
    over a gallery's parapet, else straight into a taller wall), never 20 m down from the vault; under a
    ceiling it keeps its chain."""
    _game, world = prison()
    cages = {(p.tx, p.tz): p for p in world.props if p.kind == "cage"}
    assert set(cages) == YARD_CAGES | HALL_CAGES
    for at in YARD_CAGES:
        beam = cages[at].beam
        assert beam is not None, at
        assert beam.hook - 2.0 >= 6.0 and beam.hook <= 9.0, at  # the cage itself between 6 and 8 m up
        # the beam comes out of the first wall behind the cage, at most three tiles back
        dx, dz = round(-math.cos(cages[at].yaw)), round(-math.sin(cages[at].yaw))
        back = next(k for k in range(1, 4) if world.map[at[0] + dx * k, at[1] + dz * k].solid)
        assert (back - 1) * TileMap.TILE < beam.reach <= back * TileMap.TILE, at
    assert cages[(16, 18)].beam.parapet is None  # set into the West Range's wall, 20 m tall
    assert cages[(21, 31)].beam.parapet == pytest.approx(7.0)  # on a post over the Hanging Walk's parapet
    for at in HALL_CAGES:
        assert cages[at].beam is None, at
    states = {p.props.get("state") for p in cages.values()}
    assert states == {None, "empty", "broken"}, "some hold their dead, some are empty, some broken open"
    block = next(p for p in world.props if p.kind == "headsman_block")
    butchers = cages[(3, 2)]
    assert (butchers.x, butchers.z) == (block.x, block.z)  # hung right over the headsman's block


def test_a_yard_cage_is_drawn_6_to_8_m_up_on_a_beam_reaching_back_to_its_wall():
    from ashen_vault.render import bounds, world_view

    _game, world = prison()
    for p in world.props:
        if p.kind != "cage":
            continue
        lo, hi = bounds.measure(lambda r, p=p: world_view.PROP_DRAWERS["cage"](world.view, r, p, 0.5))
        if p.beam is None:  # on its chain, from the ceiling down to its bottom
            ceil = world.map[p.tx, p.tz].ceil - p.y
            assert hi[1] == pytest.approx(ceil, abs=0.15) and lo[1] < 2.0, (p.tx, p.tz)
            continue
        assert lo[1] >= 5.8 and hi[1] <= 9.3, (p.tx, p.tz)  # hung 6-8 m up, its beam (and post) over it
        assert lo[0] <= -p.beam.reach, (p.tx, p.tz)  # the beam runs back into its wall


LOST_WATCH = {(15, 47), (38, 47), (27, 38), (21, 25)}  # gatehouse, guard stair, south yard, the Spindle


def test_the_lost_watch_lies_along_the_way_in_blocking_nothing_and_carrying_nothing():
    """The Lost Watch's four remains: by the breach in the gatehouse, at the guard stair's foot, just
    inside the south yard's door and at the Spindle's foot, each lying against a wall; scenery only."""
    _game, world = prison()
    remains = [p for p in world.props if p.kind == "watchman_remains"]
    assert {(p.tx, p.tz) for p in remains} == LOST_WATCH
    for p in remains:
        assert p.wall, (p.tx, p.tz)
        assert not world.blocked_tile(p.tx, p.tz), (p.tx, p.tz)
        assert "item" not in p.props and "gold" not in p.props, (p.tx, p.tz)


# The chained prisoners added along the prison's dark ways, beside those already in their cells: the
# Keepers' Walk (two), the Ossuary Cells (two), the guard hall, Punishment Row (by the iron maiden and at
# its east end) and the Slaughter Hall.
CHAINED_PRISONERS = {(10, 22), (10, 14), (5, 20), (1, 14), (39, 41), (25, 51), (40, 51), (1, 6)}
CHAINED_PRISONERS |= {(29, 51), (35, 53), (42, 53)}  # more of them along Punishment Row


def test_the_prisons_chained_dead_hang_against_walls_along_its_dark_ways():
    _game, world = prison()
    remains = {(p.tx, p.tz): p for p in world.props if p.kind == "prisoner_remains"}
    assert set(remains) >= CHAINED_PRISONERS
    for at, p in remains.items():
        assert p.wall, at
        assert not world.blocked_tile(*at), at


# Loose piles of bones on the floors: two of the West Range's cells, the north and south yards, Punishment
# Row and the Ossuary Cells.
BONE_PILES = {(14, 19), (14, 23), (24, 17), (19, 37), (30, 53), (6, 16)}
BONE_PILES |= {(27, 51), (41, 52), (20, 34), (23, 32)}  # Punishment Row's and the hold's


def test_loose_bones_lie_in_the_cells_yards_punishment_row_and_ossuary_blocking_nothing():
    _game, world = prison()
    piles = {(p.tx, p.tz) for p in world.props if p.kind == "bones"}
    assert piles >= BONE_PILES
    for at in piles:
        assert not world.blocked_tile(*at), at
        assert not world.map[at].solid and world.map[at].walkable, at


# Where the prison's skeletal foes may stand, by area (inclusive tile boxes: x0, z0, x1, z1).
EAST_GALLERY = (30, 13, 30, 25)
WEST_GALLERY = (11, 27, 14, 40)  # the gallery and its upper cells, the detour off it
OSSUARY_CELLS = (1, 13, 7, 20)
PUNISHMENT_ROW = (25, 51, 42, 53)
# The way in, from the breach to the south yard's door: the gatehouse and the Overlook, the guard stair,
# the guard hall and the passage up to the door.
WAY_IN = ((14, 40, 28, 47), (27, 48, 37, 49), (31, 38, 42, 47))
NEW_BONE_WALKERS = {(30, 18): EAST_GALLERY, (14, 37): WEST_GALLERY, (12, 29): WEST_GALLERY}
NEW_BONE_WALKERS |= {(26, 52): PUNISHMENT_ROW, (34, 53): PUNISHMENT_ROW}
NEW_BONE_CRAWLERS = {(6, 18): OSSUARY_CELLS, (38, 52): PUNISHMENT_ROW, (41, 53): PUNISHMENT_ROW}


def _within(at, box):
    x0, z0, x1, z1 = box
    return x0 <= at[0] <= x1 and z0 <= at[1] <= z1


def test_more_skeletal_foes_stand_on_the_galleries_and_in_the_dark_corners_never_on_the_way_in():
    """The new Bone Walkers and Crawlers stand in their own areas, on open floor; the way in keeps only the
    foes it had, so the prison's opening is no harder."""
    _game, world = prison()
    foes = {}
    for e in world.enemies:
        if e.type.id in ("bone_walker", "bone_crawler"):
            foes[TileMap.tile_coord(e.x), TileMap.tile_coord(e.z)] = e.type.id
    for kind, placed in (("bone_walker", NEW_BONE_WALKERS), ("bone_crawler", NEW_BONE_CRAWLERS)):
        for at, area in placed.items():
            assert foes.get(at) == kind, at
            assert _within(at, area), at
            tile = world.map[at]
            assert tile.walkable and not world.blocked_tile(*at), at
            assert not any(_within(at, box) for box in WAY_IN), at
    on_the_way_in = {at for at in foes if any(_within(at, box) for box in WAY_IN)}
    assert on_the_way_in == {(35, 44), (38, 44)}  # the guard hall's two, as before


def test_every_rack_in_the_prison_stands_against_a_wall():
    """The guards' spear racks stand where racks stand, two to each guard room, each backed by its wall."""
    _game, world = prison()
    racks = [p for p in world.props if p.kind == "rack"]
    assert {(p.tx, p.tz) for p in racks} == {(38, 31), (38, 33), (41, 44), (41, 46)}
    for p in racks:
        assert world.map.wall_yaw(p.tx, p.tz) is not None, (p.tx, p.tz)
        back_x, back_z = round(-math.cos(p.yaw)), round(-math.sin(p.yaw))
        assert world.map[p.tx + back_x, p.tz + back_z].solid, (p.tx, p.tz)


WARDENS_HALL_BRAZIERS = {(15, 2), (27, 2), (15, 7), (27, 7)}  # the boss arena's, left as they are
SOUTH_YARD_TORCH, BREACH_CAMPFIRE, GUARD_HALL_SCONCE = (17, 36), (22, 52), (36, 47)
SCONCE_CLEARANCE = 3  # tiles: no fire stands free nearer a sconce than this


def test_the_prisons_free_standing_fires_are_planted_torches_clear_of_its_sconces():
    """Outside the Warden's Hall no fire stands free within 3 tiles of a sconce, and every one that
    stands free is a planted torch: the one on the south yard's open floor, and the Lost Watch's at the
    iron stair's foot."""
    _game, world = prison()
    fires = [p for p in world.props if p.kind in ("torch", "brazier", "ground_torch")]
    sconces = [(p.tx, p.tz) for p in fires if p.kind == "torch" and p.wall]
    free = [p for p in fires if not p.wall and (p.tx, p.tz) not in WARDENS_HALL_BRAZIERS]
    assert {(p.tx, p.tz) for p in free} == {SOUTH_YARD_TORCH, BREACH_CAMPFIRE}
    for p in free:
        assert p.kind == "ground_torch", (p.tx, p.tz)
        assert all(math.hypot(p.tx - sx, p.tz - sz) > SCONCE_CLEARANCE for sx, sz in sconces), (p.tx, p.tz)
    assert {(p.tx, p.tz) for p in fires if p.kind == "brazier"} == WARDENS_HALL_BRAZIERS
    assert GUARD_HALL_SCONCE in sconces  # hung on the guard hall's wall


def test_eruptions_never_rise_inside_a_wall():
    _game, world = prison(at=(14, 4))  # against the hall's west wall
    w = Enemy(EnemyTypes.get("royal_executioner"), *TileMap.center(14, 2))
    world.eruption(w)  # the side circles fall east and west: the west one is in the wall
    assert len(world.eruptions) == 2
    assert all(not world.map.tile_at(f.x, f.z).solid for f in world.eruptions)


def test_a_shield_that_stops_the_hook_stops_the_drag():
    game, world = prison(at=(18, 21))
    g = Enemy(EnemyTypes.get("gaoler"), *TileMap.center(22, 21))
    world.enemy_strike = lambda *_: 0  # the shield took it all
    x = game.player.x
    world.hook(g, 0.4, 2.5)
    assert game.player.x == x and game.messages == []


def butcher(world):
    return next((e for e in world.enemies if e.type.id == "butcher"), None)


def test_the_butcher_waits_in_his_hall_up_the_keepers_lift():
    _game, world = prison()
    b = butcher(world)
    assert b is not None and b.type.boss and b.type.drop is None  # no relic: the ending is untouched
    assert world.map.tile_at(b.x, b.z).floor == pytest.approx(6.0)  # on the upper floor
    assert TileMap.tile_coord(b.z) < 8 and TileMap.tile_coord(b.x) < 11  # the slaughter hall, north-west


def test_the_butcher_drops_his_cleaver_and_stays_dead():
    _game, world = prison()
    b = butcher(world)
    b.kill()
    world.drop_enemy_loot(b)
    assert any(p.kind == "pickup" and p.props["item"] == "butcher_cleaver" for p in world.props)
    # A shrine rest brings back a living boss as he is...
    _game, world = prison()
    world.respawn_enemies()
    assert butcher(world) is not None
    # ...but once he has fallen, neither a reload nor a rest brings him back.
    _game, world = prison(flags={"butcher_dead"})
    assert butcher(world) is None
    world.respawn_enemies()
    assert butcher(world) is None


# The Butcher's leavings: his Slaughter Hall (x 1-10, z 1-7) and the antechamber before its door (x 6-10,
# z 9-11), up the Keepers' lift.
SLAUGHTER_HALL = (1, 1, 10, 7)
BUTCHERS_ANTECHAMBER = (6, 9, 10, 11)
LEAVINGS = ("carcass", "gaoler_remains", "skeleton")
# The hold, the pit in the south yard, where the dead were thrown down.
THE_HOLD = (20, 32, 23, 34)
# Where the prison's dead gaolers and bare skeletons lie: the Butcher's rooms, Punishment Row and the hold.
DEAD_GROUNDS = (SLAUGHTER_HALL, BUTCHERS_ANTECHAMBER, PUNISHMENT_ROW, THE_HOLD)


def _inside(box, p):
    x0, z0, x1, z1 = box
    return x0 <= p.tx <= x1 and z0 <= p.tz <= z1


def test_the_butchers_hall_and_its_antechamber_are_strewn_with_meat_dead_gaolers_and_bones_but_no_blood():
    """Meat on the floor, the gaolers he cut down and the bare skeletons of older kills lie through the
    Slaughter Hall and the antechamber before its door: scenery only, blocking nothing, so the fight and
    the way to it stay clear, and no blood spilt anywhere. His meat lies nowhere else; the dead gaolers
    and skeletons lie only there, on Punishment Row and in the hold. A gaoler out in the open lies on his
    face unless posed; by a wall he slumps or sits against it."""
    from ashen_vault.render import world_view

    _game, world = prison()
    for box, least in ((SLAUGHTER_HALL, (3, 3, 3)), (BUTCHERS_ANTECHAMBER, (1, 2, 2))):
        found = Counter(p.kind for p in world.props if _inside(box, p))
        assert all(found[k] >= n for k, n in zip(LEAVINGS, least, strict=True)), (box, found)
    assert any(p.kind == "meat_hooks" and _inside(BUTCHERS_ANTECHAMBER, p) for p in world.props)
    assert not any(p.kind == "blood_pool" for p in world.props)
    for p in world.props:
        if p.kind not in LEAVINGS:
            continue
        butchers = (SLAUGHTER_HALL, BUTCHERS_ANTECHAMBER) if p.kind == "carcass" else DEAD_GROUNDS
        assert any(_inside(box, p) for box in butchers), (p.kind, p.tx, p.tz)
        assert not world.blocked_tile(p.tx, p.tz), (p.tx, p.tz)
        assert "item" not in p.props and "gold" not in p.props, (p.tx, p.tz)
        if p.kind == "gaoler_remains" and "pose" not in p.props:
            assert world_view._lying(p) == (None if p.wall else "face_down"), (p.tx, p.tz)
    assert any(p.kind == "gaoler_remains" and not p.wall for p in world.props)  # one fell out in the open
    assert any(p.kind == "gaoler_remains" and p.wall for p in world.props)


def test_the_hold_holds_the_dead_thrown_down_into_it():
    """The pit in the south yard is the prison's hold: dead gaolers, skeletons and loose bones lie down on
    its floor, scenery only, under its light."""
    _game, world = prison()
    found = Counter(p.kind for p in world.props if _inside(THE_HOLD, p))
    assert found["gaoler_remains"] >= 2 and found["skeleton"] >= 2 and found["bones"] >= 2, found
    for p in world.props:
        if _inside(THE_HOLD, p) and p.kind in (*LEAVINGS, "bones"):
            assert world.map[p.tx, p.tz].pit, (p.tx, p.tz)
            assert p.y == world.map[p.tx, p.tz].floor, (p.tx, p.tz)  # down on the hold's floor


def test_punishment_row_is_a_gauntlet_of_staggered_spikes_and_blades_strewn_with_its_dead():
    """Punishment Row, from its door (39, 51) west to the chest by the iron maiden: two rows of spikes
    across all three of its lanes, each lane a third of a cycle out of step with the next so the safe gap
    walks across the row; three blades swinging across the whole width; Bone Walkers and Crawlers among
    the dead gaolers, skeletons and chained prisoners of those who tried it before."""
    from ashen_vault.world.hazards import Pendulum, SpikeTrap

    _game, world = prison()
    spikes = {
        (h.tx, h.tz): h
        for h in world.hazards
        if isinstance(h, SpikeTrap) and _within((h.tx, h.tz), PUNISHMENT_ROW)
    }
    for x in (37, 32):
        lane = [spikes[x, z] for z in (51, 52, 53)]
        phases = sorted(round(h.t / SpikeTrap.PERIOD * 3) % 3 for h in lane)
        assert phases == [0, 1, 2], (x, [h.t for h in lane])  # each a third of a cycle apart
    blades = [h for h in world.hazards if isinstance(h, Pendulum) and _within((h.tx, h.tz), PUNISHMENT_ROW)]
    assert len(blades) >= 3 and all(h.axis == "z" for h in blades)  # each swings across the row
    foes = Counter(
        e.type.id
        for e in world.enemies
        if _within((TileMap.tile_coord(e.x), TileMap.tile_coord(e.z)), PUNISHMENT_ROW)
    )
    assert foes["bone_walker"] >= 2 and foes["bone_crawler"] >= 2, foes
    dead = Counter(p.kind for p in world.props if _within((p.tx, p.tz), PUNISHMENT_ROW))
    assert dead["gaoler_remains"] >= 3 and dead["skeleton"] >= 3 and dead["prisoner_remains"] >= 4, dead
    chest = next(p for p in world.props if p.kind == "chest" and (p.tx, p.tz) == (25, 53))
    assert not world.blocked_tile(chest.tx + 1, chest.tz)  # still reached at the gauntlet's end


def test_the_prisons_lifts_are_jail_cages_open_toward_their_landings():
    _game, world = prison()
    lifts = [p for p in world.terrain.platforms if p.kind == "lift"]
    assert len(lifts) == 4 and all(p.model == "cage" for p in lifts)
    for p in lifts:
        assert p.doors, (p.x, p.z)  # every cage has a way in
        tx, tz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        for dx, dz in p.doors:
            assert world.map[tx + dx, tz + dz].walkable


def _bolt_past(world, kind, pitch=0.0):
    """Fires a bolt east from (18, 21) over a `kind` prop set on the next tile; returns how far it got."""
    from ashen_vault.world.world import Prop

    player = world.player
    player.yaw, player.pitch = 0.0, pitch
    tx, tz = TileMap.tile_coord(player.x) + 1, TileMap.tile_coord(player.z)
    x, z = TileMap.center(tx, tz)
    world.props.append(Prop(kind, x, z, world.map[tx, tz].floor, tx, tz, {}, f"test:{tx},{tz}"))
    world.fire_bolt(5)
    bolt = world.projectiles[-1]
    for _ in range(20):
        world._update_projectiles(0.05)
        if bolt.life <= 0:
            break
    return bolt.x - player.x


def test_a_bolt_flies_over_a_table_but_not_through_a_pillar():
    _game, world = prison()
    assert _bolt_past(world, "table") > 3.0
    _game, world = prison()
    assert _bolt_past(world, "pillar") < 3.0


def test_a_bolt_aimed_low_still_strikes_the_barrel():
    _game, world = prison()
    assert _bolt_past(world, "barrel", pitch=-0.5) < 3.0


def test_the_silent_bell_can_be_touched_from_the_edge_of_its_plinth():
    game = FakeGame()
    world = World(game, "harrowmere")
    bell = next(p for p in world.props if p.kind == "silent_bell")
    game.player.place(bell.x, bell.z - 3.4, math.pi / 2, world.map)  # at the plinth's edge, facing it
    assert world.focus() is bell
    game.player.place(bell.x, bell.z - 3.4, -math.pi / 2, world.map)  # turned away
    assert world.focus() is not bell


def test_the_compass_points_to_the_nearest_living_boss_and_then_to_none():
    game, world = prison()
    gates = {a.flag: TileMap.center(*a.gate) for a in world.arenas}
    near = min(gates.values(), key=lambda g: math.hypot(g[0] - game.player.x, g[1] - game.player.z))
    assert world.boss_target() == near
    tx, tz = near  # face the door: the bearing is your heading
    game.player.yaw = math.atan2(tz - game.player.z, tx - game.player.x)
    assert world.boss_bearing() == pytest.approx(game.player.heading)
    game.flags.add("butcher_dead")
    assert world.boss_target() == gates["boss_dead"]
    game.flags.add("boss_dead")
    assert world.boss_target() is None and world.boss_bearing() is None


def test_the_town_has_no_boss_to_point_at():
    game = FakeGame()
    world = World(game, "harrowmere")
    game.player.place(*TileMap.center(25, 21), 0.0, world.map)
    assert world.boss_bearing() is None


def test_town_props_hang_on_the_thin_house_walls_and_the_stalls_are_gone():
    game = FakeGame()
    world = World(game, "harrowmere")
    kinds = {p.kind for p in world.props}
    assert "stall" not in kinds
    assert {"fountain", "bench", "banner_pole", "shutters", "door_arch", "cathedral_tower"} <= kinds
    # Brannoc's forge hearth stands back against the west wall of his forge: its slab, not the tile's edge.
    hearth = next(p for p in world.props if p.kind == "forge_hearth" and (p.tx, p.tz) == (3, 14))
    assert world.map[2, 14].thin
    assert hearth.x == pytest.approx(TileMap.center(3, 14)[0] - world.map.wall_inset(3, 14, -1, 0))
    assert world.map.wall_inset(3, 14, -1, 0) == pytest.approx(1.5)


def test_pells_shopfront_is_a_closed_wall_with_his_doorstep_free():
    world = World(FakeGame(), "harrowmere")
    assert not any(p.kind == "outside_stair" for p in world.props)  # no stair up to a loft door
    assert not world.blocked_tile(38, 14)  # the step outside Pell's door
    assert all(
        world.map[x, z].walkable and not world.blocked_tile(x, z) for x in (38, 39) for z in range(12, 17)
    )
    # The corner south of his door, where the sign hangs, closes the east face right up to the doorway.
    assert world.map.tile_at(75.75, 30.5).solid
    assert not world.map.tile_at(76.25, 30.5).solid  # the street outside it


def test_an_outside_stairs_flight_fills_the_tiles_it_climbs_over():
    """No map has one now, but an `outside_stair` is still a solid flight `run` tiles long."""
    world = World(FakeGame(), "harrowmere")
    stair = Prop(kind="outside_stair", x=0, z=0, y=0, tx=10, tz=32, props={"run": "2"}, key=None, yaw=0)
    assert stair_footprint(stair) == {(10, 32), (10, 33)}
    stair.props["flip"] = "true"
    assert stair_footprint(stair) == {(10, 32), (10, 31)}
    world.props.append(stair)
    assert world.blocked_tile(10, 31) and not world.blocked_tile(10, 34)


def _town_door(at=(37, 14)):
    """Harrowmere with you on the step outside Pell's door (a door arch at 37,14 facing east)."""
    game = FakeGame()
    world = World(game, "harrowmere")
    game.player.place(*TileMap.center(at[0] + 1, at[1]), math.pi, world.map)
    door = next(p for p in world.props if p.kind == "house_door" and (p.tx, p.tz) == at)
    return game, world, door


def _swing(world, seconds=1.0):
    for _ in range(round(seconds / 0.05)):
        world.update(0.05)


def test_house_doors_start_shut_and_bar_the_doorway():
    _game, world, door = _town_door()
    assert door.open_t == 0 and world.blocked_tile(37, 14)
    assert world.focus() is door
    # Every house's arch hangs a door; the cathedral's great door stands open, with none.
    arches = [p for p in world.props if p.kind == "door_arch"]
    doors = {(p.tx, p.tz) for p in world.props if p.kind == "house_door"}
    assert {(p.tx, p.tz) for p in arches if "rose" not in p.props} == doors
    assert all((p.tx, p.tz) not in doors for p in arches if "rose" in p.props)
    assert (
        len(doors) == 12
    )  # the forge, Corvane's hut, Pell's, Wren's, Tamsin's, the watch office, the chapel, five homes


def test_a_house_door_opens_lets_you_in_and_shuts_again():
    game, world, door = _town_door()
    assert world.swing_door(door) and "door" in game.sounds
    world.update(0.05)
    assert 0 < door.open_t < 1 and not world._interactable(door)  # not while it swings
    _swing(world)
    assert door.open_t == 1.0 and not world.blocked_tile(37, 14)
    assert world._interactable(door)
    assert world.swing_door(door)
    _swing(world)
    assert door.open_t == 0.0 and world.blocked_tile(37, 14)


def test_a_house_door_will_not_shut_on_you_and_is_shut_again_when_you_return():
    game, world, door = _town_door()
    world.swing_door(door)
    _swing(world)
    game.player.x, game.player.z = TileMap.center(37, 14)  # standing in the doorway
    assert not world.swing_door(door) and door.goal == 1.0
    assert not any(k.startswith("house_door") for k in game.flags)  # never saved
    again = World(game, "harrowmere")
    assert next(p for p in again.props if p.kind == "house_door" and (p.tx, p.tz) == (37, 14)).open_t == 0


def _close_from(spot, yaw):
    """Opens Pell's door, then stands you at `spot` facing `yaw` and shuts it with what the prompt
    offers there, the way a player does: interact on whatever `focus` finds."""
    game, world, door = _town_door()
    world.swing_door(door)
    _swing(world)
    p = game.player
    p.x, p.z, p.yaw = *spot, yaw
    assert world.focus() is door
    return game, world, door, world.swing_door(door)


@pytest.mark.parametrize(
    "spot, yaw",
    [
        ((76.13, 29.0), math.pi),  # stepped back out onto the step, a shoulder still over the sill
        ((76.6, 29.6), math.pi),  # on the step, off to one side
        ((73.85, 29.0), 0.0),  # just inside, having walked in and turned round
        ((73.4, 28.3), 0.0),  # inside, beside the jamb
    ],
)
def test_a_house_door_shuts_from_wherever_you_stand_beside_it(spot, yaw):
    game, world, door, shut = _close_from(spot, yaw)
    assert shut and door.goal == 0.0
    _swing(world)
    assert door.open_t == 0.0 and world.blocked_tile(37, 14)
    p = game.player
    assert not (74.0 - p.RADIUS < p.x < 76.0 + p.RADIUS and 28.0 - p.RADIUS < p.z < 30.0 + p.RADIUS)
    # Nothing left you wedged against the shut leaf: you walk away from it freely.
    x0, z0 = p.x, p.z
    p.yaw = yaw + math.pi
    p.walk(world.map, 1, 0, 0.1, blocked=world.blocked_tile)
    assert math.hypot(p.x - x0, p.z - z0) > 0.1


def test_a_house_door_still_will_not_shut_on_you_in_its_doorway():
    for spot in ((75.0, 29.0), (75.9, 28.2)):
        _game, _world, door, shut = _close_from(spot, math.pi)
        assert not shut and door.goal == 1.0


def test_a_struck_foe_glows_red():
    from ashen_vault.render.world_view import HIT_RED

    _, world = prison()
    lights = []

    class Gpu:
        def model_light(self, rgb):
            lights.append(tuple(rgb))

    world.view._model_light(Gpu(), 0, 1, 0, flash=True, tint=(0.45, 1.1, 0.3))
    assert lights == [HIT_RED]
    red, green, blue = HIT_RED
    assert red > max(green, blue) * 1.5  # red leads, without drowning the body's own look


def test_a_smashed_barrel_flings_its_pieces_out_then_settles_and_a_loaded_one_lies_settled():
    from ashen_vault.world.world import BREAK_TIME

    _game, world = prison()
    barrel = next(p for p in world.props if p.kind in ("barrel", "crate"))
    assert barrel.open_t == 0.0 and barrel.break_t == 1.0  # whole: nothing to animate
    world.break_prop(barrel)
    assert barrel.open_t == 1.0 and barrel.break_t == 0.0  # broken at once (loot, path, save)
    world.update(BREAK_TIME / 2)
    assert 0.0 < barrel.break_t < 1.0
    world.update(BREAK_TIME)
    assert barrel.break_t == 1.0
    # Loaded from a save that holds it broken: its wreck already lies still.
    _game, world = prison(flags={barrel.key})
    again = next(p for p in world.props if p.key == barrel.key)
    assert again.open_t == 1.0 and again.break_t == 1.0


def test_hollow_inmates_kneel_until_you_come_near_then_rise_and_come_for_you():
    game, world = prison(at=(21, 51))  # up in the gaol's shaft, far from the yards
    (inmate,) = [
        e for e in world.enemies if e.type.id == "hollow_inmate" and (e.x, e.z) == TileMap.center(19, 18)
    ]
    for _ in range(20):
        world.update(0.05)
    assert inmate.state == "idle"
    x, z = TileMap.center(19, 20)
    game.player.place(x, z, -math.pi / 2, world.map)
    for _ in range(20):
        world.update(0.05)
    assert inmate.state != "idle"


def test_the_west_cells_lever_raises_every_cell_front_at_once():
    _game, world = prison(at=(4, 16))
    gates = [p for p in world.props if p.kind == "gate" and p.props.get("lever") == "west_cells"]
    (lever,) = [p for p in world.props if p.kind == "lever" and p.props.get("id") == "west_cells"]
    assert len(gates) >= 4 and all(world.blocked_tile(g.tx, g.tz) for g in gates)
    world.pull_lever(lever)
    for _ in range(60):
        world.update(0.05)
    assert not any(world.blocked_tile(g.tx, g.tz) for g in gates)


def _swinging_doors(world):
    return [p for p in world.props if p.kind == "door" and doors.swings_away(p.props)]


def test_the_prison_has_no_wooden_doors_only_its_iron_cell_doors_and_two_boss_doors():
    """Every door in the prison is its strap-iron cell door, locked or not, but the two great doors to
    the Warden's and the Butcher's lairs, which keep their own."""
    _game, world = prison()
    found = [p for p in world.props if p.kind == "door"]
    bosses = {p.props["boss"] for p in found if p.props.get("boss")}
    assert bosses == {"boss_dead", "butcher_dead"}
    others = [p for p in found if not p.props.get("boss")]
    assert len(others) == 4  # the Keepers' Walk's, the Cell Key's, the south yard's and the chapel's
    assert all(p.props.get("model") == "cell" for p in others), [(p.tx, p.tz) for p in others]
    assert not any(doors.is_plain(p.props) for p in found)


@pytest.mark.parametrize("before", (-1, 1))
def test_every_cell_door_swings_open_away_from_whoever_opens_it(before):
    """Every cell door in the prison opens on its hinge toward the side you are not standing on: the
    side it was opened from is the world's to keep, and its leaf is drawn swung back that way."""
    from ashen_vault.render import bounds, world_view

    game, world = prison()
    swinging = _swinging_doors(world)
    assert len(swinging) == 4
    for door in swinging:
        x, z = (
            (door.x + before * TileMap.TILE, door.z)
            if door.axis == "x"
            else (door.x, door.z + before * TileMap.TILE)
        )
        game.player.x, game.player.z = x, z
        world.open_door(door)
        near = {("x", -1): "w", ("x", 1): "e", ("z", -1): "n", ("z", 1): "s"}[door.axis, before]
        assert door.open_t > 0 and door.opened_from == near
        assert doors.swings_toward(door.axis, door.opened_from) == doors.OPPOSITE[near]
        door.open_t = 1.0
        lo, hi = bounds.measure(lambda r, d=door: world_view._draw_door(world.view, r, d, 0.0))
        k = 0 if door.axis == "x" else 2  # the world axis it blocks: its leaf swings out along it
        away = (lo[k] < -1.2 and hi[k] < 0.4) if before > 0 else (hi[k] > 1.2 and lo[k] > -0.4)
        assert away, (door.tx, door.tz, lo, hi)


def test_only_the_unlocked_wooden_doors_are_plain():
    """Locked doors, boss doors and the other styles keep their own look and are not hinged as a plain
    door is; of those only a cell door swings away from whoever opens it too."""
    assert doors.is_plain({}) and doors.is_plain({"from": "n"}) and doors.is_plain({"model": "wood"})
    for props in ({"key": "cell_key"}, {"boss": "boss_dead"}, {"model": "cell"}, {"model": "iron"},
                  {"model": "grille"}, {"model": "stone"}, {"seal": "gate", "model": "sealed"}):  # fmt: skip
        assert not doors.is_plain(props)
        assert doors.swings_away(props) == (props.get("model") == "cell")
    assert doors.swings_away({}) and doors.swings_away({"key": "cell_key", "model": "cell"})


def test_a_door_found_open_swings_away_from_its_barred_side_or_a_set_way():
    """Loaded already open, nobody opened it just now: a one-way door could only have been opened from
    its barred side; any other swings its own fixed way."""
    assert doors.swings_toward("x", None) in ("e", "w") and doors.swings_toward("z", None) in ("n", "s")
    assert doors.swings_toward("z", "w") in ("n", "s")  # a side it has no face on: its own way
    _, world = prison()
    door = next(p for p in _swinging_doors(world) if "from" not in p.props)
    _, world = prison(flags=(door.key,))
    found = next(p for p in world.props if p.key == door.key)
    assert found.open_t == 1.0 and found.opened_from is None


@pytest.mark.parametrize("before", (-1, 1))
def test_a_cell_door_remembers_the_side_it_was_opened_from_across_a_reload(before):
    """The side a door was opened from is saved with it, so after a reload (or a trip out and back)
    its leaf still lies on the far side from where you stood, never flipped onto yours."""
    game, world = prison()
    door = next(p for p in _swinging_doors(world) if "from" not in p.props)
    x, z = (
        (door.x + before * TileMap.TILE, door.z)
        if door.axis == "x"
        else (door.x, door.z + before * TileMap.TILE)
    )
    game.player.x, game.player.z = x, z
    world.open_door(door)
    _, world = prison(flags=game.flags)
    found = next(p for p in world.props if p.key == door.key)
    assert found.open_t == 1.0 and found.opened_from == door.opened_from


def test_every_cell_door_stands_in_the_walls_own_brick_up_to_the_ceiling():
    """Each of the prison's cell doors, the Cell Key's among them, is framed and walled over in the brick
    of the walls round it, so it looks built into the prison, with no gap between its masonry and the
    ceiling; none of it is wood."""
    from ashen_vault.render import bounds, rig, world_view

    class _Texes:
        def __init__(self):
            self.texes = set()

        def to_matrix(self, m):
            return m

        def draw_part(self, _kind, _matrix, _rgb, tex="white", glow=False):
            self.texes.add(tex)

    _game, world = prison()
    cells = [p for p in world.props if p.kind == "door" and p.props.get("model") == "cell"]
    assert (29, 33) in {(p.tx, p.tz) for p in cells}  # the Cell Key's door
    for door in cells:
        tile = world.map[door.tx, door.tz]
        gpu = _Texes()
        world_view._draw_door(world.view, rig.Rig(gpu), door, 0.0)
        assert world_view._flank_tex(world, door) in gpu.texes, (door.tx, door.tz)
        assert not gpu.texes & {"door_wood", "wood_plank", "timber"}, (door.tx, door.tz)
        (_lo, hi) = bounds.measure(lambda r, d=door: world_view._draw_door(world.view, r, d, 0.0))
        assert hi[1] == pytest.approx(tile.ceil - tile.floor), (door.tx, door.tz)


def test_the_prisons_dead_gaolers_are_each_dressed_their_own_way():
    """No two of the gaolers the Butcher cut down wear the same coat in the same colour."""
    from ashen_vault.render import prison_models

    _game, world = prison()
    dresses = [
        prison_models.gaoler_dress(p.tx * 5 + p.tz * 7) for p in world.props if p.kind == "gaoler_remains"
    ]
    assert len(dresses) >= 8
    assert len({(d.coat, d.cloth) for d in dresses}) == len(dresses)
    assert {d.head for d in dresses} == set(prison_models.GAOLER_HEADS)


def test_the_ossuary_cells_are_crowded_with_stone_coffins():
    _game, world = prison()
    coffins = [p for p in world.props if p.kind == "sarcophagus" and 1 <= p.tx <= 7 and 13 <= p.tz <= 20]
    assert len(coffins) == 6
    for p in coffins:
        assert world.blocked_tile(p.tx, p.tz)


def test_roots_break_into_the_ossuary_cells_through_their_walls_and_ceiling():
    from ashen_vault.world.world import WALL_PROPS

    _game, world = prison()

    def cells(kind):
        return [p for p in world.props if p.kind == kind and 1 <= p.tx <= 7 and 13 <= p.tz <= 20]

    assert "wall_roots" in WALL_PROPS
    assert len(cells("roots")) >= 6
    wall = cells("wall_roots")
    assert len(wall) >= 5
    for p in wall:
        assert world.map.wall_yaw(p.tx, p.tz) is not None, (p.tx, p.tz)  # each creeps down a wall
        assert not world.blocked_tile(p.tx, p.tz)


def test_the_prisons_walls_are_its_own_banded_brick():
    _game, world = prison()
    walls = {world.map[tx, tz].wall_tex for tx in range(world.map.width) for tz in range(world.map.depth)}
    assert "prison_brick" in walls and "stone_brick" not in walls


THE_BREACH = (19, 49, 23, 53)  # the cave at the foot of the way in from the gaol yard


def test_the_iron_stair_fills_its_tile_and_the_one_it_climbs_over_to_the_wall():
    """The iron stair starts beside where you land and climbs back over the tile behind it, up through
    a hatch in the cave's roof against the wall: both tiles are solid, the way out of the cave to the
    great hall stays open, and its roof is low enough for the flight to reach."""
    _game, world = prison()
    (stair,) = [p for p in world.props if p.kind == "exit" and p.props.get("model") == "iron_stair"]
    behind = (stair.tx - round(math.cos(stair.yaw)), stair.tz - round(math.sin(stair.yaw)))
    assert world.blocked_tile(stair.tx, stair.tz) and world.blocked_tile(*behind)
    back = (behind[0] - round(math.cos(stair.yaw)), behind[1] - round(math.sin(stair.yaw)))
    assert world.map[back].solid  # its hatch is against the wall
    tile = world.map[stair.tx, stair.tz]
    assert 4 <= tile.ceil - tile.floor <= 6
    sx, sz = (int(v) for v in world.map.meta["start"][:2])
    assert not world.blocked_tile(sx, sz) and abs(sx - stair.tx) + abs(sz - stair.tz) == 1


def test_the_breach_is_walled_and_roofed_in_rock_hewn_by_picks():
    """The cave the gaolers cut under the yard is its own rock, not the prison's brick, on its walls,
    its floor's sides and its roof."""
    _game, world = prison()
    x0, z0, x1, z1 = THE_BREACH
    for tx in range(x0 - 1, x1 + 2):
        for tz in range(z0 - 1, z1 + 2):
            tile = world.map[tx, tz]
            assert tile.wall_tex == "hewn_rock", (tx, tz)  # a wall's face, or a floor's sides
            assert tile.solid or tile.ceil_tex == "hewn_rock", (tx, tz)


def test_roots_break_into_the_breach_low_through_its_walls_and_up_out_of_its_floor():
    """Under the town, the Breach's rock is broken by roots where they can be seen: heaved up out of the
    floor at the walls' feet and creeping down the walls from rents a few metres up, not 18 m away under
    its vault. None of them stands in the way."""
    from ashen_vault.world.world import STATIC_PROPS, WALL_PROPS

    _game, world = prison()
    cave = [p for p in world.props if _inside(THE_BREACH, p)]
    ground = [p for p in cave if p.kind == "ground_roots"]
    wall = [p for p in cave if p.kind == "wall_roots"]
    assert "ground_roots" in WALL_PROPS and "ground_roots" in STATIC_PROPS
    assert len(ground) >= 4 and len(wall) >= 3
    assert not [p for p in cave if p.kind == "roots"]  # they would hang out of sight
    for p in ground + wall:
        assert world.map.wall_yaw(p.tx, p.tz) is not None, (p.tx, p.tz)
        assert not world.blocked_tile(p.tx, p.tz), (p.tx, p.tz)
    for p in wall:
        assert float(p.props["rise"]) <= 4.0, (p.tx, p.tz)


def test_jonathan_is_named_without_a_the():
    """A man's own name takes no "The": "Jonathan, Royal Executioner rises", as "Mother Gnawl" does."""
    assert EnemyTypes.get("royal_executioner").called == "Jonathan, Royal Executioner"
