"""The wall over a ceilinged tile's way out onto the open sky (`world/lintels.py`), an ossuary's lining,
and barred gates that never show over their walls or hang in the air."""

import glob
import os

import pytest

from ashen_vault import MAP_DIR
from ashen_vault.render import models, rig
from ashen_vault.render.mesh_builder import ROOF_SLAB, MeshBuilder
from ashen_vault.world import lintels
from ashen_vault.world.map_loader import MapLoader

# A yard under the sky (h 0) with a range of three cells on its west side, cut through a wall 12 m
# high, a covered walk along its south side that ends open, and an ossuary (lined) north of the cells.
RANGE = """[meta]
name = Range
start = 4 3 0
{meta}

[legend]
# = wall tex=stone_brick top=12
c = floor h=0 ceil=3
k = floor h=0 ceil=3 lining=ossuary
. = floor h=0

[grid]
#######
#kk####
#c#...#
#c#...#
#c#...#
###...#
#cc...#
#######
"""


def _range(walled=True):
    return MapLoader(RANGE.format(meta="walled_lintels = true" if walled else ""), name="range").parse()


def _triangles(builder, tex=None):
    for name, batch in builder.batches.items():
        if tex is not None and name != tex:
            continue
        v = batch.verts
        for k in range(0, len(v), 9):
            yield [(v[k + n], v[k + n + 1], v[k + n + 2]) for n in (0, 3, 6)]


def test_an_opening_between_walls_gets_their_lower_top():
    m = MapLoader(
        """[meta]
name = Gaps
start = 4 4 0

[legend]
# = wall tex=stone_brick top=12
L = wall tex=stone_brick top=8
c = floor h=0 ceil=3
. = floor h=0

[grid]
#######
#c#c#.#
#cLcc.#
#c#c#.#
#######
""",
        name="gaps",
    ).parse()
    # (4, 2) opens east onto the yard; along its column (3, 1)...: its row is itself alone, ended by
    # the walls north (4, 1) and south (4, 3), both 12 m.
    assert lintels.wall_over(m, 4, 2, 1, 0) == pytest.approx(12.0)
    assert lintels.wall_over(m, 3, 2, 1, 0) is None  # its east neighbour has a ceiling: no sky
    assert lintels.wall_over(m, 4, 2, 0, 1) is None  # a wall that way


def test_a_range_of_cell_fronts_shares_the_wall_over_it():
    m = MapLoader(
        """[meta]
name = Cells
start = 4 2 0

[legend]
# = wall tex=stone_brick top=20
L = wall tex=stone_brick top=10
c = floor h=0 ceil=3
. = floor h=0

[grid]
##L####
#cc...#
#cc...#
#cc...#
#c##..#
#######
""",
        name="cells",
    ).parse()
    # Column 2's three fronts make one row onto the yard, ended by the 10 m wall north of it and the
    # 20 m wall south of it at (2, 4): the lower one walls it up.
    for tz in (1, 2, 3):
        assert lintels.wall_over(m, 2, tz, 1, 0) == pytest.approx(10.0)


def test_a_covered_walk_open_at_its_end_is_no_hole_in_a_wall():
    m = MapLoader(
        """[meta]
name = Walk
start = 4 1 0

[legend]
# = wall tex=stone_brick top=20
c = floor h=0 ceil=3
. = floor h=0

[grid]
#######
#.....#
#ccc..#
#######
""",
        name="walk",
    ).parse()
    # The walk's north side opens on the yard all along, and its east end runs out into the yard.
    for tx in (1, 2, 3):
        assert lintels.wall_over(m, tx, 2, 0, -1) is None


def _face_top(builder, x, z0, z1):
    """The highest point of the faces standing on the plane x between z0 and z1."""
    tris = [
        t
        for t in _triangles(builder)
        if all(p[0] == pytest.approx(x) and z0 - 1e-6 <= p[2] <= z1 + 1e-6 for p in t)
    ]
    return max(p[1] for t in tris for p in t) if tris else None


def test_the_mesh_walls_up_an_opening_only_on_a_map_that_asks():
    gaps = """[meta]
name = Gaps
start = 4 4 0
{meta}

[legend]
# = wall tex=stone_brick top=12
c = floor h=0 ceil=3
. = floor h=0

[grid]
#######
#c#c#.#
#cccc.#
#c#c#.#
#######
"""
    walled = MapLoader(gaps.format(meta="walled_lintels = true"), name="gaps").parse()
    plain = MapLoader(gaps.format(meta=""), name="gaps").parse()
    # The face between (4, 2) and the yard at (5, 2): x = 10, z from 4 to 6.
    assert _face_top(MeshBuilder(walled).build(), 10.0, 4.0, 6.0) == pytest.approx(12.0)
    assert _face_top(MeshBuilder(plain).build(), 10.0, 4.0, 6.0) == pytest.approx(3.6)


def test_a_lined_floor_faces_its_walls_with_its_lining_on_its_side_only():
    m = _range()
    builder = MeshBuilder(m).build()
    bones = list(_triangles(builder, "ossuary"))
    assert bones, "the ossuary's walls are lined with skulls"
    # Every lined face stands round the ossuary's two tiles (x 2..6, z 2..4), none out in the cells.
    for tri in bones:
        for x, _y, z in tri:
            assert 2.0 - 1e-6 <= x <= 6.0 + 1e-6 and 2.0 - 1e-6 <= z <= 4.0 + 1e-6
    # The cell below it, sharing the wall between them, sees plain brick.
    assert m[1, 2].lining is None and m[1, 1].lining == "ossuary"


class _LeafGpu:
    """Records how high and low a model's parts reach, the gate's leaf (its iron bars) apart."""

    def __init__(self):
        self.leaf = []
        self.frame = []

    def to_matrix(self, m):
        return m

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        ys = [
            m[4] * cx + m[5] * cy + m[6] * cz + m[7]
            for cx in (-0.5, 0.5)
            for cy in (-0.5, 0.5)
            for cz in (-0.5, 0.5)
        ]
        (self.leaf if tex == "iron_bars" else self.frame).extend(ys)


def test_a_gate_under_the_sky_stands_in_a_frame_and_sinks_out_of_sight():
    shut, raised = _LeafGpu(), _LeafGpu()
    models.sky_gate(rig.Rig(shut), 0.0, "x")
    models.sky_gate(rig.Rig(raised), 1.0, "z")
    assert min(shut.leaf) == pytest.approx(0.0, abs=1e-6) and max(shut.leaf) == pytest.approx(models.GATE_H)
    assert max(shut.frame) > models.GATE_H, "its head beam spans over the leaf"
    assert max(raised.frame) == pytest.approx(max(shut.frame)) and min(shut.frame) >= -1e-6
    assert max(raised.leaf) < 0.0, "opened, its leaf lies wholly below the floor"


@pytest.mark.parametrize("axis", ["x", "z"])
def test_a_gate_under_a_ceiling_reaches_it_and_rises_wholly_above_it(axis):
    """A barred gate under a ceiling fills its tile from the floor to that ceiling, so no dark gap shows
    over its bars; raised, its whole leaf lies up in the masonry over the ceiling, no stub left hanging."""
    ceiling = 4.4
    shut, half, raised = _LeafGpu(), _LeafGpu(), _LeafGpu()
    models.gate(rig.Rig(shut), 0.0, axis, ceiling)
    models.gate(rig.Rig(half), 0.5, axis, ceiling)
    models.gate(rig.Rig(raised), 1.0, axis, ceiling)
    assert min(shut.leaf) == pytest.approx(0.0, abs=1e-6) and max(shut.leaf) == pytest.approx(ceiling)
    assert min(half.leaf) == pytest.approx(ceiling / 2)
    assert min(raised.leaf) >= ceiling - 1e-6 and max(raised.leaf) == pytest.approx(2 * ceiling)


def _maps():
    return sorted(glob.glob(os.path.join(MAP_DIR, "*.map")))


@pytest.mark.parametrize("path", _maps(), ids=lambda p: os.path.basename(p))
def test_no_raised_gate_shows_over_its_wall(path):
    """A barred gate raised into the masonry over it never shows its bars above that masonry: its leaf,
    as tall as its tile's ceiling, rises its whole height over the ceiling, and every way out of its tile
    onto the sky is walled up at least that high."""
    m = MapLoader.load_file(path)
    walled = m.meta.get("walled_lintels") == "true"
    for e in m.entities:
        if e.kind != "gate" or e.props.get("model") == "great":
            continue
        tile = m[e.tx, e.tz]
        if tile.ceil is None:
            continue  # a sky gate: framed, it sinks into its sill
        raised = tile.ceil + (tile.ceil - tile.floor)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if not lintels.opens_out(m, e.tx, e.tz, dx, dz):
                continue
            wall = lintels.wall_over(m, e.tx, e.tz, dx, dz) if walled else None
            top = max(tile.ceil + 0.6, wall or 0.0)
            assert top >= raised, f"{os.path.basename(path)}: the gate at {e.tx},{e.tz} shows over its wall"


@pytest.mark.parametrize("path", _maps(), ids=lambda p: os.path.basename(p))
def test_every_map_with_a_slot_over_a_lintel_walls_it_up(path):
    """No map leaves a slot of open sky over a lintel cut through a wall taller than it: any map with
    such an opening sets `walled_lintels`, and on a map with `roofs` (where a passage's lintel rises
    only to its roof) the passage is roofed at the wall's top (`roof=`)."""
    m = MapLoader.load_file(path)
    roofs = m.meta.get("roofs") == "true"
    if m.meta.get("walled_lintels") == "true" and not roofs:
        return
    for tz in range(m.depth):
        for tx in range(m.width):
            tile = m[tx, tz]
            if tile.solid or tile.ceil is None:
                continue
            top = tile.ceil + ROOF_SLAB
            if roofs:
                top = max(top, tile.roof if tile.roof is not None else tile.ceil)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                wall = lintels.wall_over(m, tx, tz, dx, dz)
                assert wall is None or wall <= top + 1e-6, (
                    f"{os.path.basename(path)}: a slot opens over the lintel at {tx},{tz} up to {wall}"
                )


def test_a_wall_top_walk_beside_a_ceilinged_tile_is_no_way_out():
    """A hall against a great wall whose walk runs on its top, over the hall's ceiling, opens on no sky
    that side: the wall's face closes it (the Cinderhold's south hall under the rampart)."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "cinderhold.map"))
    assert m[33, 28].floor >= m[33, 27].ceil
    assert not lintels.opens_out(m, 33, 27, 0, 1)
    assert lintels.wall_over(m, 33, 27, 0, 1) is None


@pytest.mark.parametrize("path", _maps(), ids=lambda p: os.path.basename(p))
def test_every_cage_hangs_in_a_state_it_can_be_drawn_in(path):
    """A gibbet cage's `state=` is one the model draws, so a misspelt one can't quietly draw a wrong cage."""
    m = MapLoader.load_file(path)
    for e in m.entities:
        if e.kind == "cage":
            assert e.props.get("state") in models.CAGE_STATES, f"{os.path.basename(path)}: {e.tx},{e.tz}"
