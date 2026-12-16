"""Running water (`world/currents.py`): which floors' textures slide, which way, and where a river foams."""

import pytest

from ashen_vault import map_path
from ashen_vault.world import currents, gorge
from ashen_vault.world.map_loader import MapLoader


@pytest.fixture(scope="module")
def hollow():
    return MapLoader.load_file(map_path("verdant_hollow"))


@pytest.fixture(scope="module")
def town():
    return MapLoader.load_file(map_path("harrowmere"))


def test_the_greenwater_runs_east_and_only_for_show(hollow):
    flows = currents.flows(hollow)
    assert set(flows) == {"greenwater"}
    x, z = flows["greenwater"]
    assert x > 0 and z == 0
    assert not any(t.flow for _, _, t in hollow.each_tile())  # it carries no one off


def test_the_ford_runs_the_way_it_pushes_you(town):
    (pushed,) = {t.flow for _, _, t in town.each_tile() if t.flow}
    assert currents.flows(town) == {"rapids": pushed}
    assert currents.river_flow(town) is None and not currents.white_tiles(town)


def test_a_pattern_moves_with_its_water():
    """A texture's offset grows against the flow, so what is drawn at a point comes to the next one
    downstream: the pattern at x, one second on, is the one that was at x - speed."""
    speed = 0.5
    (u, v) = currents.water_shift((speed, 0.0), 1.0)
    x = 3.0
    assert (x / currents.T + u) % 1 == pytest.approx((x - speed) / currents.T % 1)
    assert v == 0
    for t in (0.0, 12.3, 1e6):  # however long you play, it stays within one tile
        assert all(0 <= c < 1 for c in currents.foam_shift(1, (2.6, 0.0), t))


def test_foam_outruns_the_water(hollow):
    assert all(fast > 1 for _, fast in currents.SHEETS)


def test_the_river_shows_over_the_undertunnel_and_runs_white_below_its_piers(hollow):
    river = currents.river_tiles(hollow)
    assert len(set(river.values())) == 1  # one level from edge to edge
    rows = {z for _, z in river}
    over = {(x, z) for x, z in river if hollow[x, z].fall != "river"}
    assert over and {z for _, z in over} == rows  # it crosses over the culvert in every row
    white = currents.white_tiles(hollow)
    assert white and white < set(river)
    pier = {(x, z) for z in rows for x in range(hollow.width) if (x, z) not in river and x < 20}
    east = max(x for x, _ in pier)
    z = next(z for x, z in pier if x == east)
    assert {(east + k, z) for k in range(1, currents.WAKE + 1)} <= white
    west = min(x for x, _ in pier)
    assert (west - 2, z) not in white  # nothing breaks it upstream
    assert {r.side for r in gorge.reaches(hollow)} == {-1, 1}
