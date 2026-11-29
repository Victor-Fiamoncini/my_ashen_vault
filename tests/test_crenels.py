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


def test_every_run_crowns_a_crenellated_wall_over_open_ground(cemetery):
    runs, corners = crenels.layout(cemetery)
    assert len(runs) > 150 and len(corners) > 10
    for c in runs:
        wall, ground = cemetery[c.tx, c.tz], cemetery[c.tx + c.dx, c.tz + c.dz]
        assert crenels.DRESS in wall.dress.split(",") and wall.solid
        assert not ground.solid and ground.ceil is None  # never inside a roofed room
        assert wall.top - ground.floor >= crenels.MIN_HEIGHT and c.y == wall.top
        assert (math.cos(c.yaw), math.sin(c.yaw)) == pytest.approx((c.dx, c.dz), abs=1e-9)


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


def test_the_cemetery_crowns_its_walls_but_not_its_gates():
    world = World(FakeGame(), "ashen_cemetery")
    runs = [p for p in world.props if p.kind == "crenels"]
    assert runs and any(p.kind == "crenel_corner" for p in world.props)
    gates = [(e.tx, e.tz) for e in world.map.entities if e.kind in RAMPART_GATES]
    for p in runs:
        assert all(max(abs(p.tx - gx), abs(p.tz - gz)) > 1 for gx, gz in gates)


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
