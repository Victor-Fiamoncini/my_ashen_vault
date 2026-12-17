"""Headless checks for the raylib-free parts of the renderer."""

import functools
import math
import random

import pytest

from ashen_vault import map_path, screen
from ashen_vault.render import models, parts, rig, texture_gen, verdant_models, weapon_models
from ashen_vault.render.mesh_builder import MeshBuilder
from ashen_vault.ui import tinyfont
from ashen_vault.world import gibbets, winches
from ashen_vault.world.map_loader import MapLoader

# Generating every texture takes seconds; the tests only read them, so they share one set.
_all_textures = functools.cache(texture_gen.all_textures)


def test_textures_are_rgba_64():
    tex = _all_textures()
    for name, data in tex.items():
        assert len(data) == 64 * 64 * 4, name
    assert tex["iron_bars"][3] == 255  # bar pixel at (0, 0)


def test_mesh_builder_batches_shipped_maps():
    for name in (
        "ashen_cemetery",
        "harrowmere",
        "abandoned_prison",
        "verdant_hollow",
        "cinderhold",
        "cinder_keep",
        "harrow_sewers",
        "vesperholm",
        "old_harrowmere",
        "vigil_chapel",
        "herrans_castle",
        "herran_laboratory",
    ):
        m = MapLoader.load_file(map_path(name))
        b = MeshBuilder(m, lights=MeshBuilder.lights_for(m)).build()
        assert b.batches
        for batch in b.batches.values():
            assert batch.vertex_count % 3 == 0
            assert len(batch.uvs) == batch.vertex_count * 2
            assert all(0.0 <= c <= 1.0 for c in batch.colors)


def test_rig_matrix_math():
    m = rig.mul(rig.translate(1, 2, 3), rig.scale(2, 2, 2))
    assert m[3] == 1 and m[7] == 2 and m[11] == 3 and m[0] == 2


def test_tinyfont_glyphs_and_width():
    for ch, rows in tinyfont.GLYPHS.items():
        assert len(rows) == tinyfont.HEIGHT, ch
        assert all(0 <= r < 8 for r in rows), ch
    for ch, rows in tinyfont.MICRO.items():
        assert len(rows) == tinyfont.MICRO_HEIGHT and all(0 <= r < 8 for r in rows), ch
    assert [r[1] for r in tinyfont.rects("I", 0, 0, tinyfont.MICRO)] == [0, 1, 2, 3]
    assert tinyfont.width("HP 40") == 5 * tinyfont.ADVANCE - 1
    assert tinyfont.width("") == 0
    # Unknown characters draw as blanks instead of raising; lower case is upper-cased.
    assert list(tinyfont.rects("~", 0, 0)) == []
    assert list(tinyfont.rects("i", 0, 0)) == list(tinyfont.rects("I", 0, 0))
    # "-" is one 3 px run on the middle row.
    assert list(tinyfont.rects("-", 10, 20)) == [(10, 22, 3, 1)]


def test_to_internal_undoes_letterbox():
    assert screen.to_internal(480, 360, 960, 720) == (160, 120)
    # 1920x1080: scale 4.5, the 1440 px wide picture starts 240 px in.
    assert screen.to_internal(240, 0, 1920, 1080) == (0, 0)
    assert screen.to_internal(240 + 4.5 * 10, 4.5 * 20, 1920, 1080) == (10, 20)
    assert screen.to_internal(100, 500, 1920, 1080) is None
    assert screen.to_internal(1800, 500, 1920, 1080) is None


def test_menu_hit_testing():
    # list_menu(x=40, y=30, w=240): rows start at y + 20, 11 px each.
    assert screen.list_row_at(40, 30, 240, 3, 50, 50) == 0
    assert screen.list_row_at(40, 30, 240, 3, 50, 50 + 22) == 2
    assert screen.list_row_at(40, 30, 240, 3, 50, 50 + 33) is None  # below the last row
    assert screen.list_row_at(40, 30, 240, 3, 50, 40) is None  # on the title
    assert screen.list_row_at(40, 30, 240, 3, 300, 50) is None  # past the right edge
    assert screen.centered_row_at(160, 140, 14, 3, 50, 160, 140) == 0
    assert screen.centered_row_at(160, 140, 14, 3, 50, 120, 140 + 28) == 2
    assert screen.centered_row_at(160, 140, 14, 3, 50, 160, 140 + 42) is None
    assert screen.centered_row_at(160, 140, 14, 3, 50, 20, 140) is None


def test_fungus_glows_teal_by_default():
    m = MapLoader.load_file(map_path("verdant_hollow"))
    lights = MeshBuilder.lights_for(m)
    fungus = [s for s in m.entities if s.kind == "fungus"]
    assert fungus
    plain = [s for s in fungus if "color" not in s.props]  # the Sporefold's has faded
    teal = [l for l in lights if l.color == [0.3, 0.85, 0.65]]
    assert plain and len(teal) == len(plain)
    assert all(l.y < 1.6 + 1.2 for l in teal)


def test_light_at_weighs_every_light_that_reaches_a_point():
    """Lights are filed by the squares they reach; a point lit from its square's lights alone takes
    the same light as one lit by every light on the map, a kindled one too."""
    from ashen_vault.render import mesh_builder

    m = MapLoader.load_file(map_path("cinderhold"))
    b = MeshBuilder(m, lights=MeshBuilder.lights_for(m))
    b.add_light(mesh_builder.Light(31.0, 1.5, 17.0, 9.0, [1.0, 0.6, 0.3]))
    rng = random.Random(7)
    for _ in range(400):
        x, y, z = rng.uniform(-4, 140), rng.uniform(0, 6), rng.uniform(-4, 140)
        n = (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))
        keep = 1.0 - m.tile_at(x + n[0] * 0.05, z + n[2] * 0.05).dark
        every = [c * keep for c in b.ambient]
        for light in b.lights:
            mesh_builder._shine(light, every, x, y, z, *n)
        assert b.light_at(x, y, z, *n) == every


class _RecordingGpu:
    """Stands in for Gpu: counts the parts a model draws instead of touching raylib."""

    def __init__(self):
        self.parts = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        assert kind in (
            "cube",
            "sphere",
            "cyl",
            "cone",
            "quad",
            "blade",
            "lozenge",
            "wedge",
            "frustum",
            "pyramid",
        )
        assert all(0 <= c <= 255 for c in rgb), rgb
        self.parts.append((kind, matrix[7]))


def test_every_enemy_model_draws_in_every_state():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    for type_ in EnemyTypes.ALL.values():
        for state in ("idle", "chase", "windup", "attack", "recover", "hurt", "dead"):
            gpu = _RecordingGpu()
            e = Enemy(type_, 0, 0, rng=random.Random(0))
            e.state = state
            e.state_t = 0.1
            e.anim_t = 1.3
            models.enemy(rig.Rig(gpu), e)
            assert len(gpu.parts) >= 4, (type_.id, state)
            # Nothing sinks far below the floor (the y of each part's origin).
            assert min(y for _, y in gpu.parts) > -0.3, (type_.id, state)


def test_jungle_props_and_relic_icons_draw():
    from ashen_vault.player.items import Items
    from ashen_vault.render import models

    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    models.jungle_tree(r, 3, 0.5)
    models.fungus(r, 2, 0.5)
    models.vine_door(r, 0.5)
    models.cocoon(r, 4)
    models.cocoon(r, 4, broken=True)
    models.frog_idol(r, 0.0)
    models.frog_idol(r, 0.5)
    models.secret_wall(r, 6.0, 0.3, tex="vine_wall")
    for id_ in Items.ALL:
        models.item(r, id_, 0.5)
    assert len(gpu.parts) > 100


class _ExtentGpu:
    """Tracks how high a model reaches (corner of every part) and whether anything still glows."""

    def __init__(self):
        self.top = -1e9
        self.bottom = 1e9
        self.glows = 0

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        for cx in (-0.5, 0.5):
            for cy in (-0.5, 0.5):
                for cz in (-0.5, 0.5):
                    y = m[4] * cx + m[5] * cy + m[6] * cz + m[7]
                    self.top, self.bottom = max(self.top, y), min(self.bottom, y)
        self.glows += glow


JUNGLE_ENEMIES = (
    *("snare_bloom", "bark_husk", "stump_mimic", "loom_mother", "loom_brood"),
    *("rafter_spider", "silk_spinner"),
)


def _extent(type_id, state, state_t):
    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    e = Enemy(EnemyTypes.get(type_id), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.anim_t = state, state_t, 1.3
    gpu = _ExtentGpu()
    models.enemy(rig.Rig(gpu), e)
    return e, gpu


def test_death_fall_eases_from_alive_to_settled():

    e, _ = _extent("loom_mother", "idle", 5.0)
    assert parts.death_fall(e) == 0.0
    e.state, e.state_t = "dead", 0.0
    assert parts.death_fall(e) == 0.0
    e.state_t = 0.3
    assert 0.0 < parts.death_fall(e) < 1.0
    e.state_t = 5.0
    assert parts.death_fall(e) == 1.0


def test_every_enemy_collapses_into_a_death_pose():
    from ashen_vault.ai.enemy_types import EnemyTypes

    for type_id in EnemyTypes.ALL:
        _, alive = _extent(type_id, "chase", 0.5)  # awake: a Stump Mimic at rest is already stump-sized
        e, dead = _extent(type_id, "dead", 3.0)
        # The body sinks into its death pose, and the ash dissolve's span covers it, so it crumbles
        # from its real top rather than losing its top all at once.
        assert dead.top < alive.top, type_id
        span_top = (e.type.hover + e.type.height / 2) if e.type.hover else e.type.height
        assert dead.top <= span_top * 1.1, (type_id, dead.top, span_top)
        # Nothing sinks further through the floor in death than it does alive (a husk's roots dig in).
        assert dead.bottom >= min(alive.bottom, 0.0) - 0.15, (type_id, dead.bottom, alive.bottom)


def test_a_spell_can_strike_a_hovering_body_wherever_it_is_drawn():
    """A hovering foe's shot span reaches up its drawn body: Bellows hovers by its talons, its chest and
    head a metre and more above them, and bolts aimed at those once sailed through."""
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.world import shots

    for type_id, t in EnemyTypes.ALL.items():
        if t.hover is None:
            continue
        _, alive = _extent(type_id, "chase", 0.5)
        _, hi = shots.body_span(t, 0.0)
        assert hi >= alive.top * 0.85, (type_id, hi, alive.top)


def test_dead_glowing_enemies_go_dark():
    for type_id in (
        "loom_mother",
        "bark_husk",
        "royal_executioner",
        "mimic",
        "cinder_wisp",
        "sewer_rat",
        "pale_sentinel",
        "lantern_wraith",
        "moonhound",
        "veiled_knight",
        "moon_duchess",
        "glassmite",
        "grafted_footman",
        "castellan_warden",
        "amalgam",
        "herran",
        "harpy",
        "fen_lurk",
        "bilegut",
        "mire_tyrant",
        "rafter_spider",
        "silk_spinner",
    ):
        _, alive = _extent(type_id, "idle", 0.5)
        _, dead = _extent(type_id, "dead", 3.0)
        assert alive.glows > 0 and dead.glows == 0, type_id


def test_long_lists_scroll():
    assert screen.scroll_into_view(0, 3, 30) == 0
    assert screen.scroll_into_view(0, 12, 30) == 12 - screen.LIST_ROWS + 1
    assert screen.scroll_into_view(5, 3, 30) == 3
    assert screen.scroll_into_view(19, 29, 30) == 30 - screen.LIST_ROWS
    assert screen.scroll_into_view(4, 2, 5) == 0
    # Scrolled by 10: the first visible row is item 10; rows past the visible window miss.
    assert screen.list_row_at(40, 30, 240, 30, 50, 50, first=10, visible=11) == 10
    assert screen.list_row_at(40, 30, 240, 30, 50, 50 + 11 * 11, first=10, visible=11) is None


def test_motions_start_at_rest_land_on_the_blow_and_end_part_way_home():
    from ashen_vault.render import models

    for motion, (_, strike, follow) in models.MOTIONS.items():
        assert models._motion(motion, 0.0) == models.REST, motion
        end = models._motion(motion, 1.0)
        assert all(abs(a - b) < 1e-9 for a, b in zip(end, models._settle(motion), strict=True)), motion
        # Settled between the follow-through and rest: the view blends the rest of the way home.
        for e, f in zip(end, follow, strict=True):
            assert abs(e) <= abs(f) + 1e-9, motion
        hit = models._motion(motion, 0.45, hit_at=0.45)
        assert all(abs(a - b) < 1e-9 for a, b in zip(hit, strike, strict=True)), motion


class _PlacingGpu:
    """Stands in for Gpu: keeps where every part is drawn (its matrix translation)."""

    def __init__(self):
        self.at = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        self.at.append((matrix[3], matrix[7], matrix[11]))


def _view_frame(p, blends, t):
    from ashen_vault.render import models

    gpu = _PlacingGpu()
    models.weapon_view(rig.Rig(gpu), p, 0.0, t=t, blends=blends)
    return gpu.at


def _jump(a, b):
    assert len(a) == len(b)
    return max(math.dist(u, v) for u, v in zip(a, b, strict=True))


def test_a_swing_eases_home_after_it_ends_instead_of_snapping():
    from ashen_vault.player import view_blend, weapons
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.player import Player

    p = Player(inventory=Inventory(right="mace"))  # no trail: every frame draws the same parts
    blends = view_blend.ViewBlends()
    t, dt = 1.0, 1 / 60
    _view_frame(p, blends, t)
    p.start_swing()
    frames = []
    while p.swinging:
        t += dt
        p.update_timers(dt)
        frames.append(_view_frame(p, blends, t))
    recover = view_blend.RECOVER * weapons.tempo(p.hand_item("right"))
    after = []
    for _ in range(round(recover / dt) + 2):
        t += dt
        after.append(_view_frame(p, blends, t))
    # The frame after the swing ends carries on at the pace the swing was going, still on its way home...
    assert (
        0.2 * _jump(frames[-2], frames[-1])
        < _jump(frames[-1], after[0])
        < 1.25 * _jump(frames[-2], frames[-1])
    )
    # ...slowing as it arrives, and there once the recovery is over.
    assert _jump(after[-3], after[-2]) < _jump(after[0], after[1])
    rest = _view_frame(Player(inventory=Inventory(right="mace")), view_blend.ViewBlends(), t)
    assert _jump(after[0], rest) > 0.05
    assert _jump(after[-1], rest) < 1e-6


def test_a_swing_started_before_the_arm_is_home_picks_up_where_the_arm_is():
    from ashen_vault.player import view_blend
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.player import Player

    p = Player(inventory=Inventory(right="mace"))
    blends = view_blend.ViewBlends()
    t, dt = 1.0, 1 / 60
    p.start_swing()
    while p.swinging:
        t += dt
        p.update_timers(dt)
        _view_frame(p, blends, t)
    for _ in range(3):  # a few frames into the recovery
        t += dt
        before = _view_frame(p, blends, t)
    p.stamina.fill()
    assert p.start_swing()
    t += dt
    p.update_timers(dt)
    snapped = _view_frame(p, view_blend.ViewBlends(), t)  # where the new swing alone would put the arm
    assert _jump(before, _view_frame(p, blends, t)) < 0.5 * _jump(before, snapped)


def test_a_raised_shield_comes_up_over_a_few_frames():
    from ashen_vault.player import view_blend
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.player import Player

    p = Player(inventory=Inventory(right="rusted_sword", left="buckler"))
    blends = view_blend.ViewBlends()
    low = _view_frame(p, blends, 1.0)
    p.guarding = True
    first = _view_frame(p, blends, 1.0 + 1 / 60)
    up = _view_frame(p, blends, 1.0 + view_blend.GUARD + 0.05)
    assert 0 < _jump(low, first) < _jump(low, up)


def test_every_attack_motion_has_a_pose():
    from ashen_vault.player import weapons
    from ashen_vault.render import models

    for moves in weapons.MOVESETS.values():
        for a in moves.values():
            assert a.motion in models.MOTIONS or a.motion in ("jab", "hook"), a.motion


def test_first_person_view_draws_every_hand_and_swing():
    from ashen_vault.player import weapons
    from ashen_vault.player.inventory import SPELL, Inventory
    from ashen_vault.player.items import Items
    from ashen_vault.player.player import Player
    from ashen_vault.render import models

    held = [i.id for i in Items.ALL.values() if i.kind in ("weapon", "shield")]
    for body in (None, "ringmail", "blackened_plate"):
        for gloves in (None, "iron_gauntlets", "chain_mitts"):
            for id_ in [*held, None]:
                inv = Inventory(right=None, left=SPELL, body=body, hands=gloves)
                if id_:
                    inv.add(id_)
                    inv.equip(id_)
                p = Player(inventory=inv)
                p.spells = ["flame"]
                for kind in (weapons.LIGHT, weapons.HEAVY, None):
                    p.swing_t = None
                    p.guarding = kind is None
                    p.stamina.fill()
                    hand = "right"
                    if kind and p.hand_item(hand).kind == "weapon":
                        p.start_swing(hand, kind, secrets=False)
                        p.swing_t = p.swing_time * 0.5
                    gpu = _RecordingGpu()
                    models.weapon_view(rig.Rig(gpu), p, 0.0, t=1.0)
                    assert len(gpu.parts) >= 6, (id_, body, gloves, kind)
    # Edged weapons leave a smear of ghost blades through the blow; blunt ones don't.
    for id_, smears in (("rusted_sword", True), ("katana", True), ("mace", False)):
        p = Player(inventory=Inventory(right=id_))
        p.start_swing()
        p.swing_t = p.swing_hit_at
        gpu = _RecordingGpu()
        models.weapon_view(rig.Rig(gpu), p, 0.0)
        ghosts = models.TRAIL_GHOSTS if smears else 0
        blades = sum(1 for kind, _ in gpu.parts if kind == "blade")
        assert blades >= ghosts and (blades >= 1 if smears else blades == 0), id_
    # Holding a katana heavy settles into the draw stance without errors.
    p = Player(inventory=Inventory(right="katana"))
    p.charge_t = 1.0
    gpu = _RecordingGpu()
    models.weapon_view(rig.Rig(gpu), p, 0.0)
    assert gpu.parts


def test_every_special_move_has_a_pose():
    import random

    from ashen_vault.ai.enemy import COMBO_GAP, MOVES, Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    for type_ in EnemyTypes.ALL.values():
        for move in (*type_.moves, *type_.phase_moves, "kindle"):
            for state, t in (("windup", 0.3), ("attack", 0.05), ("attack", COMBO_GAP * 2.2)):
                gpu = _RecordingGpu()
                e = Enemy(type_, 0, 0, rng=random.Random(0))
                e.state, e.state_t, e.anim_t, e.attack_kind = state, t, 1.3, move
                e.phase2 = move in type_.phase_moves
                models.enemy(rig.Rig(gpu), e)
                assert len(gpu.parts) >= 4, (type_.id, move, state)
                if type_.id in ("royal_executioner", "gaoler"):
                    assert min(y for _, y in gpu.parts) > -0.3, (type_.id, move, state)
        assert set(type_.moves) <= set(MOVES), type_.id


def test_the_executioners_axe_burns_in_his_second_phase():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    e = Enemy(EnemyTypes.get("royal_executioner"), 0, 0, rng=random.Random(0))
    e.state, e.anim_t = "chase", 1.0
    calm, burning = _ExtentGpu(), _ExtentGpu()
    models.enemy(rig.Rig(calm), e)
    e.phase2 = True
    models.enemy(rig.Rig(burning), e)
    assert burning.glows > calm.glows


def _drawn(type_id, phase2=False, state="chase"):
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    e = Enemy(EnemyTypes.get(type_id), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.anim_t, e.phase2 = state, 0.5, 1.0, phase2
    gpu = _ExtentGpu()
    models.enemy(rig.Rig(gpu), e)
    count = _RecordingGpu()
    models.enemy(rig.Rig(count), e)
    return gpu, len(count.parts)


def test_bosses_have_boss_level_detail():
    bosses = (
        "royal_executioner",
        "butcher",
        "brand",
        "bellows",
        "loom_mother",
        "sexton",
        "sodden_pall",
        "moon_duchess",
        "keystone",
        "bulwark_sentinel",
        "blade_sentinel",
        "herran",
    )
    for boss in bosses:
        assert _drawn(boss)[1] >= 50, boss
    # The sewers' rats are kept to a few bold shapes on purpose, Mother Gnawl too: a rat reads best
    # as a silhouette, and fine detail (whiskers, teats, scabs) only muddied it.
    assert _drawn("rat_matron")[1] >= 25
    assert _drawn("giant_rat")[1] >= 15
    foes = (
        "bone_walker",
        "gaoler",
        "forge_golem",
        "iron_bowman",
        "slag_hound",
        "bone_crawler",
        "mimic",
        "ashen_husk",
        "mourner",
        "drowned",
        "bilge_leech",
        "pale_sentinel",
        "lantern_wraith",
        "veiled_knight",
        "glassmite",
        "hollow_inmate",
        "stone_golem",
        "sunken_sexton",
        "harpy",
        "fen_lurk",
        "bilegut",
        "mire_tyrant",
        "grafted_footman",
        "castellan_warden",
        "amalgam",
        "handcrawler",
    )
    for foe in foes:
        assert _drawn(foe)[1] >= 30, foe


def test_phase_two_changes_how_each_boss_looks():
    for boss in (
        *("royal_executioner", "butcher", "brand", "bellows", "sexton", "rat_matron", "sodden_pall"),
        "moon_duchess",
        "keystone",
        "bulwark_sentinel",
        "blade_sentinel",
        "herran",
    ):
        (calm, calm_n), (raging, raging_n) = _drawn(boss), _drawn(boss, phase2=True)
        assert raging.glows > calm.glows or raging_n > calm_n, boss
        dead, _ = _drawn(boss, phase2=True, state="dead")
        assert dead.glows == 0, f"{boss}'s fires go out when it dies"


def test_keep_props_lift_lever_and_fire_draw():
    from ashen_vault.render import models

    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    for k in (0.0, 0.5, 1.0):
        models.lever(r, k, wall=True)
        models.lever(r, k, wall=False)
    models.lift(r, 0.5, True, 6.0)
    models.lift(r, 0.5, False, 60.0)  # a very tall shaft caps its chain links
    models.lift(r, 0.5, True, 6.0, "cage", ((1, 0),))
    models.lift(r, 0.5, False, 2.0, "cage", ())  # a low shaft squats the cage
    parts.realm_crest(r, (200, 180, 140))
    parts.realm_crest(r, (200, 180, 140), cy=1.0, scale=2.0)
    models.banner(r, 0.5, 2)
    models.banner(r, 0.5, 3, burnt=True)
    models.pillar(r, 3, 4.9)
    models.sarcophagus(r, 2)
    models.cage(r, 0.5, 1, 3.4)
    models.cage(r, 0.5, 1, 4.0, bottom=1.8)
    models.beam_cage(r, 0.5, 2, gibbets.Beam(0.0, 1.0, 8.6, None))  # set straight into a tall wall
    models.beam_cage(r, 0.5, 3, gibbets.Beam(0.0, 5.0, 8.6, 7.0))  # on a parapet's post, a tie rod out
    models.beam_cage(r, 0.5, 4, gibbets.Beam(0.0, 1.4, 8.6, 7.0))  # a short reach needs no tie rod
    models.cobweb(r, 1)
    models.cobweb(r, 2)
    models.skull_niche(r, 0.5, 3)
    models.grate(r, 0.5)
    models.roots(r, 0.5, 2, 3.4)
    models.wall_roots(r, 0.5, 2, 3.4)
    models.wall_roots(r, 1.5, 7, 4.0)
    models.ground_roots(r, 3)
    models.ground_roots(r, 8)
    models.winch(r)  # no lift in reach: a slack length of chain
    run = winches.Cable(
        ((-0.55, 0.95, 0.0), (-0.55, 3.2, 0.0), (2.0, 3.2, 0.0), (2.0, 3.2, -4.0)), ceilings=(3.4,) * 4
    )
    models.winch(r, -3.0, 0.4, run, 0.6)
    models.winch(r, 0.0, 0.0, winches.Cable(run.points, ceilings=(None,) * 4), 0.0)  # under open sky
    models.winch(
        r, 1.0, 1.0, winches.Cable(((-0.55, 0.95, 0.0), (-0.55, 4.4, 0.0)), collar=True, ceilings=(4.4, 4.4))
    )
    models.headsman_block(r, 1)
    models.meat_hooks(r, 0.5, 1, 4.0)
    models.eruption(r, 0.6, 0.0, 0.5)
    models.eruption(r, 0.0, 0.8, 0.5)
    models.shockwave_ring(r, 0.4, 4.0)
    assert len(gpu.parts) > 300


def test_ossuary_texture_is_built():

    tex = _all_textures()
    assert "ossuary" in tex and len(tex["ossuary"]) == len(tex["stone_brick"])


def test_the_ossuary_wall_is_broken_prison_brick_with_the_dead_showing_through_its_holes():
    from ashen_vault.render import texture_gen as tg

    tex = _all_textures()
    size = tg.SIZE
    cells = [(x, y) for y in range(size) for x in range(size)]
    holes = [(x, y) for x, y in cells if tg.ossuary_breach(x, y) > tg.BREACH]
    assert 0.1 < len(holes) / len(cells) < 0.35  # broken in places, mostly still standing
    brick, wall = tex["prison_brick"], tex["ossuary"]
    same = sum(tg._rgb_at(wall, x, y) == tg._rgb_at(brick, x, y) for x, y in cells)
    assert same / len(cells) > 0.4  # the sound brick between the holes is the prison's own


def test_jungle_fires_mushrooms_bridge_and_wooden_lever_draw():
    from ashen_vault.render import models

    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    for lit in (True, False):
        models.brazier(r, 0.5, lit=lit)
        models.bonfire(r, 0.5, lit=lit)
    for k in (0.0, 0.5, 1.0):
        models.lever(r, k, wall=True, wood=True)
        models.lever(r, k, wall=False, wood=True)
        models.bridge(r, k)
        models.flare(r, (255, 140, 40), k)
    models.giant_mushroom(r, 3, 0.5)
    models.shelf_fungus(r, 2, 0.5)
    models.mushrooms(r, 4)
    models.cave_mouth(r, 0.5)
    models.secret_wall(r, 1.4, 0.0, tex="web_wall")
    for id_ in ("venom", "veil", "pyre"):
        models.spell_orb(r, id_, 0.5)
    assert len(gpu.parts) > 150  # the levers are plain now


def test_a_cold_fire_draws_no_flame():
    from ashen_vault.render import models

    for draw in (models.brazier, models.bonfire):
        cold, burning = _ExtentGpu(), _ExtentGpu()
        draw(rig.Rig(cold), 0.5, lit=False)
        draw(rig.Rig(burning), 0.5, lit=True)
        assert cold.glows == 0 and burning.glows > 0


def test_web_wall_texture_has_holes_to_see_through():
    from ashen_vault.render import texture_gen

    tex = texture_gen.web_wall()
    alphas = tex[3::4]
    assert 0 in alphas and 255 in alphas


def test_the_north_road_gate_burns_and_stays_on_its_tile():
    """The north road's gate is wrought in iron and fire: its fire baskets, hot seams and crest glow,
    its arch rises well above the old sandstone one, and it keeps within its tile's width."""
    from ashen_vault.render import forge_models

    class Gpu(_ExtentGpu):
        def __init__(self):
            super().__init__()
            self.wide = 0.0

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            super().draw_part(kind, m, rgb, tex, glow)
            for cx in (-0.5, 0.5):
                for cy in (-0.5, 0.5):
                    for cz in (-0.5, 0.5):
                        z = m[8] * cx + m[9] * cy + m[10] * cz + m[11]
                        self.wide = max(self.wide, abs(z))

    gpu = Gpu()
    forge_models.road_gate(rig.Rig(gpu), 0.5)
    assert gpu.glows >= 20
    assert gpu.top > 6.5
    assert gpu.wide < 1.6


def _bowman_at(state, state_t, kind="shot"):
    """Where an Iron Bowman draws his bow (its wood, not the quiver), his fists and his arrow."""
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import forge_models

    e = Enemy(EnemyTypes.get("iron_bowman"), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.attack_kind = state, state_t, kind

    class Gpu:
        def __init__(self):
            self.at = []

        def to_matrix(self, m):
            return m

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            self.at.append((rgb, (m[3], m[7], m[11])))

    gpu = Gpu()
    forge_models.iron_bowman(rig.Rig(gpu), e, 1.0)
    bow = [p for rgb, p in gpu.at if rgb == forge_models.BOW_WOOD and p[2] < 0]  # the quiver is at +Z
    return bow, gpu.at, forge_models._bow_pose(e, 0.0)


def test_the_iron_bowman_holds_his_bow_out_before_him():
    """At rest he carries the bow low in front of him; drawing, he holds it out at shoulder height in
    front, never behind his back."""
    bow, _, _ = _bowman_at("idle", 0.5)
    assert len(bow) == 5
    assert min(x for x, _, _ in bow) > -0.1
    for state, t in (("windup", 1.0), ("attack", 0.05)):
        bow, _, _ = _bowman_at(state, t)
        assert sum(x for x, _, _ in bow) / 5 > 0.35, state
        assert 1.2 < sum(y for _, y, _ in bow) / 5 < 1.7, state


def test_the_iron_bowman_draws_the_string_with_his_own_hand():
    """He reaches to his quiver, sets the arrow on the string and draws it to his cheek: his drawing
    fist lands on the hand's target at every step, the arrow rides from his fist past the bow, and once
    loosed the arrow is gone from the bow."""
    from ashen_vault.render import forge_models

    for k in (0.05, 0.12, 0.2, 0.25, 0.6, 1.0):
        _, parts, (aim, draw, _, hand, arrow) = _bowman_at("windup", k)
        fists = [p for rgb, p in parts if rgb == forge_models.DARK]
        assert math.dist(fists[-1], hand) < 1e-6, k
        if k >= forge_models.NOCK_REACH + 0.01:
            assert arrow and math.dist(arrow[0], hand) < 1e-6 and arrow[1][0] > hand[0] + 0.5, k
    _, _, (aim, draw, _, hand, _) = _bowman_at("windup", 1.0)
    assert aim == 1.0 and draw == 1.0
    assert -0.3 < hand[0] < 0.1 and hand[1] > 1.35  # back at his cheek
    _, _, (_, _, string, _, arrow) = _bowman_at("attack", 0.02)
    assert arrow is None and string != 0.0
    _, _, (aim, _, _, _, _) = _bowman_at("recover", 1.6)
    assert aim == 0.0


def test_cinderhold_props_shots_and_hazards_draw():
    from ashen_vault.render import forge_models

    gpu = _ExtentGpu()
    r = rig.Rig(gpu)
    forge_models.road_gate(r)
    forge_models.keep_door(r, 0.5)
    forge_models.spire(r, 3, 10.0)
    forge_models.spire(r, 4, 7.0, 2.8, "flat")
    forge_models.bastion(r, 2, 6.0)
    forge_models.bastion(r, 3, 14.0, 2.6, base=6.2)
    forge_models.smokestack(r, 0.5, 18.0)
    forge_models.gatehouse(r, 0.5, 1)
    forge_models.keep(r, 0.5, 2)
    forge_models.lavafall(r, 0.5, 20.0, 11)
    forge_models.anvil(r, 0.5)
    forge_models.chimney(r, 0.5, 2.6)
    forge_models.embers_rain(r, 0.5, 2)
    forge_models.magma_vent(r, 0.5)
    forge_models.magma_bomb(r, 0.5)
    forge_models.arrow(r, (150, 150, 160))
    forge_models.thunder_spear(r, 0.5)
    forge_models.mote(r, 0.5)
    assert gpu.glows > 0
    cold, roaring = _ExtentGpu(), _ExtentGpu()
    forge_models.flame_jet(rig.Rig(cold), 0.0, 0.0, 2.0, 0.5)
    forge_models.flame_jet(rig.Rig(roaring), 1.0, 1.0, 2.0, 0.5)
    assert cold.glows == 0 and roaring.glows > 0
    assert roaring.glows > 4  # the gout of flame itself


class _CountGpu(_ExtentGpu):
    def __init__(self):
        super().__init__()
        self.parts = 0
        self.texes = set()

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        super().draw_part(kind, m, rgb, tex, glow)
        self.parts += 1
        self.texes.add(tex)


def test_every_scroll_has_its_own_sealed_design():
    """No scroll falls back to the plain crate: each is a rolled parchment with rods, a ribbon and a
    wax seal carrying its spell's glowing rune, and fits the Belongings preview."""
    from ashen_vault.player.items import Items
    from ashen_vault.render import models

    scrolls = [i for i in Items.ALL.values() if i.kind == "scroll"]
    assert len(scrolls) >= 8
    assert {i.id for i in scrolls} <= set(models.SCROLLS)
    assert {i.spell for i in scrolls} <= set(models.SCROLL_RUNES)
    for item in scrolls:
        gpu = _CountGpu()
        models.item(rig.Rig(gpu), item.id, 0.5)
        assert gpu.parts >= 15 and gpu.glows >= 1, item.id
        assert gpu.top - gpu.bottom < 1.0, item.id
    runes = [tuple(models.SCROLL_RUNES[i.spell]) for i in scrolls]
    assert len(set(runes)) == len(runes)  # no two spells share a rune


def test_an_iron_chest_and_its_mimic_look_iron_open_or_shut():
    from types import SimpleNamespace

    from ashen_vault.render import models

    for is_open in (False, True):
        wood, iron = _CountGpu(), _CountGpu()
        models.chest(rig.Rig(wood), is_open)
        models.chest(rig.Rig(iron), is_open, "iron")
        assert "wood_plank" in wood.texes and "iron_plate" in iron.texes
        assert "wood_plank" not in iron.texes and iron.parts > wood.parts
    assert iron.glows == 0  # the keyhole's ember only shows on a shut chest
    shut = _CountGpu()
    models.chest(rig.Rig(shut), False, "iron")
    assert shut.glows == 1
    for state in ("dormant", "chase"):
        gpu = _CountGpu()
        e = SimpleNamespace(state=state, look="iron", state_t=0.0, anim_t=0.0)
        models.mimic(rig.Rig(gpu), e, 0.5)
        assert "iron_plate" in gpu.texes and "wood_plank" not in gpu.texes


class _SolidsGpu:
    """Keeps every box-like part's matrix, to ask which parts fill a given point."""

    def __init__(self):
        self.mats = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        if kind in ("cube", "cyl", "sphere"):
            self.mats.append(m)

    def fills(self, p):
        """Whether any part's unit box holds point `p` (its affine matrix inverted by Cramer's rule)."""
        for m in self.mats:
            a = [[m[0], m[1], m[2]], [m[4], m[5], m[6]], [m[8], m[9], m[10]]]
            v = [p[0] - m[3], p[1] - m[7], p[2] - m[11]]

            def det(c):
                return (
                    c[0][0] * (c[1][1] * c[2][2] - c[1][2] * c[2][1])
                    - c[0][1] * (c[1][0] * c[2][2] - c[1][2] * c[2][0])
                    + c[0][2] * (c[1][0] * c[2][1] - c[1][1] * c[2][0])
                )

            d = det(a)
            if abs(d) < 1e-12:
                continue
            u = []
            for col in range(3):
                c = [row[:] for row in a]
                for i in range(3):
                    c[i][col] = v[i]
                u.append(det(c) / d)
            if all(abs(k) <= 0.5 for k in u):
                return True
        return False


def test_an_open_chest_is_hollow_with_a_bottom():
    """Every chest, shut, is solid; opened, its inside is empty down to a floor, and its lid's underside
    and lining add detail a shut chest doesn't draw."""
    from ashen_vault.render import models

    floors = {"wood": 0.02, "worn": 0.02, "banded": 0.02, "iron": 0.08, "coffer": 0.08, "anatomist": 0.12}
    for style, floor_y in floors.items():
        shut, opened = _SolidsGpu(), _SolidsGpu()
        models.chest(rig.Rig(shut), False, style)
        models.chest(rig.Rig(opened), True, style)
        inside = (0.0, 0.3, 0.0)
        assert shut.fills(inside), style
        assert not opened.fills(inside), style
        assert opened.fills((0.1, floor_y, 0.1)), style  # the bottom
        assert len(opened.mats) > len(shut.mats), style


def test_a_perched_gargoyle_is_a_cold_grey_statue():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    for type_id in ("brand", "bellows"):
        e = Enemy(EnemyTypes.get(type_id), 0, 0, rng=random.Random(0))
        perched = _ExtentGpu()
        models.enemy(rig.Rig(perched), e)
        e.rouse()
        e.anim_t = 1.0
        e.state_t = e.rise_time * 0.3
        cracking = _ExtentGpu()
        models.enemy(rig.Rig(cracking), e)
        e.state_t = e.rise_time
        awake = _ExtentGpu()
        models.enemy(rig.Rig(awake), e)
        assert perched.glows == 0 and awake.glows > 0, type_id
        assert cracking.glows > 0 and cracking.bottom >= perched.bottom - 0.01, (
            type_id
        )  # fire through the stone
    # Bellows hovers once awake; perched, it squats on the parapet like Brand.
    assert awake.bottom > 0.3 and perched.bottom < 0.1


def _off_forearm(wrist):
    """Degrees between a held weapon and the forearm's line (0 = extending it, 180 = folded back)."""
    import math

    rel = (wrist + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi
    return abs(math.degrees(rel))


def test_aim_wrist_points_the_weapon_and_takes_the_short_way():
    import math

    for direction in (-math.pi / 2, 0.0, 1.0, math.pi / 2):
        for arm in (-2.0, 0.0, 1.5, 3.4):
            w = parts.aim_wrist(direction, arm)
            assert -math.pi <= w <= math.pi
            assert math.cos(arm + w) == pytest.approx(math.cos(direction))
            assert math.sin(arm + w) == pytest.approx(math.sin(direction))


def test_armed_foes_hold_weapons_out_from_the_fist_through_a_chop():
    """The weapon stays out from the hand, never folded back along the arm (the old 'glued' look),
    and the chop comes down from overhead in front rather than swinging up from behind."""
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes

    e = Enemy(EnemyTypes.get("bone_walker"), 0, 0, rng=random.Random(0))
    for state in ("idle", "chase", "windup", "attack", "recover", "hurt"):
        for t in (0.0, 0.05, 0.1, 0.2, 0.5, 2.0):
            e.state, e.state_t = state, t
            assert _off_forearm(parts.wrist_angle(e)) <= 150, (state, t)
    e.state, e.state_t = "windup", 5.0
    raised = parts.chop_angle(e)
    e.state, e.state_t = "attack", 5.0
    assert raised > parts.chop_angle(e) > 0  # down from overhead, landing in front


def test_the_executioners_axe_never_folds_back_in_any_move():
    import random

    from ashen_vault.ai.enemy import COMBO_GAP, Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes

    type_ = EnemyTypes.get("royal_executioner")
    for move in (None, *type_.moves, *type_.phase_moves, "kindle"):
        for state in ("chase", "windup", "attack", "recover"):
            for t in (0.0, 0.1, 0.3, COMBO_GAP * 1.2, COMBO_GAP * 2.5):
                e = Enemy(type_, 0, 0, rng=random.Random(0))
                e.state, e.state_t, e.attack_kind = state, t, move
                hit, _, blade, elbow, *_ = parts.executioner_arms(e, 1.3)
                wrist = parts.aim_wrist(blade, hit + elbow)
                assert _off_forearm(wrist) <= 150, (move, state, t)


def test_the_executioner_swings_his_axe_in_both_hands():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes

    def arms(state, t, move):
        e = Enemy(EnemyTypes.get("royal_executioner"), 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.attack_kind = state, t, move
        return parts.executioner_arms(e, 1.3)

    for move in (None, "combo", "slam", "eruption", "kindle"):
        hit, free, *_, grip = arms("attack", 0.05, move)
        assert grip == 1.0 and free == pytest.approx(hit), move  # the free hand is on the haft
    hit, free, *_, grip = arms("windup", 5.0, None)
    assert grip == 1.0 and free == pytest.approx(hit)  # it has taken hold by the top of the windup
    for move in ("sweep", "cinders"):
        assert arms("attack", 0.05, move)[-1] == 0.0, move  # one hand on the haft, the other free
    assert arms("chase", 0.5, None)[-1] == 0.0  # at rest the axe hangs in one fist
    # A headsman's stroke falls lower than the Butcher's cleaver, which shares the sword poses.
    e = Enemy(EnemyTypes.get("royal_executioner"), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.attack_kind = "attack", 5.0, None
    assert parts.executioner_arms(e, 1.3)[2] < parts._warden_arms(e, 1.3)[2]


def test_the_sextons_spade_never_folds_back_in_any_move():
    import random

    from ashen_vault.ai.enemy import KNELL_GAP, Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import cemetery_models

    type_ = EnemyTypes.get("sexton")
    for move in (None, *type_.moves, *type_.phase_moves):
        for state in ("chase", "windup", "attack", "recover"):
            for t in (0.0, 0.1, 0.3, KNELL_GAP * 1.2, KNELL_GAP * 2.5):
                e = Enemy(type_, 0, 0, rng=random.Random(0))
                e.state, e.state_t, e.attack_kind = state, t, move
                hit, _, blade, elbow, *_ = cemetery_models.sexton_arms(e, 1.3)
                assert _off_forearm(parts.aim_wrist(blade, hit + elbow)) <= 150, (move, state, t)


def test_the_sunken_sextons_staff_never_folds_back_and_it_raises_it_head_up_to_toll():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import sunken_models

    type_ = EnemyTypes.get("sunken_sexton")
    for move in (None, *type_.moves):
        for state in ("chase", "windup", "attack", "recover"):
            for t in (0.0, 0.1, 0.3, 0.6, 2.0):
                e = Enemy(type_, 0, 0, rng=random.Random(0))
                e.state, e.state_t, e.attack_kind = state, t, move
                _shoulder, _elbow, wrist, _ring = sunken_models.sexton_arms(e)
                assert _off_forearm(wrist) <= 150, (move, state, t)
    e = Enemy(type_, 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.attack_kind = "attack", 0.1, "toll"
    shoulder, elbow, wrist, ring = sunken_models.sexton_arms(e)
    assert ring == 1.0 and shoulder > 2.0  # the staff raised high...
    assert abs(shoulder + elbow + wrist - math.pi / 2) < 1e-6  # ...its crown pointing straight up


def test_the_keystones_moves_each_strike_their_own_pose():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import sunken_models

    type_ = EnemyTypes.get("keystone")
    poses = set()
    for move in (*type_.moves, *type_.phase_moves):
        e = Enemy(type_, 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.attack_kind = "windup", 0.9, move
        poses.add(tuple(round(v, 3) for v in sunken_models.keystone_pose(e)))
    assert len(poses) == len(type_.moves) + len(type_.phase_moves)


def test_the_keystone_holds_its_boulder_overhead_until_it_lets_it_fly():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import sunken_models

    type_ = EnemyTypes.get("keystone")
    e = Enemy(type_, 0, 0, rng=random.Random(0))
    e.attack_kind = "hurl"
    seen = []
    for state, t in (("windup", 0.1), ("windup", 2.0), ("windup", 9.0), ("attack", 0.1), ("attack", 0.6)):
        e.state, e.state_t = state, t
        _lean, left, left_elbow, right, right_elbow, _stamp, hurl, _charge = sunken_models.keystone_pose(e)
        assert (left, left_elbow) == (right, right_elbow)  # both arms, together
        seen.append((hurl, right))
    assert all(h > 0 for h, _ in seen[:4]) and seen[4][0] < 0  # held through the heave, then let go
    assert seen[2][1] > 2.5  # up before it and over its head at the end of the windup
    counts = []
    for state, t in (("windup", 9.0), ("attack", 0.6)):
        e.state, e.state_t = state, t
        gpu = _RecordingGpu()
        models.enemy(rig.Rig(gpu), e)
        counts.append(len(gpu.parts))
        if state == "windup":
            assert max(y for _, y in gpu.parts) > 8.0  # the boulder up over its head
    assert counts[0] > counts[1]
    gpu = _RecordingGpu()
    sunken_models.boulder(rig.Rig(gpu), 0.3, 1.0)
    assert len(gpu.parts) >= 8


def test_a_giants_ash_spread_draws_wide_and_is_drawn_in_as_it_rises():
    from ashen_vault.render import cemetery_models

    class _Where(_GlowGpu):
        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            self.reach = max(getattr(self, "reach", 0.0), math.hypot(matrix[3], matrix[11]))

    wide, half, gone = (_Where(), _Where(), _Where())
    for gpu, k in ((wide, 0.0), (half, 0.5), (gone, 0.9)):
        cemetery_models.ash_spread(rig.Rig(gpu), 1.0, k, 4.25)
    assert len(wide.parts) >= 30 and wide.glows >= 18  # many ember cracks
    assert wide.reach > 3.0  # far out past the heap
    assert 0 < half.reach < wide.reach  # drawn in toward its feet as it forms
    assert not gone.parts  # and gone once it stands whole


def test_old_harrowmeres_dressing_draws():
    from ashen_vault.render import sunken_models

    for name, fn in (
        ("vault_crack", lambda r: sunken_models.vault_rift(r)),
        ("vault_rift", lambda r: sunken_models.vault_rift(r, 40.0, (28.0, 6.0), 1.2)),
        ("waterfall", lambda r: sunken_models.waterfall(r, 0.3, 14.0, 4.0, 0.0)),
        ("sunken_tower", lambda r: sunken_models.sunken_tower(r, 4, 18.0)),
        ("boulder_mark", lambda r: sunken_models.boulder_mark(r, 0.5, 0.0, 0.3, 1.8)),
        ("boulder_burst", lambda r: sunken_models.boulder_mark(r, 0.0, 0.8, 0.3, 1.8)),
    ):
        gpu = _GlowGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= 5, name
        assert min(y for _, y in gpu.parts) > -0.5, name


def test_the_sextons_own_moves_each_strike_their_own_pose():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import cemetery_models

    type_ = EnemyTypes.get("sexton")
    poses = set()
    for move in cemetery_models.OWN_POSES:
        e = Enemy(type_, 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.attack_kind = "windup", 5.0, move
        poses.add(tuple(round(v, 2) for v in cemetery_models.sexton_arms(e, 0.0)))
    assert len(poses) == len(cemetery_models.OWN_POSES)
    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    for k in (0.1, 0.5, 0.9):
        cemetery_models.ash_billow(r, k, 3.8, 1.0)
        cemetery_models.dust_devil(r, k, 1.0)
        cemetery_models.dust_puff(r, k, k, 1.0)
    cemetery_models.dust_devil(r, 0.0, 1.0)  # not yet risen: nothing
    assert len(gpu.parts) > 100


def test_the_sewer_bosses_own_moves_each_strike_their_own_pose():
    import random

    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import sewer_models

    def posed(type_id, move, pose):
        e = Enemy(EnemyTypes.get(type_id), 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.attack_kind = "windup", 5.0, move
        return tuple(round(v, 2) for v in pose(e, *(() if pose is sewer_models._pall_pose else (0.0,))))

    moves = ("slam", "sweep", "bile", "engulf", "shed")
    pall = {m: posed("sodden_pall", m, sewer_models._pall_pose) for m in moves}
    assert len(set(pall.values())) == len(moves)
    rat_moves = ("pounce", "tail_lash", "squeal", "burrow")
    rat = {m: posed("rat_matron", m, sewer_models._rat_pose) for m in rat_moves}
    assert len(set(rat.values())) == len(rat_moves)
    # Under the muck only her ripple shows, low on the floor; bursting up, she rears out of it.
    from ashen_vault.ai.enemy import BURROW_TIME

    e = Enemy(EnemyTypes.get("rat_matron"), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.attack_kind, e.anim_t = "attack", 0.5, "burrow", 1.0
    under = _ExtentGpu()
    sewer_models.rat_matron(rig.Rig(under), e, 1.0)
    assert under.top < 1.0 and under.glows == 0  # she stands 1.6 m tall
    e.state_t = BURROW_TIME + 0.12
    burst = sewer_models._rat_pose(e, 0.0)
    assert burst[0] > 0 and burst[1] > 0.5  # reared up, the head thrown back
    # Raging, the face in its folds glows and bile wells in its gaping mouth; slain, it all goes out
    # and the Pall slumps into a low pool.
    e = Enemy(EnemyTypes.get("sodden_pall"), 0, 0, rng=random.Random(0))
    e.state, e.state_t, e.anim_t, e.attack_kind, e.phase2 = "windup", 0.5, 1.0, "engulf", True
    lit = _ExtentGpu()
    sewer_models.sodden_pall(rig.Rig(lit), e, 1.0)
    e.state, e.state_t = "dead", 5.0
    cold = _ExtentGpu()
    sewer_models.sodden_pall(rig.Rig(cold), e, 1.0)
    assert lit.glows > 0 and cold.glows == 0
    assert lit.top > 3.0 and cold.top < 1.0
    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    for k in (0.1, 0.5, 0.9):
        sewer_models.squeal_ring(r, k, 4.5)
        sewer_models.filth_burst(r, k, 1.0)
        sewer_models.burrow_ripple(r, k * 3, 4.4)
    n = len(gpu.parts)
    sewer_models.filth_burst(r, 0.0, 1.0)  # not yet bursting: nothing
    assert len(gpu.parts) == n > 80


def test_a_burning_web_glows_only_while_it_burns():
    from ashen_vault.render import models

    def glows(open_t):
        gpu = _ExtentGpu()
        models.burning_web(rig.Rig(gpu), 3.8, open_t, 1.0)
        return gpu.glows, gpu.top

    assert glows(0.0)[0] == 0 and glows(0.0)[1] > 3.5  # whole and cold before the fire
    assert glows(0.3)[0] > 0 and glows(0.7)[0] > 0
    gpu = _RecordingGpu()
    models.burning_web(rig.Rig(gpu), 3.8, 1.0, 1.0)
    assert not gpu.parts  # burnt away


def test_a_shrine_is_a_lit_torch_that_lights_its_ground():
    from ashen_vault.render import mesh_builder, models

    gpu = _ExtentGpu()
    models.save_statue(rig.Rig(gpu), 1.0)
    assert gpu.glows > 0 and 2.2 < gpu.top < 3.2
    assert "save_statue" in mesh_builder.LIGHT_KINDS


def test_every_map_texture_is_generated():
    import ashen_vault

    names = set(_all_textures())
    for map_name in (
        "ashen_cemetery",
        "harrowmere",
        "abandoned_prison",
        "verdant_hollow",
        "cinderhold",
        "cinder_keep",
        "harrow_sewers",
        "vesperholm",
        "old_harrowmere",
        "vigil_chapel",
        "herrans_castle",
        "herran_laboratory",
    ):
        m = MapLoader.load_file(ashen_vault.map_path(map_name))
        tiles = {m[tx, tz] for tz in range(m.depth) for tx in range(m.width)}
        used = {tex for tile in tiles for tex in (tile.wall_tex, tile.floor_tex, tile.ceil_tex) if tex}
        assert used <= names, (map_name, used - names)


def test_every_weapon_preview_is_centred_and_fits_its_window():
    from ashen_vault.player.items import Items
    from ashen_vault.render import bounds, models

    for item in Items.ALL.values():
        if item.kind != "weapon":
            continue
        lo, hi = bounds.measure(lambda r, i=item: models.item(r, i.id, 0.0))
        assert abs((lo[1] + hi[1]) / 2) < 0.05, item.id  # the whip once hung at the bottom
        assert hi[1] - lo[1] <= models.PREVIEW_HEIGHT + 1e-6, item.id
        assert hi[1] - lo[1] >= 0.9, item.id


def test_every_villager_draws_as_a_person_in_every_idle():
    """Each villager has legs, a square-shouldered torso, two jointed arms with hands and a faceless
    head sitting on the collar; whatever they do, nothing sinks below the floor and they stand about a
    person's height."""
    from ashen_vault.render import bounds, models
    from ashen_vault.world import villagers

    for id_ in (*villagers.LOOKS, "stranger"):
        look = villagers.look(id_)
        for t in (0.0, 0.7, 1.9):
            gpu = _RecordingGpu()
            models.npc(rig.Rig(gpu), look, t)
            assert len(gpu.parts) >= 35, id_
            assert min(y for _, y in gpu.parts) > -0.1, id_
        (_, lo_y, _), (_, hi_y, _) = bounds.measure(lambda r, look=look: models.npc(r, look, 0.0))
        assert lo_y > -0.1 and 1.5 < hi_y < 3.6, (id_, hi_y)  # a staff or spear may stand taller


def test_every_villager_s_neck_runs_down_into_the_chest():
    """No gap between head and body: the neck's foot sits inside the chest, in every idle and build."""
    from ashen_vault.render import bounds, models
    from ashen_vault.world import villagers

    class Parts(bounds.BoundsGpu):
        def __init__(self):
            super().__init__()
            self.found = []

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            start = len(self.points)
            super().draw_part(kind, m, rgb, tex, glow)
            self.found.append((kind, rgb, self.points[start:]))

    for id_ in (*villagers.LOOKS, "stranger"):
        look = villagers.look(id_)
        for t in (0.0, 0.7, 1.9):
            gpu = Parts()
            models.npc(rig.Rig(gpu), look, t)
            neck = next(pts for kind, rgb, pts in gpu.found if kind == "frustum" and rgb == look.skin)
            chest = next(pts for kind, rgb, pts in gpu.found if kind == "cube" and rgb == look.cloth)
            assert min(p[1] for p in neck) < max(p[1] for p in chest) - 0.02, (id_, t)


def test_villagers_have_no_eyes():
    """Faces are blank, as the old crawlers drew them: a bare head is all skin, shaded no darker than
    its shadowed brow (no dark eyes, brows or mouth)."""
    from ashen_vault.render import models
    from ashen_vault.world import villagers

    gpu = _RecordingGpu()
    colours = []
    gpu.draw_part = lambda kind, m, rgb, tex="white", glow=False: colours.append(rgb)
    look = villagers.Look(hair_style="bald")
    models._villager_head(rig.Rig(gpu), look)
    assert all(sum(c) >= sum(look.skin) * 0.75 for c in colours), colours


def test_villagers_are_built_square_without_round_parts():
    """Blocky as the old crawlers' folk: no rounded shoulders, skulls or hands, only boxes, wedges and
    faceted prisms (a held tool may still be round)."""
    import dataclasses

    from ashen_vault.render import models
    from ashen_vault.world import villagers

    for id_ in (*villagers.LOOKS, "stranger"):
        look = dataclasses.replace(villagers.look(id_), tool=None)
        gpu = _RecordingGpu()
        kinds = []
        gpu.draw_part = lambda kind, m, rgb, tex="white", glow=False, kinds=kinds: kinds.append(kind)
        models.npc(rig.Rig(gpu), look, 0.7)
        assert "sphere" not in kinds and "cyl" not in kinds, id_


def test_the_enthroned_has_no_eyes():
    """The Enthroned's face is as blank as the villagers': no dark hollows or cracks on the head (the
    throne's carved sigil behind it aside)."""
    from ashen_vault.render import bounds, models

    class Head(bounds.BoundsGpu):
        def __init__(self):
            super().__init__()
            self.dark = []

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            start = len(self.points)
            super().draw_part(kind, m, rgb, tex, glow)
            pts = self.points[start:]
            if sum(rgb) < sum(models.PETRIFIED_SHADE) * 0.8 and max(p[0] for p in pts) > -0.4:
                self.dark.append(min(p[1] for p in pts))

    gpu = Head()
    models.enthroned(rig.Rig(gpu), 0.0)
    assert gpu.dark and max(gpu.dark) < 2.4  # every crack lies below the shoulders' mantle


def test_villager_looks_are_checked_and_strangers_wear_grey():

    from ashen_vault.world import villagers

    assert villagers.look("nobody") == villagers.Look()
    with pytest.raises(AssertionError):
        villagers.Look(build="giant")
    assert villagers.look("brannoc").tool == "hammer" and villagers.look("corvane").blade == "hip"


def test_the_enthroned_is_boss_sized_on_a_throne_that_fits_its_tile():
    from ashen_vault.render import bounds, models

    gpu = _RecordingGpu()
    models.enthroned(rig.Rig(gpu), 1.0)
    assert len(gpu.parts) >= 50
    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(models.throne)
    assert lo_y >= 0 and hi_y > 4.0  # a high back
    assert max(-lo_x, hi_x, -lo_z, hi_z) <= 1.0  # inside its 2 m tile


def test_the_enthroned_is_stone_with_no_glow_but_the_drifting_dust():
    """Petrified: no eye glints, no glowing gem, no breath. The only lit specks are the dust motes."""
    from ashen_vault.render import models

    class Lit(_RecordingGpu):
        def __init__(self):
            super().__init__()
            self.lit = []

        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            if glow:
                self.lit.append(rgb)

    for t in (0.0, 7.5):
        gpu = Lit()
        models.enthroned(rig.Rig(gpu), t)
        assert gpu.lit and set(gpu.lit) == {models.DUST_MOTE}
    still = [_RecordingGpu(), _RecordingGpu()]
    models.enthroned(rig.Rig(still[0]), 0.0)
    models.enthroned(rig.Rig(still[1]), 3.0)
    statue = len(still[0].parts) - 10  # all but the ten dust motes
    assert still[0].parts[:statue] == still[1].parts[:statue], "the stone never moves"


def test_town_props_draw_and_roofs_cover_their_buildings():
    from ashen_vault.render import bounds, town_models

    gpu = _RecordingGpu()
    r = rig.Rig(gpu)
    town_models.silent_bell(r, 0.5)
    town_models.cathedral_spire(r, 15)
    town_models.cathedral_tower(r)
    town_models.cathedral_tower(r, 10, 2.2, False, 4)  # an apse turret
    town_models.chapel_tower(r)
    town_models.door_arch(r, 1)
    town_models.door_arch(r, 1, 8, 3.4, rose=True)  # the cathedral's west door
    for seed in range(4):
        town_models.pew(r, seed)
        town_models.window(r, seed)
        town_models.stained_window(r, seed)
        town_models.rose_window(r, seed)
        town_models.flying_buttress(r, seed)
        town_models.bed(r, seed)
        town_models.cupboard(r, seed)
        town_models.shelf(r, seed)
        town_models.shutters(r, seed)
        town_models.shutters(r, seed, timber=True)
        town_models.balcony(r, seed)
        town_models.banner_pole(r, 0.5, seed)
        town_models.crest_plaque(r, seed)
        town_models.fountain(r, 0.5 + seed, seed)
        town_models.bench(r, seed)
        town_models.hand_cart(r, seed)
        town_models.hay_wagon(r, seed)
        town_models.cargo(r, seed)
        town_models.fence(r, seed)
        town_models.fence(r, seed, ((1, 0), (0, 1)))
        town_models.boat(r, 0.5, seed)
    town_models.hearth(r, 0.5)
    town_models.lamp_post(r, 0.5)
    assert len(gpu.parts) > 300
    for w, d, ridge in ((6, 7, "z"), (8, 7, "x"), (17, 7, "x")):
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, w=w, d=d, ridge=ridge: town_models.roof(r, w, d, ridge, top=4.2, pitch=2.4)
        )
        # The NW corner tile is the origin: the roof spans every tile to the SE, eaves overhanging.
        assert lo_x < -1.0 and hi_x > (w - 1) * 2 + 1.0, (w, d)
        assert lo_z < -1.0 and hi_z > (d - 1) * 2 + 1.0, (w, d)
        assert lo_y >= 4.0 and hi_y == pytest.approx(4.2 + 2.4, abs=0.2)


def test_house_doors_fill_their_arch_shut_and_swing_inside_open():
    """A house door shut fills its doorway's square opening up to the lintel, standing at its outer face;
    open, it has swung in against the jamb, clear of the way through. It is drawn every frame, so it
    stays lean."""
    from ashen_vault.render import bounds, town_models

    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(lambda r: town_models.house_door(r, 0.0))
    assert lo_z == pytest.approx(-0.86, abs=0.05) and hi_z == pytest.approx(0.86, abs=0.05)
    assert (
        lo_x > 0.6
        and hi_x < 1.0
        and lo_y >= -0.01
        and hi_y == pytest.approx(2.2 + town_models.DOOR_HEAD, abs=0.06)
    )
    (lo_x, _, lo_z), (hi_x, _, hi_z) = bounds.measure(lambda r: town_models.house_door(r, 1.0))
    assert lo_x < -0.6 and hi_z < -0.5  # in along the jamb, out of the doorway
    gpu = _RecordingGpu()
    town_models.house_door(rig.Rig(gpu), 0.5)
    assert len(gpu.parts) <= 16


def test_turrets_towers_and_the_shop_signs_draw():
    from ashen_vault.render import bounds, town_models

    (_, lo_y, _), (_, hi_y, _) = bounds.measure(lambda r: town_models.roof_turret(r, 3, 3.2, 0.9, 3.6))
    assert lo_y < 0 and hi_y > 3.2 + 3.6  # corbelled out below its foot, its cone's finial above
    (lo_x, lo_y, _), (hi_x, hi_y, _) = bounds.measure(lambda r: town_models.wall_tower(r, 1, 10, 2.2, 5))
    assert lo_y >= -0.01 and hi_y > 16 and hi_x - lo_x > 4.4
    (_, _, _), (_, flat, _) = bounds.measure(lambda r: town_models.wall_tower(r, 1, 10, 2.2, 5, capped=False))
    assert flat < 12.5
    for emblem in town_models.SIGN_EMBLEMS:  # each sign hangs from its wall out over the street
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, e=emblem: town_models.shop_sign(r, e)
        )
        assert lo_x >= -1.0 and hi_x < 0.3 and lo_y > 1.8 and hi_y < 3.6 and hi_z - lo_z < 1.0
    drawn = {}
    for emblem in town_models.SIGN_EMBLEMS:
        gpu = _RecordingGpu()
        town_models.shop_sign(rig.Rig(gpu), emblem)
        drawn[emblem] = gpu.parts
    assert len({repr(parts) for parts in drawn.values()}) == len(drawn)  # no two signs alike


def test_town_trees_stand_on_the_ground_and_differ_in_shape():
    from ashen_vault.render import bounds, town_models

    sizes = {}
    for kind in town_models.TREE_KINDS:
        for seed in range(6):
            near, far = _RecordingGpu(), _RecordingGpu()
            town_models.town_tree(rig.Rig(near), kind, seed, 0.7 + seed)
            town_models.town_tree(rig.Rig(far), kind, seed, 0.7 + seed, near=False)
            assert len(far.parts) < len(near.parts), kind
            (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
                lambda r, kind=kind, seed=seed: town_models.town_tree(r, kind, seed, 1.3)
            )
            assert lo_y >= -0.01, kind  # nothing sinks into the ground
            sizes.setdefault(kind, []).append((max(hi_x - lo_x, hi_z - lo_z), hi_y))
    width = {k: max(w for w, _ in v) for k, v in sizes.items()}
    height = {k: min(h for _, h in v) for k, v in sizes.items()}
    assert width["cypress"] < 2.0 < width["olive"] < width["pine"]  # slim column, round crown, broad flat top
    assert height["cypress"] > height["pine"] > height["olive"] + 2


def test_town_trees_stand_straight_on_the_ground_with_no_dark_disc():
    """No pool of shade under a tree: only its bark meets the ground."""
    from ashen_vault.render import bounds, town_models

    class Ground(bounds.BoundsGpu):
        def __init__(self):
            super().__init__()
            self.touching = []

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            start = len(self.points)
            super().draw_part(kind, m, rgb, tex, glow)
            if min(p[1] for p in self.points[start:]) < 0.04:
                self.touching.append(tex)

    for kind in town_models.TREE_KINDS:
        for seed in range(3):
            gpu = Ground()
            town_models.town_tree(rig.Rig(gpu), kind, seed, 0.5)
            assert gpu.touching and set(gpu.touching) == {"bark"}, (kind, seed)


def test_a_seated_villager_sits_on_the_pew_seat_with_feet_on_the_floor():
    """Sat in a pew, a villager's hips rest on its seat and their feet on the floor, so they stand lower
    than on their feet and reach forward over their knees; robed or coated, cloaked or aproned."""
    from ashen_vault.render import bounds, models
    from ashen_vault.world import villagers

    for look in (
        villagers.look("hedda"),
        villagers.look("aubrey"),
        villagers.Look(cloak=(60, 60, 60), apron=(200, 200, 200), idle="pray"),
    ):
        (_, lo_y, _), (hi_x, hi_y, _) = bounds.measure(lambda r, k=look: models.npc(r, k, 0.3, seated=True))
        (_, _, _), (_, stand_y, _) = bounds.measure(lambda r, k=look: models.npc(r, k, 0.3))
        assert lo_y >= -0.01 and lo_y < 0.05  # the feet on the floor
        assert stand_y - hi_y > 0.3  # seated, a head shorter at least
        assert hi_x > 0.45  # the knees out over the seat's edge


def test_every_tool_hat_hair_and_build_a_villager_can_have_draws():
    """Options no villager uses yet (a lantern, a brimmed hat) still draw, so a new villager can."""
    from ashen_vault.render import models
    from ashen_vault.world import villagers

    for tool, hat, hair, build in zip(
        villagers.TOOLS,
        [*villagers.HATS] * 3,
        [*villagers.HAIR_STYLES] * 3,
        [*villagers.BUILDS] * 2,
        strict=False,
    ):
        for garb in villagers.GARBS:
            look = villagers.Look(tool=tool, hat=hat, hair_style=hair, build=build, garb=garb)
            gpu = _RecordingGpu()
            models.npc(rig.Rig(gpu), look, 0.4)
            assert len(gpu.parts) >= 30, (tool, hat, hair, build, garb)


def test_a_raised_shield_shows_the_hand_gripping_it():
    # The first-person view has no depth test: the arm and fist behind a raised shield must be drawn
    # after it, or the shield hides them.
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.player import Player
    from ashen_vault.render import models

    class Colours(_RecordingGpu):
        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            self.parts[-1] = tuple(rgb)

    for id_ in models.SHIELD_GRIPS:
        alone = Colours()
        weapon_models.shield(rig.Rig(alone), id_)
        p = Player(inventory=Inventory(right=None, left=id_))
        p.guarding = True
        gpu = Colours()
        models.shield_view(rig.Rig(gpu), p, p.hand_item("left"), 0.0, -1, {"body": None, "gloves": None})
        n = len(alone.parts)
        assert gpu.parts[:n] == alone.parts, id_  # the shield first...
        assert models.ASHEN in gpu.parts[n:], id_  # ...then the arm and the fist on its strap


def test_edges_and_heads_lead_their_blows():
    """A blade's edge (an axe's bit, a hammer's face) faces the way the swing travels as it lands,
    instead of lying flat along the swing with its edge pointing off to the side. Thrusts travel along
    the blade, so only cuts and blows count."""
    import math

    from ashen_vault.player import weapons
    from ashen_vault.player.items import Items
    from ashen_vault.render import models

    rest = (0.9, -0.33, 0.27, 0.25, 0.7, -0.55)
    edged = [i for i in Items.ALL if Items.get(i).kind == "weapon" and weapon_models.edge_turn(i)]
    assert set(weapon_models.HEADED) | set(weapon_models.SWORDS) | set(weapon_models.KATANAS) <= set(edged)
    for id_ in edged:
        item = Items.get(id_)
        reach = weapon_models.WEAPON_LEN.get(id_, 1.0)
        for kind in (weapons.LIGHT, weapons.HEAVY):
            a = weapons.moveset(item)[kind]
            if a.motion in ("thrust", "stab"):
                continue

            def pose(p, a=a):
                return tuple(b + d for b, d in zip(rest, models._motion(a.motion, p, a.hit_at), strict=True))

            before = models._weapon_point(pose(a.hit_at - 0.03), 1, reach)
            at = models._weapon_point(pose(a.hit_at), 1, reach)
            v = [q - p for p, q in zip(before, at, strict=True)]
            edge = models._pose_vector(pose(a.hit_at), 1, (1.0, 0.0, 0.0))
            assert sum(e * d for e, d in zip(edge, v, strict=True)) / math.hypot(*v) > 0.7, (id_, kind)


def test_every_key_and_relic_has_its_own_model():
    """No key or sigil falls back to the plain preview cube; each draws its detailed model, in
    Belongings and lying on the ground."""
    from ashen_vault.player.items import Items
    from ashen_vault.render import models

    for item in Items.ALL.values():
        if item.kind != "key":
            continue
        assert item.id in models.KEY_STYLES or item.id in models.SIGILS, item.id
        gpu = _RecordingGpu()
        models.item(rig.Rig(gpu), item.id, 0.5)
        assert len(gpu.parts) >= 20, item.id  # the old key was four boxes
        ground = _RecordingGpu()
        models.pickup(rig.Rig(ground), 0.5, item.id)
        assert len(ground.parts) > len(gpu.parts), item.id  # the item itself, in its halo


class _GlowGpu(_RecordingGpu):
    """Also notes which parts glow, and their kinds and colours, so styles can be told apart."""

    def __init__(self):
        super().__init__()
        self.glows = 0
        self.looks = []

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        super().draw_part(kind, matrix, rgb, tex, glow)
        self.glows += glow
        self.looks.append((kind, tuple(rgb), tex))


def test_every_boss_has_its_own_great_door_and_its_lamps_go_out_when_cleared():
    from ashen_vault.render import models
    from ashen_vault.world.map_loader import MapLoader

    flags = set()
    for name in (
        "ashen_cemetery",
        "abandoned_prison",
        "verdant_hollow",
        "cinder_keep",
        "harrow_sewers",
        "vesperholm",
        "old_harrowmere",
        "herrans_castle",
    ):
        m = MapLoader.load_file(map_path(name))
        flags |= {s.props["boss"] for s in m.entities if s.kind == "door" and s.props.get("boss")}
    assert flags <= set(models.BOSS_DOORS)  # no boss door falls back to another's look
    assert set(models.BOSS_DOORS) == set(models.DOOR_ARCHES) == set(models.DOOR_LEAVES)
    looks = {}
    for boss in models.BOSS_DOORS:
        lit, cold = _GlowGpu(), _GlowGpu()
        models.boss_door(rig.Rig(lit), 0.0, "x", 0.5, lit=True, boss=boss)
        models.boss_door(rig.Rig(cold), 0.0, "z", 0.5, lit=False, boss=boss)
        assert 20 <= len(lit.parts) <= 60, boss  # simple, but dressed for its boss
        assert lit.glows > 0 and cold.glows == 0, boss
        looks[boss] = frozenset(lit.looks)
    assert len(set(looks.values())) == len(looks)  # each door is dressed differently
    plain = _GlowGpu()
    models.boss_door(rig.Rig(plain), 0.5, "x", 0.0, boss="no_such_boss")  # unknown bosses get the Warden's
    assert len(plain.parts) == len(_door_parts(models, models.DEFAULT_DOOR))


def test_the_fog_gate_fills_the_doorway_from_the_floor_to_the_top():
    from ashen_vault.render import bounds, models

    for height in (models.BOSS_DOOR_TOP, 2.6):
        for t in (0.0, 1.3, 2.9):
            for axis, across in (("x", 2), ("z", 0)):
                lo, hi = bounds.measure(lambda r, t=t, h=height, a=axis: models.fog_gate(r, t, a, height=h))
                assert abs(lo[1]) < 0.01 and abs(hi[1] - height) < 0.01
                assert lo[across] <= -0.99 and hi[across] >= 0.99  # wall to wall
    rising = []
    for t in (0.0, 0.5):  # its billows climb
        gpu = _RecordingGpu()
        models.fog_gate(rig.Rig(gpu), t, "x")
        rising.append(gpu.parts)
    assert rising[0] != rising[1]


def _door_parts(models, boss):
    gpu = _GlowGpu()
    models.boss_door(rig.Rig(gpu), 0.5, "x", 0.0, boss=boss)
    return gpu.parts


def test_every_key_has_its_own_shape_and_fits_its_preview():
    from ashen_vault.render import bounds, models

    assert set(models.KEY_SHAPES) == set(models.KEY_STYLES)
    shapes = {}
    for id_, (_, size) in models.KEY_STYLES.items():
        gpu = _GlowGpu()
        models.key(rig.Rig(gpu), id_, size)
        shapes[id_] = tuple(kind for kind, _ in gpu.parts)
        lo, hi = bounds.measure(lambda r, id_=id_, size=size: models.key(r, id_, size))
        assert 0.9 < hi[1] - lo[1] < 1.8, id_  # about a preview's height
    assert len(set(shapes.values())) == len(shapes)  # no two built from the same parts


def test_a_lift_shows_its_pressure_plates_sinking():
    from ashen_vault.render import models

    up, down = _RecordingGpu(), _RecordingGpu()
    models.lift(rig.Rig(up), 0.0, False, 6.0)
    models.lift(rig.Rig(down), 0.0, False, 6.0, pressed=0.03)
    plate = [y for (_, y), (_, y2) in zip(up.parts, down.parts, strict=True) if y != y2]
    assert plate and all(y > 0 for y in plate)  # only the plate moves, and it stands on the deck
    for wood in (False, True):
        up, down = _RecordingGpu(), _RecordingGpu()
        models.call_plate(rig.Rig(up), wood=wood)
        models.call_plate(rig.Rig(down), 0.03, wood=wood)
        moved = [y for (_, y), (_, y2) in zip(up.parts, down.parts, strict=True) if y != y2]
        assert 0 < len(moved) < len(up.parts)  # the plate sinks in its frame
        assert all(-0.05 < y < 0.08 for _, y in up.parts)  # flush with the floor


class _PlateGpu:
    """Records each part's kind, colour, height and whether it lies level (no tilt off the floor)."""

    def __init__(self):
        self.parts = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        level = abs(m[4]) < 1e-6 and abs(m[6]) < 1e-6
        self.parts.append((kind, tuple(rgb), m[7], level))


def test_a_prison_call_plate_is_a_plain_round_iron_plate_with_rust_that_sinks_in_its_stone_ring():
    """The Call Plate at a cage lift's landing reads at a glance as an iron plate to step on: a round
    plate in a ring of stone over a dark recess, rust blotched on its face, nothing on it, no chain or
    shackle lying across it. It sinks by the plate's depth under your weight; its ring stays put."""
    from ashen_vault.render import prison_models
    from ashen_vault.world.terrain import PLATE_SINK

    up, down = _PlateGpu(), _PlateGpu()
    prison_models.cage_call_plate(rig.Rig(up))
    prison_models.cage_call_plate(rig.Rig(down), PLATE_SINK)
    pairs = list(zip(up.parts, down.parts, strict=True))
    moved = [u for u, d in pairs if u[2] != d[2]]
    assert 0 < len(moved) < len(up.parts)  # the plate sinks; its ring and the recess under it stay
    assert all(u[2] - d[2] == pytest.approx(PLATE_SINK) for u, d in pairs if u[2] != d[2])
    assert all(-0.05 < y < 0.08 for _, _, y, _ in up.parts)  # flush with the floor
    assert all(level for *_, level in up.parts), "it lies flat: no chain or shackle across it"
    assert "cyl" in {kind for kind, *_ in moved}  # a round plate
    assert any(r > g * 1.3 and r > b * 1.5 for _, (r, g, b), _, _ in moved), "rust on its face"
    assert min(sum(rgb) for _, rgb, _, _ in up.parts) < 60  # the dark recess under it
    looks = _GlowGpu()
    prison_models.cage_call_plate(rig.Rig(looks))
    assert looks.glows == 0


def test_a_castle_call_plate_sinks_its_slate_and_bears_herrans_hand():
    from ashen_vault.render import castle_props
    from ashen_vault.render.herran_models import GILT
    from ashen_vault.world.terrain import PLATE_SINK

    up, down = _RecordingGpu(), _RecordingGpu()
    castle_props.castle_call_plate(rig.Rig(up))
    castle_props.castle_call_plate(rig.Rig(down), PLATE_SINK)
    moved = [y for (_, y), (_, y2) in zip(up.parts, down.parts, strict=True) if y != y2]
    assert 0 < len(moved) < len(up.parts)  # the slab sinks in its curb, the curb stays
    assert all(-0.05 < y < 0.08 for _, y in up.parts)  # flush with the floor, its sigil lying flat
    looks = _GlowGpu()
    castle_props.castle_call_plate(rig.Rig(looks))
    assert GILT in {rgb for _, rgb, _ in looks.looks}  # his device, inlaid in gilt
    prison = _GlowGpu()
    from ashen_vault.render import prison_models

    prison_models.cage_call_plate(rig.Rig(prison))
    assert set(looks.looks) != set(prison.looks)


def _maps_with_lifts():
    import glob
    import os

    from ashen_vault import MAP_DIR

    found = {}
    for path in sorted(glob.glob(os.path.join(MAP_DIR, "*.map"))):
        models_ = {e.props.get("model", "") for e in MapLoader.load_file(path).entities if e.kind == "lift"}
        if models_:
            found[os.path.basename(path)[:-4]] = models_
    return found


@pytest.mark.parametrize(("name", "lift_models"), sorted(_maps_with_lifts().items()), ids=str)
def test_a_cage_lifts_landings_get_the_prison_plate_and_other_lifts_keep_theirs(
    name, lift_models, monkeypatch
):
    """Every lift on every map: a `model=cage` lift's landings get the prison grate (in Herran's Castle,
    his slate), a rune lift's its rune disc, and every other lift keeps its iron plate (the jungle's
    planks)."""
    from ashen_vault.render import castle_props, prison_models, sunken_models, world_view
    from ashen_vault.world.world import World
    from test_prison_world import FakeGame

    drawn = []
    monkeypatch.setattr(prison_models, "cage_call_plate", lambda r, sink=0.0: drawn.append("prison"))
    monkeypatch.setattr(castle_props, "castle_call_plate", lambda r, sink=0.0: drawn.append("castle"))
    monkeypatch.setattr(
        sunken_models, "rune_call_plate", lambda r, sink=0.0, cold=False: drawn.append("rune")
    )
    monkeypatch.setattr(
        models, "call_plate", lambda r, sink=0.0, wood=False: drawn.append("wood" if wood else "iron")
    )
    world = World(FakeGame(), name)
    lifts = [pl for pl in world.terrain.platforms if pl.kind == "lift"]
    assert lifts
    for pl in lifts:
        for c in pl.calls:
            world_view.draw_call_plate(rig.Rig(_RecordingGpu()), world, pl, c)
    plain = "wood" if name == "verdant_hollow" else "iron"
    cage = "castle" if name == "herrans_castle" else "prison"
    assert drawn and set(drawn) == {{"cage": cage, "rune": "rune"}.get(m, plain) for m in lift_models}
    if name == "abandoned_prison":
        assert set(drawn) == {"prison"}  # every one of the prison's lifts


def test_the_rune_lift_sleeps_cold_wakes_dim_and_blazes_as_it_rides():
    from ashen_vault.render import models, sunken_models
    from ashen_vault.world.terrain import PLATE_SINK

    assert sunken_models.rune_glow(False, True) == 0.0  # fastened and at rest: cold
    assert 0.0 < sunken_models.rune_glow(False, False) < sunken_models.rune_glow(True, False) == 1.0
    assert sunken_models.rune_glow(True, True) == 1.0  # its first ride wakes it
    assert sunken_models.rune_glow(False, True, pressed=1.0) == 1.0  # and so does a foot on a plate

    def glow(*args, **kw):
        gpu = _GlowGpu()
        models.lift(rig.Rig(gpu), 0.5, *args, **kw)
        return gpu

    cold, idle, riding = (
        glow(False, 6.0, "rune", locked=True),
        glow(False, 6.0, "rune"),
        glow(True, 6.0, "rune"),
    )
    assert cold.glows == 0 and 0 < idle.glows <= riding.glows
    assert len(riding.parts) < 90  # a modest count of parts
    assert not {tex for _, _, tex in idle.looks} & {"wood_plank", "iron_plate"}  # no oak, no iron
    teal = [rgb for _, rgb, _ in idle.looks if rgb[1] > rgb[0] + 40]
    assert teal and max(r[1] for r in teal) < max(r[1] for _, r, _ in riding.looks)  # brighter riding
    up, down = _RecordingGpu(), _RecordingGpu()
    models.lift(rig.Rig(up), 0.0, False, 6.0, "rune")
    models.lift(rig.Rig(down), 0.0, False, 6.0, "rune", pressed=PLATE_SINK)
    moved = [y for (_, y), (_, y2) in zip(up.parts, down.parts, strict=True) if y != y2]
    assert moved and all(0 < y < 0.1 for y in moved)  # only the rune plate on the deck sinks
    tall, low = _BoxGpu(), _BoxGpu()  # the crown hovers over the deck, lowered under a low ceiling
    models.lift(rig.Rig(tall), 0.0, True, 6.0, "rune")
    models.lift(rig.Rig(low), 0.0, True, 2.4, "rune")
    assert max(y for _, y, _ in tall.corners) > max(y for _, y, _ in low.corners) > 1.8


def test_a_rune_call_plate_sinks_in_its_collar_and_flares_unless_its_lift_is_fastened():
    from ashen_vault.render import sunken_models
    from ashen_vault.world.terrain import PLATE_SINK

    up, down = _GlowGpu(), _GlowGpu()
    sunken_models.rune_call_plate(rig.Rig(up))
    sunken_models.rune_call_plate(rig.Rig(down), PLATE_SINK)
    moved = [y for (_, y), (_, y2) in zip(up.parts, down.parts, strict=True) if y != y2]
    assert 0 < len(moved) < len(up.parts)  # the disc sinks in its collar
    assert all(-0.05 < y < 0.08 for _, y in up.parts)  # flush with the floor
    assert up.glows and max(rgb[1] for _, rgb, _ in down.looks) > max(rgb[1] for _, rgb, _ in up.looks)
    cold = _GlowGpu()
    sunken_models.rune_call_plate(rig.Rig(cold), cold=True)
    assert cold.glows == 0  # dark while its lift is fastened from the other end


class _BoxGpu:
    """Records every corner of every part (x, y, z) and how many parts glow."""

    def __init__(self):
        self.corners = []
        self.parts = 0
        self.glows = 0

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        assert all(0 <= c <= 255 for c in rgb), rgb
        for cx in (-0.5, 0.5):
            for cy in (-0.5, 0.5):
                for cz in (-0.5, 0.5):
                    self.corners.append(
                        tuple(
                            m[i * 4] * cx + m[i * 4 + 1] * cy + m[i * 4 + 2] * cz + m[i * 4 + 3]
                            for i in range(3)
                        )
                    )
        self.parts += 1
        self.glows += glow

    def span(self, axis):
        return min(c[axis] for c in self.corners), max(c[axis] for c in self.corners)

    def reach(self):
        return max(abs(v) for c in self.corners for v in (c[0], c[2]))


def _fortress_prop(draw, *args, **kw):
    gpu = _BoxGpu()
    draw(rig.Rig(gpu), *args, **kw)
    return gpu


def test_fortress_props_draw_in_their_place():
    """The Cinderhold's dressing draws at every moment: the statues are cold stone and fit under the
    ceiling, wall props hug the wall behind them (-X), floor props keep to their tile, the spout stays
    in front of its wall (-Z) and the battlement hangs down from its walk."""
    from ashen_vault.render import fortress_props as fp

    floor = {
        "forge_hearth": lambda r, t, s: fp.forge_hearth(r, t, s),
        "quench_trough": lambda r, t, s: fp.quench_trough(r, t),
        "crucible": lambda r, t, s: fp.crucible(r, t),
        "ingot_pile": lambda r, t, s: fp.ingot_pile(r, s),
        "slag_heap": lambda r, t, s: fp.slag_heap(r, s),
    }
    wall = {"barred_window": fp.barred_window, "tool_rack": fp.tool_rack, "great_window": fp.great_window}
    lit = {"forge_hearth", "crucible", "ingot_pile", "slag_heap", "barred_window", "great_window"}
    for t in (0.0, 0.37, 2.9):
        for seed in range(6):
            for pose in ("hunched", "snarl"):
                g = _fortress_prop(fp.gargoyle_statue, t, seed, pose=pose)
                assert g.parts >= 40 and g.glows == 0, (pose, seed)
                lo, hi = g.span(1)
                assert lo > -0.05 and hi < 2.4, (pose, seed, hi)
                assert g.reach() <= 1.0
            for name, draw in floor.items():
                g = _fortress_prop(draw, t, seed)
                assert 4 <= g.parts <= 80, (name, g.parts)
                assert g.reach() <= 1.0 and g.span(1)[0] > -0.05, name
                assert (g.glows > 0) == (name in lit), name
            for name, draw in wall.items():
                g = _fortress_prop(draw, t, seed)
                assert 8 <= g.parts <= 80, name
                lo, hi = g.span(0)
                assert lo >= -1.0 and hi <= 0.3, (name, hi)  # it hugs the wall behind it
                assert (g.glows > 0) == (name in lit), name
            g = _fortress_prop(fp.lava_spout, t, seed)
            assert g.glows > 0 and g.span(2)[0] >= -1.0 and g.span(1)[0] > -0.05
            g = _fortress_prop(fp.impaler, t, seed)
            assert g.parts >= 15 and g.glows == 0 and g.span(1)[1] < 3.2
            for span in (4.0, 8.0, 12.0):
                g = _fortress_prop(fp.battlement, t, seed, span=span)
                lo, hi = g.span(1)
                assert g.glows > 0 and lo >= -8.5 and hi <= 2.8, span  # fire bowls burn in its crenels
                x0, x1 = g.span(0)
                assert x0 >= -span / 2 - 0.2 and x1 <= span / 2 + 0.2, span


STEPPED = """[meta]
name = Stepped
start = 1 1 0
edge_top = 30

[legend]
c = wall tex=cliff_rock top=7
k = wall tex=black_brick top=16
x = wall tex=iron_plate top=20
. = floor h=0

[grid]
xxxxx
kkkkk
ccccc
.....
.....
"""


def test_a_wall_rising_behind_a_lower_one_is_built():
    """A curtain wall behind its cliff, and a taller tower behind that, show above the walls before
    them: each gets its cap and the face that steps up from the wall in front."""
    from ashen_vault.world.map_loader import MapLoader

    b = MeshBuilder(MapLoader(STEPPED, name="stepped").parse()).build()
    assert {(2, 2), (2, 1), (2, 0)} <= b._exposed
    cliff = b.batches["cliff_rock"].verts
    brick = b.batches["black_brick"].verts
    stone = b.batches["iron_plate"].verts
    assert max(cliff[1::3]) == pytest.approx(7)
    assert min(brick[1::3]) == pytest.approx(7) and max(brick[1::3]) == pytest.approx(16)
    assert min(stone[1::3]) == pytest.approx(16) and max(stone[1::3]) == pytest.approx(20)


def test_iron_door_stands_in_a_frame_that_stays_put():
    """An iron door's leaf rises into the masonry round it; the jambs and lintel never move."""
    from ashen_vault.render import models

    def ys(open_t, style):
        gpu = _BoxGpu()
        models.door(rig.Rig(gpu), open_t, "x", style=style, frame=6.0)
        return gpu

    shut, raised = ys(0.0, "iron"), ys(1.0, "iron")
    assert shut.parts == raised.parts > 20
    assert max(c[1] for c in shut.corners) == pytest.approx(6.0)  # the masonry fills up to the ceiling
    assert max(c[1] for c in raised.corners) <= 6.0 + 1e-6  # the raised leaf hides inside it
    assert ys(0.0, "wood").parts == 1  # the plain slab is unchanged


def test_a_burnt_banner_is_darker_and_more_ragged_than_a_clean_one():
    """The Cinderhold's banners are the realm's after the fires: sooty cloth, a charred and smouldering
    hem, burn holes; the crest still on it. A clean banner keeps its colours."""
    from ashen_vault.render import models

    class Colours(_RecordingGpu):
        def __init__(self):
            super().__init__()
            self.glows = 0

        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            self.parts[-1] = tuple(rgb)
            self.glows += glow

    clean, burnt = Colours(), Colours()
    models.banner(rig.Rig(clean), 0.5, 2)
    models.banner(rig.Rig(burnt), 0.5, 2, burnt=True)
    crimson = parts.REALM_CRIMSON[0]
    assert crimson in clean.parts and crimson not in burnt.parts  # the realm flies the city's red
    assert models.CHAR in burnt.parts and models.CHAR not in clean.parts
    assert burnt.glows > 0 == clean.glows  # a tip or two still smoulders
    assert len(burnt.parts) <= len(clean.parts) + 30  # it sways, so it stays lean


ROOFED = """[meta]
name = Roofed
start = 1 4 0
edge_top = 16
roofs = true

[legend]
k = wall tex=black_brick top=16 cap=slate
# = wall tex=cliff_rock top=8 cap=slate
. = floor h=0 ceil=6 roof_tex=iron_plate
, = floor h=0

[grid]
kkkkk
#...#
#...#
#####
#,,,#
"""


def _roofed(roofs=True):
    text = ROOFED if roofs else ROOFED.replace("roofs = true\n", "")
    return MeshBuilder(MapLoader(text, name="roofed").parse()).build()


def test_roofs_close_a_ceilinged_room_seen_from_above():
    """Under `[meta] roofs`, a ceilinged room has a roof just over its ceiling, the wall rising past it
    has its face above the roof, and every wall tile is capped, even one walled in by its equals."""
    b = _roofed()
    roof = b.batches["iron_plate"].verts
    assert all(y == pytest.approx(6.6) for y in roof[1::3])
    assert (2, 0) in b._exposed and (0, 3) in b._exposed  # the tall wall, and a buried wall tile
    brick = b.batches["black_brick"].verts
    assert any(y == pytest.approx(6.6) for y in brick[1::3]) and max(brick[1::3]) == pytest.approx(16)
    assert max(_roofed(roofs=False).batches["black_brick"].verts[1::3]) == pytest.approx(6)  # inside only


def test_without_roofs_the_mesh_is_unchanged():
    b = _roofed(roofs=False)
    assert "iron_plate" not in b.batches  # no roof
    assert (2, 0) not in b._exposed  # nothing outside sees the tall wall over the room


def test_a_raised_floor_shows_its_side_over_a_lower_wall():
    """A tower's footing on the wall top (a floor above the wall beside it) is closed down to that wall."""
    text = """[meta]
name = Footing
start = 1 2 0
edge_top = 4

[legend]
# = wall tex=cliff_rock top=8
^ = floor tex=slate h=16 side=black_brick
, = floor h=0

[grid]
###
#^#
,,,
"""
    b = MeshBuilder(MapLoader(text, name="footing").parse()).build()
    side = b.batches["black_brick"].verts
    assert min(side[1::3]) == pytest.approx(0) and max(side[1::3]) == pytest.approx(16)
    assert any(y == pytest.approx(8) for y in side[1::3])  # down to the walls beside it, not only the road


class _TexGpu(_RecordingGpu):
    """Records each part's colour and texture."""

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        super().draw_part(kind, matrix, rgb, tex, glow)
        self.parts[-1] = (tuple(rgb), tex)


def test_the_bare_player_is_ashen_grey():
    """The player is one of the Ashen: a bare arm and hand are grey ash, grained with its texture,
    never the villagers' flesh."""
    from ashen_vault.render import models

    gpu = _TexGpu()
    r = rig.Rig(gpu)
    hand, shade = models.arm(r, (0.9, -0.3, 0.3), 1)
    models.fist(r, hand, shade)
    assert (models.ASH_ARM, "ash_skin") in gpu.parts
    assert (models.ASHEN, "white") in gpu.parts
    assert all(rgb != models.SKIN for rgb, _ in gpu.parts)
    gloved = _TexGpu()
    models.fist(rig.Rig(gloved), *models.GLOVES["leather_gloves"], "leather_gloves")
    assert all(tex == "white" for _, tex in gloved.parts)


def test_the_player_s_hands_have_jointed_fingers_and_a_thumb():
    """Four fingers of three bones each and a thumb: a human hand, not a block."""
    from ashen_vault.render import models

    for gloves in models.GLOVES:
        for draw in (
            lambda r, g=gloves: models.fist(r, *models.GLOVES[g], g),
            lambda r, g=gloves: models._open_hand(r, *models.GLOVES[g], 1, g),
        ):
            gpu = _RecordingGpu()
            draw(rig.Rig(gpu))
            assert len(gpu.parts) >= 4 * 2 * len(models.BONES) + 3 + 1, gloves


def test_every_finger_and_thumb_stays_on_its_hand():
    """However a hand curls (gripping, clenched, relaxed or cupping a spell), no part of it strays
    off the hand: a thumb once shot up out of the fist like a pole."""
    from ashen_vault.render import models

    hands = [(models.fist, c, (1,)) for c in (models.CURL, models.CLENCH)]
    hands += [(models._open_hand, c, ()) for c in (models.OPEN_CURL, models.CUP_CURL)]
    for gloves, rgb in models.GLOVES.items():
        for draw, curl, side in hands:
            gpu = _PlacingGpu()
            if side:
                draw(rig.Rig(gpu), *rgb, gloves, *side, curl=curl)
            else:
                draw(rig.Rig(gpu), *rgb, 1, gloves, curl=curl)
            far = max(math.dist((0, 0, 0), p) for p in gpu.at)
            assert far < 0.25, (draw.__name__, gloves, curl, far)


def test_each_hand_rides_on_its_forearm():
    """The heel of every gripping hand meets the end of its forearm, however the weapon is turned."""
    from ashen_vault.render import models

    for pose in ((0.9, -0.15, 0.26, 0.25, 0.7, -0.55), (0.8, 0.1, -0.1, 1.2, -0.4, 0.9)):
        for side in (1, -1):
            gpu = _PlacingGpu()
            r = rig.Rig(gpu)
            with models._pose_at(r, pose, side):
                for grip in (None, models.GRIP_TURN):
                    wrist, turn, _heel = models.hand_wrist(r, side, grip)
                    models.fist(r, *models.GLOVES[None], None, side, turn)
            nearest = min(math.dist(wrist, p) for p in gpu.at)
            assert nearest < 0.06, (pose, side, nearest)


def test_sword_trails_span_each_blade():
    """The smear of a cut reaches the point of the (now longer) blade."""

    for id_, spec in weapon_models.SWORDS.items():
        assert weapon_models.WEAPON_LEN[id_] >= spec.get("base", 0.13) + spec["length"], id_


def test_each_greatsword_has_a_hilt_of_its_own():
    """The greatswords share a length but never a look: no two pair the same guard, pommel and lugs."""
    from ashen_vault.player.items import Items

    great = [i for i in weapon_models.SWORDS if Items.get(i).category == "greatsword"]
    hilts = {
        (
            weapon_models.SWORDS[i].get("guard"),
            weapon_models.SWORDS[i].get("pommel"),
            weapon_models.SWORDS[i].get("lugs"),
        )
        for i in great
    }
    assert len(great) >= 3 and len(hilts) == len(great)


def test_wrists_bend_only_so_far_through_every_swing():
    """A swing turns the forearm with the hand: the wrist never breaks far off the forearm's line,
    and the forearm still rises from below the hand."""
    from ashen_vault.render import models

    rest = (0.9, -0.19, 0.28, 0.25, 0.7, -0.55)
    for motion in models.MOTIONS:
        if motion in ("lash", "snare"):  # a whip's wrist snaps
            continue
        for i in range(21):
            off = models._motion(motion, i / 20, 0.4)
            pose = tuple(a + b for a, b in zip(rest, off, strict=True))
            r = rig.Rig(_PlacingGpu())
            with models._pose_at(r, pose, 1):
                wrist, _turn, heel = models.hand_wrist(r, 1, models.GRIP_TURN)
            elbow = models._elbow(wrist, 1, heel)
            fore = [e - w for e, w in zip(elbow, wrist, strict=True)]
            n = math.sqrt(sum(c * c for c in fore))
            bend = math.degrees(math.acos(sum(f / n * h for f, h in zip(fore, heel, strict=True))))
            assert bend < 80, (motion, i, bend)
            assert fore[1] < 0, (motion, i)


def test_the_mourner_kindles_fire_in_its_palm_before_it_throws():
    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    def glows(state, kind):
        e = Enemy(EnemyTypes.get("mourner"), 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.anim_t, e.attack_kind = state, 0.6, 1.0, kind
        gpu = _ExtentGpu()
        models.enemy(rig.Rig(gpu), e)
        return gpu.glows

    assert glows("chase", None) == 0 and glows("windup", "melee") == 0
    assert glows("windup", "fireball") > 0


def test_the_cemeterys_bone_walkers_rise_in_their_own_grave_clothes():
    from ashen_vault.ai.enemy import Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import models

    def drawn(look, state="chase", state_t=0.5):
        e = Enemy(EnemyTypes.get("bone_walker"), 0, 0, rng=random.Random(0), look=look)
        e.state, e.state_t, e.anim_t = state, state_t, 1.3
        gpu, count = _ExtentGpu(), _RecordingGpu()
        models.enemy(rig.Rig(gpu), e)
        models.enemy(rig.Rig(count), e)
        return e, gpu, count.parts

    *_, keep_parts = drawn(None)
    e, alive, grave_parts = drawn("grave")
    assert len(grave_parts) >= 30 and grave_parts != keep_parts
    _, dead, _ = drawn("grave", "dead", 3.0)
    assert dead.top < alive.top and dead.top <= e.type.height * 1.1
    assert dead.bottom >= min(alive.bottom, 0.0) - 0.15
    assert alive.glows > 0 and dead.glows == 0


def test_a_thorn_shot_and_a_flying_flame_draw_a_steady_number_of_glowing_parts():
    from ashen_vault.render import models

    def count(draw, t):
        gpu = _RecordingGpu()
        draw(rig.Rig(gpu), t)
        return gpu.parts

    def thorn(r, t):
        return models.thorn_shot(r, (150, 210, 70), t)

    def flame(r, t):
        return parts.fireball(r, (255, 140, 50), t, trail=(-1.0, 0.0, 0.0))

    for draw in (thorn, flame):
        sizes = {len(count(draw, t / 7)) for t in range(20)}
        assert len(sizes) == 1, draw  # nothing pops in and out from frame to frame
    assert len(count(flame, 0.0)) <= 20  # a flame stays lean: one is drawn for every bolt and spark


def test_villager_hands_are_smaller_than_the_arm_and_close_round_what_they_hold():
    """A villager's hand is a hand, not a mitt: narrower than the arm, four three-boned fingers and a
    thumb, and closing it round a haft draws the fingertips up into a fist; from afar it is three parts."""
    from ashen_vault.render import bounds, models

    for side in (1, -1):
        lo, hi = bounds.measure(lambda r, s=side: models._villager_hand(r, (200, 160, 120), s))
        assert hi[0] - lo[0] < models.ARM and hi[2] - lo[2] < models.ARM
        gpu = _RecordingGpu()
        models._villager_hand(rig.Rig(gpu), (200, 160, 120), side)
        assert len(gpu.parts) == 3 + 4 * 4 + 3  # palm, wrist, thumb root; knuckle and bones; thumb
        rest = bounds.measure(lambda r, s=side: models._villager_hand(r, (200, 160, 120), s))[0][1]
        fist = bounds.measure(
            lambda r, s=side: models._villager_hand(r, (200, 160, 120), s, curl=models.GRIP_CURL, thumb=1.0)
        )[0][1]
        assert fist > rest + 0.02  # the fingertips curl up toward the palm
        far = _RecordingGpu()
        models._villager_hand_far(rig.Rig(far), (200, 160, 120), side)
        assert len(far.parts) == 3


def test_every_way_between_maps_is_built_in_detail():
    """The gates, doors, wells, caves and ropes that lead from map to map are landmarks of their own,
    not a handful of boxes; the road gate's two ends differ."""
    from ashen_vault.render import (
        cemetery_models,
        forge_models,
        models,
        moon_models,
        prison_models,
        sewer_models,
        sunken_models,
        town_models,
    )

    def parts(fn):
        gpu = _RecordingGpu()
        fn(rig.Rig(gpu))
        return gpu.parts

    exits = {
        "road_gate": lambda r: forge_models.road_gate(r, 0.3),
        "keep_door": lambda r: forge_models.keep_door(r, 0.3),
        "well": lambda r: models.well(r, 0.3),
        "cave_mouth": lambda r: models.cave_mouth(r, 0.3),
        "rope": lambda r: models.rope(r, 0.3),
        "cemetery_gate": lambda r: cemetery_models.cemetery_gate(r, 0.0),
        "sewer_grate": lambda r: sewer_models.sewer_grate(r, 0.3),
        "gaol_grate": lambda r: town_models.gaol_grate(r, 0.3),
        "sewer_ladder": lambda r: sewer_models.sewer_ladder(r, 0.3),
        "iron_stair": lambda r: prison_models.iron_stair(r),
        "vesper_gate": lambda r: moon_models.vesper_gate(r, 0.0, 0.3),
        "vesper_gate open": lambda r: moon_models.vesper_gate(r, 1.0, 0.3),
        "cistern_breach": lambda r: sunken_models.cistern_breach(r, 0.3),
        "sunken_stair": lambda r: sunken_models.sunken_stair(r, 0.3),
        "chapel_door": lambda r: moon_models.chapel_door(r, 0.3),
        "argent_portal": lambda r: moon_models.argent_portal(r, 0.3),
        "argent_portal dormant": lambda r: moon_models.argent_portal(r, 0.3, lit=False),
    }
    for name, fn in exits.items():
        assert len(parts(fn)) >= 25, name
        assert min(y for _, y in parts(fn)) > -0.1, name
    assert parts(exits["vesper_gate"]) != parts(exits["vesper_gate open"])
    # Dormant, the portal's arch stands with no rings turning in it and no frost rising off it.
    assert len(parts(exits["argent_portal dormant"])) < len(parts(exits["argent_portal"]))


def test_a_sewer_ladder_climbs_into_the_dark_not_a_glow():
    """A ladder up out of the sewers or the prison ends in a black opening in its shaft's vault: nothing
    of it glows, and the topmost part is the dark of the climb beyond."""
    from ashen_vault.render import sewer_models

    class Gpu:
        def __init__(self):
            self.parts = []

        def to_matrix(self, m):
            return m

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            self.parts.append((m[7], rgb, glow))

    for height in (3.4, 11.0):
        gpu = Gpu()
        sewer_models.sewer_ladder(rig.Rig(gpu), 0.3, height)
        assert not any(glow for _, _, glow in gpu.parts), height
        y, rgb, _ = max(gpu.parts, key=lambda p: p[0])
        assert y == pytest.approx(height - 0.02) and rgb == parts.PASSAGE_DARK, height


def test_the_prisons_iron_stair_climbs_over_the_tile_behind_up_through_a_hatch_in_the_roof():
    """The flight rises from its own tile's +X side back over the tile behind (-X) into a black hatch
    in the roof against the wall, whatever the roof's height; nothing of it glows, leaves the two tiles
    or rises through the roof."""
    from ashen_vault.render import prison_models

    class Gpu:
        def __init__(self):
            self.parts = []

        def to_matrix(self, m):
            return m

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            self.parts.append((m[3], m[7], rgb, glow))

    for height in (4.0, 5.4, 7.0):
        gpu = Gpu()
        prison_models.iron_stair(rig.Rig(gpu), height)
        assert not any(glow for *_, glow in gpu.parts)
        assert min(x for x, *_ in gpu.parts) > prison_models.STAIR_WALL - 0.05
        assert max(x for x, *_ in gpu.parts) < 1.0  # inside its own tile's +X edge
        assert min(y for _, y, *_ in gpu.parts) > -0.1
        assert max(y for _, y, *_ in gpu.parts) <= height
        (hatch,) = [(x, y) for x, y, rgb, _ in gpu.parts if rgb == parts.PASSAGE_DARK]
        assert hatch[1] == pytest.approx(height, abs=0.05)
        assert prison_models.STAIR_WALL < hatch[0] < prison_models.STAIR_HATCH


def test_town_and_fortress_statues_and_carts_are_detailed():
    from ashen_vault.render import fortress_props, town_models

    for fn in (town_models.hand_cart, town_models.hay_wagon, town_models.cargo, town_models.town_statue,
               fortress_props.forge_statue, fortress_props.ore_cart):  # fmt: skip
        for seed in (0, 1, 2):
            gpu = _RecordingGpu()
            fn(rig.Rig(gpu), seed)
            assert len(gpu.parts) >= 30, (fn.__name__, seed)
            assert min(y for _, y in gpu.parts) > -0.1, fn.__name__


def test_lyras_colossi_tower_over_the_hall_each_broken_its_own_way_with_nothing_behind():
    from ashen_vault.render import bounds, prison_models

    looks = set()
    for seed in range(12):
        gpu = _RecordingGpu()
        prison_models.lyra_ruin(rig.Rig(gpu), seed)
        assert len(gpu.parts) >= 60, seed
        looks.add(len(gpu.parts))
        (lo_x, lo_y, _), (_, hi_y, _) = bounds.measure(lambda r, s=seed: prison_models.lyra_ruin(r, s))
        assert 7.0 <= hi_y <= 10.0, (seed, hi_y)  # a colossus, not a chapel idol
        assert lo_y > -0.2, seed
        assert lo_x > -1.2, seed  # nothing lies behind her: her back may be to a drop or a wall
    assert len(looks) >= 4  # arms and heads break differently from statue to statue
    statues = [e for e in MapLoader.load_file(map_path("old_harrowmere")).entities if e.kind == "lyra_statue"]
    assert 3 <= len(statues) <= 5


def test_the_lost_watch_lies_in_its_gear_in_every_pose_within_its_tile():
    """A watchman of the Lost Watch: dry bone in the town watch's kit (kettle helm, mail, red tabard,
    kite shield, a broken pole-arm), slumped, face down or sat by its tile's seed, each pose its own,
    lying low on the floor inside its tile with its back to the wall, and nothing on it glowing."""
    from ashen_vault.render import bounds, prison_models

    poses = {}
    for seed in range(9):
        gpu = _GlowGpu()
        prison_models.watchman_remains(rig.Rig(gpu), seed)
        assert len(gpu.parts) >= 30, seed  # as armed and armoured a regular as any foe
        assert gpu.glows == 0, seed
        colours = {rgb for _, rgb, _ in gpu.looks}
        assert parts.BONE in colours and parts.CREST_GOLD in colours, seed
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, s=seed: prison_models.watchman_remains(r, s)
        )
        assert lo_y > -0.05 and hi_y < 1.6, (seed, lo_y, hi_y)
        assert lo_x >= -1.0 and hi_x <= 1.0 and lo_z >= -1.0 and hi_z <= 1.0, seed
        poses.setdefault(prison_models.watch_pose(seed), set()).add(tuple(round(y, 2) for _, y in gpu.parts))
    assert set(poses) == set(prison_models.WATCH_POSES) and len(prison_models.WATCH_POSES) >= 3
    heights = [next(iter(v)) for v in poses.values()]
    assert len(set(heights)) == len(heights)  # each pose lays its body out its own way
    assert all(len(v) > 1 for v in poses.values())  # and repeats of one pose still differ


def _within_tile_and_low(draw, top):
    from ashen_vault.render import bounds

    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(draw)
    assert lo_y > -0.05 and hi_y < top, (lo_y, hi_y)
    assert lo_x >= -1.0 and hi_x <= 1.0 and lo_z >= -1.0 and hi_z <= 1.0, (lo_x, hi_x, lo_z, hi_z)


def _bloody(rgb):
    """Whether a colour reads as spilt blood: deep red with little green or blue in it, other than the
    Butcher's raw meat itself."""
    from ashen_vault.render import prison_models

    r, g, b = rgb
    return rgb not in (prison_models.MEAT, prison_models.MEAT_DARK) and r > 60 and r > 3 * g and r > 3 * b


def test_a_gaoler_the_butcher_cut_down_lies_in_his_gear_in_every_pose_with_no_blood():
    """A dead gaoler (`gaoler_remains`): bone in the coat he wore hacked open, his brass keys and his
    hood or cap, his cudgel by him, in any pose a body lies in (slumped, face down, sat or sprawled),
    low on the floor inside his tile; nothing on him glows, and no blood is spilt round him."""
    from ashen_vault.render import prison_models

    looks = {}
    for pose in prison_models.REMAINS_POSES:
        for seed in range(3):
            gpu = _GlowGpu()
            prison_models.gaoler_remains(rig.Rig(gpu), seed, pose)
            assert gpu.glows == 0, pose
            colours = {rgb for _, rgb, _ in gpu.looks}
            dress = prison_models.gaoler_dress(seed)
            want = {parts.BONE, dress.cloth, prison_models.GAOLER_KEYS, prison_models.GASH}
            assert want <= colours, (pose, want - colours)
            assert not any(_bloody(rgb) for rgb in colours), pose
            if dress.head != "bare":
                assert dress.headcloth in colours, pose  # on his head, or knocked off beside him
            _within_tile_and_low(lambda r, s=seed, p=pose: prison_models.gaoler_remains(r, s, p), 1.6)
            looks.setdefault(pose, set()).add(tuple(round(y, 2) for _, y in gpu.parts))
    assert set(looks) == {"slumped", "face_down", "sat", "sprawled"}
    assert len({min(v) for v in looks.values()}) == len(looks)  # each pose lays him out its own way
    seeded = _GlowGpu()
    prison_models.gaoler_remains(rig.Rig(seeded), 1)  # with no pose, as his seed has a watchman lie
    posed = _GlowGpu()
    prison_models.gaoler_remains(rig.Rig(posed), 1, prison_models.watch_pose(1))
    assert seeded.parts == posed.parts


def test_the_gaolers_are_each_dressed_their_own_way():
    """Seed 0 wears the living gaolers' jerkin and sackcloth hood; the rest are dressed by their seed in
    every cut of coat, colour and headgear, and two dresses draw two different bodies."""
    from ashen_vault.render import prison_models

    first = prison_models.gaoler_dress(0)
    assert (first.coat, first.cloth, first.head) == ("jerkin", prison_models.GAOLER_JERKIN, "sack_hood")
    dresses = [prison_models.gaoler_dress(seed) for seed in range(1, 200)]
    assert {d.coat for d in dresses} == set(prison_models.GAOLER_COATS)
    assert {d.head for d in dresses} == set(prison_models.GAOLER_HEADS)
    assert {d.cloth for d in dresses} == set(prison_models.GAOLER_CLOTHS)
    drawn = {}
    for seed in range(1, 40):
        gpu = _GlowGpu()
        prison_models.gaoler_remains(rig.Rig(gpu), seed, "sat")
        drawn.setdefault(prison_models.gaoler_dress(seed)[:3], set()).add(tuple(gpu.looks))
    assert len({next(iter(v)) for v in drawn.values()}) == len(drawn)


def test_a_skeleton_sprawls_on_its_back_all_bare_bone_flat_on_the_floor():
    """A whole skeleton (`skeleton`): only bone, nothing worn, sprawled flat on its back by default, arms
    and legs flung wide, inside its tile."""
    from ashen_vault.render import bounds, prison_models

    for seed in range(4):
        gpu = _GlowGpu()
        prison_models.skeleton(rig.Rig(gpu), seed)
        assert gpu.glows == 0
        bone = {parts.BONE, parts._dim(parts.BONE, 0.9), parts._dim(parts.BONE, 0.92)}
        bone |= {parts._dim(parts.BONE, 0.95), parts._dim(parts.BONE, 0.85), parts._dim(parts.BONE, 0.78)}
        others = {rgb for _, rgb, _ in gpu.looks} - bone
        assert all(max(rgb) < 60 or rgb[0] > 150 for rgb in others), others  # bone, or its dark hollows
        _within_tile_and_low(lambda r, s=seed: prison_models.skeleton(r, s), 0.45)  # flat: lying down
        (lo, hi) = bounds.measure(lambda r, s=seed: prison_models.skeleton(r, s))
        assert hi[2] - lo[2] > 1.2, seed  # its arms flung wide


def test_the_butchers_carcasses_lie_inside_their_tile_as_ribs_or_joints_with_no_blood_round_them():
    """The Butcher's leavings (`carcass`): raw meat, a split side of ribs or a heap of hacked joints by
    seed, low on the floor inside its tile, with no pool of blood under it."""
    from ashen_vault.render import prison_models

    cuts = {}
    for seed in range(4):
        gpu = _GlowGpu()
        prison_models.carcass(rig.Rig(gpu), seed)
        colours = {rgb for _, rgb, _ in gpu.looks}
        assert {prison_models.MEAT, parts.BONE} <= colours, seed
        assert not any(_bloody(rgb) for rgb in colours), seed
        _within_tile_and_low(lambda r, s=seed: prison_models.carcass(r, s), 0.6)
        cuts.setdefault(prison_models.carcass_cut(seed), set()).add(len(gpu.parts))
    assert set(cuts) == set(prison_models.CARCASS_CUTS) and len(prison_models.CARCASS_CUTS) >= 2


def test_lyras_altar_holds_out_the_argent_sigil_until_it_is_taken_within_its_tile():
    """Vesperholm's altar of Lyra: the old god behind it, six arms out, all of it inside its tile (it
    stands on the end of a bridge one tile wide); what she holds is drawn in her hands until taken,
    when the halo behind her goes cold."""
    from ashen_vault.render import bounds, moon_models

    held = []

    def offering(r):
        held.append(True)
        r.part("cube", 0, 0, 0, 0.3, 0.3, 0.05, (255, 255, 255), glow=True)

    def draw(taken):
        gpu = _GlowGpu()
        moon_models.lyra_altar(rig.Rig(gpu), taken, 0.5, offering)
        return gpu

    full, bare = draw(False), draw(True)
    assert held == [True]  # only the untaken altar holds it
    assert len(full.parts) >= 60 and bare.glows < full.glows
    assert moon_models.LYRA_OFFERING[1] > 1.2  # over the altar's slab, in her lowest hands
    for taken in (False, True):
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, k=taken: moon_models.lyra_altar(r, k, 0.5, offering)
        )
        assert lo_y > -0.05 and 2.4 <= hi_y <= 3.6, (taken, hi_y)
        assert lo_x >= -1.0 and hi_x <= 1.0 and lo_z >= -1.0 and hi_z <= 1.0, taken  # within its 2 m tile


def test_a_fake_wall_shimmers_sears_crumbles_and_is_gone():
    from ashen_vault.render import models

    def draw(open_t, **kw):
        gpu = _GlowGpu()
        models.secret_wall(rig.Rig(gpu), 4.0, open_t, tex="ash_brick", **kw)
        return gpu

    intact = draw(0.0, t=0.5, shimmer=True, near=True)
    assert len(intact.parts) == 2 + 3  # two 2 m blocks and the motes that give it away
    assert all(tex == "ash_brick" for *_, tex in intact.looks if tex != "white")
    assert draw(0.1).glows > 0  # ember cracks as it sears
    crumbling = draw(0.6, t=1.0)
    assert len(crumbling.parts) > 20
    assert len(draw(0.999, t=1.0).parts) < len(crumbling.parts)  # its cells have fallen away
    assert draw(1.0).parts == []


def test_a_fake_wall_takes_the_texture_of_the_walls_beside_it():
    from ashen_vault.render.world_view import secret_wall_tex
    from ashen_vault.world.map_loader import MapLoader

    m = MapLoader(
        "[meta]\nname = S\nstart = 1 1 0\n\n[legend]\n# = wall tex=ash_brick\n% = wall tex=ash_rock\n"
        ". = floor h=0\n\n[grid]\n#####\n#.W.#\n##%##\n#####\n\n[entities]\nW = secret_wall\n"
    ).parse()
    assert secret_wall_tex(m, 2, 1) in ("ash_brick", "ash_rock")
    m2 = MapLoader(
        "[meta]\nname = S\nstart = 1 1 0\n\n[legend]\n# = wall tex=ash_brick\n% = wall tex=ash_rock\n"
        ". = floor h=0\n\n[grid]\n#####\n#.W.#\n#.%.#\n##%##\n\n[entities]\nW = secret_wall\n"
    ).parse()
    assert secret_wall_tex(m2, 2, 1) == "ash_brick"  # north wall vs south: north first on a tie


def test_the_sewers_dressing_draws_and_hangs_on_its_wall():
    from ashen_vault.render import sewer_models
    from ashen_vault.world.world import STATIC_PROPS, WALL_PROPS

    for name, fn in (
        ("drain_pipe", lambda r: sewer_models.drain_pipe(r, 0.3, 4)),
        ("sluice_wheel", lambda r: sewer_models.sluice_wheel(r, 4)),
        ("outfall_grate", lambda r: sewer_models.outfall_grate(r, 4)),
        ("rat_nest", lambda r: sewer_models.rat_nest(r, 4)),
    ):
        gpu = _RecordingGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= 8, name  # a pipe and its trickle; the rest a dozen parts and more
        assert min(y for _, y in gpu.parts) > -0.1, name
    assert {"drain_pipe", "sluice_wheel", "outfall_grate"} <= set(WALL_PROPS)
    assert {"sluice_wheel", "outfall_grate", "rat_nest"} <= STATIC_PROPS
    assert "drain_pipe" not in STATIC_PROPS  # its trickle of sludge pours on


def test_each_jungle_mushroom_takes_one_of_several_looks():
    """Mushroom clumps, glowing fungus, shelf fungus and giant mushrooms each draw in more than one
    shape, picked by their seed, so the same pattern isn't repeated across a map."""

    def shapes(draw, n):
        """One drawing per look, the first seed that picks it: the parts' kinds and heights."""
        out = {}
        for seed in range(200):
            look = models._variant(seed, n)
            if look not in out:
                gpu = _RecordingGpu()
                draw(rig.Rig(gpu), seed)
                out[look] = tuple((kind, round(y, 2)) for kind, y in gpu.parts)
        assert sorted(out) == list(range(n))
        return set(out.values())

    assert len(shapes(models.mushrooms, 6)) == 6
    assert len(shapes(lambda r, s: models.fungus(r, s, 0.0), 4)) == 4
    assert len(shapes(lambda r, s: models.shelf_fungus(r, s, 0.0), 4)) == 4
    assert len(shapes(lambda r, s: models.giant_mushroom(r, s, 0.0), 4)) == 4
    assert len(shapes(verdant_models.grass_tuft, 4)) == 4  # the field's grass, the same way
    looks = {models._variant(s, 6) for s in range(30)}
    assert looks == set(range(6))


def test_faded_mushrooms_keep_their_shape_and_lose_their_colour():
    def looks(draw, seed, faded):
        gpu = _GlowGpu()
        draw(rig.Rig(gpu), seed, faded)
        return gpu

    def vivid(gpu):
        return max(max(rgb) - min(rgb) for _, rgb, _ in gpu.looks)

    for draw in (models.mushrooms, lambda r, s, faded: models.fungus(r, s, 0.0, faded)):
        for seed in range(12):
            fresh, faded = looks(draw, seed, False), looks(draw, seed, True)
            assert fresh.parts == faded.parts and fresh.glows == faded.glows
            assert vivid(faded) < vivid(fresh), seed


def test_the_sewers_grow_their_own_mushrooms_and_the_sump_caps_light_the_dark():
    from ashen_vault.render import mesh_builder, sewer_models
    from ashen_vault.world.world import BLOCKING_PROPS, STATIC_PROPS

    looks = {}
    for name, fn in (
        ("inkcaps", lambda r, seed: sewer_models.inkcaps(r, seed)),
        ("sump_caps", lambda r, seed: sewer_models.sump_caps(r, seed)),
    ):
        for seed in range(6):
            gpu = _GlowGpu()
            fn(rig.Rig(gpu), seed)
            assert len(gpu.parts) >= 12, name
            assert min(y for _, y in gpu.parts) > -0.1, name
            looks.setdefault(name, set()).update(gpu.looks)
            assert (gpu.glows > 0) == (name == "sump_caps"), name  # only the sump caps glow
        assert name in STATIC_PROPS and name not in BLOCKING_PROPS, name
    assert "sump_caps" in mesh_builder.LIGHT_KINDS and "inkcaps" not in mesh_builder.LIGHT_KINDS
    jungle = _GlowGpu()
    models.mushrooms(rig.Rig(jungle), 4)
    for name, seen in looks.items():  # not the jungle's caps in a new place
        assert not {rgb for _, rgb, _ in jungle.looks} & {rgb for _, rgb, _ in seen}, name
    sewers = MapLoader.load_file(map_path("harrow_sewers")).entities
    kinds = [e.kind for e in sewers]
    assert kinds.count("inkcaps") >= 6 and kinds.count("sump_caps") >= 6
    assert "mushrooms" not in kinds and "fungus" not in kinds


class _FootprintGpu(_RecordingGpu):
    """Also notes where each part's centre stands across the floor."""

    def __init__(self):
        super().__init__()
        self.spots = []

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        super().draw_part(kind, matrix, rgb, tex, glow)
        self.spots.append((matrix[3], matrix[11]))


def _seeds_for_each(n):
    seeds = {}
    for seed in range(400):
        seeds.setdefault(models.variant(seed, n), []).append(seed)
    assert sorted(seeds) == list(range(n))
    return seeds


@pytest.mark.parametrize(("kind", "looks"), [("barrel", models.BARREL_LOOKS), ("crate", models.CRATE_LOOKS)])
def test_crates_and_barrels_take_a_look_by_their_tile_and_stay_on_it(kind, looks):
    from ashen_vault.world.world import PROP_TOP

    draw = getattr(models, kind)
    shapes = set()
    for look, seeds in _seeds_for_each(looks).items():
        for seed in seeds[:6]:
            for broken, t in ((False, 1.0), (True, 0.0), (True, 0.5), (True, 1.0)):
                gpu = _FootprintGpu()
                draw(rig.Rig(gpu), seed, broken=broken, t=t)
                assert gpu.parts, (kind, look, seed)
                assert min(y for _, y in gpu.parts) > -0.1, (kind, look, seed)
                top = max(y for _, y in gpu.parts)  # part centres: the tallest cask's lid sits a hair over
                assert top < PROP_TOP[kind] + 0.05, (kind, look, seed)
                assert all(abs(x) < 1.0 and abs(z) < 1.0 for x, z in gpu.spots), (kind, look, seed)
        gpu = _GlowGpu()
        draw(rig.Rig(gpu), seeds[0])
        shapes.add(frozenset(gpu.looks))
    assert len(shapes) == looks  # each look is drawn its own way
    assert [models.variant(s, looks) for s in range(50)] == [models.variant(s, looks) for s in range(50)]


class _MatrixGpu(_GlowGpu):
    """Also keeps every part's whole matrix, to tell two drawings apart exactly."""

    def __init__(self):
        super().__init__()
        self.matrices = []

    def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
        super().draw_part(kind, matrix, rgb, tex, glow)
        self.matrices.append(tuple(matrix))


@pytest.mark.parametrize("kind", ["barrel", "crate", "urn", "cocoon"])
def test_a_smashed_container_flings_its_pieces_out_and_settles_into_its_wreck(kind):
    from ashen_vault.world.world import PROP_TOP

    draw = getattr(models, kind)
    for seed in range(12):
        settled, default = _MatrixGpu(), _MatrixGpu()
        draw(rig.Rig(settled), seed, broken=True, t=1.0)
        draw(rig.Rig(default), seed, broken=True)
        assert settled.matrices == default.matrices and settled.looks == default.looks
        assert all(tex != "mist" for _, _, tex in settled.looks)  # the dust has settled
        flying = []
        for t in (0.0, 0.2, 0.5, 0.8, 0.99):
            gpu = _FootprintGpu()
            draw(rig.Rig(gpu), seed, broken=True, t=t)
            # The dust puffs come on top of the pieces, and only while it breaks.
            assert len(gpu.parts) == len(settled.parts) + models.BREAK_DUST, (kind, seed, t)
            assert min(y for _, y in gpu.parts) > -0.1, (kind, seed, t)
            assert max(y for _, y in gpu.parts) < PROP_TOP[kind] + 0.05, (kind, seed, t)
            assert all(abs(x) < 1.0 and abs(z) < 1.0 for x, z in gpu.spots), (kind, seed, t)
            mid = _MatrixGpu()
            draw(rig.Rig(mid), seed, broken=True, t=t)
            flying.append(mid.matrices[: len(settled.matrices)])
        assert all(m != settled.matrices for m in flying)  # on the move until it settles


def test_every_chest_style_draws_opens_and_is_spelt_right_in_the_maps():
    import glob
    import os

    from ashen_vault import MAP_DIR

    shapes = set()
    for style in models.CHEST_SHELLS:
        shut, wide = _GlowGpu(), _GlowGpu()
        models.chest(rig.Rig(shut), False, style)
        models.chest(rig.Rig(wide), True, style)
        assert len(shut.parts) >= 4, style
        assert min(y for _, y in shut.parts + wide.parts) > -0.1, style
        assert shut.parts != wide.parts, style  # the lid swings open
        shapes.add(frozenset(shut.looks))
    assert len(shapes) == len(models.CHEST_SHELLS)
    used = set()
    for path in glob.glob(os.path.join(MAP_DIR, "*.map")):
        for e in MapLoader.load_file(path).entities:
            if e.kind in ("chest", "mimic"):
                used.add(e.props.get("model", "wood"))
    assert used <= set(models.CHEST_SHELLS), used - set(models.CHEST_SHELLS)
    assert {"worn", "banded", "coffer"} <= used  # the new styles stand in the maps


def test_vesperholms_dressing_draws_and_stands_still():
    from ashen_vault.render import mesh_builder, moon_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS, WALL_PROPS

    for name, fn in (
        ("moon_lamp", lambda r: moon_models.moon_lamp(r, 4)),
        ("veiled_statue", lambda r: moon_models.veiled_statue(r, 4)),
        ("silver_tree", lambda r: moon_models.silver_tree(r, 4)),
        ("moon_window", lambda r: moon_models.moon_window(r, 4)),
        ("moon_great_window", lambda r: moon_models.moon_great_window(r, 4)),
        ("moon_spire", lambda r: moon_models.moon_spire(r, 4, 16.0)),
        ("moon_roof", lambda r: moon_models.moon_roof(r, 6, 4, "x", 5.5, 3.0, 0.4, seed=3)),
        ("moon_portal", lambda r: moon_models.moon_portal(r, 4)),
    ):
        gpu = _GlowGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= 12, name
        assert min(y for _, y in gpu.parts) > -0.1, name
        assert name in STATIC_PROPS, name
    assert {"moon_lamp", "veiled_statue", "silver_tree"} <= set(BLOCKING_PROPS)
    gpu = _GlowGpu()
    moon_models.moon_great_window(rig.Rig(gpu), 4)
    assert max(y for _, y in gpu.parts) <= moon_models.GREAT_WINDOW_HIGH  # the maps hang it by this
    assert gpu.glows >= 30  # its stained panes, rose and boss all shine
    assert {"moon_window", "moon_great_window"} <= set(WALL_PROPS) and {
        "moon_spire",
        "moon_roof",
        "moon_portal",
    } <= set(LANDMARKS)
    assert not {"moon_roof", "moon_portal"} & set(BLOCKING_PROPS)  # the cathedral's doorway stays open
    assert {"moon_lamp", "moon_window", "moon_great_window"} <= set(mesh_builder.LIGHT_KINDS)  # they shine
    warm = [float(c) for c in mesh_builder.LIGHT_COLOR["moon_lamp"].split(",")]
    assert warm[0] > warm[1] > warm[2]  # the lamps burn orange under the cold moon


def test_the_gorge_and_the_great_walls_new_dressing_is_built_in_detail():
    """Vesperholm's gorge walls (houses hung over the drop, towers of three shapes, buttresses, oriels,
    the city beyond) and the Cinderhold's great wall (buttresses, slag runnels, gibbets, the smelting
    flues) are each built of many parts, lit where they should be, and drawn out to the fog."""
    from ashen_vault.render import bounds, fortress_props, moon_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS, WALL_PROPS

    built = {
        "moon_townhouse": lambda r: moon_models.moon_townhouse(r, 4, 3, 9.0, 8.0, 2),
        "gorge_buttress": lambda r: moon_models.gorge_buttress(r, 4, 9.0, 16.0),
        "moon_oriel": lambda r: moon_models.moon_oriel(r, 4),
        "distant_city": lambda r: moon_models.distant_city(r, 4),
        "wall_buttress": lambda r: fortress_props.wall_buttress(r, 4, 16.0, -8.0),
        "slag_runnel": lambda r: fortress_props.slag_runnel(r, 4, 16.0, -8.0),
        "gibbet_cages": lambda r: fortress_props.gibbet_cages(r, 4, 16.0),
        "chimney_cluster": lambda r: fortress_props.chimney_cluster(r, 0.3, 4),
        **{
            f"moon_tower {style}": lambda r, s=style: moon_models.moon_tower(r, 4, 20.0, s)
            for style in moon_models.TOWER_STYLES
        },
    }
    for name, fn in built.items():
        gpu = _GlowGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= 20, name
        kind = name.split()[0]
        if kind not in ("gorge_buttress", "gibbet_cages"):  # frost and iron: nothing in them burns
            assert gpu.glows, name  # a lit window, a burning slit, molten slag, the coals
        assert kind in LANDMARKS and kind not in BLOCKING_PROPS, kind
        assert (kind in STATIC_PROPS) == (kind != "chimney_cluster"), kind  # only the smoke moves
    looks = set()
    for style in moon_models.TOWER_STYLES:
        gpu = _GlowGpu()
        moon_models.moon_tower(rig.Rig(gpu), 4, 20.0, style)
        looks.add(frozenset(gpu.looks))
    assert len(looks) == len(moon_models.TOWER_STYLES)  # no two tower shapes alike
    assert "moon_oriel" in WALL_PROPS
    # A house's back keeps to its wall's tile; its front and undercroft hang out over the drop.
    (x0, y0, _), (x1, _, _) = bounds.measure(lambda r: moon_models.moon_townhouse(r, 4, 3, 9.0, 8.0, 2))
    assert x0 >= -1.05 and x1 > moon_models.FACE + 0.5 and y0 < 9.0 - 4
    # The far city stands wholly beyond the wall it is set on.
    (x0, _, _), _ = bounds.measure(lambda r: moon_models.distant_city(r, 4))
    assert x0 > moon_models.FACE
    # The great wall's dressing runs from its top down into the lava.
    for fn in (fortress_props.wall_buttress, fortress_props.slag_runnel):
        (_, y0, _), (_, y1, _) = bounds.measure(lambda r, f=fn: f(r, 4, 16.0, -8.0))
        assert y0 <= -7.5 and y1 >= 13


def test_vesperholms_grand_stair_is_its_own_moonstone_flight_with_lamps_down_it():
    """The stair from the overlook into the Gate Court is Vesperholm's own, not Harrowmere's: its
    treads climb from each tile's floor to the floor of the tile above as `grand_stair`'s do, never
    below a tile's floor; over its cheek walls stand railings, and the city's lamps on piers down it."""
    from ashen_vault.render import bounds, mesh_builder, moon_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS

    run, rise = 12, 0.5
    (x0, y0, z0), (x1, y1, z1) = bounds.measure(lambda r: moon_models.moon_stair(r, run, 3, rise, 5))
    assert y0 >= -(run - 1) * rise - 1e-6  # never below the foot tile's floor
    assert x0 == pytest.approx(-1, abs=0.1) and x1 == pytest.approx(run * 2 - 1, abs=0.1)
    assert z1 - z0 > 9 and y1 > rise + 3  # its cheeks either side, the lamps over the head of the flight
    gpu = _GlowGpu()
    moon_models.moon_stair(rig.Rig(gpu), run, 3, rise, 5)
    assert gpu.glows >= 2 * 2 * 3  # a pair of lamps at the head and two pairs down the flight, each lit
    assert "moon_stair" in STATIC_PROPS and "moon_stair" in LANDMARKS and "moon_stair" not in BLOCKING_PROPS
    assert "moon_stair" in mesh_builder.LIGHT_KINDS


def test_vesperholms_cathedral_has_a_great_gate_a_rose_and_a_grand_victorian_roof():
    """The cathedral's gate spans its three-tile doorway and towers over it, and its great rose glows
    high in the roof's gable. The cathedral's roof is grander than a house's: a flèche on its ridge and taller dormers."""
    from ashen_vault.render import bounds, moon_models

    (_, y0, z0), (_, y1, z1) = bounds.measure(lambda r: moon_models.moon_portal(r, 4, 14.0, 17.0))
    assert z1 - z0 > 3 * 2 + 2 and y1 > 14.0 + 3 and y0 > -0.1  # wider than its doorway, up into the gable
    gpu = _GlowGpu()
    moon_models.moon_rose(rig.Rig(gpu), 1, 2.6)
    assert len(gpu.parts) >= 60
    house = bounds.measure(lambda r: moon_models.moon_roof(r, 22, 18, "z", 14, 9, 0.5))
    grand = bounds.measure(lambda r: moon_models.moon_roof(r, 22, 18, "z", 14, 9, 0.5, grand=True))
    assert grand[1][1] > house[1][1] + 10  # the flèche stands far over the ridge
    assert moon_models._arch_top(0, 5, 3, 1.25) > moon_models._arch_top(2, 5, 3, 1.25) > 5
    assert moon_models._arch_top(3.5, 5, 3, 1.25) == 5


def test_harrowmeres_cathedral_front_a_great_door_a_grand_stair_and_a_runner_down_the_nave():
    """The cathedral's great door spans its three-tile doorway and holds the great rose in the gable
    over it; its stair's steps climb from each tile's floor to the floor of the tile above, never below
    a tile's floor, the balustrade and newels standing over the cheek walls; the runner lies flat."""
    from ashen_vault.render import bounds, mesh_builder, town_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, RAMPART_GATES, STATIC_PROPS

    (_, y0, z0), (_, y1, z1) = bounds.measure(lambda r: town_models.cathedral_portal(r, 4))
    assert z1 - z0 > 3 * 2 + 2 and y1 > 9 + 3 and y0 > -0.1  # wider than its doorway, up into the gable
    gpu = _GlowGpu()
    town_models.great_rose(rig.Rig(gpu), 1)
    assert len(gpu.parts) >= 60
    run, rise = 5, 0.4
    (x0, y0, z0), (x1, y1, z1) = bounds.measure(
        lambda r: town_models.grand_stair(r, run, 3, rise, cheeks=False)
    )
    assert y0 >= -(run - 1) * rise - 1e-6 and y1 == pytest.approx(rise, abs=0.01)  # up to the floor above
    assert x0 == pytest.approx(-1) and x1 == pytest.approx(run * 2 - 1, abs=0.05) and z1 - z0 < 6.2
    (_, _, gz0), (_, gy1, gz1) = bounds.measure(lambda r: town_models.grand_stair(r, run, 3, rise))
    assert gz1 - gz0 > 9 and gy1 > rise + 2  # the cheeks' balustrades either side, lanterns on the newels
    (_, _, sz0), (_, _, sz1) = bounds.measure(
        lambda r: town_models.grand_stair(r, 3, 2, offset=-1, cheeks=False)
    )
    assert (sz0 + sz1) / 2 == pytest.approx(-1, abs=0.01)  # set across two tiles
    (_, ry0, _), (rx1, ry1, _) = bounds.measure(lambda r: town_models.nave_runner(r, 3, head=False))
    assert ry0 >= 0 and ry1 < 0.05 and rx1 == pytest.approx(1)  # it runs on to the tile's edge
    for k in ("cathedral_portal", "grand_stair", "stair_flight", "nave_runner"):
        assert k in STATIC_PROPS and k not in BLOCKING_PROPS, k
    assert {"cathedral_portal", "grand_stair"} <= set(LANDMARKS) and "cathedral_portal" in RAMPART_GATES
    assert "grand_stair" in mesh_builder.LIGHT_KINDS  # its lanterns light the porch


def test_vesperholms_foes_moves_each_strike_their_own_pose_and_the_glaive_never_folds_back():
    import random

    from ashen_vault.ai.enemy import COMBO_GAP, Enemy
    from ashen_vault.ai.enemy_types import EnemyTypes
    from ashen_vault.render import moon_models

    type_ = EnemyTypes.get("moon_duchess")
    poses = {}
    for move in (None, *type_.moves, *type_.phase_moves, "kindle"):
        for state in ("chase", "windup", "attack", "recover"):
            for t in (0.0, 0.1, 0.3, COMBO_GAP * 1.2, COMBO_GAP * 2.5):
                e = Enemy(type_, 0, 0, rng=random.Random(0))
                e.state, e.state_t, e.attack_kind = state, t, move
                hit, _, blade, elbow, *_ = moon_models.duchess_arms(e, 1.3)
                assert _off_forearm(parts.aim_wrist(blade, hit + elbow)) <= 150, (move, state, t)
        e = Enemy(type_, 0, 0, rng=random.Random(0))
        e.state, e.state_t, e.attack_kind = "windup", 5.0, move
        poses[move] = tuple(round(v, 2) for v in moon_models.duchess_arms(e, 0.0))
    poses.pop(None)  # a plain chop winds up as the combo does
    assert len(set(poses.values())) == len(poses)  # every move strikes its own pose
    # A blinker fades into the moonlight as it winds up, and is whole again after.
    knight = Enemy(EnemyTypes.get("veiled_knight"), 0, 0, rng=random.Random(0))
    knight.state, knight.state_t, knight.attack_kind = "windup", 5.0, "blink"
    assert moon_models._fading(knight) == 1.0
    knight.state = "recover"
    assert moon_models._fading(knight) == 0.0


def test_vesperholms_lances_beams_and_mist_draw():
    from ashen_vault.render import moon_models

    gpu = _GlowGpu()
    r = rig.Rig(gpu)
    moon_models.frost_lance(r, (200, 220, 255), 0.5)
    lance = gpu.glows
    assert lance >= 8  # all of it shining
    for k in (0.1, 0.5, 0.9):
        moon_models.moonbeam(r, k, k, 1.0)
        moon_models.blink_mist(r, k, 1.2)
    before = len(gpu.parts)
    moon_models.moonbeam(r, 0.0, 0.0, 1.0)  # not yet called down: nothing
    assert len(gpu.parts) == before > 80


def test_the_reverse_cut_mirrors_the_slash_and_smears_the_other_way():
    from ashen_vault.player import weapons
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.player import Player
    from ashen_vault.render import models

    for a in weapons.HEAVY_OVERRIDES.values():
        assert a.motion in models.MOTIONS, a.motion
    wind, strike, follow = models.MOTIONS["slash_left"]
    s_wind, _s_strike, s_follow = models.MOTIONS["slash"]
    # The slash winds up on the right and finishes low on the left; the reverse cut the other way round.
    assert s_wind[2] > 0 > s_follow[2]
    assert wind[2] < 0 < follow[2] and wind[1] > 0 > follow[1]
    assert wind[4] < strike[4] < follow[4], "the blade swings across to the right"
    rest = (0.9, -0.33, 0.27, 0.25, 0.7, -0.55)

    def tip(motion, phase):
        pose = tuple(b + d for b, d in zip(rest, models._motion(motion, phase, 0.45), strict=True))
        return models._weapon_point(pose, 1, 1.6)

    # Through the blow, the blade's tip travels right (+z) in the reverse cut and left in the slash.
    assert tip("slash_left", 0.45)[2] > tip("slash_left", 0.36)[2]
    assert tip("slash", 0.45)[2] < tip("slash", 0.36)[2]
    # The long katanas' heavy leaves its smear of ghost blades, and an art's smear burns in its light.
    for id_ in ("moonless_tachi", "nodachi"):
        p = Player(inventory=Inventory(right=id_))
        p.stats.level = 99
        a = p.start_swing(kind=weapons.HEAVY, secrets=False)
        assert a.motion == "slash_left"
        p.swing_t = p.swing_hit_at
        gpu = _RecordingGpu()
        models.weapon_view(rig.Rig(gpu), p, 0.0)
        assert sum(1 for kind, _ in gpu.parts if kind == "blade") >= models.TRAIL_GHOSTS, id_


def test_the_pale_crescent_draws_as_a_broad_glowing_arc_that_fades():
    from ashen_vault.render import moon_models

    def drawn(life):
        gpu = _GlowGpu()
        moon_models.crescent_wave(rig.Rig(gpu), (190, 215, 255), 2.4, life, 0.3)
        return gpu

    full = drawn(0.9)
    assert full.glows == len(full.parts) >= 2 * moon_models.CRESCENT_SEGMENTS
    gpu = _PlacingGpu()
    moon_models.crescent_wave(rig.Rig(gpu), (190, 215, 255), 2.4, 0.9, 0.3)
    zs = [z for _, _, z in gpu.at]
    assert max(zs) - min(zs) > 1.8, "as broad as the wave it shows"
    assert all(x <= 0.05 for x, _, _ in gpu.at), "bowed forward: its apex leads"


def test_the_katana_cut_sweeps_the_whole_view_and_its_thrust_keeps_the_arm_bent():
    from ashen_vault.player import weapons
    from ashen_vault.player.inventory import Inventory
    from ashen_vault.player.items import Items
    from ashen_vault.player.player import Player
    from ashen_vault.render import models

    assert weapons.moveset(Items.get("katana"))[weapons.LIGHT].motion == "katana_cut"
    assert weapons.moveset(Items.get("rusted_sword"))[weapons.LIGHT].motion == "slash"
    rest = (0.9, -0.19, 0.28, 0.25, 0.7, -0.55)

    def tip_on_screen(motion, key):
        pose = tuple(b + d for b, d in zip(rest, models.MOTIONS[motion][key], strict=True))
        x, y, z = models._weapon_point(pose, 1, 1.7)
        return z / x, y / x

    # Wound up with the tip still in view (the slash lifts it out of the top), then carried through
    # on one long diagonal from the upper right to the lower left.
    wind, follow = tip_on_screen("katana_cut", 0), tip_on_screen("katana_cut", 2)
    assert wind[1] < 0.6 < tip_on_screen("slash", 0)[1]
    assert wind[0] > 0.3 and wind[1] > 0.3 and follow[0] < -0.6 and follow[1] < -0.3
    assert math.dist(wind, follow) > 1.5
    # It winds up sooner than other swings, so more of the swing is the cut itself.
    assert models.CUT_WIND_AT["katana_cut"] < models.WIND_AT
    # The lunge carries the point in: the arm drives on only a short way.
    assert all(key[0] <= 0.25 for key in models.MOTIONS["thrust"])
    # The cut leaves a crescent of many ghosts, more than other blades' smear.
    p = Player(inventory=Inventory(right="katana"))
    p.start_swing()
    p.swing_t = p.swing_hit_at
    gpu = _RecordingGpu()
    models.weapon_view(rig.Rig(gpu), p, 0.0)
    assert sum(1 for kind, _ in gpu.parts if kind == "blade") >= models.TRAIL_STYLE["katana"][1]


def test_the_terracotta_tiles_and_the_stone_and_timber_wall_are_generated():
    tex = _all_textures()
    for name in ("clay_tile", "stone_timber"):
        assert name in tex and len(tex[name]) == 64 * 64 * 4, name
    clay = tex["clay_tile"]
    reds = [clay[i] - clay[i + 2] for i in range(0, len(clay), 4)]
    assert sum(reds) / len(reds) > 50  # warm fired clay, not slate
    wall = tex["stone_timber"]

    def mean(rows):
        px = [sum(wall[(y * 64 + x) * 4 : (y * 64 + x) * 4 + 3]) for y in rows for x in range(64)]
        return sum(px) / len(px)

    # The foot (the last rows, as on a map's wall) is Harrowmere's sooty grey ashlar, darker than the
    # plastered storey above it, and grey rather than the tan of the plain `ashlar`.
    assert mean(range(40, 64)) < mean(range(0, 32))
    foot = [wall[(y * 64 + x) * 4 : (y * 64 + x) * 4 + 3] for y in range(40, 64) for x in range(64)]
    assert sum(p[0] - p[2] for p in foot) / len(foot) < 12
    assert mean(range(28, 32)) < 200  # the sill beam between the two


def test_a_hipped_roof_slopes_on_every_side_over_the_same_eaves_as_a_gabled_one():
    from ashen_vault.render import bounds, town_models

    class Tex(_RecordingGpu):
        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            self.texes = [*getattr(self, "texes", []), (kind, tex)]

    gable = bounds.measure(lambda r: town_models.roof(r, 4, 3, "x", 5.6, 3.0, "clay_tile", eave=0.4))
    hip = bounds.measure(lambda r: town_models.roof(r, 4, 3, "x", 5.6, 3.0, "clay_tile", eave=0.4, hip=True))
    for a, b in zip(gable[0] + gable[1], hip[0] + hip[1], strict=True):
        assert a == pytest.approx(b, abs=0.15)  # the same eaves, the same ridge height
    gpu = Tex()
    town_models.roof(rig.Rig(gpu), 4, 3, "x", 5.6, 3.0, "clay_tile", wall_tex="timber", eave=0.4, hip=True)
    kinds = [k for k, _ in gpu.texes]
    assert kinds.count("pyramid") == 2  # a hip at each end
    assert ("wedge", "timber") not in gpu.texes  # no gable ends to fill
    assert {t for k, t in gpu.texes if k in ("wedge", "pyramid")} == {"clay_tile"}
    # The ridge is shorter than the building by its width, and gone on a square one.
    assert town_models.hip_ridge(6.8, 8.8) == pytest.approx(2.0)
    assert town_models.hip_ridge(6.8, 6.8) == 0.0
    square = Tex()
    town_models.roof(rig.Rig(square), 3, 3, hip=True)
    assert [k for k, _ in square.texes].count("wedge") == 0
    # Gabled, an existing roof draws just as it did: its gable ends in the wall's texture.
    old = Tex()
    town_models.roof(rig.Rig(old), 4, 3, tex="slate", wall_tex="ashlar")
    assert ("wedge", "ashlar") in old.texes and "pyramid" not in [k for k, _ in old.texes]


def test_the_new_town_dressing_is_built_in_detail_and_set_where_it_belongs():
    """Jetties, dormers, pentices, outside stairs and street arches are full models, all baked; the hung
    ones take their wall's facing; the arch leaves its street clear and its piers on the tiles either
    side; turrets and balconies can wear the terracotta too."""
    from ashen_vault.render import bounds, town_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS, TOWN_PROPS, WALL_PROPS

    models_ = {
        "jetty": (lambda r: town_models.jetty(r, 3, 3), 60),
        "dormer": (lambda r: town_models.dormer(r, 1), 25),
        "pentice": (lambda r: town_models.pentice(r, 0, 1), 25),
        "outside_stair": (lambda r: town_models.outside_stair(r, 2, 2, 3.0), 40),
        "street_arch": (lambda r: town_models.street_arch(r, 1), 60),
        "street_arch gable": (lambda r: town_models.street_arch(r, 2, 3, "gable"), 50),
    }
    for name, (fn, least) in models_.items():
        gpu = _RecordingGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= least, (name, len(gpu.parts))
        kind = name.split()[0]
        assert kind in STATIC_PROPS and kind in TOWN_PROPS and kind not in BLOCKING_PROPS, kind
    assert {"jetty", "pentice", "outside_stair"} <= set(WALL_PROPS)
    assert {"jetty", "dormer", "street_arch"} <= set(LANDMARKS)
    # A jetty spans its tiles along the wall, overhanging it; a stair climbs `rise` along it, or back.
    (x0, _, z0), (x1, _, z1) = bounds.measure(lambda r: town_models.jetty(r, 0, 3))
    assert z1 - z0 == pytest.approx(6.0, abs=0.3) and x0 >= -1.1 and x1 < 0  # 0.6 m proud of the wall
    (_, sy0, sz0), (_, sy1, sz1) = bounds.measure(lambda r: town_models.outside_stair(r, 0, 2, 3.0))
    assert sy0 >= -0.01 and sy1 > 3.0 + 2.0 and sz0 >= -1.05 and sz1 <= 3.05
    (_, _, fz0), (_, _, fz1) = bounds.measure(lambda r: town_models.outside_stair(r, 0, 2, 3.0, flip=True))
    assert fz0 == pytest.approx(-sz1, abs=0.01) and fz1 == pytest.approx(-sz0, abs=0.01)
    # The street arch: piers centred on the tiles flanking a 3-tile street, the street itself clear
    # up past head height, about 5 m tall at its crown and parapet.
    (_, ay0, az0), (_, ay1, az1) = bounds.measure(lambda r: town_models.street_arch(r, 0))
    assert az1 == pytest.approx(-az0, abs=0.01) and 4.5 < az1 <= 5.0
    assert 5.0 < ay1 < 6.6 and ay0 >= -0.01

    class Clear(_RecordingGpu):
        """Notes every part that comes down into the street's walkway below 2.4 m."""

        def __init__(self):
            super().__init__()
            self.low = []

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            super().draw_part(kind, m, rgb, tex, glow)
            for cx in (-0.5, 0.5):
                for cy in (-0.5, 0.5):
                    for cz in (-0.5, 0.5):
                        y = m[4] * cx + m[5] * cy + m[6] * cz + m[7]
                        z = m[8] * cx + m[9] * cy + m[10] * cz + m[11]
                        if abs(z) < 3.0 and y < 2.4:
                            self.low.append((kind, y, z))

    clear = Clear()
    town_models.street_arch(rig.Rig(clear), 0)
    assert clear.low == []
    # Turrets and balconies wear the town's oxblood tile unless told otherwise.
    for fn in (town_models.roof_turret, town_models.balcony):
        for roof_tex in ("clay_tile", "slate"):
            gpu = _GlowGpu()
            if roof_tex == "clay_tile":
                fn(rig.Rig(gpu), 1)
            else:
                fn(rig.Rig(gpu), 1, roof_tex=roof_tex)
            assert roof_tex in {tex for *_, tex in gpu.looks}, (fn.__name__, roof_tex)


def test_the_gaol_grate_blocks_its_tile_like_the_well_and_entity_flags_read_bare_or_valued():
    from ashen_vault.world import world as world_mod

    assert {"well", "gaol_grate"} <= set(world_mod.BLOCKING_EXITS)
    assert world_mod.flag({"hip": None}, "hip") and world_mod.flag({"hip": "true"}, "hip")
    assert not world_mod.flag({"hip": "false"}, "hip") and not world_mod.flag({}, "hip")


def test_the_fen_lurk_holds_its_spear_in_both_fists():
    """Through a lope, a windup and a thrust both its fists close on the haft (they lie on its line),
    the right behind the left, and the haft stays level whatever the hunch of its back."""
    from ashen_vault.render import fen_models

    for draw, lean in ((0.0, -0.55), (-0.35, -0.85), (0.32, -0.3)):
        (ox, oy), angle, hands = fen_models._spear_grip(draw, lean)
        assert abs(angle + lean) < 0.1, "level in the world"
        c, s = math.cos(angle), math.sin(angle)
        for hx, hy in hands.values():
            assert abs(-(hx - ox) * s + (hy - oy) * c) < 1e-9, "on the haft"
        along = {side: (hx - ox) * c + (hy - oy) * s for side, (hx, hy) in hands.items()}
        assert along[1] < 0 < along[-1], "the right fist behind, the left before"
        assert abs(ox - (0.22 + draw)) < 1e-9, "the fists go with the spear"


def test_the_great_fen_gate_is_built_in_detail_and_its_portcullis_winds_clear():
    from ashen_vault.render import fen_models

    gate = _RecordingGpu()
    fen_models.fen_great_gate(rig.Rig(gate), 3, 0.3)
    assert len(gate.parts) >= 100
    fires = _ExtentGpu()
    fen_models.fen_great_gate(rig.Rig(fires), 3, 0.3)
    assert fires.glows > 0, "its cressets and slits burn"
    shut, raised = _ExtentGpu(), _ExtentGpu()
    fen_models.great_portcullis(rig.Rig(shut), 0.0, 0, 3)
    fen_models.great_portcullis(rig.Rig(raised), 1.0, 0, 3)
    assert shut.bottom < 0.0 and raised.bottom > 4.5, "it winds up clear of the passage"


def test_the_wall_over_a_boss_door_rises_to_its_tiles_ceiling():
    """No slot of open dark runs up from a boss door's lintel: masonry fills it to the tile's ceiling."""
    from ashen_vault.render import models

    for frame, reaches in ((models.BOSS_DOOR_TOP, False), (4.0, False), (6.0, True)):
        gpu = _RecordingGpu()
        models.boss_door_infill(rig.Rig(gpu), "x", "herran_dead", frame)
        tops = [y for _, y in gpu.parts]
        assert bool(tops) == (frame > models.BOSS_DOOR_TOP)
        assert (bool(tops) and max(tops) > models.BOSS_DOOR_CLEAR) == reaches


def test_harrowmeres_ruin_lies_low_in_its_tile_and_its_broken_windows_are_dark():
    """The debris of the town's ruin is built in detail in every style, baked, blocks nothing and lies
    low inside its own tile; a boarded-up window shows no light, where a whole one glows."""
    from ashen_vault.render import bounds, town_models
    from ashen_vault.world.world import BLOCKING_PROPS, STATIC_PROPS

    assert "town_debris" in STATIC_PROPS and "town_debris" not in BLOCKING_PROPS
    for style in town_models.DEBRIS_STYLES:
        for seed in (0, 5, 17):
            gpu = _GlowGpu()
            town_models.town_debris(rig.Rig(gpu), seed, style)
            assert len(gpu.parts) >= 8 and gpu.glows == 0, (style, seed)
            (x0, y0, z0), (x1, y1, z1) = bounds.measure(
                lambda r, seed=seed, style=style: town_models.town_debris(r, seed, style)
            )
            assert y1 < 0.6 and y0 > -0.1, (style, seed)
            assert max(-x0, x1, -z0, z1) < 1.0, (style, seed)
    whole, boarded = _GlowGpu(), _GlowGpu()
    town_models.shutters(rig.Rig(whole), 3)
    town_models.shutters(rig.Rig(boarded), 3, broken=True)
    assert whole.glows > 0 and boarded.glows == 0
    assert any(tex == "wood_plank" and kind == "cube" for kind, _, tex in boarded.looks)


def test_harrowmeres_darker_corners_burn_and_stand_where_they_belong():
    """The founder's altar, the gaol yard's ground torches and the burning tree burn and flicker, drawn
    each frame and casting light; the whipping post is baked; all four fill their tiles. The altar
    and the torches keep inside their tile, and the town has no balcony left."""
    from ashen_vault.render import bounds, mesh_builder, town_models
    from ashen_vault.world.world import BLOCKING_PROPS, FACING_PROPS, LANDMARKS, STATIC_PROPS

    burning = {
        "founder_altar": (lambda r, t: town_models.founder_altar(r, t, 4), 60),
        "ground_torch": (lambda r, t: town_models.ground_torch(r, t, 4), 20),
        "burning_tree": (lambda r, t: town_models.burning_tree(r, t, 4), 80),
    }
    for kind, (fn, least) in burning.items():
        a, b = _GlowGpu(), _GlowGpu()
        fn(rig.Rig(a), 0.0)
        fn(rig.Rig(b), 0.7)
        assert len(a.parts) >= least and a.glows > 0, kind
        assert a.parts != b.parts, kind  # its flames move
        assert kind not in STATIC_PROPS and kind in mesh_builder.LIGHT_KINDS, kind
    for kind in ("founder_altar", "ground_torch"):
        (x0, y0, z0), (x1, _, z1) = bounds.measure(lambda r, k=kind: burning[k][0](r, 0.3))
        assert max(-x0, x1, -z0, z1) < 1.0 and y0 > -0.05, kind
    gpu = _GlowGpu()
    town_models.chain_post(rig.Rig(gpu), 4)
    assert len(gpu.parts) >= 30 and gpu.glows == 0
    assert "chain_post" in STATIC_PROPS
    assert {"founder_altar", "ground_torch", "chain_post", "burning_tree"} <= set(BLOCKING_PROPS)
    assert "founder_altar" in FACING_PROPS and "burning_tree" in LANDMARKS
    kinds = [e.kind for e in MapLoader.load_file(map_path("harrowmere")).entities]
    assert "balcony" not in kinds
    assert kinds.count("ground_torch") == 4 and kinds.count("burning_tree") == 1
    assert {"founder_altar", "chain_post"} <= set(kinds)


def test_harrowmeres_founder_stands_in_his_chapel_against_the_wall_he_raised():
    """The founder's statue and its altar stand under the roof of a little chapel built against the
    town's west wall beside the watch office, the statue's back to the wall and its face to the chapel's
    door down a clear aisle, with Old Berthe at prayer under the same roof."""
    m = MapLoader.load_file(map_path("harrowmere"))
    specs = {e.kind: e for e in m.entities}
    statue, altar = specs["town_statue"], specs["founder_altar"]
    (garrick,) = [e for e in m.entities if e.kind == "npc" and e.props.get("id") == "garrick"]
    (berthe,) = [e for e in m.entities if e.kind == "npc" and e.props.get("id") == "berthe"]
    assert statue.tx == 1 and m[0, statue.tz].solid  # its back to the town wall
    assert (altar.tx, altar.tz) == (statue.tx + 1, statue.tz)  # the altar before it
    assert abs(statue.tz - garrick.tz) <= 8  # beside the watch office
    for s in (statue, altar, berthe):
        assert m[s.tx, s.tz].ceil is not None and m[s.tx, s.tz].ceil >= 4.4, s.kind  # roofed, and high
    (door,) = [e for e in m.entities if e.kind == "door_arch" and e.tz == statue.tz and e.tx < 10]
    assert all(m[x, statue.tz].walkable for x in range(altar.tx + 1, door.tx + 2))  # the aisle to it
    roofs = [e for e in m.entities if e.kind == "roof" and (e.tx, e.tz) == (statue.tx, statue.tz - 2)]
    assert roofs and all(
        r.tx <= s.tx < r.tx + int(r.props["span"].split(",")[0])
        and r.tz <= s.tz < r.tz + int(r.props["span"].split(",")[1])
        for r in roofs
        for s in (statue, altar, berthe)
    )


def test_the_founders_chapel_is_small_with_a_bell_tower_over_its_door_and_lancets_down_its_sides():
    """The chapel is five tiles deep and three across inside, a clear aisle down its middle from the
    door to the altar and the statue, so you can walk up to the altar; Berthe prays in a pew to one
    side of the aisle facing it, an empty pew across from hers, and the south-west sewer grate stands in
    the open street clear of it; its bell tower stands over the door, rising out of the roof's front
    well over its ridge, its face flush with the facade so it stands no further out into the street;
    and tall stained-glass lancets pierce both side walls facing each other, glowing within and set in
    stone without."""
    from ashen_vault.render import bounds, town_models
    from ashen_vault.world.world import BLOCKING_PROPS

    m = MapLoader.load_file(map_path("harrowmere"))
    statue = next(e for e in m.entities if e.kind == "town_statue")
    (roof,) = [e for e in m.entities if e.kind == "roof" and (e.tx, e.tz) == (statue.tx, statue.tz - 2)]
    w, d = (int(v) for v in roof.props["span"].split(","))
    assert (w, d) == (5, 5)
    (door,) = [e for e in m.entities if e.kind == "door_arch" and e.tz == statue.tz and e.tx < 10]
    assert door.tx == roof.tx + w - 1  # in the front wall
    aisle = {(x, statue.tz) for x in range(statue.tx + 2, door.tx + 1)}
    assert all(m[x, z].walkable for x, z in aisle)
    in_the_way = [
        e for e in m.entities if (e.tx, e.tz) in aisle and (e.kind in BLOCKING_PROPS or e.kind == "npc")
    ]
    assert not in_the_way  # nothing between the door and the altar's step
    pews = [e for e in m.entities if e.kind == "pew" and e.tx < 10]
    (berthe,) = [e for e in m.entities if e.kind == "npc" and e.props.get("id") == "berthe"]
    assert "pew" in berthe.props and berthe.props["yaw"] == "180"  # facing the altar
    assert len(pews) == 1 and pews[0].props["yaw"] == "180"  # the empty one, facing it too
    (pew,) = pews
    assert pew.tx == berthe.tx and {pew.tz, berthe.tz} == {statue.tz - 1, statue.tz + 1}  # either side
    for x in range(roof.tx, door.tx + 1):
        assert m[x, roof.tz].solid and m[x, roof.tz + d - 1].solid  # the side walls
        assert all(m[x, statue.tz + dz].walkable for dz in (-1, 0, 1)) or x == door.tx  # the nave
    (grate,) = [e for e in m.entities if e.kind == "exit" and e.props.get("model") == "sewer_grate" and e.tx < 10
                and e.tz > 30]  # fmt: skip
    assert grate.tz > roof.tz + d - 1  # south of the chapel
    assert all(
        m[grate.tx + dx, grate.tz + dz].walkable for dx in (-1, 0, 1) for dz in (-1, 0)
    )  # in the street
    (tower,) = [e for e in m.entities if e.kind == "chapel_tower"]
    dx, dz = (float(v) for v in tower.props["shift"].split(","))
    assert m[tower.tx, tower.tz].solid and (tower.tx + dx / 2, tower.tz + dz / 2) == (door.tx, door.tz)
    (_lo_x, _lo_y, _lo_z), (_hi_x, hi_y, _hi_z) = bounds.measure(town_models.chapel_tower)
    gpu = _RecordingGpu()
    gpu.draw_part = lambda kind, matrix, rgb, tex="white", glow=False: gpu.parts.append(
        (matrix[3], matrix[7])
    )
    town_models.chapel_tower(rig.Rig(gpu))
    low = [x for x, y in gpu.parts if y < town_models.CHAPEL_DOOR_CLEAR]  # at the street, by the door
    assert low and max(low) < 1.1  # no further out than the facade's doorstep
    assert hi_y > float(roof.props["top"]) + float(roof.props["pitch"]) + 6
    inside = [e for e in m.entities if e.kind == "window" and e.tx < 10 and abs(e.tz - statue.tz) == 1]
    outside = {(e.tx, e.tz) for e in m.entities if e.kind == "stained_window" and e.tx < 10}
    for wall, step in ((roof.tz, 1), (roof.tz + d - 1, -1)):  # the north wall, then the south
        lancets = sorted(e.tx for e in inside if e.tz == wall + step)
        assert lancets and all(berthe.tx < x < door.tx for x in lancets)  # behind the pews
        assert sorted(x for x, z in outside if z == wall - step) == lancets  # the same glass without
        assert all(m[x, wall].solid for x in lancets)


def test_harrowmeres_and_the_fens_new_dressing_is_built_in_detail():
    """Harrowmere's harbour light, windmill, chimney stacks, stalls, washing, nets and wrecks, and the
    fen's runoff sluices, marsh-lights, fallen watchtower and palisade are each built of many parts,
    lit where they burn or foul the mire, and listed where they belong (baked if they never move,
    drawn to the fog if they make a skyline, solid if they fill their tile)."""
    from ashen_vault.render import bounds, fen_models, town_models
    from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS

    built = {
        "lighthouse": (lambda r: town_models.lighthouse(r, 4), True),
        "windmill": (lambda r: town_models.windmill(r, 0.3, 4), False),
        "house_chimney": (lambda r: town_models.house_chimney(r, 0.3, 4), False),
        "market_stall": (lambda r: town_models.market_stall(r, 4), False),
        "washing_line": (lambda r: town_models.washing_line(r, 4), False),
        "net_rack": (lambda r: town_models.net_rack(r, 4), False),
        "wreck": (lambda r: town_models.wreck(r, 4), False),
        "runoff_sluice": (lambda r: fen_models.runoff_sluice(r, 0.3, 4), True),
        "marsh_lights": (lambda r: fen_models.marsh_lights(r, 0.3, 4), True),
        "fallen_watchtower": (lambda r: fen_models.fallen_watchtower(r, 4), False),
        "rotten_palisade": (lambda r: fen_models.rotten_palisade(r, 4), False),
    }
    for kind, (fn, lit) in built.items():
        gpu = _GlowGpu()
        fn(rig.Rig(gpu))
        assert len(gpu.parts) >= (6 if kind == "marsh_lights" else 15), kind
        assert bool(gpu.glows) == lit, kind
    moving = {"windmill", "house_chimney", "runoff_sluice", "marsh_lights"}
    for kind in built:
        assert (kind in STATIC_PROPS) == (kind not in moving), kind
    assert {"lighthouse", "windmill", "house_chimney", "wreck", "runoff_sluice"} <= set(LANDMARKS)
    assert {"lighthouse", "windmill", "market_stall", "net_rack", "wreck"} <= set(BLOCKING_PROPS)
    assert "washing_line" not in BLOCKING_PROPS and "marsh_lights" not in BLOCKING_PROPS
    for s in (2, 5, 11):  # stalls sell fish, fruit or bread
        gpu = _GlowGpu()
        town_models.market_stall(rig.Rig(gpu), s)
    # The washing hangs over your head; the sluice pours from its mouth right down into the mire.
    (_, y0, _), _ = bounds.measure(lambda r: town_models.washing_line(r, 4))
    assert y0 > 2.4
    (_, y0, _), (_, y1, _) = bounds.measure(lambda r: fen_models.runoff_sluice(r, 0.3, 4, 9.0, -0.3))
    assert y0 <= -0.2 and y1 >= 3.0


def test_the_hamlets_watchtower_stands_tall_on_its_prop_then_falls_flat_across_the_lagoon():
    """Standing, the watchtower's five tiles rise ten metres over its foot, leaning out a little; fallen,
    each lies flat as a deck along +X, tile by tile from its foot, the lookout at the tip. Its prop leans
    up toward it and, knocked away, lies on the bank."""
    from ashen_vault.render import bounds, fen_models

    n = 5
    (_, _, _), (_, top, _) = bounds.measure(lambda r: fen_models.watchtower_bridge(r, 0.0, n - 1, n))
    assert top > 2 * n - 1.5
    (_, _, _), (x1, _, _) = bounds.measure(lambda r: fen_models.watchtower_bridge(r, 0.0, n - 1, n))
    foot = -1.0 - 2.0 * (n - 1)  # each tile draws from its own centre; the foot is on the first's -X edge
    assert x1 > foot + 1.0, "it leans out toward the lagoon"
    for i in range(n):
        (x0, y0, _), (x1, y1, _) = bounds.measure(lambda r, i=i: fen_models.watchtower_bridge(r, 1.0, i, n))
        assert y1 < 1.3 and y0 > -1.5, i
        assert x0 >= -1.7 and x1 <= 1.8, i  # its own tile (the roof's hood hangs a little past the tip)
    gpu = _GlowGpu()
    fen_models.watchtower_bridge(rig.Rig(gpu), 0.5, 0, n)
    assert len(gpu.parts) >= 15
    (_, _, _), (_, up, _) = bounds.measure(lambda r: fen_models.tower_prop(r, 0.0))
    (_, _, _), (_, down, _) = bounds.measure(lambda r: fen_models.tower_prop(r, 1.0))
    assert up > 1.8 and down < 0.8


def test_harrowmere_is_built_of_one_sooty_stone():
    """The town's wall, its houses, the cathedral, the terrace it stands on and the stair's cheek walls
    are all one stone, and the models carved of it (towers, portal, fountain, benches) draw it too, in
    the bright copy tinted dark, so they match the walls."""
    from ashen_vault.render import town_models

    m = MapLoader.load_file(map_path("harrowmere"))
    # The cliffs, the hedges and the bell's low plinth, and out on the Green Trail the dead orchard's
    # wall of field stone and the trappers' log hut: none of them built by the town.
    natural = ("cliff_rock", "vine_wall", "flagstone", "rough_stone", "log_wall")
    walls = {t.wall_tex for _, _, t in m.each_tile() if t.solid and t.wall_tex not in natural}
    assert walls == {"soot_ashlar", "stone_timber"}, walls
    tex = _all_textures()
    for name in ("soot_ashlar", "soot_ashlar_tint"):
        px = tex[name]
        grey = [px[i] - px[i + 2] for i in range(0, len(px), 4)]
        assert abs(sum(grey) / len(grey)) < 12, name  # grey, not the plain ashlar's tan
    dark = sum(tex["soot_ashlar"][i] for i in range(0, 64 * 64 * 4, 4)) / (64 * 64)
    assert dark < 90
    for draw in (
        lambda r: town_models.fountain(r, 0.3, 2),
        lambda r: town_models.bench(r, 1),
        lambda r: town_models.wall_tower(r, 3),
        lambda r: town_models.cathedral_portal(r, 1),
    ):
        gpu = _GlowGpu()
        draw(rig.Rig(gpu))
        texes = {t for _, _, t in gpu.looks}
        assert town_models.STONE_TEX in texes and not texes & {"ashlar", "rough_stone"}, texes


def test_harrowmeres_market_has_rotted_and_its_banners_are_torn_or_gone():
    """Nothing bright is left on the market's stalls; the realm's banners on their poles hang whole,
    torn or are gone but for a scrap, and a wall banner can be torn."""
    from ashen_vault.render import town_models

    for seed in range(6):
        gpu = _GlowGpu()
        town_models.market_stall(rig.Rig(gpu), seed)
        assert max(max(rgb) for _, rgb, _ in gpu.looks) < 130, seed

    def cloth(style):
        gpu = _GlowGpu()
        town_models.banner_pole(rig.Rig(gpu), 0.0, 4, style)
        return gpu

    whole, torn, bare = cloth("whole"), cloth("torn"), cloth("bare")
    assert len(bare.parts) < len(torn.parts) and len(bare.parts) < len(whole.parts)
    assert whole.looks != torn.looks
    assert len(bare.parts) <= 8  # pole, foot, finial, crossbar and the scrap
    plain, ragged = _GlowGpu(), _GlowGpu()
    models.banner(rig.Rig(plain), 0.0, 3)
    models.banner(rig.Rig(ragged), 0.0, 3, torn=True)
    assert plain.looks != ragged.looks
    m = MapLoader.load_file(map_path("harrowmere"))
    styles = {e.props.get("style") for e in m.entities if e.kind == "banner_pole"}
    assert {"whole", "torn", "bare"} <= styles


class _TintGpu:
    """Records each part's tint, texture and how high and low it reaches."""

    def __init__(self):
        self.parts = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        ys = [
            m[4] * cx + m[5] * cy + m[6] * cz + m[7]
            for cx in (-0.5, 0.5)
            for cy in (-0.5, 0.5)
            for cz in (-0.5, 0.5)
        ]
        self.parts.append((tuple(rgb), tex, min(ys), max(ys)))


def test_the_prisons_cell_door_stands_in_plain_wall_up_to_the_ceiling_with_black_hinges():
    """The cell door's jambs, lintel, plinths, sill and the masonry over it are the walls round it: the
    walls' own brick in the walls' own tint, no darker bands, up to the ceiling. Its hinges and pintles
    are the leaf's black strap iron: nothing on it is rust-red."""
    gpu = _TintGpu()
    models.door(rig.Rig(gpu), 0.0, "x", style="cell", frame=4.4, wall_tex="black_brick")
    masonry = [p for p in gpu.parts if p[1] == "black_brick"]
    assert len(masonry) >= 5  # two jambs, a lintel, the masonry over it and the sill at the least
    assert all(rgb == models.WHITE for rgb, *_ in masonry), "in the walls' own tint"
    assert max(hi for *_, hi in masonry) == pytest.approx(4.4)  # up to the ceiling
    assert not [p for p in gpu.parts if p[1] == "stone_brick"], "no brick of its own"
    assert not [p for p in gpu.parts if p[0] == (92, 58, 40)], "no rust-red hinges or pintles"
    for keep in ("iron_plate",):  # its kick plate, hatch and box lock stay
        assert [p for p in gpu.parts if p[1] == keep]


def test_the_prisons_cell_door_is_its_own_plain_strap_iron_leaf_swinging_on_its_hinges():
    """The Abandoned Prison's barred door (`door model=cell`) is a cell door of its own, not the
    cemetery's grille: a leaf of flat strap iron with no spikes or scrollwork, under a lintel a gaoler
    stoops at, swinging back on its hinges against the wall without rising; the grille is the
    cemetery's and the Hollow's alone. It is drawn every frame, so it stays lean."""
    from ashen_vault.render import bounds

    def box(open_t, swing=-1):
        return bounds.measure(lambda r: models.door(r, open_t, "x", style="cell", frame=3.2, swing=swing))

    (lo, hi), (open_lo, open_hi) = box(0.0), box(1.0)
    assert abs(lo[0]) < 0.4 and hi[0] < 0.4  # shut, all of it lies in the frame's depth
    assert open_hi[1] == pytest.approx(hi[1])  # nothing rises
    assert open_lo[0] < -1.2 and open_hi[0] < 0.4  # swung back to -X, against the passage's wall
    (other_lo, other_hi) = box(1.0, swing=1)
    assert other_hi[0] > 1.2 and other_lo[0] > -0.4  # or the other way: away from whoever opened it
    (leaf_lo, leaf_hi) = bounds.measure(lambda r: models._cell_leaf(r, 1.34, 2.22, True))
    assert leaf_lo[1] >= 0 and leaf_hi[1] <= models.CELL_TOP  # under the lintel
    gpu = _RecordingGpu()
    models.door(rig.Rig(gpu), 0.0, "x", style="cell", frame=3.2)
    assert len(gpu.parts) <= 90
    assert not [k for k, *_ in gpu.parts if k == "cone"]  # no spikes
    models_by_map = {
        name: {e.props.get("model") for e in MapLoader.load_file(map_path(name)).entities if e.kind == "door"}
        for name in ("abandoned_prison", "ashen_cemetery", "verdant_hollow")
    }
    assert "cell" in models_by_map["abandoned_prison"] and "grille" not in models_by_map["abandoned_prison"]
    assert all("cell" not in v for k, v in models_by_map.items() if k != "abandoned_prison")


def test_the_cemeterys_grille_door_swings_on_its_hinges_away_from_its_bar():
    """The cemetery's wrought-iron door (`door model=grille`) never rises out of its frame as a plain
    door does: opening, its drop-bar swings up and then its leaf swings away from the bar's side, back
    against the passage's wall. It is drawn every frame, so it stays lean."""
    from ashen_vault.render import bounds, cemetery_models

    def box(open_t, bar):
        return bounds.measure(
            lambda r: models.door(r, open_t, "x", style="grille", frame=3.6, bar=bar, capped=True)
        )

    def parts_drawn(bar):
        gpu = _RecordingGpu()
        models.door(rig.Rig(gpu), 0.0, "x", style="grille", frame=3.6, bar=bar, capped=True)
        return len(gpu.parts)

    (lo, hi), (open_lo, open_hi) = box(0.0, 1), box(1.0, 1)
    assert abs(lo[0]) < 0.4 and hi[0] < 0.4  # shut, all of it lies in the frame's depth
    assert open_hi[1] == pytest.approx(hi[1])  # nothing rises
    assert open_lo[0] < -1.2  # swung out to -X, away from the bar on +X
    assert box(1.0, -1)[1][0] > 1.2  # and the other way round with the bar on -X
    (leaf_lo, leaf_hi) = bounds.measure(lambda r: cemetery_models._grille_leaf(r, 1.44, 2.52, True))
    assert leaf_lo[1] >= 0 and leaf_hi[1] <= cemetery_models.GRILLE_TOP  # under the lintel
    assert parts_drawn(0) < parts_drawn(1) <= 90


def test_loose_bones_lie_three_ways_within_their_tile():
    """A body fallen on its back, one strewn about or a heap, by seed: whole skulls, jointed long bones,
    each low on the floor, inside its own tile, and lean enough for a Bone Crawler to lie disguised as one."""
    from ashen_vault.render import bounds

    assert {models.bone_layout(s) for s in range(3)} == set(models.BONE_LAYOUTS)
    for seed in range(12):
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(lambda r, s=seed: models.bones(r, s))
        assert max(-lo_x, -lo_z, hi_x, hi_z) < 1.0 and 0.25 < hi_y < 0.6 and lo_y > -0.08
        gpu = _RecordingGpu()
        models.bones(rig.Rig(gpu), seed)
        assert 60 < len(gpu.parts) <= 130


def test_the_verdant_hollows_withy_gate_swings_away_from_its_bar_in_the_passages_wall():
    """The Verdant Hollow's plain door (`door model=withy`) is its own: a hurdle of woven saplings that,
    as the cemetery's grille does, lifts its bar and then swings away from it, never rising. The hollow
    has none of the cemetery's grilles, and it is drawn every frame, so it stays lean."""
    from ashen_vault.render import bounds, verdant_models

    def box(open_t, bar):
        return bounds.measure(
            lambda r: models.door(r, open_t, "x", style="withy", frame=3.0, bar=bar, wall_tex="cliff_rock")
        )

    def parts_drawn(bar):
        gpu = _RecordingGpu()
        models.door(rig.Rig(gpu), 0.0, "x", style="withy", frame=3.0, bar=bar, wall_tex="cliff_rock")
        return len(gpu.parts)

    (lo, hi), (open_lo, open_hi) = box(0.0, 1), box(1.0, 1)
    assert abs(lo[0]) < 0.4 and hi[0] < 0.4  # shut, all of it lies in the frame's depth
    assert open_hi[1] == pytest.approx(hi[1])  # nothing rises
    assert open_lo[0] < -1.2  # swung out to -X, away from the bar on +X
    assert box(1.0, -1)[1][0] > 1.2  # and the other way round with the bar on -X
    (leaf_lo, leaf_hi) = bounds.measure(lambda r: verdant_models._withy_leaf(r, 1.38, 2.25))
    assert leaf_lo[1] >= 0 and leaf_hi[1] <= verdant_models.WITHY_TOP  # under the lintel
    assert parts_drawn(0) < parts_drawn(1) <= 110
    doors_by_map = {
        name: {e.props.get("model") for e in MapLoader.load_file(map_path(name)).entities if e.kind == "door"}
        for name in ("ashen_cemetery", "verdant_hollow")
    }
    assert "grille" not in doors_by_map["verdant_hollow"]
    assert "withy" not in doors_by_map["ashen_cemetery"]


def test_a_plain_wooden_door_swings_on_its_hinge_under_a_wall_of_the_passages_stone():
    """A plain wooden door (`style="plank"`) never rises into the masonry: one leaf hung on one jamb
    swings away from the side it was opened from (`swing`, along the slab's local X), in a dark timber
    frame, and over its lintel a block of the passage's own wall closes the opening up to the ceiling.
    It draws closed, part-way and open from either side, and stays lean: it is drawn every frame."""
    from ashen_vault.render import bounds

    def box(open_t, swing, frame=4.4):
        return bounds.measure(
            lambda r: models.door(
                r, open_t, "x", style="plank", frame=frame, swing=swing, wall_tex="stone_brick"
            )
        )

    for swing in (-1, 1):
        for open_t in (0.0, 0.5, 1.0):
            gpu = _RecordingGpu()
            models.door(
                rig.Rig(gpu), open_t, "x", style="plank", frame=4.4, swing=swing, wall_tex="stone_brick"
            )
            assert 0 < len(gpu.parts) <= 60
    (lo, hi) = box(0.0, 1)
    assert abs(lo[0]) < 0.4 and hi[0] < 0.4  # shut, all of it lies in the frame's depth
    assert hi[1] == pytest.approx(4.4)  # the wall over it reaches the ceiling: no gap
    assert lo[2] >= -1.01 and hi[2] <= 1.01  # between the passage's walls
    open_lo, open_hi = box(1.0, 1)
    assert open_hi[0] > 1.2 and open_lo[0] > -0.4  # swung into the +X side, away from its opener
    open_lo, open_hi = box(1.0, -1)
    assert open_lo[0] < -1.2 and open_hi[0] < 0.4  # and the other way round
    assert box(1.0, 1)[1][1] == pytest.approx(hi[1])  # nothing rises
    (leaf_lo, leaf_hi) = bounds.measure(lambda r: models._plank_leaf(r, 1.6, models.PLANK_TOP - 0.04))
    assert leaf_lo[1] >= 0 and leaf_hi[1] <= models.PLANK_TOP  # under the lintel

    class _TexGpu(_RecordingGpu):
        def draw_part(self, kind, matrix, rgb, tex="white", glow=False):
            super().draw_part(kind, matrix, rgb, tex, glow)
            self.texes = [*getattr(self, "texes", []), tex]

    gpu = _TexGpu()
    models.door(rig.Rig(gpu), 0.0, "z", style="plank", frame=3.2, swing=-1, wall_tex="black_brick")
    assert "black_brick" in gpu.texes and "door_wood" in gpu.texes


def test_a_plain_doors_leaf_swings_toward_the_side_the_world_says():
    """`world_view.door_swing` turns the world's compass side into the slab's local X (an "x" door's
    X is the world's; a "z" door's +X faces north), the same sense as a one-way door's bar."""
    from types import SimpleNamespace

    from ashen_vault.render import world_view

    def door(axis, opened_from):
        return SimpleNamespace(axis=axis, opened_from=opened_from)

    assert world_view.door_swing(door("x", "w")) == 1  # opened from the west: swings east, +X
    assert world_view.door_swing(door("x", "e")) == -1
    assert world_view.door_swing(door("z", "s")) == 1  # opened from the south: swings north, +X
    assert world_view.door_swing(door("z", "n")) == -1
    assert world_view.door_swing(door("x", None)) in (-1, 1)


@pytest.mark.parametrize(
    "name",
    (
        "abandoned_prison",
        "harrow_sewers",
        "ashen_cemetery",
        "verdant_hollow",
        "cinderhold",
        "cinder_keep",
        "old_harrowmere",
        "vesperholm",
        "herrans_castle",
    ),
)
def test_every_door_on_every_map_draws_shut_part_way_and_open_from_either_side(name):
    """Every door a map holds goes through `world_view._draw_door` (its choice of style, frame height
    and wall texture) shut, part-way and open, opened from either side, without error."""
    from ashen_vault.render import bounds, world_view
    from ashen_vault.world import doors
    from ashen_vault.world.world import World
    from test_prison_world import FakeGame

    world = World(FakeGame(), name)
    world.view._model_light = lambda *_a, **_k: None
    found = [p for p in world.props if p.kind == "door"]
    assert found
    for p in found:
        for side in doors.SIDES:
            p.opened_from = side
            for open_t in (0.0, 0.5, 1.0):
                p.open_t = open_t
                gpu = _RecordingGpu()
                world_view._draw_door(world.view, rig.Rig(gpu), p, 0.0)
                assert gpu.parts, (name, p.tx, p.tz)
        if not doors.is_plain(p.props) and not p.props.get("boss") and p.props.get("model", "wood") == "wood":
            # A locked wooden door is walled up over its lintel, to the ceiling: no gap over its leaf.
            p.open_t = 0.0
            tile = world.map[p.tx, p.tz]
            top = bounds.measure(lambda r, p=p: world_view._draw_door(world.view, r, p, 0.0))[1][1]
            if tile.ceil is not None:
                assert top == pytest.approx(tile.ceil - tile.floor), (name, p.tx, p.tz)
            else:
                assert top > models.GATE_H, (name, p.tx, p.tz)


def test_a_gibbet_cage_holds_its_dead_or_hangs_empty_or_broken_open():
    """A cage's `state=`: by default a skull and bones lie in it; `empty` holds nothing; `broken` holds
    nothing either, its door torn open and hanging out from it, two of its bars gone."""
    from ashen_vault.render import bounds
    from ashen_vault.render.parts import BONE

    def looks(state):
        gpu = _GlowGpu()
        models.cage(rig.Rig(gpu), 0.0, 0, 4.4, state=state)
        return gpu

    full, empty, broken = looks(None), looks("empty"), looks("broken")
    assert BONE in {rgb for _, rgb, _ in full.looks}
    assert BONE not in {rgb for _, rgb, _ in empty.looks}
    assert BONE not in {rgb for _, rgb, _ in broken.looks}

    def reach(state):
        lo, hi = bounds.measure(lambda r: models.cage(r, 0.0, 0, 4.4, state=state))
        return max(hi[0], -lo[0], hi[2], -lo[2])

    assert reach("broken") > reach("empty") + 0.2  # its door hangs out from the cage
    assert reach("empty") == pytest.approx(reach(None), abs=0.05)
