"""Roots grown through the Verdant Hollow's ceilings (`world/ceiling_roots.py`)."""

import pytest

from ashen_vault import map_path
from ashen_vault.render import verdant_models
from ashen_vault.render.rig import Rig
from ashen_vault.world import ceiling_roots
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.world import BLOCKING_PROPS, STATIC_PROPS, World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def hollow():
    return MapLoader.load_file(map_path("verdant_hollow"))


def test_every_house_and_burrow_of_the_hollow_has_roots_through_its_ceiling(hollow):
    rooted = {(t.tx, t.tz) for t in ceiling_roots.tufts(hollow)}
    for tx, tz, tile in hollow.each_tile():
        if tile.walkable and tile.ceil_tex in ("wood_plank", "bark", "canopy") and tile.ceil is not None:
            assert (tx, tz) in rooted, (tx, tz)
    for kind in (
        "hearth",
        "hollow_table",
        "loom_table",
        "save_statue",
    ):  # over the furniture too, but never under the sky
        for spec in (s for s in hollow.entities if s.kind == kind):
            assert ((spec.tx, spec.tz) in rooted) == (hollow[spec.tx, spec.tz].ceil is not None)


def test_roots_run_on_unbroken_from_tile_to_tile(hollow):
    """Where a root leaves one tile's ceiling, its neighbour's takes it up at the same spot."""
    tufts = {(t.tx, t.tz): t for t in ceiling_roots.tufts(hollow)}
    links = 0
    for (tx, tz), tuft in tufts.items():
        for x, z in tuft.links:
            dx, dz = (int(x), 0) if abs(x) == ceiling_roots.HALF else (0, int(z))
            other = tufts[tx + dx, tz + dz]
            assert (x - 2 * dx, z - 2 * dz) in other.links
            assert hollow[tx, tz].ceil == hollow[tx + dx, tz + dz].ceil
            links += 1
    assert links > 100


def test_hanging_roots_stay_over_your_head(hollow):
    for t in ceiling_roots.tufts(hollow):
        tile = hollow[t.tx, t.tz]
        room = tile.ceil - tile.floor - t.hang
        assert room >= ceiling_roots.HEADROOM - 1e-6 or t.hang == ceiling_roots.MIN_HANG


def test_the_roots_are_baked_decor_that_blocks_nothing():
    assert "ceiling_roots" in STATIC_PROPS and "ceiling_roots" not in BLOCKING_PROPS
    world = World(FakeGame(), "verdant_hollow")
    props = [p for p in world.props if p.kind == "ceiling_roots"]
    assert len(props) == len(ceiling_roots.tufts(world.map))


def test_a_tuft_draws_the_same_every_time_and_not_like_its_neighbour(hollow):
    class Gpu:
        def __init__(self):
            self.parts = []

        @staticmethod
        def to_matrix(m):
            return tuple(m)

        def draw_part(self, kind, m, rgb, tex="white", glow=False):
            self.parts.append((kind, m, tuple(rgb)))

    def drawn(tuft):
        gpu = Gpu()
        rig = Rig(gpu)
        with rig.entity(0, 0, 0, 0):
            verdant_models.ceiling_roots(rig, tuft, 3.2)
        return gpu.parts

    a, b = ceiling_roots.tufts(hollow)[:2]
    assert drawn(a) == drawn(a) and drawn(a) != drawn(b)
