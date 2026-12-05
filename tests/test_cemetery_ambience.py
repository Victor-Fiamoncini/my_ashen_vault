"""The Cemetery of Ashes' ambience: its ground fog (`world/ground_fog.py`), the crows on its walls and
trees (`world/crows.py`), the iron lanterns along its lane and the turrets crowning the Sexton's yard
(`world/crenels.py`)."""

import math

import pytest

from ashen_vault import map_path
from ashen_vault.audio import synth
from ashen_vault.player.player import Player
from ashen_vault.render import bounds, cemetery_models, mesh_builder, town_models, world_view
from ashen_vault.render.rig import Rig
from ashen_vault.world import crenels, crows, ground_fog
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import BLOCKING_PROPS, LANDMARKS, STATIC_PROPS, World
from test_prison_world import FakeGame

# A misted court: the mist fills it from wall to wall but for a path out of it, `.`, without any.
COURT = (
    "[meta]\nname = C\nstart = 1 1 0\ndefault = ,\n\n[legend]\n# = wall top=4 dress=crenels\n"
    ", = floor h=0.4 mist=0.5\n. = floor h=0\n\n[grid]\n#######\n#,,,,,#\n#,,,,,#\n#,,,,,#\n###.###\n"
)
HOLLOW, FIELD, LANE, TERRACE, YARD, CHAPEL = (17, 58), (10, 38), (18, 47), (10, 32), (14, 6), (14, 24)


@pytest.fixture(scope="module")
def cemetery():
    return MapLoader.load_file(map_path("ashen_cemetery"))


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "ashen_cemetery")


class _Parts:
    """A GPU that records the parts drawn."""

    def __init__(self):
        self.parts = []

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        self.parts.append((kind, tuple(round(v, 5) for v in m), rgb, glow))

    @staticmethod
    def to_matrix(m):
        return m


def _world_at(tx, tz, flags=()):
    game = FakeGame(flags)
    world = World(game, "ashen_cemetery")
    x, z = TileMap.center(tx, tz)
    game.player.place(x, z, 0.0, world.map)
    return game, world


# --- ground fog ----------------------------------------------------------------------------------


def test_mist_lies_only_over_the_waking_hollow_the_lower_field_and_the_sextons_yard(cemetery):
    misted = {(tx, tz): (floor, depth) for tx, tz, floor, depth, _ in ground_fog.tiles(cemetery)}
    assert HOLLOW in misted and FIELD in misted and YARD in misted
    assert not {LANE, TERRACE, CHAPEL} & set(misted)
    for (tx, tz), (floor, depth) in misted.items():
        tile = cemetery[tx, tz]
        assert not tile.solid and tile.ceil is None and floor == tile.floor and 0 < depth <= 0.6
    hollow = sum(1 for tx, tz in misted if tz > 51)
    yard = sum(1 for tx, tz in misted if tz < 11)
    assert hollow > 180 and len(misted) - hollow - yard > 180  # both fields of graves, from wall to wall
    assert yard == 18 * 9  # and the Sexton's yard, all of it


def test_mist_pools_against_walls_and_thins_where_it_runs_out_onto_clear_ground():
    court = MapLoader(COURT).parse()
    layers = {(tx, tz): n for tx, tz, _, _, n in ground_fog.tiles(court)}
    assert len(layers) == 15 and (3, 4) not in layers  # never over the path out
    assert layers[1, 1] == layers[5, 3] == len(ground_fog.LAYERS)  # in its corners, held by the walls
    assert layers[3, 3] < len(ground_fog.LAYERS)  # where the path leads out of it
    assert all(n >= 1 for n in layers.values())


def test_each_sheet_lies_within_the_mists_depth_and_drifts_slowly_its_own_way():
    heights = [ground_fog.sheet_y(0.4, 0.5, k) for k in range(len(ground_fog.LAYERS))]
    assert heights == sorted(heights) and heights[0] > 0.4 and heights[-1] <= 0.9
    for k in range(len(ground_fog.LAYERS)):
        for t in (0.0, 3.7, 41.0, 600.0):
            (x0, z0), (x1, z1) = ground_fog.drift(k, t), ground_fog.drift(k, t + 0.5)
            assert math.hypot(x1 - x0, z1 - z0) / 0.5 <= ground_fog.MAX_DRIFT
    ways = [ground_fog.drift(k, 100.0) for k in range(len(ground_fog.LAYERS))]
    assert len({(round(x, 2), round(z, 2)) for x, z in ways}) == len(ways)  # each its own way


def test_the_mist_is_built_in_metre_squares_over_its_tiles_at_each_sheets_height(world):
    batches = world.view.mist_batches()
    tiles = ground_fog.tiles(world.map)
    for k, batch in enumerate(batches):
        over = [t for t in tiles if t[4] > k]
        assert batch.vertex_count == len(over) * 4 * 6 and len(batch.light) == len(batch.verts)
        ys = set(batch.verts[1::3])
        assert ys <= {ground_fog.sheet_y(floor, depth, k) for _, _, floor, depth, _ in over}
    assert len(world_view.MIST_TEX) == len(ground_fog.LAYERS)


# --- crows ---------------------------------------------------------------------------------------


def test_every_crow_perches_on_a_whole_merlon_over_the_wall_its_marker_stands_before(world):
    marked = [e for e in world.map.entities if e.kind == crows.CROW]
    on_walls = world.crows[: len(marked)]
    assert len(marked) >= 5
    for e, c in zip(marked, on_walls, strict=True):
        wall = [(e.tx + dx, e.tz + dz) for dx, dz in crenels.FACES if world.map[e.tx + dx, e.tz + dz].solid]
        assert any(math.hypot(c.x - TileMap.center(*w)[0], c.z - TileMap.center(*w)[1]) < 1.2 for w in wall)
        assert any(c.y - crenels.MERLON_TOP == pytest.approx(world.map[w].top) for w in wall)
    runs, _ = crenels.layout(world.map)
    tops = {(round(x, 3), round(y, 3), round(z, 3)) for r in runs for x, y, z in crenels.merlons(r)}
    assert all((round(c.x, 3), round(c.y, 3), round(c.z, 3)) in tops for c in on_walls)


def test_a_crow_marker_must_stand_before_a_crenellated_wall():
    text = COURT.replace(",,,,,#\n###", ",,C,,#\n###") + "\n[entities]\nC = crow\n"
    court = MapLoader(text).parse()
    with pytest.raises(ValueError):
        crows.on_walls(court, crenels.layout(court)[0])
    text = (
        COURT.replace("#,,,,,#\n#,,,,,#\n#,,,,,#", "#C,,,,#\n#,,,,,#\n#,,,,,#") + "\n[entities]\nC = crow\n"
    )
    court = MapLoader(text).parse()
    (c,) = crows.on_walls(court, crenels.layout(court)[0])
    assert c.y == pytest.approx(4 + crenels.MERLON_TOP) or c.y == pytest.approx(4 + crenels.COPING_TOP)


def test_the_dead_trees_crows_sit_on_their_limbs(world):
    trees = [
        e
        for e in world.map.entities
        if e.kind == "tree" and e.props.get("kind") == "dead" and int(e.props.get("crows", "0"))
    ]
    assert trees
    perched = world.crows[-len(trees) :]
    for e, c in zip(trees, perched, strict=True):
        cx, cz = TileMap.center(e.tx, e.tz)
        _, _, limbs = crows.dead_tree_limbs(e.tx * 7 + e.tz)
        mids = [
            (cx + m[0], world.map[e.tx, e.tz].floor + m[1] + crows.LIMB_SEAT, cz + m[2]) for _, m, _ in limbs
        ]
        assert any(math.dist((c.x, c.y, c.z), m) < 1e-9 for m in mids)


def test_the_dead_tree_is_drawn_through_the_limbs_the_crows_find():
    _, _, limbs = crows.dead_tree_limbs(23)
    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(lambda r: town_models.dead_tree(r, 23))
    for _, (x, y, z), _ in limbs:
        assert lo_x < x < hi_x and lo_y < y < hi_y and lo_z < z < hi_z


def test_crows_idle_out_of_step_and_stay_small_and_on_their_perch():
    poses = [[cemetery_models.crow_idle(t * 0.25, seed) for t in range(80)] for seed in (3, 4, 9)]
    assert poses[0] != poses[1] != poses[2]
    assert any(p[1] > 0 for p in poses[0]) and any(p[3] > 0 for p in poses[0])  # a hop, a ruffle
    for flown in (-1.0, 0.4):
        for t in (0.0, 1.3, 5.1, 9.9):
            (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
                lambda r, t=t, f=flown: cemetery_models.crow(r, t, 5, f)
            )
            assert (
                lo_y > (-0.4 if flown >= 0 else -0.05) and hi_y < 0.75
            )  # on its perch, no taller than a crow
            assert max(hi_x - lo_x, hi_z - lo_z) < (1.8 if flown >= 0 else 0.9)


def test_a_crow_takes_flight_as_you_come_close_startling_its_neighbours_and_never_comes_back():
    game, world = _world_at(14, 6, flags=("sexton_dead",))  # in the Sexton's yard, clear of its crows
    yard = [c for c in world.crows if c.y > 6]
    assert yard and all(c.perched for c in yard)
    world.update(0.1)
    assert all(c.perched for c in yard)
    (tree,) = [c for c in world.crows if math.hypot(c.x - 53.1, c.z - 19.9) < 0.1]
    game.player.place(tree.x + 2.0, tree.z - 2.0, 0.0, world.map)
    world.update(0.1)
    assert not tree.perched and "wings" in game.sounds
    x, y, z, _ = tree.at()
    world.update(1.5)
    x1, y1, z1, _ = tree.at()
    assert y1 > y + 3.0 and math.hypot(x1 - game.player.x, z1 - game.player.z) > math.hypot(
        x - game.player.x, z - game.player.z
    )
    for _ in range(int(crows.GONE / 0.5) + 1):
        world.update(0.5)
    assert tree not in world.crows
    world.respawn_enemies()  # resting at a shrine brings foes back, not crows
    assert tree not in world.crows
    assert "wings" in synth.sounds()


def test_one_crow_rising_startles_the_others_near_it():
    a = crows.Crow(0.0, 4.0, 0.0, 0.0, 1)
    b = crows.Crow(2.0, 4.0, 1.0, 0.0, 2)
    c = crows.Crow(20.0, 4.0, 0.0, 0.0, 3)
    risen = crows.update([a, b, c], 0.1, -3.0, 0.0)
    assert set(risen) == {a, b} and c.perched
    assert a.at()[0] == pytest.approx(0.0) and a.hx > 0  # it leaps up, then flies off away from you
    a.flown = 2.0
    assert a.at()[0] > 2.0 and a.at()[1] > 4.0 + crows.CLIMB * 1.9


# --- lanterns ------------------------------------------------------------------------------------


def test_the_lanes_lanterns_stand_on_posts_that_block_and_burn_with_a_live_flame(world):
    lanterns = [p for p in world.props if p.kind == "grave_lantern"]
    assert len(lanterns) >= 4
    assert all(world.map[p.tx, p.tz].floor == -0.4 for p in lanterns)  # in the sunken lane
    assert all(world.blocked_tile(p.tx, p.tz) for p in lanterns)
    assert "grave_lantern" in BLOCKING_PROPS and "grave_lantern" in STATIC_PROPS
    assert "grave_lantern" in mesh_builder.LIGHT_KINDS
    for p in lanterns:  # the crook reaches out over the lane, never into the wall
        out = (p.x + math.cos(p.yaw), p.z + math.sin(p.yaw))
        assert not world.map.tile_at(*out).solid

    def flame(t):
        gpu = _Parts()
        world_view.LIVE_PARTS["grave_lantern"](world.view, Rig(gpu), lanterns[0], t)
        return gpu.parts

    assert flame(0.0) and flame(0.0) != flame(0.7) and all(glow for *_, glow in flame(0.0))


def test_a_lantern_post_stays_in_its_tile_and_its_lantern_hangs_overhead():
    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(lambda r: cemetery_models.grave_lantern(r, 3))
    assert lo_y >= 0 and 2.9 < hi_y < 3.4
    assert lo_x > -1 and hi_x < 1 and lo_z > -1 and hi_z < 1


# --- turrets -------------------------------------------------------------------------------------


def test_a_turret_crowns_each_corner_of_the_sextons_yard(world):
    turrets = [p for p in world.props if p.kind == crenels.TURRET]
    assert sorted((p.tx, p.tz) for p in turrets) == [(8, 1), (8, 11), (27, 1), (27, 11)]
    assert crenels.TURRET in LANDMARKS and crenels.TURRET in STATIC_PROPS
    for p in turrets:
        sx, sz = crenels.turret_seat(world.map, p.tx, p.tz)
        cx, cz = TileMap.center(p.tx, p.tz)
        assert (p.x - cx, p.z - cz) == pytest.approx((sx * crenels.TURRET_SHIFT, sz * crenels.TURRET_SHIFT))
        assert p.y == world.map[p.tx, p.tz].top and float(p.props["drop"]) == pytest.approx(9 - 1.6)
        assert world.map[p.tx, p.tz].solid  # it changes nothing underfoot
    corners = [p for p in world.props if p.kind == "crenel_corner"]
    seats = {(p.tx, p.tz) for p in turrets}
    assert not any((TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)) in seats for c in corners)


def test_no_parapet_runs_on_through_a_turret(world):
    turrets = crenels.turrets(world.map)
    runs, _ = crenels.layout(world.map, towers=turrets)
    trimmed = 0
    for r in runs:
        ux, uz = -r.dz, r.dx
        for off in (-crenels.DEPTH, crenels.OVERHANG):
            for i in range(41):
                u = -r.lo + (r.lo + r.hi) * i / 40
                x, z = r.x + r.dx * off + ux * u, r.z + r.dz * off + uz * u
                for t in turrets:
                    if math.hypot(x - t.x, z - t.z) < crenels.TURRET_RADIUS - 1e-6:  # inside its drum:
                        end = r.hi - u if u > 0 else u + r.lo  # only the very end of the run
                        assert end < crenels.DEPTH + crenels.OVERHANG
                        trimmed += 1
    assert trimmed
    stopped = [r for r in runs if min(r.lo, r.hi) < 1.0 - crenels.DEPTH]
    assert len(stopped) == 8  # two to a turret
    for r in stopped:  # each ends inside its turret's drum, front and back, so no gap shows between them
        s = -1 if r.lo < r.hi else 1
        u = s * min(r.lo, r.hi)
        for off in (-crenels.DEPTH, crenels.OVERHANG):
            x, z = r.x + r.dx * off - r.dz * u, r.z + r.dz * off + r.dx * u
            assert min(math.hypot(x - t.x, z - t.z) for t in turrets) < crenels.TURRET_RADIUS


def test_a_turret_is_seated_only_in_a_corner_of_crenellated_walls():
    court = MapLoader(COURT).parse()
    assert crenels.turret_seat(court, 0, 0) == (1, 1)
    assert crenels.turret_seat(court, 6, 4) == (-1, -1)
    with pytest.raises(ValueError):
        crenels.turret_seat(court, 3, 0)  # a straight run of wall


def test_a_turrets_shaft_keeps_out_of_your_way_in_the_corner_and_its_drum_rises_over_the_walls():
    # In the corner its shaft stands out less than you can come near it, kept off both walls.
    reach = crenels.TURRET_SHAFT - crenels.TURRET_SHIFT * math.sqrt(2)
    assert reach < Player.RADIUS * (math.sqrt(2) - 1)
    assert cemetery_models.TURRET_RADIUS == crenels.TURRET_RADIUS
    assert cemetery_models.TURRET_SHAFT == crenels.TURRET_SHAFT
    assert cemetery_models.TURRET_RISE == crenels.TURRET_RISE
    (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
        lambda r: cemetery_models.corner_turret(r, 7, 7.4)
    )
    assert lo_y == pytest.approx(-7.4)
    assert hi_y == pytest.approx(crenels.TURRET_RISE + crenels.MERLON_TOP, abs=0.05)
    out = crenels.TURRET_RADIUS + crenels.OVERHANG + 0.1  # its parapet, on corbels
    assert max(-lo_x, hi_x, -lo_z, hi_z) < out * math.sqrt(2)  # (each round part measured by its box)


def test_a_whole_merlon_tops_out_where_the_crows_perch():
    for seed in range(14):
        if seed % 7 in (3, 2):  # one of its two merlons crumbled
            continue
        (_, _, _), (_, hi_y, _) = bounds.measure(lambda r, s=seed: cemetery_models.crenels(r, s))
        assert hi_y == pytest.approx(crenels.MERLON_TOP)
