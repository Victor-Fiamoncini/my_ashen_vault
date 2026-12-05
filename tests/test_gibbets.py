"""How a gibbet cage hangs (`world/gibbets.py`): from a beam out of a wall under open sky, else its chain."""

import glob
import math
import os

import pytest

from ashen_vault import MAP_DIR
from ashen_vault.world import gibbets
from ashen_vault.world.map_loader import MapLoader


def tiles(grid, legend="# = wall top=20\n! = wall top=7\n. = floor h=0\n- = floor h=0 ceil=4"):
    return MapLoader(f"[meta]\nname = t\nstart = 1 1 0\n\n[legend]\n{legend}\n\n[grid]\n{grid}\n").parse()


@pytest.mark.parametrize(
    ("grid", "yaw"),
    [
        ("#######\n#.....#\n#.....#\n!.....#\n#.....#\n#.....#\n#######", 0.0),  # wall at -x: faces +x
        ("#######\n#.....#\n#.....#\n#.....!\n#.....#\n#.....#\n#######", math.pi),  # at +x
        ("###!###\n#.....#\n#.....#\n#.....#\n#.....#\n#.....#\n#######", math.pi / 2),  # at -z
        ("#######\n#.....#\n#.....#\n#.....#\n#.....#\n#.....#\n###!###", -math.pi / 2),  # at +z
    ],
)
def test_a_beam_juts_from_the_nearest_wall_whichever_side_it_stands(grid, yaw):
    """The cage at the middle (3,3) stands three tiles from every wall; the parapet (`!`, 7 m) ties with the
    tall walls, and the low parapet wins, its beam on a post reaching 5 m from its face."""
    b = gibbets.beam(tiles(grid), 3, 3)
    assert b.yaw == pytest.approx(yaw)
    assert b.reach == pytest.approx(5.0)
    assert b.parapet == pytest.approx(7.0)


def test_a_nearer_tall_wall_carries_the_beam_in_its_face():
    b = gibbets.beam(tiles("#####\n#!..#\n#...#\n#####"), 2, 2)  # the wall at +z is nearer the parapet
    assert b.yaw == pytest.approx(-math.pi / 2) and b.reach == pytest.approx(1.0) and b.parapet is None


def test_under_a_ceiling_or_far_from_any_wall_a_cage_keeps_its_chain():
    assert gibbets.beam(tiles("#####\n#---#\n#####"), 2, 1) is None
    far = "#########\n" + "#.......#\n" * 7 + "#########"
    assert gibbets.beam(tiles(far), 4, 4) is None  # four tiles from every wall


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(MAP_DIR, "*.map"))), ids=os.path.basename)
def test_every_cage_under_open_sky_has_a_wall_near_for_its_beam(path):
    """No cage in any area dangles from a vault far above: under open sky, a wall stands near for a beam."""
    m = MapLoader.load_file(path)
    for e in m.entities:
        if e.kind == "cage" and not m[e.tx, e.tz].ceil:
            assert gibbets.beam(m, e.tx, e.tz) is not None, (e.tx, e.tz)
