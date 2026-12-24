"""The House's cellar in the Verdant Hollow: the Briar Key among the hoard two of the Green Patrol carried
off from Luciana's Castle, and the two of them, dead over it."""

import pytest

from ashen_vault.render import bounds, verdant_models
from ashen_vault.world.world import World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "verdant_hollow")


@pytest.fixture(scope="module")
def key_chest(world):
    (chest,) = [p for p in world.props if p.kind == "chest" and p.props.get("item") == "briar_key"]
    return chest


def _near(world, chest, kind):
    return [p for p in world.props if p.kind == kind and max(abs(p.tx - chest.tx), abs(p.tz - chest.tz)) <= 2]


def test_the_briar_key_lies_among_the_castles_treasure(world, key_chest):
    styles = {p.props["style"] for p in _near(world, key_chest, "treasure_hoard")}
    assert styles == set(verdant_models.HOARD_STYLES)
    assert len(_near(world, key_chest, "spilt_coins")) >= 2


def test_two_of_the_watch_died_over_it_and_say_so(world, key_chest):
    looters = [p for p in _near(world, key_chest, "watchman_remains") if "loot" in p.props]
    assert len(looters) == 2
    words = " ".join(p.props["read"] for p in looters)
    assert "key" in words and "knife" in words


def test_the_hoard_leaves_the_way_down_to_the_key_open(world, key_chest):
    m = world.map
    seen, todo = set(), [(7, 37)]  # the House's floor, at the head of the cellar steps
    while todo:
        at = todo.pop()
        if at in seen or not m[at].walkable or world.blocked_tile(*at):
            continue
        seen.add(at)
        todo += [(at[0] + dx, at[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    assert (key_chest.tx, key_chest.tz - 1) in seen
    for p in _near(world, key_chest, "spilt_coins"):
        assert (p.tx, p.tz) in seen, "coin is strewn only where you can walk"


@pytest.mark.parametrize("style", verdant_models.HOARD_STYLES)
def test_a_hoard_keeps_to_its_tile(style):
    for seed in range(12):
        lo, hi = bounds.measure(lambda r, s=seed: verdant_models.treasure_hoard(r, s, style))
        assert lo[0] > -1.06 and hi[0] < 1.06 and max(-lo[2], hi[2]) < 1.06, (style, seed)
        assert lo[1] > -0.05 and hi[1] < 1.4, (style, seed)


def test_strewn_coin_and_a_looters_share_lie_low_in_the_tile():
    for seed in range(12):
        lo, hi = bounds.measure(lambda r, s=seed: verdant_models.spilt_coins(r, s))
        assert lo[1] > -0.05 and hi[1] < 0.3 and max(-lo[0], hi[0], -lo[2], hi[2]) < 1.0, seed
        lo, hi = bounds.measure(lambda r, s=seed: verdant_models.looters_share(r, s))
        assert lo[1] > -0.05 and hi[1] < 0.6 and max(-lo[0], hi[0], -lo[2], hi[2]) < 1.0, seed
