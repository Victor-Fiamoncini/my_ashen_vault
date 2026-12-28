"""The open gorge past the Verdant Hollow's grid (`world/gorge.py`): the river at its bottom, its cliffs
and the forest on its banks run on past the west and east edges, out of sight in the fog."""

from itertools import pairwise
from pathlib import Path

import pytest

from ashen_vault import map_path
from ashen_vault.world import gorge
from ashen_vault.world.map_loader import MapLoader

MAPS = sorted(
    p.stem for p in (Path(__file__).resolve().parent.parent / "src" / "ashen_vault" / "maps").glob("*.map")
)

# A gorge two tiles wide across a six-tile map: the far bank north of it at 0.4, the near one at -0.4.
GORGE = """[meta]
name = Gorge
start = 1 4 0
open_gorge = true
default = #

[legend]
# = wall tex=vine_wall top=6 cap=canopy
. = floor tex=leaf_litter h=0.4 side=cliff_rock
, = floor tex=cobble_moss h=-0.4 side=cliff_rock
~ = floor tex=rapids h=-10 side=cliff_rock lining=cliff_rock chasm fall=river

[grid]
######
#....#
~~~~~~
~~~~~~
#,,,,#
######
"""
T = gorge.T


@pytest.fixture(scope="module")
def ravine():
    return MapLoader(GORGE, name="gorge").parse()


def _reach(ravine, side):
    (reach,) = [r for r in gorge.reaches(ravine) if r.side == side]
    return reach


def test_only_the_verdant_hollow_opens_its_gorge_past_the_edges():
    assert [n for n in MAPS if gorge.is_open(MapLoader.load_file(map_path(n)))] == ["verdant_hollow"]


def test_the_gorge_runs_on_past_both_edges_it_reaches(ravine):
    west, east = _reach(ravine, -1), _reach(ravine, 1)
    for reach in (west, east):
        assert (reach.z0, reach.z1) == (2 * T, 4 * T)
        assert reach.floor == -10 and reach.tex == "rapids" and reach.wall_tex == "cliff_rock"
        assert (reach.north, reach.south) == (0.4, -0.4)  # the banks' heights, from the nearest ground
        assert (reach.north_tex, reach.south_tex) == ("leaf_litter", "cobble_moss")
    assert west.edge == 0 and east.edge == 6 * T


def test_the_river_runs_from_the_edge_out_of_sight_without_gaps(ravine):
    for side in (-1, 1):
        reach = _reach(ravine, side)
        cells = gorge.river_cells(reach)
        assert all(z0 >= reach.z0 - 1e-6 and z1 <= reach.z1 + 1e-6 for _x0, z0, _x1, z1 in cells)
        out = [abs(x - reach.edge) for x0, _z0, x1, _z1 in cells for x in (x0, x1)]
        assert min(out) == pytest.approx(0) and max(out) >= gorge.REACH
        # Every band of cells spans the gorge from brink to brink, and meets the next one.
        bands = sorted({(x0, x1) for x0, _z0, x1, _z1 in cells}, key=lambda b: abs(b[0] - reach.edge))
        for x0, x1 in bands:
            across = sorted((z0, z1) for a, z0, b, z1 in cells if (a, b) == (x0, x1))
            assert across[0][0] == pytest.approx(reach.z0) and across[-1][1] == pytest.approx(reach.z1)
            assert all(p[1] == pytest.approx(q[0]) for p, q in pairwise(across))
        spans = [sorted((x0, x1), key=lambda x: abs(x - reach.edge)) for x0, x1 in bands]
        assert all(abs(p[1] - q[0]) < 1e-6 for p, q in pairwise(spans))
        # Fine by the edge, so the seam doesn't warp; coarse far off, where they cost little.
        sizes = [abs(x1 - x0) for x0, x1 in bands]
        assert sizes[0] == pytest.approx(gorge.FIRST_CELL) and sizes[-1] > sizes[0]
        assert sizes == sorted(sizes)


def test_the_cliffs_wall_the_river_up_to_each_bank_as_far_as_it_runs(ravine):
    reach = _reach(ravine, 1)
    cliffs = gorge.cliffs(reach)
    north = [c for c in cliffs if c.z == reach.z0]
    south = [c for c in cliffs if c.z == reach.z1]
    assert north and south and len(north) + len(south) == len(cliffs)
    assert all((c.low, c.high, c.facing) == (reach.floor, reach.north, 1) for c in north)
    assert all((c.low, c.high, c.facing) == (reach.floor, reach.south, -1) for c in south)
    river = {(x0, x1) for x0, _z0, x1, _z1 in gorge.river_cells(reach)}
    assert {(c.x0, c.x1) for c in north} == river == {(c.x0, c.x1) for c in south}


def test_undergrowth_closes_both_banks_back_from_the_brink_out_of_sight(ravine):
    for side in (-1, 1):
        reach = _reach(ravine, side)
        stands = gorge.stands(reach)
        assert stands == gorge.stands(reach)  # the same forest every time the map is built
        for bank, brink, ground in ((-1, reach.z0, reach.north), (1, reach.z1, reach.south)):
            row = sorted((s for s in stands if s.bank == bank), key=lambda s: abs(s.x0 - reach.edge))
            assert row, bank
            for s in row:
                assert s.base == ground
                assert gorge.THICKET_MIN <= s.top - ground <= gorge.THICKET_MAX
                near = s.z1 if bank == -1 else s.z0  # its face toward the river
                assert gorge.SET_BACK_MIN <= (brink - near) * bank * -1 <= gorge.SET_BACK_MAX
                assert abs(s.z1 - s.z0) >= gorge.FOREST_DEPTH - 1e-6
                assert not (reach.z0 < s.z0 < reach.z1 or reach.z0 < s.z1 < reach.z1)  # never over the river
            # Stand after stand along the bank, from the edge out past where the river ends.
            xs = [sorted((s.x0, s.x1), key=lambda x: abs(x - reach.edge)) for s in row]
            assert abs(xs[0][0] - reach.edge) < 1e-6 and abs(xs[-1][1] - reach.edge) >= gorge.REACH
            assert all(abs(p[1] - q[0]) < 1e-6 for p, q in pairwise(xs))
            assert len({round(s.top, 2) for s in row}) > 3  # a ragged skyline, not a wall


def test_the_banks_ground_runs_from_the_brink_to_the_undergrowth(ravine):
    reach = _reach(ravine, -1)
    stands = gorge.stands(reach)
    strips = gorge.bank_strips(reach, stands)
    assert len(strips) == len(stands)
    for s in stands:
        brink = reach.z0 if s.bank == -1 else reach.z1
        face = s.z1 if s.bank == -1 else s.z0
        (strip,) = [g for g in strips if (g.x0, g.x1) == (s.x0, s.x1) and g.y == s.base]
        assert (strip.z0, strip.z1) == pytest.approx(tuple(sorted((brink, face))))


def test_rows_of_trees_stand_on_both_banks_before_the_undergrowth(ravine):
    """Two staggered rows along each bank, the first on the open ground between the brink and the
    undergrowth, from the edge out to where the fog has long hidden them."""
    for side in (-1, 1):
        reach = _reach(ravine, side)
        trees = gorge.trees(reach)
        assert trees == gorge.trees(reach)
        assert all((t.x - reach.edge) * side > 0 for t in trees)  # all past the edge
        for bank, brink, ground in ((-1, reach.z0, reach.north), (1, reach.z1, reach.south)):
            mine = [t for t in trees if (t.z - brink) * bank > 0]
            assert mine and all(t.y == ground for t in mine)
            assert {round(abs(t.z - brink), 2) for t in mine} == set(gorge.TREE_ROWS)
            assert min(gorge.TREE_ROWS) < gorge.SET_BACK_MIN  # the front row stands clear of the undergrowth
            for back in gorge.TREE_ROWS:
                out = sorted(abs(t.x - reach.edge) for t in mine if round(abs(t.z - brink), 2) == back)
                assert (
                    out[0] <= gorge.TREE_GAP + gorge.TREE_SWAY
                    and out[-1] > gorge.TREES_OUT - 2 * gorge.TREE_GAP
                )
                assert all(b - a <= gorge.TREE_GAP + 2 * gorge.TREE_SWAY for a, b in pairwise(out))
            assert len({t.seed % 3 for t in mine}) == 3  # of every kind


def test_the_rim_opens_beside_the_gorge_and_its_brinks_only(ravine):
    """No rim wall stands where the gorge, or the ground at its brinks, meets the grid's edge: the
    edge tiles of its rows and of the BRINK_ROWS either side of them, where they are open ground."""
    rim = gorge.open_rim(ravine)
    assert rim == {(0, 2), (0, 3), (5, 2), (5, 3)}  # the bank rows beside it are walled on this map
    banked = MapLoader(GORGE.replace("#....#", "......").replace("#,,,,#", ",,,,,,"), name="banked").parse()
    assert gorge.open_rim(banked) == {(x, z) for x in (0, 5) for z in (1, 2, 3, 4)}
    shut = MapLoader(GORGE.replace("open_gorge = true\n", ""), name="shut").parse()
    assert gorge.open_rim(shut) == set()


def test_no_gorge_without_the_meta_key_or_a_chasm_at_the_edge(ravine):
    shut = MapLoader(GORGE.replace("open_gorge = true\n", ""), name="shut").parse()
    assert not gorge.is_open(shut) and gorge.reaches(shut) == []
    walled = MapLoader(GORGE.replace("~~~~~~", "#~~~~#"), name="walled").parse()
    assert gorge.reaches(walled) == []
