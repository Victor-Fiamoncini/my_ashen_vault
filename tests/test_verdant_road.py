"""The colossus of Lyra on the Reed Islet."""

import pytest

from ashen_vault.render import bounds, prison_models, verdant_models
from ashen_vault.world.world import World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "verdant_hollow")


def _props(world, kind):
    return [p for p in world.props if p.kind == kind]


def test_lyra_stands_over_the_islets_chest_taken_by_the_jungle(world):
    (lyra,) = _props(world, "lyra_statue")
    (chest,) = [p for p in _props(world, "chest") if p.props["item"] == "blue_moss"]
    assert lyra.props["model"] == "overgrown" and lyra.tx == chest.tx and 0 < chest.tz - lyra.tz <= 2
    assert lyra.yaw == pytest.approx(chest.yaw)  # both face whoever comes off the Low Span
    seed = int(lyra.props["seed"])
    arms = [(k, side) for k in range(3) for side in (-1, 1)]
    assert sum(prison_models.lyra_arm_whole(seed, *arm) for arm in arms) >= 3
    _, bare = bounds.measure(lambda r: prison_models.lyra_ruin(r, seed))
    _, grown = bounds.measure(lambda r: verdant_models.lyra_overgrown(r, seed))
    assert bare[1] + 0.5 < grown[1] < 12  # the fig stands over her head
