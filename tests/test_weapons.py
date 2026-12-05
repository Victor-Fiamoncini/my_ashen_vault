import math
import os
import random
from types import SimpleNamespace

from ashen_vault import MAP_DIR
from ashen_vault.ai.enemy import Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.player import weapons
from ashen_vault.player.combat import Combat
from ashen_vault.player.inventory import Inventory
from ashen_vault.player.items import Items
from ashen_vault.player.player import Player
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.world import World
from conftest import risen


def armed(weapon_id, level=99):
    p = Player(inventory=Inventory(right=weapon_id))
    p.stats.level = level
    return p


ALL_WEAPONS = [i for i in Items.ALL.values() if i.kind == "weapon"] + [Items.FISTS]


def test_every_weapon_has_light_and_heavy_attacks_that_cost_stamina():
    assert len(ALL_WEAPONS) >= 17
    for item in ALL_WEAPONS:
        assert item.category in weapons.CATEGORY_NAMES, item.id
        assert item.category in weapons.TEMPO, item.id
        light = weapons.attack(item)
        heavy = weapons.attack(item, weapons.HEAVY)
        assert (light.kind, heavy.kind) == ("light", "heavy")
        assert not light.heavy and heavy.heavy, item.id
        assert heavy.damage > light.damage or heavy.targets > light.targets or heavy.cone < 0
        assert 0 < light.stamina < heavy.stamina, item.id
        assert light.time < heavy.time, item.id


def test_bigger_weapons_swing_slower():
    p_katana, p_sword, p_zwei = armed("katana"), armed("rusted_sword"), armed("zweihander")
    for p in (p_katana, p_sword, p_zwei):
        assert p.start_swing()
    assert p_katana.swing_time < p_sword.swing_time < p_zwei.swing_time
    assert weapons.tempo(Items.get("nodachi")) > weapons.tempo(Items.get("katana"))


def test_heavy_swing_spends_stamina_and_lasts_longer():
    p = armed("claymore")
    light = armed("claymore")
    assert p.start_swing(kind=weapons.HEAVY).name == "Overhead cleave"
    assert math.isclose(p.stamina.value, 1 - p.attack.stamina)
    light.start_swing()
    assert light.stamina.value < 1.0, "light attacks cost stamina too"
    assert p.swing_time > light.swing_time
    assert p.swing_hit_at > light.swing_hit_at


def test_winded_heavy_falls_back_to_light_and_exhaustion_stops_swings():
    p = armed("war_hammer")
    p.stamina.value = 0.2  # a ground slam costs more than that
    assert not p.can_heavy()
    assert p.start_swing(kind=weapons.HEAVY).name == "Smash"
    assert p.stamina.value < 0.2
    tired = armed("rusted_sword")
    tired.stamina.drain(99)
    assert tired.stamina.exhausted
    assert tired.start_swing() is None


def test_sprint_drains_slower_than_before():
    from ashen_vault.player.combat import Stamina

    assert Stamina.DRAIN_TIME >= 5.0


def test_the_quick_attack_is_gone():
    assert not hasattr(weapons, "QUICK") and not hasattr(weapons, "DOUBLE_CLICK")
    assert all(
        set(moves) <= {weapons.LIGHT, weapons.HEAVY, weapons.SECRET} for moves in weapons.MOVESETS.values()
    )
    assert not hasattr(armed("rusted_sword"), "double_strike")


def test_every_weapon_gauge_refills_slower_than_its_speed():
    assert weapons.GAUGE_REFILL > 1
    for item in ALL_WEAPONS:
        assert weapons.refill_time(item) == item.speed * weapons.GAUGE_REFILL, item.id
    p = armed("rusted_sword")
    speed = Items.get("rusted_sword").speed
    gauge = p.gauge("right")
    gauge.spend()
    p.update_timers(speed)
    assert not gauge.full, "a speed's worth of seconds no longer fills it"
    p.update_timers(speed * (weapons.GAUGE_REFILL - 1) + 0.01)
    assert gauge.full


def test_weight_classes_scale_cost_damage_and_tempo():
    hatchet, great = Items.get("hatchet"), Items.get("great_iron_hammer")
    assert (weapons.weight(hatchet), weapons.weight(great)) == ("light", "great")
    for kind in (weapons.LIGHT, weapons.HEAVY):
        assert weapons.attack(hatchet, kind).stamina < weapons.attack(great, kind).stamina
    assert weapons.attack(hatchet, weapons.HEAVY).damage < weapons.attack(great, weapons.HEAVY).damage
    assert weapons.tempo(hatchet) < weapons.tempo(great)
    base = weapons.MOVESETS["sword"][weapons.HEAVY]
    sizes = ["light", "medium", "heavy", "great"]
    costs = [weapons.WEIGHTS[w][weapons.HEAVY][0] for w in sizes]
    hits = [weapons.WEIGHTS[w][weapons.HEAVY][1] for w in sizes]
    assert costs == sorted(costs) and hits == sorted(hits)
    for w in sizes:
        st = {k: weapons.WEIGHTS[w][k][0] for k in (weapons.LIGHT, weapons.HEAVY)}
        assert base.stamina * st[weapons.HEAVY] < 1.0
    for item in ALL_WEAPONS:
        assert item.weight in weapons.WEIGHTS, item.id
        assert weapons.attack(item, weapons.HEAVY).stamina < 0.8, f"{item.id}: a heavy must be affordable"
        if weapons.has_secret(item):
            assert weapons.attack(item, weapons.SECRET).stamina < 1.0, item.id


def test_the_heavier_class_of_a_category_costs_more_for_its_heavy():
    claymore, zwei = Items.get("claymore"), Items.get("zweihander")
    assert weapons.attack(claymore, weapons.HEAVY).stamina < weapons.attack(zwei, weapons.HEAVY).stamina
    p = armed("zweihander")
    p.charge_t = weapons.CHARGE_TIME
    a = p.start_swing(kind=weapons.HEAVY)
    assert math.isclose(1 - p.stamina.value, a.stamina)


def test_hit_stop_holds_the_swing():
    p = armed("war_hammer")
    p.start_swing()
    p.update_timers(0.1)
    t = p.swing_t
    p.land_hit(object())
    p.update_timers(0.01)
    assert p.swing_t == t


def ctx(**kw):
    return weapons.Context(**kw)


def test_secret_attacks_need_their_moment():
    katana, whip, axe, club, hammer, sword = (
        Items.get(i)
        for i in ("katana", "leather_whip", "bearded_axe", "oak_cudgel", "war_hammer", "ashblade")
    )
    H, L = weapons.HEAVY, weapons.LIGHT
    assert weapons.secret(katana, H, ctx(charge_t=1.3, still_t=2.0)).name == "Sheathed Draw"
    assert weapons.secret(katana, H, ctx(charge_t=1.3, still_t=0.5)) is None, "moved during the draw"
    assert weapons.secret(katana, H, ctx(charge_t=0.5, still_t=2.0)) is None
    assert weapons.secret(whip, H, ctx(sprinting=True, since_sprint=0)).name == "Snare"
    assert weapons.secret(whip, H, ctx()) is None
    assert weapons.secret(axe, H, ctx(since_sprint=0.3)).name == "Leaping Hew"
    assert weapons.secret(axe, H, ctx(since_sprint=1.0)) is None
    assert weapons.secret(club, L, ctx(combo=2)).name == "Skull-ringer"
    assert weapons.secret(club, L, ctx(combo=1)) is None
    assert weapons.secret(club, H, ctx(combo=5)) is None
    assert weapons.secret(hammer, H, ctx(since_hit=0.5)).name == "Aftershock"
    assert weapons.secret(hammer, H, ctx()) is None
    assert weapons.secret(sword, H, ctx(sprinting=True, since_hit=0, charge_t=5, still_t=9)) is None
    for item in ALL_WEAPONS:
        if weapons.has_secret(item):
            s = weapons.attack(item, weapons.SECRET)
            assert s.kind == "secret" and s.heavy and s.stamina > 0


def test_player_unleashes_the_club_secret_on_the_third_blow():
    p = armed("oak_cudgel")
    foe = object()
    for _ in range(2):
        p.start_swing()
        p.land_hit(foe)
        p.swing_t = None
        p.stamina.fill()
    assert p.start_swing().name == "Skull-ringer"
    assert p.combo_n == 0


def test_hammer_answers_a_blow_with_the_aftershock():
    p = armed("war_hammer")
    p.charge_t = weapons.CHARGE_TIME
    assert p.start_swing(kind=weapons.HEAVY).name == "Ground slam"
    p.swing_t = None
    p.stamina.fill()
    p.take_blow(5, 3, 0)
    p.charge_t = weapons.CHARGE_TIME
    assert p.start_swing(kind=weapons.HEAVY).name == "Aftershock"


def test_shields_and_spells_never_swing():
    p = Player(inventory=Inventory(right="rusted_sword"))
    p.inventory.add("buckler")
    p.inventory.equip("buckler", "right")
    assert p.start_swing("right") is None
    assert p.start_swing("left") is None, "the left hand holds the spell"
    assert p.stamina.value == 1.0 and not p.swinging


def test_katana_draw_from_a_still_hold():
    p = armed("katana")
    p.update_timers(1.5)
    p.charge_t = 1.3
    assert p.start_swing(kind=weapons.HEAVY).name == "Sheathed Draw"


def test_the_katana_lunges_and_the_long_katanas_cut_back_the_other_way():
    katana = weapons.attack(Items.get("katana"), weapons.HEAVY)
    assert katana.motion == "thrust" and katana.lunge == 1.0 and katana.name == "Lunging thrust"
    for id_ in ("moonless_tachi", "nodachi"):
        heavy = weapons.attack(Items.get(id_), weapons.HEAVY)
        assert heavy.motion == "slash_left" and heavy.lunge == 0, id_
        assert heavy.kind == weapons.HEAVY and heavy.cone < katana.cone, "a cut reaches wider than a thrust"


def test_a_heavy_override_leaves_the_rest_of_the_moveset_alone():
    base = weapons.MOVESETS["katana"]
    for id_ in ("moonless_tachi", "nodachi"):
        item = Items.get(id_)
        moves = weapons.moveset(item)
        assert moves[weapons.LIGHT] is base[weapons.LIGHT]
        assert moves[weapons.SECRET] is base[weapons.SECRET]
        assert weapons.tempo(item) == weapons.TEMPO["katana"] + weapons.WEIGHT_TEMPO[item.weight]
        # The Sheathed Draw still comes out of a still hold.
        p = armed(id_)
        p.update_timers(1.5)
        p.charge_t = 1.3
        assert p.start_swing(kind=weapons.HEAVY).name == "Sheathed Draw", id_
        # A plain charged heavy is the reverse cut, and costs what the category's heavy costs.
        p = armed(id_)
        p.charge_t = weapons.CHARGE_TIME
        a = p.start_swing(kind=weapons.HEAVY, secrets=False)
        assert a.motion == "slash_left"
        assert a.stamina == weapons.sized(item, base[weapons.HEAVY]).stamina * p.burden.cost
    assert weapons.moveset(Items.get("katana")) is base


def test_damage_multiplier():
    base = Combat.damage(10, 4, 1.0, 0)
    assert Combat.damage(10, 4, 1.0, 0, mult=2.0) == base * 2


def test_heavy_blow_staggers_the_boss_when_a_light_one_does_not():
    boss = risen(Enemy(EnemyTypes.get("royal_executioner"), 0, 0, rng=random.Random(1)))
    boss.take_hit(10)
    assert boss.state != "hurt"
    boss.take_hit(10, poise_mult=2.0)
    assert boss.state == "hurt"


def fake_world(*enemy_xz):
    """Just enough of a World for melee_targets: the player at the origin facing +X."""
    enemies = [Enemy(EnemyTypes.get("bone_walker"), x, z, rng=random.Random(1)) for x, z in enemy_xz]
    player = Player()
    player.yaw = 0.0
    return SimpleNamespace(player=player, enemies=enemies, can_see=lambda *_: True)


def test_melee_cone_and_limit():
    w = fake_world((1.5, 0.0), (0.0, 1.6), (-1.5, 0.0), (1.8, 0.3))
    ahead = World.melee_targets(w, 2.0)
    assert ahead == [w.enemies[0], w.enemies[3]]
    assert World.melee_targets(w, 2.0, limit=1) == [w.enemies[0]]
    everywhere = World.melee_targets(w, 2.0, cone=-1)
    assert set(everywhere) == set(w.enemies)
    narrow = World.melee_targets(w, 2.0, cone=0.99)
    assert narrow == [w.enemies[0]]


def _move(category, kind):
    return weapons.MOVESETS[category][kind]


def test_sweeping_cuts_cleave_and_thrusts_do_not():
    for category in ("sword", "katana"):
        cut = _move(category, weapons.LIGHT)
        assert cut.targets == weapons.CLEAVE and cut.cone == weapons.CLEAVE_CONE, category
    assert weapons.HEAVY_OVERRIDES["nodachi"].targets == weapons.CLEAVE
    for category, kind in (
        ("katana", weapons.HEAVY),  # the lunging thrust
        ("fists", weapons.LIGHT),  # a jab
        ("whip", weapons.LIGHT),  # the crack of its tip
        ("mace", weapons.LIGHT),  # overhand blows drop straight onto one foe
        ("hammer", weapons.LIGHT),
        ("sword", weapons.HEAVY),
    ):
        assert _move(category, kind).targets == weapons.SINGLE, (category, kind)


def test_a_cut_goes_through_two_foes_side_by_side_where_a_thrust_stops_on_one():
    off = math.radians(40)
    w = fake_world((1.4, 0.0), (1.6 * math.cos(off), 1.6 * math.sin(off)))
    katana = Items.get("katana")
    cut = weapons.attack(katana)
    both = World.melee_targets(w, katana.reach * cut.reach, cut.cone, cut.targets)
    assert both == w.enemies  # nearest first
    thrust = weapons.attack(katana, weapons.HEAVY)
    assert World.melee_targets(w, katana.reach * thrust.reach, thrust.cone, thrust.targets) == [w.enemies[0]]


def test_keep_has_the_new_weapon_chests():
    m = MapLoader.load_file(os.path.join(MAP_DIR, "abandoned_prison.map"))
    items = {s.props.get("item") for s in m.entities if s.kind == "chest"}
    assert {"claymore", "war_hammer"} <= items


def test_only_heavy_and_great_weapons_land_heavy_blows():
    for heavy in ("bastard_sword", "claymore", "zweihander", "war_hammer"):
        assert weapons.is_heavy(Items.get(heavy)), heavy
    for light in ("katana", "leather_whip", "rusted_sword", "mace"):
        assert not weapons.is_heavy(Items.get(light)), light
    assert not weapons.is_heavy(SimpleNamespace(weight=None))  # unweighted is medium
