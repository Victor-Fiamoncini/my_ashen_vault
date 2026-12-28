"""The old road from the Old Span to Luciana's Castle, and the colossus of Lyra on the Reed Islet."""

import pytest

from ashen_vault.render import bounds, prison_models, verdant_models
from ashen_vault.render.rig import Rig
from ashen_vault.world import footsteps
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def world():
    return World(FakeGame(), "verdant_hollow")


def _props(world, kind):
    return [p for p in world.props if p.kind == kind]


def _walk(world, start, keep=lambda _at: True):
    seen, todo = set(), [start]
    while todo:
        at = todo.pop()
        if at in seen or not keep(at) or not world.map[at].walkable or world.blocked_tile(*at):
            continue
        seen.add(at)
        todo += [(at[0] + dx, at[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return seen


def _road(world):
    return {(x, z) for x, z, t in world.map.each_tile() if t.floor_tex == "noble_paving"}


def test_the_road_is_paved_unbroken_from_the_old_span_to_the_castles_door(world):
    road = _road(world)
    (door,) = [p for p in _props(world, "door") if p.props.get("key") == "briar_key"]
    foot = min(
        (p for p in world.terrain.platforms if p.kind == "bridge" and p.model == "cast"), key=lambda p: p.z
    )
    start = (TileMap.tile_coord(foot.x), TileMap.tile_coord(foot.z) - 1)
    assert start in road and (door.tx, door.tz + 1) in _walk(world, start, road.__contains__)
    assert footsteps.surface(world.map[start]) == "stone"


def test_the_roads_fence_faces_it_and_leaves_ways_into_the_woods(world):
    road, fences = _road(world), _props(world, "noble_fence")
    rails = [p for p in fences if p.props.get("style") != "pier"]
    assert len(rails) > 30 and len(fences) - len(rails) == 3
    for p in rails:
        dx, dz = {0: (1, 0), 90: (0, 1), 180: (-1, 0), -90: (0, -1)}[int(p.props["yaw"])]
        assert (p.tx + dx, p.tz + dz) in road, (p.tx, p.tz)
    reach = _walk(world, (20, 34))
    (chest,) = [p for p in _props(world, "chest") if (p.tx, p.tz) == (15, 31)]
    assert (chest.tx, chest.tz + 1) in reach  # the woods' chest, north of it
    assert any(z == 37 and 14 < x < 40 for x, z in reach)  # and the trees to its south
    assert all((p.tx, p.tz) in road for p in _props(world, "paving_growth"))


def test_the_fence_keeps_to_its_tile_in_many_states_of_ruin():
    shapes = set()
    for seed in range(24):
        for style, reach, high in (("pier", 1.7, 4.6), (None, 1.35, 2.2)):  # the pier's ferns lean out of it
            lo, hi = bounds.measure(lambda r, s=seed, k=style: verdant_models.noble_fence(r, s, k))
            assert max(-lo[0], hi[0], -lo[2], hi[2]) < reach and hi[1] < high, (seed, style)
        shapes.add(round(hi[1], 2))
    assert len(shapes) >= 3  # standing, leaning and broken


class _Leaves:
    """Counts the parts drawn, and those of them in leaf."""

    def __init__(self):
        self.parts = self.green = 0

    @staticmethod
    def to_matrix(m):
        return m

    def draw_part(self, _kind, _matrix, _rgb, tex="white", glow=False):
        self.parts += 1
        self.green += tex in ("canopy", "vine_wall")


def test_the_fence_is_bare_stone_and_iron_with_only_a_little_green_on_it(world):
    ivied = 0
    fences = _props(world, "noble_fence")
    for p in fences:
        gpu = _Leaves()
        verdant_models.noble_fence(Rig(gpu), p.tx * 7 + p.tz * 3, p.props.get("style"))
        assert gpu.green < gpu.parts * 0.2, (p.tx, p.tz)
        ivied += gpu.green > 2  # more than its hedge's last bushes
    assert 0 < ivied < len(fences) / 2


def test_what_breaks_up_the_paving_is_low_enough_to_walk_over():
    for seed in range(12):
        _lo, hi = bounds.measure(lambda r, s=seed: verdant_models.paving_growth(r, s))
        assert hi[1] < 0.6, seed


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
