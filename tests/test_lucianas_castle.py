"""Luciana's Castle in the Verdant Hollow, played headless: its three puzzles, its foes and the Needle."""

import math
import os

import pytest

from ashen_vault import MAP_DIR
from ashen_vault import game as game_mod
from ashen_vault.ai.enemy import Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.ai.spawns import spawn_enemies
from ashen_vault.player import weapons
from ashen_vault.player.items import Items
from ashen_vault.render import (
    bounds,
    loom_chambers,
    loom_doors,
    loom_dressing,
    loom_models,
    loom_quarters,
    loom_workrooms,
    models,
    texture_gen,
    verdant_models,
    world_view,
)
from ashen_vault.render.mesh_builder import MeshBuilder
from ashen_vault.render.rig import Rig
from ashen_vault.world import castle_puzzles, collision, ramparts
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import LANDMARKS, STATIC_PROPS, World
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


def test_the_three_hearths_are_gilt_braziers_the_size_of_the_plain_one():
    _game, world = castle()
    assert {p.props.get("model") for p in hearths(world)} == {"noble"}
    assert world_view.BRAZIERS["noble"] is loom_dressing.noble_brazier
    assert not props(world, "brazier", model="noble", seal=None), "only the hearths of the puzzle"
    for lit in (False, True):
        plain = bounds.measure(lambda r, lit=lit: models.brazier(r, 0.4, lit=lit))
        lo, hi = bounds.measure(lambda r, lit=lit: loom_dressing.noble_brazier(r, 0.4, lit))
        assert lo[1] >= -0.01 and max(-lo[0], hi[0], -lo[2], hi[2]) < 0.5
        assert plain[1][1] - 0.05 < hi[1] < plain[1][1] + 0.3, "its fire burns where the plain one's does"


# --- The Threads


def strands(world):
    """(the strand that holds the counterweight, the others)."""
    weight = props(world, "counterweight")[0]
    to = f"{weight.tx},{weight.tz}"
    every = props(world, "silk_strand")
    return next(p for p in every if p.props["to"] == to), [p for p in every if p.props["to"] != to]


def queens_door(world):
    return props(world, "door", boss="spider_dead")[0]


def test_the_right_thread_drops_the_weight_and_unbolts_the_queens_door():
    game, world = castle()
    right, _wrong = strands(world)
    door = queens_door(world)
    assert world.bolted(door) and not props(world, "gate", lever=door.props["lever"])
    scorch(world, right)
    run(world)
    assert not world.bolted(door)
    assert door.open_t == 0, "unbolted, but yours to open"
    assert not any(e.type.id == "loom_brood" for e in world.enemies)
    _game, again = reload(game)
    assert not again.bolted(queens_door(again))


def test_a_bolted_door_will_not_open_until_its_thread_is_burnt():
    game, world = castle()
    game.world, game.player = world, world.player
    door = queens_door(world)
    game_mod.Game._open_door(game, door)
    assert door.open_t == 0 and game.messages[-1] == game_mod.DOOR_BOLTED
    scorch(world, strands(world)[0])
    game_mod.Game._open_door(game, door)
    assert door.open_t > 0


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
    assert world.bolted(queens_door(world))
    game, world = reload(game)
    right, wrong = strands(world)
    assert all(p.open_t == 1.0 for p in wrong) and right.open_t == 0
    scorch(world, right)
    run(world)
    assert not world.bolted(queens_door(world))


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

REIGNS = ["The Founder", "The Founder's House", "The Widow Queen", "Queen Luciana"]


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


@pytest.mark.parametrize("lit", [1, 2, 3])
def test_a_candle_out_of_turn_snuffs_them_all_and_the_line_can_be_begun_again(lit):
    game, world = castle()
    if lit < 3:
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
    places = [words.index(w) for w in ("the founder", "his house", "the widow", "she comes last")]
    assert places == sorted(places)


def test_every_puzzle_of_fire_and_silk_on_every_map_is_whole():
    """Each thread holds something up, each weight has its door, each seal its hearths and silk, and each
    line of portraits its wall and one reign apiece."""
    for world in (World(FakeGame(), name) for name in MAPS):
        for p in props(world, "silk_strand"):
            held = castle_puzzles.load(world.props, p)
            if held.kind == "counterweight":
                assert props(world, "door", lever=held.props["lever"])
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
    assert len(patrol) == 7, "the Green Patrol's five, and the two who stole from the castle"
    assert sum("loot" in p.props for p in patrol) == 2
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


# --- its pictures, doors, webs and dead roses

HALL = {(tx, tz) for tx in range(43, 54) for tz in range(19, 27)}


def test_five_great_pictures_hang_in_the_great_hall_between_their_candles():
    """Each a picture of its own, whole on solid wall, clear of every doorway, under the ceiling and over
    your head's height at the crown; the queen's faces you as you come in."""
    _game, world = castle()
    m = world.map
    pictures = props(world, "great_painting")
    assert len(pictures) == 5 and {(p.tx, p.tz) for p in pictures} <= HALL
    assert {p.props["style"] for p in pictures} == set(texture_gen.PAINTINGS)
    for p in pictures:
        back = (-round(math.cos(p.yaw)), -round(math.sin(p.yaw)))
        for i in (-1, 0, 1):
            assert m[p.tx + back[0] + i * back[1], p.tz + back[1] + i * back[0]].solid
        style = p.props["style"]
        for seed in range(5):  # however it has slipped
            lo, hi = bounds.measure(
                lambda r, style=style, seed=seed: loom_dressing.great_painting(r, seed, style)
            )
            assert max(-lo[2], hi[2]) < 3.0 and lo[0] >= -1.1
            tile = m[p.tx, p.tz]
            assert hi[1] + float(p.props["rise"]) < tile.ceil - tile.floor
    lights = [li for li in MeshBuilder.lights_for(m) if (li.x // 2, li.z // 2) in HALL]
    for p in pictures:
        assert any(math.dist((li.x, li.z), (p.x, p.z)) < 1.2 for li in lights), p.props["style"]
    (queen,) = props(world, "great_painting", style="queen")
    assert math.sin(queen.yaw) == pytest.approx(1) and abs(queen.tx - 48) <= 1


def test_only_the_candles_by_a_great_picture_move():
    _game, world = castle()
    (queen,) = props(world, "great_painting", style="queen")
    assert "great_painting" in STATIC_PROPS
    assert not any(glow for *_, glow in drawn(world, queen))  # old oils, never lit from behind

    def flames(t):
        gpu = _Parts()
        loom_dressing.painting_flames(Rig(gpu), t)
        return gpu.drawn

    assert flames(0.0) != flames(0.4) and all(glow for *_, glow in flames(0.0))


@pytest.mark.parametrize("design", list(texture_gen.CANVASES))
def test_a_picture_covers_its_canvas_in_sober_colours(design):
    canvas = [texture_gen.loom_painting(design, *at) for at in texture_gen.CANVASES[design].tiles]
    texels = [tuple(tex[i : i + 4]) for tex in canvas for i in range(0, len(tex), 4)]
    assert all(a == 255 for *_, a in texels)
    assert len(set(texels)) > 400, "a picture, not a plain ground"
    assert sum(max(c[:3]) - min(c[:3]) for c in texels) / len(texels) < 80


def test_every_picture_in_the_castle_is_a_painted_canvas():
    """The monarchs, the gallery's pictures and the little portraits are oils as the hall's are."""
    _game, world = castle()
    shown = set()
    for kind in ("royal_portrait", "gallery_painting", "little_portraits"):
        for p in props(world, kind):
            gpu, seen = _Parts(), set()
            gpu.draw_part = lambda *_a, tex="white", glow=False, seen=seen: seen.add(tex)
            rig = Rig(gpu)
            with rig.entity(p.x, p.y, p.z, p.yaw):
                world.view._draw_prop(rig, p)
            pictures = {t.removeprefix("loom_painting_")[:-3] for t in seen if t.startswith("loom_painting_")}
            assert pictures, kind
            shown |= pictures
    assert shown == {*texture_gen.MONARCHS, *texture_gen.GALLERY, *texture_gen.LITTLE}


def test_the_gallerys_pictures_hang_whole_on_solid_wall_clear_of_each_other():
    _game, world = castle()
    m = world.map
    hung = [*props(world, "royal_portrait"), *props(world, "gallery_painting")]
    assert len(props(world, "gallery_painting")) == 4
    for p in hung:
        dz = -round(math.sin(p.yaw))
        tile = m[p.tx, p.tz]
        lo, hi = bounds.measure(
            (lambda r, p=p: loom_dressing.gallery_painting(r, 2, p.props["style"]))
            if p.kind == "gallery_painting"
            else (lambda r, p=p: loom_dressing.royal_portrait(r, int(p.props["reign"]), True, 0.0))
        )
        assert hi[1] < tile.ceil - tile.floor and lo[0] > -1.1 and hi[0] < -0.5
        half = max(-lo[2], hi[2])
        for i in (-1, 0, 1) if half > 1 else (0,):
            assert m[p.tx + i, p.tz + dz].solid, (p.kind, p.tx + i)
        assert not [q for q in hung if q is not p and q.tz == p.tz and abs(q.tx - p.tx) * 2 < 2 * half]


# --- the bedchamber and the laboratory's moss

CHAMBER = {(tx, tz) for tx in range(57, 62) for tz in range(9, 14)}


def test_the_queens_bedchamber_is_a_great_room_with_its_bed_at_the_far_end():
    _game, world = castle()
    m = world.map
    assert all(m[at].walkable for at in CHAMBER)
    rim = {(tx, tz) for tx in range(56, 63) for tz in range(8, 15)} - CHAMBER
    assert {at for at in rim if m[at].walkable} == {(59, 14), (60, 14), (61, 14)}, "one way in"
    (bed,), (bench,), (carpet,) = (props(world, k) for k in ("noble_bed", "bed_bench", "royal_carpet"))
    assert (bed.tx, bed.tz) == (59, 9) and math.sin(bed.yaw) == pytest.approx(1)
    assert (bench.tx, bench.tz) == (59, 10)
    assert world.blocked_tile(59, 9) and world.blocked_tile(59, 10)
    assert not world.blocked_tile(carpet.tx, carpet.tz), "you walk on it"
    assert len(props(world, "little_portraits")) == 3
    assert not [p for p in props(world, "bed") if p.tz < 31]


def test_you_can_walk_round_the_bedchamber_to_both_sides_of_the_bed():
    _game, world = castle()
    seen, todo = set(), [(60, 15)]
    while todo:
        at = todo.pop()
        if at in seen or not world.map[at].walkable or world.blocked_tile(*at):
            continue
        seen.add(at)
        todo += [(at[0] + dx, at[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    assert {(58, 10), (60, 10), (57, 9), (61, 9)} <= seen


def test_the_bedchambers_furniture_keeps_to_its_place():
    tile = {
        "dressing_table": loom_chambers.dressing_table,
        "noble_wardrobe": loom_chambers.noble_wardrobe,
        "little_portraits": loom_chambers.little_portraits,
        "moss_shelf": loom_workrooms.moss_shelf,
        "bed_bench": loom_chambers.bed_bench,
    }
    for kind, model in tile.items():
        for seed in range(4):
            lo, hi = bounds.measure(lambda r, s=seed, m=model: m(r, s))
            assert lo[0] > -1.06 and hi[0] < 1.0 and max(-lo[2], hi[2]) < 1.1 and lo[1] > -0.02, kind
    lo, hi = bounds.measure(lambda r: loom_chambers.noble_bed(r, 0))
    assert lo[0] > -1.06 and max(-lo[2], hi[2]) < 1.1
    bench_lo, _ = bounds.measure(lambda r: loom_chambers.bed_bench(r, 0))
    assert hi[0] < 2 + bench_lo[0], "the bench stands clear of the bed's foot"
    lo, hi = bounds.measure(lambda r: loom_chambers.royal_carpet(r, 0))
    assert hi[1] < 0.09 and hi[0] < 3.0 and hi[2] < 3.0


def test_no_little_portrait_hangs_twice_in_the_castle():
    _game, world = castle()
    hung = [
        d for p in props(world, "little_portraits") for *_, d in loom_chambers.LITTLE_HANGS[p.props["style"]]
    ]
    assert len(hung) == 12 and sorted(hung) == sorted(texture_gen.LITTLE)


# --- the laboratory, the sewing hall and the little altar

LABORATORY = {(tx, tz) for tx in range(55, 60) for tz in range(25, 30)}
WING = {(tx, tz) for tx in range(51, 55) for tz in (28, 29)} | {(54, 27)}
SEWING_HALL = {(tx, tz) for tx in range(33, 42) for tz in range(26, 30)}


def test_the_laboratory_has_a_wing_of_tubes_and_one_way_in():
    _game, world = castle()
    m = world.map
    room = LABORATORY | WING
    assert all(m[at].walkable for at in room)
    beside = {(tx + dx, tz + dz) for tx, tz in room for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))} - room
    assert {at for at in beside if m[at].walkable} == {(60, 28)}, "the stair, and no other way"
    tubes = props(world, "specimen_tube")
    assert {p.props.get("style", "curled") for p in tubes} == set(loom_workrooms.TUBE_STYLES)
    for p in tubes:
        assert (p.tx, p.tz) in room and world.blocked_tile(p.tx, p.tz)
    clear = {(tx, 28) for tx in range(52, 60)}
    assert not any(world.blocked_tile(*at) for at in clear), "you can walk the length of it"


@pytest.mark.parametrize("style", loom_workrooms.TUBE_STYLES)
def test_a_specimen_tube_stands_in_its_tile_up_to_the_ceiling(style):
    for seed in range(6):
        lo, hi = bounds.measure(lambda r, s=seed: loom_workrooms.specimen_tube(r, s, style, 4.6))
        assert lo[0] > -1 and hi[0] < 1.15 and max(-lo[2], hi[2]) < 1 and lo[1] > -0.1, seed
        assert 4.4 < hi[1] < 4.65


def test_the_moss_lies_low_on_its_trays_and_hangs_in_no_strands():
    """It is one mat to a tray: nothing that glows stands up off it or dangles below its edge."""
    gpu = _Parts()
    loom_workrooms.moss_shelf(Rig(gpu), 3)
    for kind, m, glow in gpu.drawn:
        high = math.hypot(*m[4:7])  # the part's own height: the Y row of its matrix
        assert not glow or (kind in ("cube", "sphere") and high < 0.3)
    mats = [tuple(texture_gen.moss_fringe()[i : i + 4]) for i in range(0, 64 * 64 * 4, 4)]
    assert all(a == 255 for *_, a in mats[-64:]) and all(a == 0 for *_, a in mats[:64])


def test_the_sewing_hall_is_laid_out_round_the_gown():
    _game, world = castle()
    (gown,) = props(world, "gown_stand")
    assert (gown.tx, gown.tz) in SEWING_HALL and "eight sleeves" in gown.props["read"]
    for kind in ("great_loom", "spinning_wheel", "cutting_table", "cloth_shelves", "dress_form"):
        assert {(p.tx, p.tz) for p in props(world, kind)} <= SEWING_HALL and props(world, kind), kind
    round_it = {(gown.tx + dx, gown.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1))}
    assert not any(world.blocked_tile(*at) for at in round_it)


def test_the_workrooms_furniture_keeps_to_its_place():
    models_ = {
        "pinned_spider": loom_workrooms.pinned_spider,
        "great_loom": loom_workrooms.great_loom,
        "gown_stand": loom_workrooms.gown_stand,
        "spinning_wheel": loom_workrooms.spinning_wheel,
        "cutting_table": loom_workrooms.cutting_table,
        "cloth_shelves": loom_workrooms.cloth_shelves,
        "lyra_shrine": loom_workrooms.lyra_shrine,
        **{s: (lambda r, n, s=s: loom_workrooms.dress_form(r, n, s)) for s in loom_workrooms.DRESS_STYLES},
    }
    for kind, model in models_.items():
        for seed in range(4):
            lo, hi = bounds.measure(lambda r, s=seed, m=model: m(r, s))
            assert lo[0] > -1.06 and hi[0] < 1.06 and max(-lo[2], hi[2]) < 1.06 and lo[1] > -0.05, kind
            assert hi[1] < 4.5, kind


def test_a_little_altar_to_lyra_stands_at_the_end_of_the_chapel_with_its_candles_lit():
    _game, world = castle()
    (altar,) = props(world, "lyra_shrine")
    assert (altar.tx, altar.tz) == (33, 23) and math.cos(altar.yaw) == pytest.approx(1)
    assert world.map[32, 23].solid
    stand_by(world, altar)
    assert world.focus() is altar, "read from beside it, for the cold hearth stands before it"

    def flames(t):
        gpu = _Parts()
        loom_workrooms.shrine_flames(Rig(gpu), t)
        return gpu.drawn

    assert flames(0.0) != flames(0.4) and "lyra_shrine" in STATIC_PROPS


def moss_shelf(world):
    return props(world, "moss_shelf")[0]


def test_the_laboratorys_shelf_gives_one_blue_moss_whenever_you_have_none():
    _game, world = castle()
    shelf, pack = moss_shelf(world), world.player.inventory
    stand_by(world, shelf)
    assert world.focus() is shelf
    for _ in range(5):  # it never runs out
        assert world.pick_shelf(shelf) == "blue_moss" and pack.count("blue_moss") == 1
        assert world.pick_shelf(shelf) is None and pack.count("blue_moss") == 1
        pack.remove("blue_moss")
    pack.add("blue_moss", 3)
    assert world.pick_shelf(shelf) is None and pack.count("blue_moss") == 3


def test_taking_the_moss_says_so_and_leaves_no_mark_on_the_save():
    from ashen_vault.game import Game

    fake, world = castle()
    game = Game.__new__(Game)
    game.world, game.player, game.messages, game.flags = world, world.player, [], fake.flags
    game.message, game.sfx = game.messages.append, lambda *_a, **_kw: None
    before = set(fake.flags)
    stand_by(world, moss_shelf(world))
    game._interact()
    game._interact()
    assert "Obtained {Blue Moss}" in game.messages[0] and "still carry {Blue Moss}" in game.messages[1]
    assert fake.flags == before and world.player.inventory.count("blue_moss") == 1


def test_one_moss_pays_for_a_spell_of_fire_and_the_shelf_needs_none_to_reach():
    """From inside the first web you can walk to the shelf with no fire at all: past it, no puzzle of the
    castle can leave you stuck for want of magic."""
    from ashen_vault.player.spells import Spells

    _game, world = castle()
    assert Items.get("blue_moss").mana >= max(Spells.get(s).cost for s in ("flame", "pyre"))
    shelf = moss_shelf(world)
    for door in props(world, "door", model="chamber"):  # no lock on any
        world.open_prop(door)
        door.open_t = 1.0
    seen, todo = set(), [(48, 25)]
    while todo:
        at = todo.pop()
        if at in seen or not world.map[at].walkable or world.blocked_tile(*at):
            continue
        seen.add(at)
        todo += [(at[0] + dx, at[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    assert (shelf.tx, shelf.tz) in seen
    hearth = next(p for p in hearths(world) if math.dist((p.tx, p.tz), (shelf.tx, shelf.tz)) < 3)
    assert hearth, "one of the Three Hearths stands beside it"
    assert any((li.x // 2, li.z // 2) == (shelf.tx, shelf.tz) for li in MeshBuilder.lights_for(world.map))


def test_the_hung_watchman_is_a_body_in_a_web_within_his_tile():
    """Head, arms and a boot out of the silk, his back to the wall, his feet off the floor."""
    for seed in range(6):
        lo, hi = bounds.measure(lambda r, s=seed: loom_models.silk_watchman(r, s))
        assert lo[0] > -1.0 and hi[0] < 0 and max(-lo[2], hi[2]) <= 1.0
        assert lo[1] >= 0 and 2.2 < hi[1] < 2.8
        gpu = _Parts()
        loom_models.silk_watchman(Rig(gpu), seed)
        assert sum(kind == "sphere" for kind, *_ in gpu.drawn) > 10


def test_the_castles_own_doors_are_tall_and_part_away_from_you():
    _game, world = castle()
    own = props(world, "door", model="loom")  # the gatehouse's and the postern
    assert len(own) == 2
    for p in own:
        tile = world.map[p.tx, p.tz]
        assert tile.ceil - tile.floor >= loom_dressing.PORTAL_HIGH
    assert models.PLANK_TOP * 1.5 <= loom_dressing.DOOR_TOP

    def box(open_t, swing, bar=0):
        return bounds.measure(
            lambda r: models.door(r, open_t, "x", style="loom", frame=5.2, swing=swing, bar=bar)
        )

    (lo, hi), (open_lo, open_hi) = box(0.0, 1), box(1.0, 1)
    assert lo[0] > -0.45 and hi[0] < 0.45  # shut, it lies in the passage's depth
    assert open_hi[0] > 0.8 and open_lo[0] > -0.45  # both leaves swung to +X
    assert open_hi[1] == pytest.approx(hi[1])  # nothing rises
    assert box(1.0, -1)[0][0] < -0.8
    # barred, the bar comes up before the leaves stir
    early = loom_dressing.DOOR_BAR_LIFT * 0.9
    assert box(early, -1, bar=1)[0][0] == pytest.approx(box(0.0, -1, bar=1)[0][0])


def test_every_room_of_the_castle_has_a_wooden_door_of_its_own():
    """One to a room, each carved for it, in a plain gap between two walls, with headroom for its arch,
    and no lock, bar or bolt on any."""
    _game, world = castle()
    inner = props(world, "door", model="chamber")
    assert sorted(p.props["style"] for p in inner) == sorted(loom_doors.CHAMBERS)
    assert len({made.carving for made in loom_doors.CHAMBERS.values()}) == len(loom_doors.CHAMBERS)
    for p in inner:
        tile = world.map[p.tx, p.tz]
        assert tile.ceil - tile.floor > loom_doors.HEAD, p.props["style"]
        dx, dz = (1, 0) if p.axis == "x" else (0, 1)
        assert all(world.map[p.tx + s * dz, p.tz + s * dx].solid for s in (-1, 1))
        for s in (-1, 1):  # floor to stand on either side, nothing in the way
            at = (p.tx + s * dx, p.tz + s * dz)
            assert world.map[at].walkable and not world.blocked_tile(*at), p.props["style"]
            assert world.map[at].floor == tile.floor
        assert not {"key", "from", "lever", "boss", "seal"} & p.props.keys()


def test_an_inner_door_opens_from_either_side_away_from_you_and_stays_open():
    game, world = castle()
    game.world, game.player = world, world.player
    (door,) = props(world, "door", style="chapel")
    for side, swing in ((-1, 1), (1, -1)):
        world.player.x, world.player.z = door.x + side * 2, door.z
        door.open_t = 0.0
        assert world.blocked_tile(door.tx, door.tz)
        game_mod.Game._open_door(game, door)
        assert world_view.door_swing(door) == swing
        for _ in range(240):
            world.update(1 / 60)
        assert not world.blocked_tile(door.tx, door.tz)
    _game, again = reload(game)
    assert not again.blocked_tile(door.tx, door.tz)


@pytest.mark.parametrize("style", sorted(loom_doors.CHAMBERS))
def test_an_inner_doors_leaf_swings_under_its_arch(style):
    def box(open_t, swing=1):
        return bounds.measure(
            lambda r: models.door(r, open_t, "x", style="chamber", frame=3.2, swing=swing, look=style)
        )

    (lo, hi), (open_lo, open_hi) = box(0.0), box(1.0)
    assert lo[0] > -0.45 and hi[0] < 0.45 and max(-lo[2], hi[2]) < 1.05
    assert open_hi[0] > 1.2 and open_lo[0] > -0.45 and open_hi[1] == pytest.approx(hi[1])
    assert box(1.0, -1)[0][0] < -1.2
    assert all(top < loom_doors.CROWN for _z, top in map(loom_doors._board, range(loom_doors.BOARDS)))
    gpu = _Parts()
    models.door(Rig(gpu), 0.0, "x", style="chamber", frame=3.2, look=style)
    assert len(gpu.drawn) <= 160  # drawn every frame


def test_a_portal_frames_a_castle_door_only_where_its_wall_has_the_room():
    from ashen_vault.render.world_view import _portal_sides

    _game, world = castle()
    (front,) = props(world, "door", key="briar_key")
    (postern,) = [p for p in props(world, "door", model="loom") if "from" in p.props]
    assert set(_portal_sides(world, front)) == {1, -1}
    assert set(_portal_sides(world, postern)) == {1, -1}
    m = world.map
    m.set_override((postern.tx - 1, postern.tz + 1), m[postern.tx - 2, postern.tz + 1])
    assert _portal_sides(world, postern) == (1,)  # only into the thread room, were the lane any narrower
    gpu = _Parts()
    models.door(Rig(gpu), 0.0, "z", style="loom", frame=5.2, bar=1, portals=(1, -1))
    assert len(gpu.drawn) <= 160  # drawn every frame


def test_the_castles_webs_hang_on_its_walls_in_many_kinds():
    _game, world = castle()
    webs = props(world, "cobweb", model="loom")
    assert len(webs) >= 30 and all(p.wall and p.tz < 35 for p in webs)
    assert not [p for p in props(world, "cobweb") if p.tz < 34 and p not in webs]
    looks = {tuple(sorted(kind for kind, *_ in drawn(world, p))) for p in webs}
    assert len(looks) >= 6


@pytest.mark.parametrize("corner", [0, 1, -1])
def test_a_web_stays_in_its_tile_under_its_ceiling(corner):
    for style in loom_dressing.CORNER_WEBS if corner else loom_dressing.WALL_WEBS:
        for seed in range(8):
            lo, hi = bounds.measure(lambda r, s=seed, k=style: loom_dressing.loom_web(r, s, 3.2, corner, k))
            assert lo[1] > 0.2 and hi[1] < 3.75, (style, seed)
            assert lo[0] > -1.25 and max(-lo[2], hi[2]) < 1.6, (style, seed)


def test_the_dead_rose_beds_come_in_four_looks_and_keep_to_their_tile():
    _game, world = castle()
    front = [p for p in props(world, "rose_bed") if p.tz == 31]
    assert len({len(drawn(world, p)) for p in front}) >= 3
    looks = set()
    for seed in range(40):
        lo, hi = bounds.measure(lambda r, s=seed: loom_models.rose_bed(r, s))
        looks.add((seed * 2654435761 >> 7) % 4)
        assert hi[1] < 1.9 and max(-lo[0], hi[0], -lo[2], hi[2]) < 1.3, seed
    assert looks == {0, 1, 2, 3}


# --- the servants' wing

WING_ROOMS = {
    "hall": {(tx, tz) for tx in range(17, 23) for tz in range(26, 30)},
    "dormitory": {(tx, tz) for tx in range(17, 23) for tz in range(22, 25)},
    "housekeeper's": {(tx, tz) for tx in range(26, 28) for tz in range(22, 25)},
}
UNDER = [(29, 26), (30, 26), (31, 26)]  # the passage's tiles under the lane


def walk(at, yaw, seconds):
    """Walks straight ahead from the middle of tile `at` of the castle: (the tile you end on, your height)."""
    _game, world = castle()
    player, ground = world.player, world.terrain
    player.place(*TileMap.center(*at), yaw, world.map)
    ground.update(0.05, player, lambda *_a: None)
    for _ in range(round(seconds / 0.05)):
        player.x, player.z = collision.move(
            world.map, player.x, player.z, math.cos(yaw) * 0.15, math.sin(yaw) * 0.15, player.RADIUS,
            blocked=world.blocked_tile, floating=ground.open_to, ground=ground.floor,
        )  # fmt: skip
        ground.update(0.05, player, lambda *_a: None)
    at = (TileMap.tile_coord(player.x), TileMap.tile_coord(player.z))
    return at, ground.floor(player.x, player.z)


def test_you_walk_under_the_lane_and_over_the_passage_and_never_from_one_to_the_other():
    """Or the castle would open from the forecourt with no Briar Key."""
    assert walk((33, 26), math.pi, 6.0) == ((24, 26), pytest.approx(-0.2))
    assert walk((28, 26), 0.0, 4.0)[0][0] >= 33
    at, high = walk((30, 22), math.pi / 2, 4.5)
    assert at[0] == 30 and at[1] >= 28 and high < 2  # down the lane, over the bridge
    for tx in (29, 30, 31):
        for yaw in (0.0, math.pi):  # off the side of the bridge, onto the passage's mouth: rock
            (ex, _), high = walk((tx, 26), yaw, 2.0)
            assert 29 <= ex <= 31 and high == pytest.approx(2.8)


def test_the_servants_wing_is_reached_only_from_the_sewing_hall():
    _game, world = castle()
    m = world.map
    seen, todo = set(), [(27, 26)]
    while todo:
        at = todo.pop()
        if at in seen or not m[at].walkable or at == (32, 26):
            continue
        seen.add(at)
        todo += [(at[0] + dx, at[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                 if at not in UNDER or dz == 0]  # fmt: skip
    for room in WING_ROOMS.values():
        assert room <= seen
    assert all(tx <= 31 and tz >= 22 for tx, tz in seen), "no other way in"
    assert (33, 26) in SEWING_HALL and not world.blocked_tile(33, 26)


def test_every_room_of_the_servants_wing_is_furnished():
    _game, world = castle()

    def kinds(room):
        return [p.kind for p in world.props if (p.tx, p.tz) in WING_ROOMS[room]]

    assert kinds("dormitory").count("servant_bed") == 6
    assert {"servant_drawers", "servant_trunk", "peg_rail"} <= set(kinds("dormitory"))
    assert {"loom_table", "loom_chair", "wash_stand", "bell_board", "cupboard"} <= set(kinds("hall"))
    assert {"servant_bed", "servant_drawers", "chest"} <= set(kinds("housekeeper's"))


CORRIDOR = {(24, tz) for tz in range(22, 29)} | {(25, 26), (26, 26), (27, 26)}


def test_the_servants_corridor_is_dressed_as_they_lived_in_it_and_stays_open():
    _game, world = castle()
    here = [p for p in world.props if (p.tx, p.tz) in CORRIDOR]
    kinds = [p.kind for p in here]
    assert {"boot_bench", "sampler", "rota_board", "broom_corner", "peg_rail", "candles"} <= set(kinds)
    assert kinds.count("rag_runner") == 2
    assert all("read" in p.props for p in here if p.kind in ("sampler", "rota_board"))
    (bench,) = [p for p in here if p.kind == "boot_bench"]
    blocked = {(bench.tx, bench.tz)}
    assert all(not world.blocked_tile(*at) for at in CORRIDOR - blocked), "only its dead end is furnished"
    for door in ("servants", "dormitory", "housekeeper"):
        (p,) = props(world, "door", model="chamber", style=door)
        assert any((p.tx + dx, p.tz) in CORRIDOR - blocked for dx in (-1, 1)), door


def test_the_rag_runners_lie_flat_down_the_middle_of_the_corridor():
    for length in (3, 6):
        lo, hi = bounds.measure(lambda r, n=length: loom_quarters.rag_runner(r, 5, n))
        assert lo[1] >= 0 and hi[1] < 0.03
        assert hi[0] < 1.0 and lo[0] > 1.0 - length * TileMap.TILE and hi[0] - lo[0] > length * 2 - 0.6
        assert max(-lo[2], hi[2]) < 0.5


def test_the_castle_and_the_earthen_houses_have_tables_and_chairs_of_their_own():
    _game, world = castle()
    assert not props(world, "table")
    assert all(p.tz < 31 for p in (*props(world, "loom_table"), *props(world, "loom_chair")))
    for kind in ("hollow_table", "hollow_chair"):
        where = [p.tz for p in props(world, kind)]
        assert min(where) > 31 and max(where) - min(where) > 20, "in the House and in the Burrow"


def test_the_servants_furniture_keeps_to_its_place():
    models_ = {
        **{k: (lambda r, n, k=k: loom_quarters.loom_table(r, n, k)) for k in loom_quarters.TABLE_STYLES},
        "fallen": lambda r, n: loom_quarters.loom_chair(r, n, fallen=True),
        **{
            f.__name__: f
            for f in (
                loom_quarters.loom_chair,
                loom_quarters.servant_bed,
                loom_quarters.servant_drawers,
                loom_quarters.servant_trunk,
                loom_quarters.wash_stand,
                loom_quarters.peg_rail,
                loom_quarters.bell_board,
                loom_quarters.boot_bench,
                loom_quarters.sampler,
                loom_quarters.rota_board,
                loom_quarters.broom_corner,
                verdant_models.hollow_table,
                verdant_models.hollow_chair,
                verdant_models.hollow_shelf,
            )
        },
    }
    for kind, model in models_.items():
        for seed in range(12):
            lo, hi = bounds.measure(lambda r, s=seed, m=model: m(r, s))
            assert lo[0] > -1.06 and hi[0] < 1.06 and max(-lo[2], hi[2]) < 1.06, (kind, seed)
            assert lo[1] > -0.05 and hi[1] < 2.75, (kind, seed)


# --- its outer walls, its feast and its chests


def test_the_postern_stands_in_the_middle_of_its_lane():
    _game, world = castle()
    (postern,) = [p for p in props(world, "door", model="loom") if "from" in p.props]
    m, z = world.map, postern.tz + 1
    west = next(i for i in range(1, 9) if m[postern.tx - i, z].solid)
    east = next(i for i in range(1, 9) if m[postern.tx + i, z].solid)
    assert west == east == 2
    for row in range(z, z + 9):  # and the lane keeps its width down to the bank
        walls = [m[postern.tx + i, row] for i in (-2, 2)]
        # solid either side, or the mouth of the servants' passage under it, its ceiling below your feet
        assert all(t.solid or t.ceil < 2.8 for t in walls)
        assert not any(m[postern.tx + i, row].solid for i in (-1, 0, 1))


def faces(world, kind):
    """{(tx, tz, dx, dz)} of the wall faces that `kind` dresses."""
    return {(p.tx, p.tz, round(math.cos(p.yaw)), round(math.sin(p.yaw))) for p in props(world, kind)}


def test_battlements_crown_the_castles_walls_unbroken_over_its_doors():
    _game, world = castle()
    runs = faces(world, "crenels")
    assert {(x, 30, 0, 1) for x in range(22, 63) if not 29 <= x <= 31} <= runs  # the front, but for the lane
    assert {(x, 21, 0, 1) for x in (29, 30, 31)} <= runs  # over the postern
    assert {(x, 14, 0, -1) for x in range(28, 46)} <= runs  # over the queen's own door
    assert {(x, 1, 0, 1) for x in range(28, 44)} <= runs  # and all along her backyard's far wall


def test_you_are_walled_in_by_the_castle_and_not_the_forest():
    """The front, the forecourt and the backyard: wherever the castle's grounds meet a wall, it is hers."""
    _game, world = castle()
    m = world.map
    grounds = [(x, z) for x in range(46, 61) for z in range(31, 35)]
    grounds += [(x, z) for x in range(28, 44) for z in range(2, 14)]
    for x, z in grounds:
        assert not m[x, z].solid
        for dx, dz in ramparts.FACES:
            wall = m[x + dx, z + dz]
            assert not wall.solid or {"crenels", "curtain"} <= set(wall.dress.split(",")), (x + dx, z + dz)


def test_the_curtain_walls_bays_keep_clear_of_doors_and_of_what_hangs_on_them():
    _game, world = castle()
    bays = props(world, "curtain_bay")
    assert len(bays) > 80 and {p.props["kind"] for p in bays} == {"pier", "arch"}
    assert "curtain_bay" in LANDMARKS and "curtain_bay" in STATIC_PROPS
    before = {(p.tx + round(math.cos(p.yaw)), p.tz + round(math.sin(p.yaw))) for p in bays}
    assert not before & {(p.tx, p.tz) for p in world.props if p.wall}
    for door in props(world, "door"):
        assert not before & {(door.tx + i, door.tz + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}


@pytest.mark.parametrize("kind", ["pier", "arch"])
@pytest.mark.parametrize("height", [6.2, 6.6, 8.6])
def test_a_curtain_bay_keeps_close_to_its_wall_and_under_the_battlements(kind, height):
    for seed in range(3):
        lo, hi = bounds.measure(lambda r, s=seed: loom_dressing.curtain_bay(r, s, kind, height))
        assert hi[0] <= 0.45 and hi[1] <= height - 0.4 and max(-lo[2], hi[2]) <= 1.01


def test_one_long_table_fills_the_great_hall_with_a_guest_at_every_side():
    _game, world = castle()
    table = props(world, "banquet_table")
    assert sorted(p.tx for p in table) == list(range(45, 50)) and len({p.tz for p in table}) == 1
    assert all(world.blocked_tile(p.tx, p.tz) and (p.tx, p.tz) in HALL for p in table)
    (head,) = [p for p in props(world, "silk_guest") if "crowned" in p.props]
    assert (head.tx, head.tz) == (44, table[0].tz)
    seated = [p for p in world.props if p.kind in ("silk_guest", "silk_watchman") and (p.tx, p.tz) in HALL]
    assert len(seated) >= 7
    lit = [p for p in table if loom_dressing._DISHES[p.tx - 45] is loom_dressing._candelabrum]
    assert len(lit) == 2


def test_the_tables_tiles_meet_as_one_board_and_only_its_candles_move():
    n = 5
    for i in range(n):
        lo, hi = bounds.measure(lambda r, i=i: loom_dressing.banquet_table(r, i, n))
        assert lo[0] <= -1.0 + 1e-6 and hi[0] >= 1.0 - 1e-6
        assert max(-lo[0], hi[0]) < 1.3 and max(-lo[2], hi[2]) < 1.35 and lo[1] >= 0

        def flames(t, i=i):
            gpu = _Parts()
            loom_dressing.banquet_flames(Rig(gpu), i, n, t)
            return gpu.drawn

        if loom_dressing._DISHES[i] is loom_dressing._candelabrum:
            assert flames(0.0) != flames(0.4)
        else:
            assert flames(0.0) == []


def test_a_chandelier_hangs_over_the_middle_of_the_table_and_lights_it():
    _game, world = castle()
    (lamp,) = props(world, "chandelier")
    table = props(world, "banquet_table")
    assert lamp.x == pytest.approx(sum(p.x for p in table) / len(table))
    assert lamp.z == pytest.approx(table[0].z)
    assert not world.blocked_tile(lamp.tx, lamp.tz)  # you walk under it
    (spec,) = [e for e in world.map.entities if e.kind == "chandelier"]
    light = MeshBuilder.light_for(world.map, spec)
    assert (light.x, light.z) == (lamp.x, lamp.z)
    assert light in MeshBuilder.lights_for(world.map)


def test_the_chandelier_clears_your_head_and_only_its_lit_candles_move():
    ceil_h = 7.0
    lo, hi = bounds.measure(lambda r: loom_dressing.chandelier(r, 3, ceil_h))
    assert lo[1] > 2.9 and ceil_h - 0.1 < hi[1] < ceil_h + 0.1
    assert max(-lo[0], hi[0], -lo[2], hi[2]) < 2.1

    def flames(t):
        gpu = _Parts()
        loom_dressing.chandelier_flames(Rig(gpu), ceil_h, t)
        return gpu.drawn

    candles = len(loom_dressing._chandelier_candles())
    one = _Parts()
    loom_dressing._flame(Rig(one), 0, 0, 0, 0.1, 0.0)
    assert len(flames(0.0)) == (candles - len(loom_dressing.CHANDELIER_DEAD)) * len(one.drawn)
    assert flames(0.0) != flames(0.4)


def test_the_castles_chests_are_its_own_and_stand_nowhere_else():
    _game, world = castle()
    chests = props(world, "chest")
    # The Briar Key's chest is one of hers too, carried off to the House's cellar by her looters.
    (briar,) = [p for p in chests if p.props["item"] == "briar_key"]
    assert briar.props["model"] == "queen" and briar.tz > 35
    chests = [p for p in chests if p is not briar]
    own = [p for p in chests if p.props.get("model") in ("queen", "silkbound")]
    assert len(own) == 8 and {p.props["model"] for p in own} == {"queen", "silkbound"}
    assert all(p.tz < 35 for p in own)
    (needle,) = [p for p in chests if p.props["item"] == "lucianas_needle"]
    assert needle.props["model"] == "queen"
    inside = [p for p in chests if p.tz < 31]
    assert all(p in own for p in inside)
    for name in MAPS:
        if name != HOLLOW:
            styles = {p.props.get("model") for p in World(FakeGame(), name).props if p.kind == "chest"}
            assert not styles & {"queen", "silkbound"}, name
