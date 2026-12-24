"""What grows on the Greenwater's cliffs (`world/gorge_dressing.py`), and the light the river throws up them."""

import math

import pytest

from ashen_vault import map_path
from ashen_vault.render import bounds, verdant_models
from ashen_vault.render.mesh_builder import MeshBuilder
from ashen_vault.world import currents, gorge_dressing
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import BLOCKING_PROPS, STATIC_PROPS, World
from test_currents import CULVERT
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def hollow():
    return MapLoader.load_file(map_path("verdant_hollow"))


@pytest.fixture(scope="module")
def growths(hollow):
    return gorge_dressing.growths(hollow)


def test_both_cliffs_and_the_islet_are_dressed_the_same_way_every_time(hollow, growths):
    assert gorge_dressing.growths(hollow) == growths
    kinds = {kind for kind, _, _ in gorge_dressing.GROWTHS}
    river = currents.river_tiles(hollow)
    z0, z1 = min(z for _, z in river) * TileMap.TILE, (max(z for _, z in river) + 1) * TileMap.TILE
    for brink in (z0, z1):
        assert {g.kind for g in growths if g.z == brink} == kinds
    assert any(z0 < g.z < z1 for g in growths)  # the islet


def test_a_growth_stands_on_rock_and_faces_the_water(hollow, growths):
    """Never on a bridge's cast stone, nor under where one lands."""
    river = currents.river_tiles(hollow)
    spans = {(e.tx, e.tz) for e in hollow.entities if e.kind == "bridge"}
    for g in growths:
        at = [TileMap.tile_coord(c) for c in (g.x + math.cos(g.yaw), g.z + math.sin(g.yaw))]
        if hollow.inside(*at):
            assert tuple(at) in river and tuple(at) not in spans
        assert g.y == min(river.values()) and g.height >= gorge_dressing.MIN_HEIGHT


def test_it_thins_out_past_the_edges(hollow, growths):
    width = hollow.width * TileMap.TILE
    near = [g for g in growths if width < g.x <= width + gorge_dressing.FAR / 2]
    far = [g for g in growths if g.x > width + gorge_dressing.FAR / 2]
    assert len(near) > len(far)


def test_only_a_gorge_with_a_river_is_dressed():
    assert gorge_dressing.growths(MapLoader.load_file(map_path("vesperholm"))) == []


def test_the_growths_are_baked_scenery():
    world = World(FakeGame(), "verdant_hollow")
    assert any(p.kind == "cliff_growth" for p in world.props)
    assert "cliff_growth" in STATIC_PROPS and "cliff_growth" not in BLOCKING_PROPS


@pytest.mark.parametrize("style", ["vines", "ledge", "moss", "boulders"])
def test_a_growth_keeps_to_its_cliff(style):
    for seed in range(12):
        (lo_x, lo_y, _), (hi_x, hi_y, _) = bounds.measure(
            lambda r, k=seed: verdant_models.cliff_growth(r, style, 10.4, k)
        )
        assert hi_x < 2.6 and hi_y < 12.0  # it neither reaches a bridge nor stands over the brink
        assert lo_y > -1.6 and lo_x > -1.6


def test_the_river_lights_its_gorge_and_not_the_banks(hollow):
    light = MeshBuilder(hollow).light_at
    river = next((x, z) for (x, z) in sorted(currents.river_tiles(hollow)) if x == 30)
    x, z = TileMap.center(*river)
    ambient = hollow.meta["ambient"]
    level = hollow[river].floor
    assert all(a > b for a, b in zip(light(x, level + 2, z), ambient, strict=True))
    assert light(x, level + 11, z) == pytest.approx(ambient)  # gone by the brink
    assert light(-30.0, level + 2, z) == pytest.approx(light(x, level + 2, z))  # on past the edge


def test_the_river_lights_nothing_in_a_culvert_under_it():
    m = MapLoader(CULVERT, name="culvert").parse()
    light = MeshBuilder(m).light_at
    x, z = TileMap.center(2, 1)
    under, ambient = m[2, 1], m.meta["ambient"]
    assert all(a <= b for a, b in zip(light(x, under.floor + 1, z), ambient, strict=True))
    assert light(x, under.roof, z) == pytest.approx(light(TileMap.center(0, 1)[0], -10, z))
