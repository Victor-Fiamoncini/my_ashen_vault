"""The chimneys over the Verdant Hollow's hearths (`hearth chimney=<style>`): the House's and the castle's."""

import pytest

from ashen_vault.render import bounds, verdant_models
from ashen_vault.world.world import CHIMNEY, LANDMARKS, STATIC_PROPS, World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "verdant_hollow")


def _pairs(world):
    stacks = {(p.tx, p.tz): p for p in world.props if p.kind == CHIMNEY}
    return [(p, stacks[p.tx, p.tz]) for p in world.props if p.kind == "hearth"]


def test_every_hearth_in_the_hollow_has_its_chimney(world):
    pairs = _pairs(world)
    assert {h.props["chimney"] for h, _ in pairs} == {"daub", "loom"}
    for hearth, stack in pairs:
        assert (stack.x, stack.y, stack.z, stack.yaw) == (hearth.x, hearth.y, hearth.z, hearth.yaw)
    assert CHIMNEY in STATIC_PROPS and CHIMNEY in LANDMARKS


def test_harrowmeres_hearths_have_none():
    town = World(FakeGame(), "harrowmere")
    assert any(p.kind == "hearth" for p in town.props)
    assert not any(p.kind == CHIMNEY for p in town.props)


def test_a_chimney_runs_from_the_fire_to_the_open_air(world):
    """The breast reaches the ceiling and never through the roof; the stack starts under the roof and
    stands clear over it and over the wall behind."""
    for hearth, stack in _pairs(world):
        tile = world.map[hearth.tx, hearth.tz]
        style, ceil, roof = stack.props["style"], tile.ceil - tile.floor, float(stack.props["roof"])
        (lo_x, lo_y, _), (hi_x, hi_y, _) = bounds.measure(
            lambda r, s=style, c=ceil: verdant_models.hearth(r, s, c, 0.0)
        )
        assert lo_y >= -0.05 and ceil - 0.1 <= hi_y <= roof
        assert lo_x >= -1.05 and hi_x <= 0.1  # against its wall, out of the way you walk
        (_, lo_y, _), (_, hi_y, _) = bounds.measure(
            lambda r, s=style, h=roof: verdant_models.chimney(r, s, h)
        )
        assert ceil < lo_y < roof and hi_y > roof + 2
        wall = world.map.wall_behind(hearth.tx, hearth.tz, hearth.yaw)
        assert tile.floor + hi_y > wall.top + 2
        (_, lo_y, _), _ = bounds.measure(lambda r, h=roof: verdant_models.chimney_smoke(r, 3.0, h))
        assert lo_y > roof + 1  # the smoke, out of its top
