"""What shows in the Verdant Hollow's walls of bare earth (`world/earth_dressing.py`)."""

import pytest

from ashen_vault import map_path
from ashen_vault.render import bounds, verdant_models
from ashen_vault.world import earth_dressing
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import BLOCKING_PROPS, STATIC_PROPS, World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def hollow():
    return MapLoader.load_file(map_path("verdant_hollow"))


def test_every_wall_of_the_burrow_and_the_cellar_is_dressed(hollow):
    faces = earth_dressing.faces(hollow)
    assert earth_dressing.faces(hollow) == faces
    assert {f.look for f in faces} == set(earth_dressing.LOOKS)
    burrow = next(e for e in hollow.entities if e.props.get("item") == "scroll_venom")
    cellar = next(e for e in hollow.entities if e.props.get("item") == "briar_key")
    for spot in (burrow, cellar):
        assert any((f.tx, f.tz) == (spot.tx, spot.tz) for f in faces)
    for f in faces:
        assert hollow[f.tx, f.tz].lining == earth_dressing.LINING
        assert hollow.wall_behind(f.tx, f.tz, f.yaw) is not None  # it faces out of a wall


def test_no_two_stretches_side_by_side_look_alike(hollow):
    looks = {(f.tx, f.tz, round(f.yaw, 2)): f.look for f in earth_dressing.faces(hollow)}
    for (tx, tz, yaw), look in looks.items():
        for dx, dz in ((1, 0), (0, 1)):
            assert looks.get((tx + dx, tz + dz, yaw)) != look


def test_only_the_hollow_has_walls_of_bare_earth():
    assert earth_dressing.faces(MapLoader.load_file(map_path("harrowmere"))) == []


@pytest.mark.parametrize("look", earth_dressing.LOOKS)
def test_a_face_keeps_to_its_wall(look):
    """It is baked and blocks nothing, so it stays out of your way and under the ceiling."""
    assert "earth_face" in STATIC_PROPS and "earth_face" not in BLOCKING_PROPS
    for seed in range(20):
        (_, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, k=seed: verdant_models.earth_face(r, look, 2.6, k)
        )
        assert hi_x < 0.55 and hi_y < 2.75 and lo_y > -0.3
        assert max(-lo_z, hi_z) < TileMap.TILE / 2 + 0.35


def test_the_world_lays_them_out():
    world = World(FakeGame(), "verdant_hollow")
    assert sum(p.kind == "earth_face" for p in world.props) == len(earth_dressing.faces(world.map))
