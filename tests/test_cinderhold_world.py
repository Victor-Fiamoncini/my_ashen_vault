"""The Cinderhold's mechanics driven headless: lava, flame jets and magma vents, lightning against
iron, seeking motes, and the twin gargoyles on the roof of its keep (a map of its own)."""

import math
import random

from ashen_vault.ai.enemy import DIVE_OVERSHOOT, MOVES, Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.player.items import Items
from ashen_vault.player.spells import Spells
from ashen_vault.render.mesh_builder import MeshBuilder
from ashen_vault.world import elements, relics, shots
from ashen_vault.world.hazards import Eruption, FlameJet, MagmaVent
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.wall_cracks import dressed
from ashen_vault.world.world import LAVA_MIN, LAVA_SHARE, World, gate_runs
from conftest import risen
from test_enemy import FakeWorld, tick
from test_prison_world import FakeGame
from test_verdant_world import JungleGame, foe

KEEP = "cinder_keep"
ROOF = (10, 6)  # on the keep's roof, in sight of both perches
ANTECHAMBER = (22, 5)  # before the great door, far from the perches
BRIDGE = (29, 48)
FOUNDRY = (11, 18)  # beside the golem's crossing
FEN_GATE_Z = 70  # the fen gate: the Sallow Fen lies south of it, the fortress's road north


def hold(at, yaw=0.0, flags=(), game=None, keep_enemies=False, map_name="cinderhold"):
    game = game or JungleGame(flags)
    world = World(game, map_name)
    if not keep_enemies:
        world.enemies = []
    x, z = TileMap.center(*at)
    game.player.place(x, z, yaw, world.map)
    return game, world


def run(world, seconds, dt=0.05):
    for _ in range(round(seconds / dt)):
        world.update(dt)


def twins(world):
    return {e.type.id: e for e in world.enemies if e.type.twin}


# --- lava ----------------------------------------------------------------------------------------


def test_lava_tiles_are_glowing_pits():
    _, world = hold(FOUNDRY)
    tile = world.map[8, 16]
    assert tile.lava and tile.pit and tile.hazardous
    assert not world.map[11, 16].lava


def test_lava_sears_a_share_of_your_hp_and_hauls_you_back_to_solid_ground():
    game, world = hold((10, 16))
    run(world, 0.1)  # remember the stone you stand on
    safe = (game.player.x, game.player.z)
    game.player.stats.max_hp = game.player.stats.hp = 100
    x, z = TileMap.center(9, 16)
    game.player.x, game.player.z = x, z
    game.player.y = world.map[9, 16].floor
    run(world, 0.05)
    assert game.wounds == [(max(LAVA_MIN, round(100 * LAVA_SHARE)), "The lava")]
    assert (game.player.x, game.player.z) == safe
    assert any("lava" in m for m in game.messages)


def test_lava_never_sears_the_dead_twice():
    game, world = hold((10, 16))
    run(world, 0.1)
    game.player.stats.hp = 1
    game.player.x, game.player.z = TileMap.center(9, 16)
    game.player.y = world.map[9, 16].floor
    run(world, 0.05)
    run(world, 0.05)
    assert len(game.wounds) == 1


def test_lava_floors_shine_and_light_their_shores_only():
    _, world = hold(FOUNDRY)
    lava = MeshBuilder.lava_lights(world.map)
    assert lava
    for light in lava:
        tx, tz = TileMap.tile_coord(light.x), TileMap.tile_coord(light.z)
        assert world.map[tx, tz].floor_tex == "lava"
    # The middle of the gorge, far from any footing, casts nothing.
    gorge = TileMap.center(10, 45)
    assert all(math.hypot(light.x - gorge[0], light.z - gorge[1]) > 3 for light in lava)
    # Lava ignores the dark: its floor is drawn at full brightness however dim its tile.
    colors = world.view.builder.batches["lava"].colors
    assert min(colors) >= 0.99


# --- flame jets ---------------------------------------------------------------------------------


def test_a_flame_jet_hisses_then_roars_along_its_line_and_wounds_once_a_burst():
    jet = FlameJet(5, 5, direction="e", length=3, every=4.0)
    x, z = TileMap.center(6, 5)  # two metres down its line
    assert jet.state == "idle" and jet.hit(x, z) == 0
    while jet.state == "idle":
        jet.update(0.05)
    assert jet.state == "warn" and jet.glow < 1.0 and jet.hit(x, z) == 0
    roared = False
    while jet.state == "warn":
        roared = jet.update(0.05) or roared
    assert roared
    for _ in range(4):
        jet.update(0.05)
    assert jet.hit(x, z) == FlameJet.DAMAGE
    assert jet.hit(x, z) == 0  # one wound per gout
    assert jet.hit(*TileMap.center(6, 6)) == 0  # off to the side of its line
    assert jet.hit(*TileMap.center(9, 5)) == 0  # past its reach


def test_flame_jets_on_the_ledge_burn_the_player_who_stands_in_them():
    game, world = hold((24, 30))
    world.hazards = [h for h in world.hazards if isinstance(h, FlameJet) and (h.tx, h.tz) == (24, 30)]
    run(world, 4.0)
    assert any(source == "The flames" for _, source in game.wounds)
    assert "jet" in game.sounds


# --- magma vents ---------------------------------------------------------------------------------


def test_a_magma_vent_lobs_bombs_at_the_player_on_open_ground_in_reach():
    vent = MagmaVent(0, 0, targets=[(9.0, 9.0, 0.0)], every=2.0, count=2, radius=12)
    assert vent.update(1.0, player_spot=(3.0, 1.0, 0.0)) == []
    bombs = vent.update(1.0, player_spot=(3.0, 1.0, 0.0))
    assert len(bombs) == 2
    first, second = bombs
    assert (first.x, first.z) == (3.0, 1.0)
    assert (second.x, second.z) == (9.0, 9.0)
    assert second.t < first.t  # the second lands a beat later
    assert first.origin == (vent.x, vent.HEIGHT, vent.z)


def test_a_lobbed_bomb_arcs_from_its_vent_and_lands_as_the_flame_bursts():
    f = Eruption(10.0, 0.0, 0.0, origin=(0.0, 2.0, 0.0))
    assert f.bomb() is not None
    x0, y0, _ = f.bomb()
    assert (x0, y0) == (0.0, 2.0)
    f.update(Eruption.WARN / 2)
    x, y, _ = f.bomb()
    assert 0 < x < 10 and y > 2.0  # high in its arc
    f.update(Eruption.WARN / 2 + 0.01)
    assert f.state == "burst" and f.bomb() is None


def test_bridge_vents_only_aim_at_solid_open_ground():
    _, world = hold(BRIDGE)
    vents = [h for h in world.hazards if isinstance(h, MagmaVent)]
    assert len(vents) >= 4
    for vent in vents:
        assert vent.targets
        for x, z, floor in vent.targets:
            tile = world.map.tile_at(x, z)
            assert tile.walkable and not tile.hazardous and tile.open_sky and tile.floor == floor


def test_the_bridge_vents_rain_fire_on_whoever_crosses():
    game, world = hold(BRIDGE)
    game.player.stats.max_hp = game.player.stats.hp = 999
    run(world, 12.0)
    assert any(source == "The fire" for _, source in game.wounds)
    assert "lob" in game.sounds


def test_fire_and_lava_sound_softly_and_fade_with_distance():
    """Vents, their bombs and the jets are background: never loud, quieter the farther they are, and
    silent from across the fortress."""
    game, world = hold(BRIDGE)
    near = Eruption(world.player.x + 1, world.player.z, origin=(0.0, 2.0, 0.0))
    far = Eruption(world.player.x + 40, world.player.z, origin=(0.0, 2.0, 0.0))
    world.eruptions = [near, far]
    run(world, Eruption.WARN + 0.1)
    bursts = [v for name, v in game.volumes if name == "eruption"]
    assert len(bursts) == 1 and bursts[0] <= 0.25  # only the near one, and softly
    game.volumes.clear()
    run(world, 12.0)
    assert game.volumes and all(v <= 0.3 for _, v in game.volumes)
    _game, world = hold(FOUNDRY)
    world.sfx_near("jet", world.player.x + 30, world.player.z, 0.3, 10)
    assert not _game.volumes
    world.sfx_near("jet", world.player.x + 5, world.player.z, 0.3, 10)
    ((name, volume),) = _game.volumes
    assert name == "jet" and math.isclose(volume, 0.15)


# --- elements -----------------------------------------------------------------------------------


def test_iron_foes_conduct_lightning_and_shrug_off_fire():
    golem = EnemyTypes.get("forge_golem")
    hound = EnemyTypes.get("slag_hound")
    bowman = EnemyTypes.get("iron_bowman")
    walker = EnemyTypes.get("bone_walker")
    assert elements.mult(golem, "lightning") == elements.LIGHTNING_MULT
    assert elements.mult(golem, "fire") == elements.FIREPROOF_MULT
    assert elements.mult(bowman, "lightning") == elements.LIGHTNING_MULT
    assert elements.mult(bowman, "fire") == 1.0
    assert elements.mult(hound, "lightning") == 1.0
    assert elements.mult(walker, None) == 1.0
    assert elements.burns(walker, "fire") and not elements.burns(golem, "fire")
    assert elements.staggers(bowman, "lightning")
    assert not elements.staggers(EnemyTypes.get("brand"), "lightning")  # bosses are too heavy


def test_a_thunder_spear_bites_iron_harder_and_jolts_it():
    _game, world = hold(FOUNDRY, yaw=-math.pi / 2)
    golem = foe(world, "forge_golem", (11, 16))
    world.fire_bolt(20, effect="thunder", rgb=(200, 225, 255), speed=Spells.THUNDER_SPEED)
    for _ in range(20):
        world.update(0.02)
        if golem.hp < golem.type.hp:
            break
    assert golem.hp == golem.type.hp - 30
    assert golem.state == "hurt"  # jolted, for all its poise


def test_fire_splashes_off_fireproof_foes():
    _game, world = hold(FOUNDRY, yaw=-math.pi / 2)
    golem = foe(world, "forge_golem", (11, 17))
    world.pyre(magic=10, gauge=1.0)
    full = Spells.pyre_damage(10, 1.0)
    assert golem.hp == golem.type.hp - round(full * elements.FIREPROOF_MULT)
    assert "burn" not in golem.status


def test_the_new_weapons_carry_their_elements():
    storm, slag = Items.get("stormbrand"), Items.get("slagbreaker")
    assert storm.element == "lightning" and storm.category == "sword"
    assert slag.element == "fire" and slag.two_handed and slag.level > storm.level


# --- the new spells -----------------------------------------------------------------------------


def test_thunder_and_motes_are_taught_by_scrolls():
    for spell in ("thunder", "motes"):
        assert Items.get(f"scroll_{spell}").spell == spell
        assert spell in Spells.ALL
    assert Spells.thunder_damage(10, 1.0) > Spells.thunder_damage(4, 1.0)
    assert 3 * Spells.mote_damage(6, 1.0) > Spells.mote_damage(6, 1.0)


def test_a_mote_steers_toward_a_foe_off_to_the_side():
    dx, _dy, dz = shots.home(6.0, 0.0, 0.0, 0.0, 1.0, 0.0, 5.0, 1.0, 5.0, turn=3.0, dt=0.1)
    assert dz > 0 and math.isclose(math.hypot(dx, dz), 6.0)
    assert math.atan2(dz, dx) <= 0.3 + 1e-9  # turns no faster than it may


def test_arcane_motes_fan_out_and_seek_out_a_foe_you_did_not_aim_at():
    _game, world = hold(FOUNDRY, yaw=-math.pi / 2)  # facing north, up the hall
    wisp = foe(world, "cinder_wisp", (12, 16))  # off to the right
    wisp.state = "chase"
    motes = world.motes(5)
    assert len(motes) == Spells.MOTES and all(m.homing for m in motes)
    run(world, 2.0)
    assert wisp.hp < wisp.type.hp


def test_motes_ignore_perched_statues():
    _game, world = hold(ROOF, map_name=KEEP, yaw=math.pi, keep_enemies=True)
    world.enemies = [e for e in world.enemies if e.perched]
    pr_ = world.motes(5)[1]
    before = (pr_.dx, pr_.dz)
    world._steer(pr_, 0.1)
    assert (pr_.dx, pr_.dz) == before


# --- enemies ------------------------------------------------------------------------------------


def test_iron_bowmen_loose_arrows_that_fly_fast():
    _game, world = hold(BRIDGE)
    bowman = foe(world, "iron_bowman", (29, 42))
    world.enemy_fire(bowman)
    (arrow,) = world.projectiles
    assert arrow.effect == "arrow"
    assert math.hypot(arrow.dx, arrow.dz) > 10


def test_every_cinderhold_foe_fights_from_its_map_spot():
    _, world = hold(BRIDGE, keep_enemies=True)
    kinds = {e.type.id for e in world.enemies}
    assert {"forge_golem", "iron_bowman", "slag_hound", "mimic"} <= kinds
    _, keep = hold(ROOF, map_name=KEEP, keep_enemies=True)
    assert {"brand", "bellows", "forge_golem", "iron_bowman", "slag_hound"} <= {
        e.type.id for e in keep.enemies
    }


# --- the twin gargoyles --------------------------------------------------------------------------


def test_the_gargoyles_perch_as_statues_until_you_come_near_then_wake_together():
    game, world = hold(ANTECHAMBER, map_name=KEEP, keep_enemies=True)
    pair = twins(world)
    assert set(pair) == {"brand", "bellows"}
    assert all(e.perched and e.alive for e in pair.values())
    run(world, 0.5)
    assert all(e.perched for e in pair.values())  # still too far off
    game.player.x, game.player.z = TileMap.center(*ROOF)
    run(world, 0.2)
    assert not any(e.perched for e in pair.values())
    assert "screech" in game.sounds
    assert sum("tear free" in m for m in game.messages) == 1


def test_striking_a_perched_gargoyle_wakes_it():
    e = Enemy(EnemyTypes.get("brand"), 0, 0)
    assert e.perched
    e.take_hit(3)
    assert not e.perched and e.alive


def test_a_twin_waits_its_turn_while_the_other_is_mid_move():
    _game, world = hold(ROOF, map_name=KEEP, keep_enemies=True)
    pair = twins(world)
    brand, bellows = pair["brand"], pair["bellows"]
    for e in (brand, bellows):
        e.rouse()
        e.cooldowns = dict.fromkeys(e.cooldowns, 0.0)
    brand._begin_windup("slam")
    assert world.twin_busy(bellows)
    assert bellows._pick_move(world, 6.0) is None
    brand._switch("recover")
    assert not world.twin_busy(bellows)


class TwinWorld(FakeWorld):
    def __init__(self, px, pz, fallen=False, busy=False):
        super().__init__(px, pz)
        self.fallen = fallen
        self.busy = busy
        self.breaths = 0
        self.roused = []

    def twin_fallen(self, _enemy):
        return self.fallen

    def twin_busy(self, _enemy):
        return self.busy

    def breath(self, _enemy):
        self.breaths += 1

    def rouse_twin(self, enemy):
        self.roused.append(enemy)


def test_a_twin_flies_into_its_rage_only_when_the_other_falls():
    e = Enemy(EnemyTypes.get("bellows"), 0, 0, rng=random.Random(2))
    risen(e)
    w = TwinWorld(12.0, 0.0, busy=True)  # its twin keeps it from any special move
    e.hp = 10  # half HP is no trigger for a twin
    tick(e, w, 0.5)
    assert not e.phase2 and w.raged == 0
    w.fallen = True
    tick(e, w, 2.0)
    assert e.phase2 and w.raged == 1
    assert "eruption" in e.cooldowns


def test_bellows_breathes_fire_in_a_line_toward_you_and_past():
    game, world = hold(ROOF, map_name=KEEP, keep_enemies=True)
    bellows = twins(world)["bellows"]
    bellows.rouse()
    world.breath(bellows)
    line = world.eruptions
    assert len(line) >= 4
    px, pz = game.player.x, game.player.z
    reach = max(math.hypot(f.x - bellows.x, f.z - bellows.z) for f in line)
    assert reach > math.hypot(px - bellows.x, pz - bellows.z)  # rakes on past you
    delays = [-f.t for f in line]
    assert delays == sorted(delays)  # bursts in order, from its jaws outward
    assert "breath" in game.sounds


def test_bellows_chooses_its_breath_at_range_and_looses_it_once():
    e = Enemy(EnemyTypes.get("bellows"), 0, 0, rng=random.Random(0))
    risen(e)
    w = TwinWorld(6.0, 0.0)
    e.cooldowns = {m: (0.0 if m == "breath" else 99.0) for m in e.cooldowns}
    tick(e, w, 0.05)
    assert e.attack_kind == "breath"
    tick(e, w, MOVES["breath"][0] + 0.8)
    assert w.breaths == 1


def test_a_dive_swoops_through_where_you_stood_and_strikes_once():
    e = Enemy(EnemyTypes.get("bellows"), 0, 0, rng=random.Random(0))
    risen(e)
    w = TwinWorld(8.0, 0.0)
    e.cooldowns = {m: (0.0 if m == "dive" else 99.0) for m in e.cooldowns}
    tick(e, w, 0.05)
    assert e.attack_kind == "dive"
    tick(e, w, MOVES["dive"][0] + 0.1)
    assert e.diving
    tick(e, w, 1.2)
    assert w.strikes == 1 and w.struck == [MOVES["dive"][2]]
    assert e.x > 8.0 + DIVE_OVERSHOOT / 2  # carried on past


def test_the_pair_falls_together_one_relic_one_flag():
    _game, world = hold(ROOF, map_name=KEEP, keep_enemies=True)
    pair = twins(world)
    brand, bellows = pair["brand"], pair["bellows"]
    brand.kill()
    assert not relics.boss_falls(brand.type, world.enemies)  # Bellows fights on
    bellows.kill()
    assert relics.boss_falls(bellows.type, world.enemies)
    assert relics.boss_falls(EnemyTypes.get("royal_executioner"), [])
    # Back on the map later, one Iron Sigil waits on the roof, not two.
    drops = relics.pending_drops(world.map, {"gargoyles_dead"}, lambda _i: False)
    assert [d[0] for d in drops] == ["iron_sigil"]
    assert relics.pending_drops(world.map, {"gargoyles_dead", "iron_sigil_taken"}, lambda _i: False) == []


def test_the_iron_sigil_lies_on_the_roof_once_the_pair_has_fallen():
    _game, world = hold(ROOF, map_name=KEEP, flags={"gargoyles_dead"}, keep_enemies=True)
    assert not twins(world)
    (sigil,) = [p for p in world.props if p.kind == "pickup" and p.props.get("item") == "iron_sigil"]
    assert world.map[sigil.tx, sigil.tz].floor >= 12


def test_a_shrine_rest_brings_a_fallen_twin_back_beside_its_living_other():
    _game, world = hold(ROOF, map_name=KEEP, keep_enemies=True)
    pair = twins(world)
    pair["brand"].kill()
    pair["bellows"].hp = 40
    world.respawn_enemies()
    back = twins(world)
    assert back["brand"].alive and back["bellows"].alive
    assert back["bellows"].hp == back["bellows"].type.hp  # the pair starts over
    assert all(e.perched for e in back.values())


def test_a_shrine_rest_leaves_a_living_pair_as_it_is():
    _game, world = hold(ROOF, map_name=KEEP, keep_enemies=True)
    pair = twins(world)
    pair["bellows"].hp = 40
    world.respawn_enemies()
    assert twins(world)["bellows"] is pair["bellows"] and pair["bellows"].hp == 40


def test_the_five_sigils_end_the_game():
    assert relics.ENDING_RELICS == (
        "ember_sigil",
        "verdant_sigil",
        "iron_sigil",
        "argent_sigil",
        "auric_sigil",
    )
    assert relics.held(lambda i: i != "verdant_sigil") == [
        "ember_sigil",
        "iron_sigil",
        "argent_sigil",
        "auric_sigil",
    ]
    flags = set()
    relics.mark_taken("iron_sigil", flags)
    assert flags == {"iron_sigil_taken"}


def test_a_fake_game_without_jungle_damage_still_builds_the_hold():
    world = World(FakeGame(), "cinderhold")
    assert world.map.meta["name"] == "The Cinderhold"


def test_the_compass_points_up_to_the_keep_until_the_gargoyles_fall():
    _game, world = hold(BRIDGE)
    (door,) = [p for p in world.props if p.kind == "exit" and p.props.get("map") == KEEP]
    assert world.boss_target() == (door.x, door.z)
    assert world.boss_bearing() is not None
    _game, world = hold(BRIDGE, flags={"gargoyles_dead"})
    assert world.boss_target() is None


def test_the_fortress_mimic_wears_the_iron_chest_disguise():
    _game, world = hold(BRIDGE, keep_enemies=True)
    (mimic,) = [e for e in world.enemies if e.type.id == "mimic"]
    assert mimic.look == "iron"
    chests = [p for p in world.props if p.kind == "chest" and p.tz < FEN_GATE_Z]  # the fen's are worn wood
    assert chests and all(p.props.get("model") == "iron" for p in chests)


def test_a_flame_bolt_aimed_at_bellows_in_flight_burns_it():
    game, world = hold(ROOF, yaw=0.0, map_name=KEEP)
    px, pz = game.player.x, game.player.z
    bellows = Enemy(EnemyTypes.get("bellows"), px + 4.0, pz, rng=random.Random(0))
    risen(bellows)
    world.enemies = [bellows]
    chest = world.enemy_y(bellows) + bellows.type.hover + 1.4
    game.player.pitch = math.atan2(chest - (game.player.eye_y - shots.BOLT_DROP), 4.0)
    world.fire_bolt(30)
    for _ in range(40):
        world.update(0.02)
        if bellows.hp < bellows.type.hp:
            break
    assert bellows.hp < bellows.type.hp
    assert bellows.flashing  # far too heavy to stagger, but the hit shows


def test_blunt_weapons_crack_brittle_stone_and_edges_skate_off():
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.player.items import Items

    golem = EnemyTypes.get("stone_golem")
    mace = next(i for i in Items.ALL.values() if i.category == "mace")
    sword = next(i for i in Items.ALL.values() if i.category == "sword")
    assert elements.brittle_mult(golem, mace) == elements.BRITTLE_STRIKE_MULT
    assert elements.brittle_mult(golem, sword) == elements.BRITTLE_EDGE_MULT
    assert elements.brittle_mult(golem, None) == elements.BRITTLE_STRIKE_MULT  # bare fists
    assert elements.brittle_mult(EnemyTypes.get("sewer_rat"), mace) == 1.0  # flesh does not care
    assert EnemyTypes.get("keystone").brittle and not EnemyTypes.get("sunken_sexton").brittle


# --- the Sallow Fen -----------------------------------------------------------------------------------

FEN_START = (30, 122)
DEEP_MIRE = (6, 80)  # the deep belt under the curtain wall
SHALLOWS = (24, 108)  # the shallow mire south of the lagoon
RUNOFF = (10, 73)  # the fouled runoff below the west culvert
FEN_PATH = (26, 110)  # the dirt path winding north from the watch-post court
MOUND = (21, 111)  # the flank of the crowned mound west of the path
SQUARE = (28, 88)  # the great square, the old moot ringed by sink-holes
MOOT_LEVER = (30, 90)
CROSSING_PLANK = (29, 100)  # a rotting plank on the great rotten bridge out to the square
SHRINE_COURT = (34, 118)  # beside the watch-post shrine
TOWER_JETTY = (17, 92)  # the Drowned Hamlet's jetty, at the leaning watchtower's foot
DYKE_LIP = (52, 102)  # the Reedbeds' dyke, 1.2 m over the shallows
TOWER_TOP = (17, 74)  # the Drowned Tower's broken top, beside its chest


def beacons(world):
    return [p for p in world.props if p.kind == "fen_beacon"]


def fen_gates(world):
    return [p for p in world.props if p.kind == "gate" and p.props.get("lever") == "fen_beacons"]


def fen_gate(world):
    return fen_gates(world)[0]


def test_wading_the_fen_works_toxic_into_you_until_it_takes_hold():
    game, world = hold(DEEP_MIRE)
    tile = world.map[DEEP_MIRE]
    assert tile.afflict[0] == "toxic" and tile.slow < 1
    for _ in range(600):  # 30 s
        world.update_terrain(0.05)
        game.player.ailments.update(0.05, game.player.stats.max_hp)
        if game.player.ailments.toxic:
            break
    assert game.player.ailments.toxic
    assert "toxic" in game.sounds and any("toxin" in m for m in game.messages)


def test_the_road_the_dirt_paths_the_mounds_and_the_square_work_no_toxin_into_you():
    for at in (FEN_START, FEN_PATH, MOUND, SQUARE):
        game, world = hold(at)
        for _ in range(100):
            world.update_terrain(0.05)
        assert game.player.ailments.meters["toxic"] == 0, at


def test_the_fen_gate_opens_only_once_every_beacon_is_smothered():
    game, world = hold(FEN_START)
    lit = beacons(world)
    assert len(lit) == 3 and all(not world.is_doused(b) for b in lit)
    gate = fen_gate(world)
    for i, b in enumerate(lit):
        assert world._interactable(b)
        assert gate.open_t == 0, "still shut"
        assert world.douse(b)
        assert not world.douse(b), "already out"
        assert not world._interactable(b)
        assert game.messages[-1] == (
            "The last beacon dies. Far off, a gate grinds open."
            if i == 2
            else f"The beacon's violet fire gutters and dies. ({i + 1} of 3)"
        )
    assert gate.open_t > 0 and "lever:fen_beacons" in game.flags
    assert all(g.open_t > 0 for g in fen_gates(world)), "the whole great gate rises as one"
    assert game.sounds.count("douse") == 3


def test_smothered_beacons_stay_dark_and_the_gate_stays_open_on_a_later_visit():
    game, world = hold(FEN_START)
    for b in beacons(world):
        world.douse(b)
    _, again = hold(FEN_START, game=JungleGame(game.flags))
    assert all(again.is_doused(b) for b in beacons(again))
    assert again._opened(fen_gate(again))
    assert all(not again._light_on(e) for e in again.map.entities if e.kind == "fen_beacon")


def fen_bridges(world):
    return [p for p in world.terrain.platforms if p.lever == "fen_causeway"]


def test_the_moot_lever_lets_both_rotten_drawbridges_down_as_whole_spans():
    _game, world = hold(SQUARE)
    bridges = fen_bridges(world)
    assert len(bridges) == 12 and all(p.locked and p.model == "rotten" for p in bridges)
    tiles = [(TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)) for p in bridges]
    assert all(world.map[t].drown == "mire" for t in tiles)
    # North, three tiles out from the square's north edge; east, three out from its east edge.
    assert world._bridge_runs[29, 84] == (0, 3) and world._bridge_runs[29, 82] == (2, 3)
    assert world._bridge_runs[39, 89] == (0, 3) and world._bridge_runs[41, 90] == (2, 3)
    lever = next(p for p in world.props if p.kind == "lever" and p.props.get("id") == "fen_causeway")
    assert (lever.tx, lever.tz) == MOOT_LEVER and lever.props["model"] == "rotten"
    world.pull_lever(lever)
    assert not any(p.locked for p in bridges)
    for _ in range(60):
        world.update_terrain(0.05)
    assert all(p.lowered == 1.0 for p in bridges)


def test_the_moot_lever_stands_at_the_heart_of_a_square_ringed_by_sink_holes():
    """The square's only ways on are the great rotten bridge from the south, the two drawbridges and the
    hamlet's watchtower once it falls: every tile beside it is a drowning sink-hole, a drawbridge tile or
    the bridge's rotten deck."""
    _game, world = hold(SQUARE)
    m = world.map
    square = {(x, z) for x, z, tile in m.each_tile() if tile.floor_tex == "flagstone" and 83 < z < 97}
    xs, zs = [x for x, _ in square], [z for _, z in square]
    assert ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2) == MOOT_LEVER
    bridges = {(s.tx, s.tz) for s in m.entities if s.kind == "bridge"}
    for x, z in square:
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n in square:
                continue
            assert m[n].drown == "mire" or n in bridges or m[n].floor_tex == "rotten_wood", n


def test_the_crossing_planks_rot_over_a_fouled_pool_that_sickens_but_does_not_drown():
    game, world = hold((CROSSING_PLANK[0], CROSSING_PLANK[1] - 1))
    pool = world.map[CROSSING_PLANK]
    assert pool.liquid and pool.drown is None and pool.afflict[0] == "toxic"
    planks = [p for p in world.terrain.platforms if p.kind == "plank" and p.z > 190]
    assert len(planks) == 4
    world.update_terrain(0.05)  # on the rotten deck before it: sound timber
    game.player.place(*TileMap.center(*CROSSING_PLANK), 0.0, world.map)
    hp = game.player.stats.hp
    for _ in range(60):  # stand on it: it gives way, and the pool spits you back onto sound timber
        world.update_terrain(0.05)
    assert game.player.alive and game.player.stats.hp < hp
    assert game.player.ailments.meters["toxic"] >= 40 or game.player.ailments.toxic
    assert world.map.tile_at(game.player.x, game.player.z).floor_tex == "rotten_wood"


def test_once_the_bridges_are_down_the_fen_can_be_crossed_dry():
    """From the road a dry way (no fouled mire, no sink-hole) runs over the path, the great rotten
    bridge, the square and the north drawbridge up to the fen gate; until the lever is pulled it does not."""
    from test_world import _reachable

    _game, world = hold(SQUARE)
    m = world.map
    fouled = _fouled(world)
    below_gate = (30, FEN_GATE_Z + 1)
    assert below_gate in _reachable(m, FEN_START, shortcuts=True, avoid=fouled)
    before = _reachable(m, FEN_START, avoid=fouled)
    assert below_gate not in before
    assert MOOT_LEVER in before  # the great rotten bridge alone gets you to the lever


def test_the_fen_gate_is_one_great_portcullis_three_tiles_wide_between_two_towers():
    _game, world = hold(FEN_START)
    gates = sorted(fen_gates(world), key=lambda g: g.tx)
    assert [(g.tx, g.tz) for g in gates] == [(29, FEN_GATE_Z), (30, FEN_GATE_Z), (31, FEN_GATE_Z)]
    assert all(g.props["model"] == "great" and g.axis == "z" for g in gates)
    assert [world._gate_runs[g.tx, g.tz] for g in gates] == [(0, 3), (1, 3), (2, 3)]
    m = world.map
    for x in (28, 32):  # its towers, standing out into the fen over the curtain wall
        assert all(
            m[x, z].solid and m[x, z].top > m[x - 1 if x == 28 else x + 1, FEN_GATE_Z].top for z in (70, 71)
        )
    wall = [m[x, FEN_GATE_Z] for x in range(5, 55) if x not in range(28, 33)]
    assert all(t.solid and dressed(t, "rampart") for t in wall), (
        "the curtain wall closes the fen's north side"
    )
    assert all(dressed(t) for t in wall)  # and the heat behind it has cracked it


def test_a_row_of_great_gate_tiles_on_one_lever_is_one_run():
    from ashen_vault.world.tile_map import EntitySpec

    def gate(tx, tz, lever="a", model="great"):
        return EntitySpec(kind="gate", tx=tx, tz=tz, props={"lever": lever, "model": model})

    runs = gate_runs([gate(4, 2), gate(5, 2), gate(9, 9), gate(3, 7), gate(3, 8), gate(6, 2, lever="b")])
    assert runs[4, 2] == (0, 2) and runs[5, 2] == (1, 2) and runs[6, 2] == (0, 1)
    assert runs[9, 9] == (0, 1)
    assert runs[3, 7] == (0, 2) and runs[3, 8] == (1, 2)  # a row running north to south
    assert gate_runs([gate(1, 1, model=None)]) == {}  # a plain gate of bars is no great gate


SUNKEN_WAY = ((23, 116), (9, 96))  # (mouth at the watch-post court, end at the Drowned Hamlet)


def test_the_west_sunken_way_runs_dry_under_the_mire_between_low_walls_out_to_the_west_beacon():
    """A trench cut below the mire, walled against it, leads from the watch-post court out to the west
    beacon in the Drowned Hamlet before any lever is pulled; the east and north beacons are dry only once
    the moot's drawbridges are down. No step down into the trench is taller than half a metre."""
    from test_world import _reachable

    game, world = hold(SQUARE)
    m = world.map
    fouled = _fouled(world)
    trench = {(x, z) for x, z, tile in m.each_tile() if tile.floor_tex == "cobble_moss"}
    for x, z in trench:
        tile = m[x, z]
        assert tile.floor < m[MOUND].floor and not tile.afflict and not tile.liquid, (x, z)
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if not m[n].solid and n not in trench:  # a mouth: a short step up out of it
                assert abs(m[n].floor - tile.floor) <= 0.5, (x, z, n)
            if n not in trench and m[n].solid:
                assert m[n].top >= tile.floor + 1.2, "walled well over the mire's surface"
    west = min(beacons(world), key=lambda b: b.tx)
    others = [b for b in beacons(world) if b is not west]
    before = _reachable(m, FEN_START, avoid=fouled)
    assert _beside(west) & before, "the west beacon, dry from the shrine"
    assert not any(_beside(b) & before for b in others)
    after = _reachable(m, FEN_START, shortcuts=True, avoid=fouled)
    assert all(_beside(b) & after for b in others), (
        "the east and north beacons, dry once the bridges are down"
    )
    assert all(end in trench for end in SUNKEN_WAY)
    for _ in range(100):  # walking it works no toxin into you
        game.player.place(*TileMap.center(9, 105), 0.0, m)
        world.update_terrain(0.05)
    assert game.player.ailments.meters["toxic"] == 0


def _fouled(world):
    decks = {(TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)) for p in world.terrain.platforms}
    return {(x, z) for x, z, tile in world.map.each_tile() if tile.afflict} - decks


def _beside(b):
    return {(b.tx + dx, b.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))}


def test_the_mire_fouls_worse_the_nearer_the_fortress_wall():
    """Toxic 7 in the shallows to the south, more in the deep belt under the curtain wall, and most of all
    in the runoff below the culverts that spill the fortress's waste into the fen."""
    _game, world = hold(FEN_START)
    m = world.map
    doses = [m[at].afflict for at in (SHALLOWS, DEEP_MIRE, RUNOFF)]
    assert all(d and d[0] == "toxic" for d in doses)
    assert doses[0][1] < doses[1][1] < doses[2][1]
    sluices = [e for e in m.entities if e.kind == "runoff_sluice"]
    assert any(abs(e.tx - RUNOFF[0]) <= 1 for e in sluices), "the runoff pours from a culvert"


def test_the_hamlets_watchtower_falls_across_the_lagoon_onto_the_moot_as_one_span():
    """Knocking away its rotten prop drops the leaning watchtower from the hamlet's jetty across the
    sink-holes onto the moot: a shortcut back from the west beacon, joining two places you already reach."""
    from test_world import _reachable

    _game, world = hold(TOWER_JETTY)
    m = world.map
    span = [p for p in world.terrain.platforms if p.lever == "fen_tower"]
    assert len(span) == 5 and all(p.locked and p.model == "watchtower" for p in span)
    tiles = sorted((TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)) for p in span)
    assert [world._bridge_runs[t] for t in tiles] == [(i, 5) for i in range(5)]
    assert all(m[t].drown == "mire" for t in tiles)
    first, last = tiles[0], tiles[-1]
    assert (first[0] - 1, first[1]) == TOWER_JETTY and m[last[0] + 1, last[1]].floor_tex == "flagstone"
    (prop,) = [p for p in world.props if p.kind == "lever" and p.props.get("id") == "fen_tower"]
    assert prop.props["model"] == "prop" and math.dist((prop.tx, prop.tz), TOWER_JETTY) < 2
    fouled = _fouled(world)
    before = _reachable(m, FEN_START, avoid=fouled)
    assert TOWER_JETTY in before and SQUARE in before
    assert SQUARE not in _reachable(m, TOWER_JETTY, avoid=fouled | {(9, 96)})  # not without the trench
    world.pull_lever(prop)
    for _ in range(60):
        world.update_terrain(0.05)
    assert all(p.lowered == 1.0 for p in span)


def test_the_reedbeds_dyke_drops_into_the_shallows_with_no_climb_back():
    """From the east beacon's side a dyke climbs to a lip 1.2 m over the shallows: a drop down to them,
    near the shrine, that cannot be climbed again, so the way back from the east beacon is short."""
    from ashen_vault.world.collision import STEP_HEIGHT
    from test_world import _reachable, _steps

    _game, world = hold(FEN_START)
    m = world.map
    below = (DYKE_LIP[0], DYKE_LIP[1] + 1)
    assert m[DYKE_LIP].floor - m[below].floor > STEP_HEIGHT
    assert below in _reachable(m, DYKE_LIP)
    assert DYKE_LIP not in _reachable(m, below, avoid={(x, z) for x, z, t in m.each_tile() if t.dark > 0})
    east = max(beacons(world), key=lambda b: b.tx)
    assert _steps(m, DYKE_LIP, SHRINE_COURT, []) < 40
    assert any(math.dist((east.tx, east.tz), t) < 4 for t in _reachable(m, DYKE_LIP, avoid=_fouled(world)))


def test_the_reedbeds_and_the_marsh_light_hollow_lie_in_the_dark():
    _game, world = hold(FEN_START)
    m = world.map
    east = max(beacons(world), key=lambda b: b.tx)
    assert m[east.tx - 4, east.tz].dark > 0  # the reeds round the east beacon
    hollow = [s for s in m.entities if s.kind == "chest" and s.props.get("item") == "blue_moss" and s.tz > 70]
    assert hollow and all(m[s.tx, s.tz].dark >= 0.4 for s in hollow)
    assert any(
        m[s.tx, s.tz].drown == "mire" for s in m.entities if s.kind == "marsh_lights" and m[s.tx, s.tz].dark
    )


def test_the_drowned_towers_stair_climbs_to_its_top_and_its_chest():
    """Off the gate apron, stepping mounds lead dry to a ruined tower whose stair climbs to its top,
    2.4 m over the fen, where a chest lies."""
    from test_world import _reachable

    _game, world = hold(FEN_START)
    m = world.map
    assert m[TOWER_TOP].floor == 2.4
    (chest,) = [
        s for s in m.entities if s.kind == "chest" and s.props.get("item") == "menders_kit" and s.tz > 70
    ]
    assert math.dist((chest.tx, chest.tz), TOWER_TOP) == 1 and m[chest.tx, chest.tz].floor == 2.4
    apron = (27, 74)
    assert TOWER_TOP in _reachable(m, apron, avoid=_fouled(world))


def test_the_great_dead_trees_stand_on_the_mounds_and_fill_their_tiles():
    _game, world = hold(SQUARE)
    trees = [p for p in world.props if p.kind == "huge_rotten_tree"]
    assert len(trees) >= 8
    assert all(world.blocked_tile(p.tx, p.tz) for p in trees)
    assert sum(world.map[p.tx, p.tz].floor_tex == "dirt_hill" for p in trees) >= 5


def test_tamsin_stocks_fenbane_once_you_have_seen_the_fen():
    from ashen_vault import dialogue

    assert "fenbane" not in dialogue.shop_stock("tamsin", set())
    assert "fenbane" in dialogue.shop_stock("tamsin", {"visited_sallow_fen"})


def test_the_mire_tyrant_keeps_the_north_beacon_and_falls_only_once():
    _, world = hold(FEN_START, keep_enemies=True)
    (tyrant,) = [e for e in world.enemies if e.type.id == "mire_tyrant"]
    north = max(beacons(world), key=lambda b: -b.tz)
    assert math.hypot(tyrant.x - north.x, tyrant.z - north.z) < 5 * TileMap.TILE
    assert tyrant.type.once and not tyrant.type.boss and tyrant.loot == "fenbane"
    assert {e.type.id for e in world.enemies} >= {"fen_lurk", "bilegut"}


# --- the Sallow Fen and the Gargoyle Way ----------------------------------------------------------------

ROAD = range(28, 33)  # the Gargoyle Way's five lanes, from the fen gate up to the long bridge


def step_to(world, at):
    world.player.x, world.player.z = TileMap.center(*at)
    world._update_regions()


def test_the_north_road_lands_you_in_the_sallow_fen_and_the_keep_stair_in_the_cinderhold():
    _, world = hold(FEN_START)
    assert world.region_at(*TileMap.center(*FEN_START)) == "Sallow Fen"
    assert world.region_at(*TileMap.center(35, 118)) == "Sallow Fen"  # the fen's watch-post shrine
    for at in ((47, 3), (33, 26), (36, 62), (30, 58)):  # the keep stair, two shrines, the bridge head
        assert world.region_at(*TileMap.center(*at)) == "The Cinderhold", at


def test_going_through_the_fen_gate_raises_the_cinderhold_and_coming_back_the_fen():
    game, world = hold((30, 72))
    world._update_regions()  # settles where you start, silently
    assert world.region == "Sallow Fen" and game.titles == []
    step_to(world, (30, 71))
    assert game.titles == [], "still in the fen"
    step_to(world, (30, 69))
    step_to(world, (30, 68))
    step_to(world, (31, 68))
    assert game.titles == ["The Cinderhold"], "once, on crossing"
    step_to(world, (30, 71))
    assert game.titles == ["The Cinderhold", "Sallow Fen"]


def test_the_gargoyle_way_runs_straight_and_its_gargoyles_face_it_from_their_niches():
    _, world = hold(FEN_START)
    for z in range(58, 68):
        for x in ROAD:
            assert not world.map[x, z].solid, (x, z)
    statues = [s for s in world.map.entities if s.kind == "gargoyle_statue" and 58 <= s.tz <= 68]
    assert len(statues) == 4
    for s in statues:
        assert s.tx not in ROAD
        assert float(s.props["yaw"]) == (0 if s.tx < ROAD.start else 180), "facing the road"
    assert not any(
        s.kind in ("rubble", "slag_heap") and s.tx in ROAD and 58 <= s.tz <= 68 for s in world.map.entities
    )


def test_the_great_wall_over_the_moat_is_cracked_and_the_fires_behind_it_glow_through():
    """Seen from the long bridge, the great wall's face over the moat is split by cracks in the bays
    between its great windows, and the moat's cliffs and the fen's curtain wall are too, in soot-black
    with the fortress's fires glowing through many of them; none splits by a gate, a lavafall or a
    window hung on the wall."""
    from ashen_vault.render.world_view import CRACK_TONES

    _game, world = hold(FEN_START)
    m = world.map
    cracks = [p for p in world.props if p.kind == "wall_crack"]
    face = [c for c in cracks if c.tz == 30 and m[c.tx, 31].chasm]  # the great wall's face over the moat
    assert len(face) >= 5
    assert all(c.y >= m[c.tx, c.tz].top - float(m.meta["crack_span"]) - 1e-6 for c in face)
    assert len([c for c in cracks if m[c.tx, c.tz].wall_tex == "cliff_rock"]) >= 6  # the moat's cliffs
    assert len([c for c in cracks if c.tz == FEN_GATE_Z]) >= 4  # the fen's curtain wall
    assert {c.props["stone"] for c in cracks} <= {"black_brick", "cliff_rock"} <= set(CRACK_TONES)
    glowing = [c for c in cracks if c.props["seep"] == "true"]
    assert 0.3 * len(cracks) <= len(glowing) <= 0.7 * len(cracks)
    for e in (e for e in m.entities if e.kind == "lavafall"):  # two tiles clear of each lavafall
        assert all(abs(c.x / TileMap.TILE - (e.tx + 0.5)) > 2 for c in face), e.tx
    for c in face:  # its spread stays off the windows' tiles
        for e in (e for e in m.entities if e.kind == "great_window"):
            lo, hi = c.x - float(c.props["reach"]), c.x + float(c.props["reach"])
            assert hi <= e.tx * TileMap.TILE + 1e-6 or lo >= (e.tx + 1) * TileMap.TILE - 1e-6, (c.tx, e.tx)


def test_the_great_walls_face_is_dressed_with_buttresses_drains_and_gibbets():
    """The great wall over the moat carries buttresses, drains of slag and gibbets on its own tiles, out
    of reach, clear of the bridge head, and a smelting house's flues rise behind the front."""
    _game, world = hold(FEN_START)
    m = world.map
    face = [e for e in m.entities if e.kind in ("wall_buttress", "slag_runnel", "gibbet_cages")]
    assert {e.kind for e in face} == {"wall_buttress", "slag_runnel", "gibbet_cages"}
    for e in face:
        assert e.tz == 30 and m[e.tx, e.tz].solid and m[e.tx, 31].chasm, (e.kind, e.tx)
        assert not 20 <= e.tx <= 36  # clear of the bridge head
    assert [e for e in m.entities if e.kind == "chimney_cluster"]
