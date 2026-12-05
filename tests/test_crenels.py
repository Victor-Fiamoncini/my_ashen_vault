"""The crenellated tops of the cemetery's walls (`world/crenels.py`) and the ash chapel's altar."""

import math

import pytest

from ashen_vault import map_path
from ashen_vault.render import bounds, cemetery_models
from ashen_vault.world import crenels
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import RAMPART_GATES, World
from test_prison_world import FakeGame

# A walled court round a lone pillar: four inner corners round the court, four outer ones on the pillar.
COURT = (
    "[meta]\nname = C\nstart = 1 1 0\ndefault = .\n\n[legend]\n# = wall top=4 dress=crenels\n"
    ". = floor h=0\n\n[grid]\n#####\n#...#\n#.#.#\n#...#\n#####\n"
)


@pytest.fixture(scope="module")
def cemetery():
    return MapLoader.load_file(map_path("ashen_cemetery"))


# A tall crenellated wall (H) over a court walled lower (L), with a lower alcove in its south wall; the
# plain walls (#) stand as tall as H.
STEPS = (
    "[meta]\nname = S\nstart = 3 2 0\ndefault = .\n\n[legend]\n# = wall top=8\n"
    "H = wall top=8 dress=crenels\nL = wall top=4 dress=crenels\n. = floor h=0\n\n"
    "[grid]\n#######\n#HHHHH#\n#L...L#\n#L...L#\n#LL.LL#\n#######\n"
)


def test_every_run_crowns_a_crenellated_wall_over_open_ground_or_a_lower_wall(cemetery):
    runs, corners = crenels.layout(cemetery)
    bridged = crenels.bridges(cemetery)
    assert len(runs) > 150 and len(corners) > 10
    over_walls = 0
    for c in runs:
        wall, ground = cemetery[c.tx, c.tz], cemetery[c.tx + c.dx, c.tz + c.dz]
        top = bridged.get((c.tx, c.tz, c.dx, c.dz))
        if top is not None:  # a doorway walled up to its walls' top carries their parapet across
            assert not wall.solid and wall.ceil is not None and c.y == top
            assert top - (ground.top if ground.solid else ground.floor) >= crenels.MIN_HEIGHT
            continue
        assert crenels.DRESS in wall.dress.split(",") and wall.solid
        if ground.solid:  # a lower wall's top: the face stands clear over it
            below, over_walls = ground.top, over_walls + 1
        else:
            assert ground.ceil is None  # never inside a roofed room
            below = ground.floor
        assert wall.top - below >= crenels.MIN_HEIGHT and c.y == wall.top
        assert (math.cos(c.yaw), math.sin(c.yaw)) == pytest.approx((c.dx, c.dz), abs=1e-9)
    assert over_walls  # the yard's tall walls over the shrine court's, the chapel's over the field's


def test_a_crown_follows_its_walls_height_where_it_changes():
    steps = MapLoader(STEPS).parse()
    runs, corners = crenels.layout(steps)
    tall = {c.tx: c for c in runs if c.tz == 1}
    # The tall wall's south face is crowned all along at its own top, over the lower walls too.
    assert sorted(tall) == [1, 2, 3, 4, 5] and all(c.y == 8 and c.dz == 1 for c in tall.values())
    # Its ends meet the plain walls beside it, as tall as it with no parapet: square merlons close them.
    assert tall[1].caps == (False, True) and tall[5].caps == (True, False)
    assert all(c.caps == (False, False) for x, c in tall.items() if x not in (1, 5))
    # The court's lower runs butt into the tall wall's face, uncapped, with no corner merlon there.
    for tx, dx in ((1, 1), (5, -1)):
        (side,) = [c for c in runs if (c.tx, c.tz, c.dx) == (tx, 2, dx)]
        assert side.y == 4 and side.caps == (False, False) and side.lo == side.hi == 1.0
    # Corner merlons only between runs of one height: the court's two south corners, at its top.
    assert len(corners) == 2 and all(c.y == 4 and c.z > 6 for c in corners)
    # No run goes straight on into one of another height.
    by_face = {(c.tx, c.tz, c.dx, c.dz): c for c in runs}
    for c in runs:
        for s in (-1, 1):
            n = by_face.get((c.tx - s * c.dz, c.tz + s * c.dx, c.dx, c.dz))
            if n is not None and n.y != c.y:
                assert (c.lo if s < 0 else c.hi) == 1.0 and steps[n.tx, n.tz].top > c.y


def test_a_capped_end_keeps_a_whole_merlon_flush_with_it():
    steps = MapLoader(STEPS).parse()
    runs, _ = crenels.layout(steps)
    end = next(c for c in runs if (c.tx, c.tz) == (1, 1))
    tops = crenels.merlons(end)
    x, y, _ = max(tops, key=lambda t: -t[0])  # the one at its west end
    assert y == end.y + crenels.MERLON_TOP
    assert x == pytest.approx(end.x - (end.hi - crenels.END_MERLON / 2))
    for seed in range(14):  # whole, slit or crumbled elsewhere, the capped end's merlon stands whole
        (_, _, lo_z), (_, hi_y, hi_z) = bounds.measure(
            lambda r, s=seed: cemetery_models.crenels(r, s, caps=(True, True))
        )
        assert hi_y == pytest.approx(crenels.MERLON_TOP)
        assert lo_z >= -1.03 and hi_z <= 1.03  # within its own reach


def test_outer_corners_close_over_each_other_and_inner_ones_take_a_corner_merlon():
    court = MapLoader(COURT).parse()
    runs, corners = crenels.layout(court)
    pillar = {(c.dx, c.dz): c for c in runs if (c.tx, c.tz) == (2, 2)}
    assert set(pillar) == set(crenels.FACES)
    for (dx, _), c in pillar.items():  # the x-facing runs reach over the corners, the others stop short
        reach = 1.0 + crenels.OVERHANG if dx else 1.0 - crenels.DEPTH
        assert (c.lo, c.hi) == pytest.approx((reach, reach))
    ring = [c for c in runs if (c.tx, c.tz) != (2, 2)]
    assert len(ring) == 12 and all(c.lo == c.hi == 1.0 for c in ring)
    assert len(corners) == 4
    for c in corners:  # each fills the wall top in a corner of the court, against its two runs
        tx, tz = TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)
        assert court[tx, tz].solid and (tx, tz) in ((0, 0), (4, 0), (0, 4), (4, 4))
        assert min(abs(c.x - 2), abs(c.x - 8)) == pytest.approx(crenels.DEPTH / 2)


def test_the_cemetery_crowns_its_walls_up_to_its_doors_and_over_its_gate():
    world = World(FakeGame(), "ashen_cemetery")
    runs = [p for p in world.props if p.kind == "crenels"]
    assert runs and any(p.kind == "crenel_corner" for p in world.props)
    doors = [(e.tx, e.tz) for e in world.map.entities if e.kind == "door"]
    assert len(doors) == 2  # the Sexton's door and the wicket: walled up to the walls beside them
    for dx, dz in doors:
        beside = [p for p in runs if abs(p.tx - dx) + abs(p.tz - dz) == 1]
        assert beside  # the crown runs on up to the door from either side
        for p in beside:  # along the wall, never down into the door's slot, and closed at it
            yaw = float(p.yaw)
            face = (round(math.cos(yaw)), round(math.sin(yaw)))
            assert (p.tx + face[0], p.tz + face[1]) != (dx, dz)
            assert p.props["caps"] in ("lo", "hi")
    (gate,) = [e for e in world.map.entities if e.kind in RAMPART_GATES and e.kind == "exit"]
    assert any((p.tx, p.tz) == (gate.tx, gate.tz - 1) for p in runs)  # the wall over the gate is crowned


@pytest.mark.parametrize("lo,hi", [(1.0, 1.0), (1.18, 0.6), (0.6, 1.18)])
def test_a_run_stands_out_no_farther_than_you_stand_off_a_wall(lo, hi):
    for seed in range(14):  # every merlon, whole, slit or crumbled
        (lo_x, lo_y, lo_z), (hi_x, hi_y, hi_z) = bounds.measure(
            lambda r, s=seed: cemetery_models.crenels(r, s, lo, hi)
        )
        assert hi_x <= 0.41  # the player's radius: you brush along it as along the bare wall
        assert lo_x >= -crenels.DEPTH - 0.05  # it keeps to the wall's top edge
        assert lo_y > -1.4 and hi_y > 0.6  # corbels under the top, merlons over it
        assert lo_z >= -lo - 0.03 and hi_z <= hi + 0.03  # within its own reach
    assert cemetery_models.CRENEL_DEPTH == crenels.DEPTH
    assert cemetery_models.CRENEL_OVERHANG == crenels.OVERHANG


def test_the_flame_bolts_scroll_lies_on_the_chapel_altar():
    world = World(FakeGame(), "ashen_cemetery")
    (altar,) = [p for p in world.props if p.kind == "altar"]
    assert altar.props["model"] == "ash"
    assert world.take_from_altar(altar) == "scroll_flame" and altar.open_t == 1.0


CEMETERY_DOORWAYS = {(17, 18), (25, 22), (17, 29), (18, 29), (33, 32), (15, 46)}


def test_the_parapet_runs_on_unbroken_over_a_doorway_walled_up_to_its_walls(cemetery):
    """Over each doorway the cemetery walls up to their top (`walled_lintels`), the parapet goes straight
    on from the walls either side: no end merlon and no bare stretch over the door."""
    bridged = crenels.bridges(cemetery)
    assert {(tx, tz) for tx, tz, _dx, _dz in bridged} == CEMETERY_DOORWAYS
    runs = {(r.tx, r.tz, r.dx, r.dz): r for r in crenels.layout(cemetery)[0]}
    for key, top in bridged.items():
        run = runs[key]
        assert run.y == top and run.caps == (False, False) and (run.lo, run.hi) == (1.0, 1.0)


DOORWAY = (
    "[meta]\nname = D\nstart = 1 1 0\ndefault = .\n{meta}\n[legend]\n# = wall top=8\n"
    "H = wall top=8 dress=crenels\n. = floor h=0\nd = floor h=0 ceil=3\n, = floor h=0 ceil=3\n\n"
    "[grid]\n#######\n#.....#\n#HHdHH#\n#,,,,,#\n#######\n"
)


@pytest.mark.parametrize("walled", [True, False])
def test_only_a_map_that_walls_up_its_lintels_bridges_its_doorways(walled):
    m = MapLoader(DOORWAY.format(meta="walled_lintels = true" if walled else ""), name="doorway").parse()
    runs = {(r.tx, r.tz, r.dx, r.dz): r for r in crenels.layout(m)[0]}
    if walled:
        assert crenels.bridges(m) == {(3, 2, 0, -1): 8.0}
        assert runs[(3, 2, 0, -1)].caps == (False, False)
        assert not any(runs[(x, 2, 0, -1)].caps[i] for x, i in ((2, 1), (4, 0)))
    else:
        assert crenels.bridges(m) == {} and (3, 2, 0, -1) not in runs
        assert runs[(2, 2, 0, -1)].caps[1] and runs[(4, 2, 0, -1)].caps[0]  # end merlons either side
