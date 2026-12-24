"""The Verdant Hollow's two bridges of cast stone over the Greenwater: the Old Span and the Low Span."""

import pytest

from ashen_vault.render import bounds, verdant_models
from ashen_vault.render.world_view import CAST_BRIDGES
from ashen_vault.world import footsteps
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "verdant_hollow")


def _bridges(world, model):
    return {
        (TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)): p
        for p in world.terrain.platforms
        if p.kind == "bridge" and p.model == model
    }


def test_both_bridges_are_the_hollows_own_and_ring_as_stone(world):
    assert all(_bridges(world, model) for model in CAST_BRIDGES)
    for model in CAST_BRIDGES:
        for tile, p in _bridges(world, model).items():
            assert footsteps.surface(world.map[tile], p) == "stone"


def test_the_low_span_runs_from_the_south_bank_to_the_reed_islet(world):
    tiles = _bridges(world, "slab")
    by_place = sorted(tiles, key=lambda t: world._bridge_runs[t][0])
    n = len(by_place)
    assert [world._bridge_runs[t] for t in by_place] == [(i, n) for i in range(n)]
    (bx, bz), (ix, iz) = by_place[0], by_place[-1]
    assert world.map[bx, bz + 1].walkable and not world.map[bx, bz + 1].chasm  # the bank
    assert world.map[ix, iz - 1].walkable and not world.map[ix, iz - 1].chasm  # the islet


def test_the_old_spans_piers_stand_in_the_river_and_nothing_blocks_its_deck(world):
    """Its rubble, ferns and broken parapets are for show: nothing taller than a step stands in the
    middle of the deck, and no pier stops short of the water or goes far below it."""
    for tile in _bridges(world, "cast"):
        span = world._bridge_spans[tile]
        seed = tile[0] * 7 + tile[1] * 31
        (_, lo, _), _ = bounds.measure(lambda r, s=span, k=seed: verdant_models.cast_span(r, s, k))
        if span.piers:
            assert -span.depth - 0.6 <= lo <= -span.depth + 0.1
        mids = []

        class Gpu:
            def draw_part(self, kind, m, rgb, tex="white", glow=False, out=mids):
                if abs(m[3]) < 0.3:
                    out.append(m[7])

            @staticmethod
            def to_matrix(m):
                return m

        from ashen_vault.render.rig import Rig

        verdant_models.cast_span(Rig(Gpu()), span, seed)
        assert max(mids) < 0.5


def test_a_bridge_always_weathers_the_same_way(world):
    (tile, *_) = _bridges(world, "cast")
    span = world._bridge_spans[tile]
    a, b = (bounds.measure(lambda r: verdant_models.cast_span(r, span, 5)) for _ in range(2))
    assert a == b
    c, d = (bounds.measure(lambda r: verdant_models.low_span(r, 2, 4, 9.7, 5)) for _ in range(2))
    assert c == d
