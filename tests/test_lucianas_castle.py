"""Luciana's Castle in the Verdant Hollow, played headless: its three puzzles, its foes and the Needle."""

import math
import os

import pytest

from ashen_vault import MAP_DIR
from ashen_vault.ai.enemy import Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.ai.spawns import spawn_enemies
from ashen_vault.player import weapons
from ashen_vault.player.items import Items
from ashen_vault.render.rig import Rig
from ashen_vault.world import castle_puzzles
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_prison_world import FakeGame

HOLLOW = "verdant_hollow"
MAPS = sorted(f.removesuffix(".map") for f in os.listdir(MAP_DIR) if f.endswith(".map"))


def castle(flags=()):
    game = FakeGame(flags)
    return game, World(game, HOLLOW)


def reload(game):
    """The same save, loaded again."""
    return castle(game.flags)


def props(world, kind, **having):
    return [p for p in world.props if p.kind == kind and all(p.props.get(k) == v for k, v in having.items())]


def stand_by(world, p, yaw=None):
    """Puts the player on the open tile nearest `p`, facing it."""
    m = world.map
    spots = [
        (dx, dz)
        for dx, dz in ((0, 1), (1, 0), (-1, 0), (0, -1))
        if m[p.tx + dx, p.tz + dz].walkable and not world.blocked_tile(p.tx + dx, p.tz + dz)
    ]
    dx, dz = spots[0]
    x, z = TileMap.center(p.tx + dx, p.tz + dz)
    world.player.place(x, z, math.atan2(-dz, -dx) if yaw is None else yaw, m)


def scorch(world, p):
    """Pyre's gout of fire, from beside `p`."""
    stand_by(world, p)
    world.flame_cone(3.0, lambda e: None)


def run(world, seconds=3.0):
    for _ in range(round(seconds / 0.05)):
        world.update(0.05)


# --- The Three Hearths


def hearths(world):
    return props(world, "brazier", seal="grand_stair")


def silk(world):
    return props(world, "secret_wall", seal="grand_stair")


def test_fire_alone_will_not_clear_the_silk_on_the_grand_stair():
    game, world = castle()
    assert len(silk(world)) == 3 and len(hearths(world)) == 3
    scorch(world, silk(world)[1])
    assert all(world.blocked_tile(p.tx, p.tz) for p in silk(world))
    assert "too thick" in game.messages[-1]
    assert len(game.messages) == 1  # said once, though the gout washes over all three


@pytest.mark.parametrize("order", [(0, 1, 2), (2, 0, 1), (1, 2, 0)])
def test_the_silk_burns_away_once_all_three_hearths_are_lit_in_any_order(order):
    game, world = castle()
    for i in order[:2]:
        scorch(world, hearths(world)[i])
        assert all(world.blocked_tile(p.tx, p.tz) for p in silk(world))
    assert "2 of 3" in game.messages[-1]
    scorch(world, hearths(world)[order[2]])
    assert not any(world.blocked_tile(p.tx, p.tz) for p in silk(world))


def test_lit_hearths_and_the_open_stair_survive_a_save():
    game, world = castle()
    scorch(world, hearths(world)[0])
    _game, again = reload(game)
    assert [again.is_lit(p) for p in hearths(again)] == [True, False, False]
    for p in hearths(world)[1:]:
        scorch(world, p)
    _game, again = reload(game)
    assert not any(again.blocked_tile(p.tx, p.tz) for p in silk(again))


# --- The Threads


def strands(world):
    """(the strand that holds the counterweight, the others)."""
    weight = props(world, "counterweight")[0]
    to = f"{weight.tx},{weight.tz}"
    every = props(world, "silk_strand")
    return next(p for p in every if p.props["to"] == to), [p for p in every if p.props["to"] != to]


def portcullis(world):
    return props(world, "gate")[0]


def test_the_right_thread_drops_the_weight_and_raises_the_portcullis():
    game, world = castle()
    right, _wrong = strands(world)
    gate = portcullis(world)
    assert world.blocked_tile(gate.tx, gate.tz)
    scorch(world, right)
    run(world)
    assert not world.blocked_tile(gate.tx, gate.tz)
    assert not any(e.type.id == "loom_brood" for e in world.enemies)
    _game, again = reload(game)
    assert not again.blocked_tile(gate.tx, gate.tz)


def test_every_wrong_thread_drops_brood_once_and_the_right_one_still_works():
    game, world = castle()
    world.enemies = []
    right, wrong = strands(world)
    assert len(wrong) == 3
    for n, p in enumerate(wrong, start=1):
        scorch(world, p)
        assert sum(e.type.id == "loom_brood" for e in world.enemies) == 2 * n
        scorch(world, p)  # burnt through: nothing more comes of it
        assert len(world.enemies) == 2 * n
    gate = portcullis(world)
    assert world.blocked_tile(gate.tx, gate.tz)
    game, world = reload(game)
    right, wrong = strands(world)
    assert all(p.open_t == 1.0 for p in wrong) and right.open_t == 0
    scorch(world, right)
    run(world)
    assert not world.blocked_tile(gate.tx, gate.tz)


def test_one_burst_of_fire_parts_one_thread():
    for p in props(castle()[1], "silk_strand"):
        _game, world = castle()
        scorch(world, next(q for q in world.props if q.key == p.key))
        assert [q.key for q in props(world, "silk_strand") if q.open_t > 0] == [p.key]


@pytest.mark.parametrize(("at", "yaw"), [((41, 13), math.pi / 2), ((33, 22), -math.pi / 2)])
def test_fire_lights_nothing_through_a_wall(at, yaw):
    """The gallery's candles hang behind the backyard's south wall, and the thread room lies behind the
    chapel's north one: fire in one room leaves the next alone."""
    game, world = castle()
    world.player.place(*TileMap.center(*at), yaw, world.map)
    before, said = set(game.flags), list(game.messages)
    world.flame_cone(3.2, lambda e: None)
    assert (game.flags, game.messages) == (before, said)


def test_a_flame_bolt_parts_the_thread_it_is_aimed_at():
    _game, world = castle()
    world.enemies = []
    right, _wrong = strands(world)
    x, z = TileMap.center(
        right.tx + round(math.cos(right.yaw)) * 2, right.tz + round(math.sin(right.yaw)) * 2
    )
    world.player.place(x, z, math.atan2(right.z - z, right.x - x), world.map)
    world.fire_bolt(5)
    run(world, 1.5)
    assert right.open_t > 0


# --- The Line of Monarchs

REIGNS = ["The Founder", "The Bridge King", "The Widow Queen", "The Bell King", "Queen Luciana"]


def portrait(world, title):
    return props(world, "royal_portrait", title=title)[0]


def treasury(world):
    return props(world, "secret_wall", line="monarchs")[0]


def test_candles_lit_in_order_of_reign_open_the_treasury_for_good():
    game, world = castle()
    wall = treasury(world)
    for title in REIGNS:
        assert world.blocked_tile(wall.tx, wall.tz)
        scorch(world, portrait(world, title))
    assert not world.blocked_tile(wall.tx, wall.tz)
    _game, again = reload(game)
    assert not again.blocked_tile(wall.tx, wall.tz)
    assert all(again.candle_lit(portrait(again, t)) for t in REIGNS)


@pytest.mark.parametrize("lit", [1, 2, 3, 4])
def test_a_candle_out_of_turn_snuffs_them_all_and_the_line_can_be_begun_again(lit):
    game, world = castle()
    if lit < 4:
        for title in REIGNS[:lit]:
            scorch(world, portrait(world, title))
        scorch(world, portrait(world, REIGNS[lit + 1]))
    else:
        scorch(world, portrait(world, REIGNS[-1]))
    assert not any(world.candle_lit(portrait(world, t)) for t in REIGNS)
    game, world = reload(game)
    for title in REIGNS:
        scorch(world, portrait(world, title))
    wall = treasury(world)
    assert not world.blocked_tile(wall.tx, wall.tz)


def test_no_blade_opens_the_latched_wall():
    _game, world = castle()
    wall = treasury(world)
    stand_by(world, wall)
    assert wall not in world.strike_props(4.0, cone=-1)


def test_the_portraits_hang_out_of_order_and_the_sergeants_note_gives_the_order():
    _game, world = castle()
    hung = [p.props["title"] for p in sorted(props(world, "royal_portrait"), key=lambda p: p.tx)]
    assert sorted(hung) == sorted(REIGNS) and hung != REIGNS and hung != REIGNS[::-1]
    (note,) = props(world, "watchman_remains", title="The sergeant's note")
    words = note.props["read"].lower()
    places = [
        words.index(w) for w in ("the founder", "the bridge", "the widow", "the bell", "she comes last")
    ]
    assert places == sorted(places)


def test_every_puzzle_of_fire_and_silk_on_every_map_is_whole():
    """Each thread holds something up, each weight has its gate, each seal its hearths and silk, and each
    line of portraits its wall and one reign apiece."""
    for world in (World(FakeGame(), name) for name in MAPS):
        for p in props(world, "silk_strand"):
            held = castle_puzzles.load(world.props, p)
            if held.kind == "counterweight":
                assert props(world, "gate", lever=held.props["lever"])
        for web in (p for p in props(world, "secret_wall") if "seal" in p.props):
            assert castle_puzzles.hearths(world.props, web.props["seal"])
        for line in {p.props["line"] for p in props(world, "royal_portrait")}:
            reigns = [int(p.props["reign"]) for p in castle_puzzles.portraits(world.props, line)]
            assert reigns == list(range(1, len(reigns) + 1))
            assert props(world, "secret_wall", line=line)


# --- what can be read


def test_notes_and_bodies_can_be_read_as_often_as_you_like():
    _game, world = castle()
    readable = [p for p in world.props if "read" in p.props]
    patrol = [p for p in readable if p.kind in ("watchman_remains", "silk_watchman")]
    assert len(patrol) == 5, "the Green Patrol's five"
    for p in readable:
        stand_by(world, p)
        assert world.focus() is p, p.props.get("title")
        assert world.focus() is p


def test_what_is_read_fits_its_box():
    from ashen_vault.ui import hud

    width = hud.DIALOGUE_W - 2 * hud.PANEL_PAD
    for p in (p for name in MAPS for p in World(FakeGame(), name).props):
        for line in p.props.get("read", "").split("|"):
            assert len(hud.wrap(line, width)) <= 2, line


# --- its foes


def lone(type_id, at=(46, 25)):
    """The castle with one foe, hung or stood at the tile `at`, and the player three tiles off."""
    game, world = castle()
    world.enemies = []
    spec = next(e for e in spawn_enemies(world.map, set()) if e.type.id == type_id)
    foe = Enemy(spec.type, *TileMap.center(*at), yaw=0.0)
    world.enemies.append(foe)
    x, z = TileMap.center(at[0] + 3, at[1])
    world.player.place(x, z, math.pi, world.map)
    return game, world, foe


def test_a_rafter_spider_waits_overhead_and_drops_when_you_pass_under():
    _game, world, spider = lone("rafter_spider")
    floor = world.map.floor_at(spider.x, spider.z)
    run(world, 2.0)
    assert spider.hanging and world.enemy_y(spider) - floor > 3.0, "it has not stirred"
    assert spider not in world.melee_targets(9.0), "out of a blade's reach"
    x, z = TileMap.center(47, 25)
    world.player.place(x, z, math.pi, world.map)
    run(world, 1.0)
    assert not spider.hanging and world.enemy_y(spider) == floor
    assert spider in world.melee_targets(9.0, cone=-1)


def test_a_rafter_spider_shot_off_its_thread_falls_and_fights():
    _game, world, spider = lone("rafter_spider")
    spider.take_hit(5)
    run(world, 1.0)
    assert spider.alt == 0 and spider.state not in ("hanging", "dropping", "idle")


def test_a_rafter_spider_slain_on_its_thread_falls_to_the_floor():
    _game, world, spider = lone("rafter_spider")
    spider.take_hit(99)
    run(world, 1.0)
    assert not spider.alive and spider.alt == 0


def test_every_rafter_spider_hangs_clear_of_your_head_and_under_its_ceiling():
    for world in (World(FakeGame(), name) for name in MAPS):
        for e in (e for e in world.enemies if e.type.hang):
            tile = world.map.tile_at(e.x, e.z)
            assert tile.floor + 2.0 <= world.enemy_y(e) <= tile.ceil - e.type.tall


def test_a_silk_spinners_web_slows_you():
    game, world, spinner = lone("silk_spinner")
    for _ in range(120):
        world.update(0.05)
        if world.player.webbed_t > 0:
            break
    assert world.player.webbed_t > 0 and "Sticky silk binds your legs!" in game.messages
    assert math.dist((spinner.x, spinner.z), (world.player.x, world.player.z)) > 3.0, "it keeps its distance"


@pytest.mark.parametrize("gap", [2.2, 3.0, 3.8])
def test_a_silk_spinner_backs_away_from_you_before_it_spits(gap):
    _game, world, spinner = lone("silk_spinner")
    player = world.player
    player.place(spinner.x + gap, spinner.z, math.pi, world.map)
    spinner.alert()
    run(world, 4.0)
    assert math.dist((spinner.x, spinner.z), (player.x, player.z)) >= 3.9


def test_a_cornered_silk_spinner_still_spits():
    _game, world, spinner = lone("silk_spinner", at=(43, 25))
    world.player.place(spinner.x + 3.0, spinner.z, math.pi, world.map)
    spinner.alert()
    for _ in range(160):
        world.update(0.05)
        if world.player.webbed_t > 0:
            break
    assert world.player.webbed_t > 0


def test_the_castles_spiders_number_a_dozen_or_so_and_fear_fire():
    _game, world = castle()
    kinds = [e.type for e in world.enemies if e.type.id in ("rafter_spider", "silk_spinner")]
    assert 12 <= len(kinds) <= 14
    assert {t.id for t in kinds} == {"rafter_spider", "silk_spinner"}
    assert all(t.flammable for t in kinds)


def test_the_queen_keeps_the_loom_mothers_stats_under_her_own_name():
    _game, world = castle()
    queen = next(e for e in world.enemies if e.type.boss)
    t = queen.type
    assert (t.id, t.dead_flag, t.drop, t.brood) == (
        "loom_mother",
        "spider_dead",
        "verdant_sigil",
        "loom_brood",
    )
    assert (t.hp, t.damage, t.poise, t.moves) == (240, 19, 16, ("sweep", "web", "pounce"))
    assert t.called == "Luciana, the Loom Mother"


# --- Luciana's Needle


def test_the_needle_thrusts_quickly_and_reaches_further_than_any_plain_sword():
    needle, sword = Items.get("lucianas_needle"), Items.get("rusted_sword")
    moves = weapons.moveset(needle)
    assert {moves[k].motion for k in (weapons.LIGHT, weapons.HEAVY)} == {"stab", "thrust"}
    assert needle.reach > Items.get("bastard_sword").reach
    assert weapons.tempo(needle) < weapons.tempo(sword)


def test_its_wounds_open_after_a_few_blows_and_only_flesh_bleeds():
    (kind, amount), *_ = Items.get("lucianas_needle").inflicts
    assert kind == "bleed"
    rat = Enemy(EnemyTypes.get("giant_rat"), 0, 0)
    bursts = [rat.wound(amount) for _ in range(4)]
    assert bursts[:3] == [0, 0, 0] and bursts[3] > 0
    bones = Enemy(EnemyTypes.get("bone_walker"), 0, 0)
    assert not any(bones.wound(amount) for _ in range(12))


def test_the_needles_blows_make_a_foe_bleed():
    from ashen_vault.game import Game

    _fake, world, spider = lone("silk_spinner")
    spider.hp = 1000
    game = Game.__new__(Game)
    game.world, game.player, game.messages = world, world.player, []
    game.message, game.sfx = game.messages.append, lambda *_a, **_kw: None
    hits = []
    game.damage_enemy = lambda e, dmg, *_a, **kw: hits.append((dmg, kw))
    needle = Items.get("lucianas_needle")
    world.player.place(spider.x + 1.5, spider.z, math.pi, world.map)
    for _ in range(4):
        assert game._strike(needle, weapons.attack(needle, weapons.LIGHT)) == [spider]
    assert game.messages == ["The Silk Spinner bleeds!"]
    assert hits[-1][1] == {"stagger": False} and hits[-1][0] >= 5 and len(hits) == 5


def test_a_wound_left_alone_closes():
    _game, _world, spider = lone("rafter_spider")
    spider.wound(60)
    for _ in range(300):
        spider.update(0.05, _world)
    assert spider.bleed == 0


# --- how it is drawn


class _Parts:
    def __init__(self):
        self.drawn = []

    @staticmethod
    def to_matrix(m):
        return tuple(m)

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        self.drawn.append((kind, m, glow))


def drawn(world, p):
    gpu = _Parts()
    rig = Rig(gpu)
    with rig.entity(p.x, p.y, p.z, p.yaw):
        world.view._draw_prop(rig, p)
    return gpu.drawn


def test_each_thread_is_drawn_from_its_wall_to_the_load_it_holds():
    """What you trace with your eyes is what will fall: each thread's parts end over its own load."""
    _game, world = castle()
    for p in props(world, "silk_strand"):
        tx, tz = (int(v) for v in p.props["to"].split(","))
        lx, lz = TileMap.center(tx, tz)
        at = [(m[3], m[11]) for _, m, _ in drawn(world, p)]
        assert min(math.dist(a, (lx, lz)) for a in at) < 0.1
        assert min(math.dist(a, (p.x, p.z)) for a in at) < 1.1


def test_a_lit_portraits_candle_burns_and_a_parted_thread_is_gone():
    _game, world = castle()
    founder = portrait(world, "The Founder")
    assert not any(glow for *_, glow in drawn(world, founder))
    scorch(world, founder)
    assert any(glow for *_, glow in drawn(world, founder))
    right, _ = strands(world)
    before = len(drawn(world, right))
    scorch(world, right)
    run(world)
    assert len(drawn(world, right)) < before / 3
