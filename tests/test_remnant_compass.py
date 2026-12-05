"""The compass's Remnant marker: where it points when you have left gold in a heap of your ashes. At the
heap on the map you stand on; else at the exit that starts the route with the fewest map changes to it,
counting only ways you can take now; nothing when no such route reaches it."""

import glob
import math
import os

import pytest

from ashen_vault import MAP_DIR, map_path
from ashen_vault.player import remnant
from ashen_vault.world import edition, routes
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_verdant_world import JungleGame

PLAZA = (25, 21)  # Harrowmere's plaza, by the Silent Bell


def stand(map_name, at=PLAZA, flags=(), heap=None):
    """A headless world on `map_name` with the player on tile `at`, and a heap of ashes left at
    `heap` = (map, tx, tz) if given."""
    game = JungleGame(flags)
    world = World(game, map_name)
    game.player.place(*TileMap.center(*at), 0.0, world.map)
    if heap:
        heap_map, tx, tz = heap
        x, z = TileMap.center(tx, tz)
        game.player.remnant = {"map": heap_map, "x": x, "z": z, "gold": 50}
    return game, world


def ways_to(world, dest):
    return [p for p in world.props if p.kind == "exit" and p.props["map"] == dest]


def grate_arriving_at(world, at):
    """Harrowmere's sewer grate whose way down comes out on the sewer tile `at`."""
    (grate,) = [p for p in ways_to(world, "harrow_sewers") if p.props["at"].startswith(f"{at[0]},{at[1]},")]
    return grate


def test_no_remnant_no_mark():
    _game, world = stand("harrowmere")
    assert world.remnant_target() is None and world.remnant_bearing() is None


def test_a_remnant_on_this_map_is_pointed_at_until_it_is_gathered():
    game, world = stand("harrowmere", heap=("harrowmere", 30, 21))
    assert world.remnant_target() == (TileMap.center(30, 21), "heap")
    game.player.yaw = 0.0  # facing +x, straight at it
    bearing, kind = world.remnant_bearing()
    assert bearing == pytest.approx(game.player.heading) and kind == "heap"
    game.player.yaw = math.pi  # turned away, it lies due behind
    assert (world.remnant_bearing()[0] - game.player.heading) % 360 == pytest.approx(180)
    remnant.gather(game.player)
    assert world.remnant_bearing() is None


def test_a_remnant_one_map_away_is_reached_by_the_way_to_that_map():
    _game, world = stand("harrowmere", heap=("abandoned_prison", 21, 40))
    (grate,) = ways_to(world, "abandoned_prison")
    assert world.remnant_target() == ((grate.x, grate.z), "exit")
    _game, prison = stand("abandoned_prison", at=(21, 51), heap=("harrowmere", 30, 21))
    (stair,) = ways_to(prison, "harrowmere")
    assert prison.remnant_target() == ((stair.x, stair.z), "exit")


@pytest.mark.parametrize(
    ("heap_at", "arrival"),
    [((41, 4), (43, 2)), ((4, 38), (3, 39)), ((42, 38), (43, 39)), ((3, 4), (2, 3))],
)
def test_of_the_four_sewer_grates_it_takes_the_one_that_comes_down_nearest_the_remnant(heap_at, arrival):
    _game, world = stand("harrowmere", heap=("harrow_sewers", *heap_at))
    grate = grate_arriving_at(world, arrival)
    assert world.remnant_target() == ((grate.x, grate.z), "exit")


def test_a_remnant_two_maps_away_is_reached_by_the_sewer_grate_nearest_you():
    flags = {"pall_dead"}  # the cistern's breach down to Old Harrowmere is open
    for grate in ways_to(World(JungleGame(flags), "harrowmere"), "harrow_sewers"):
        _game, world = stand(
            "harrowmere", at=(grate.tx, grate.tz), flags=flags, heap=("old_harrowmere", 4, 3)
        )
        assert world.remnant_target() == ((grate.x, grate.z), "exit")


def test_a_way_locked_behind_its_flag_is_never_taken():
    _game, world = stand("harrowmere", heap=("old_harrowmere", 4, 3))  # the Pall still lives
    assert world.remnant_bearing() is None


def test_a_hidden_way_is_taken_only_once_it_shows_itself():
    with edition.chosen("full"):
        _game, city = stand("vesperholm", at=(21, 50), heap=("herrans_castle", 19, 81))
        assert city.remnant_bearing() is None
        _game, city = stand(
            "vesperholm", at=(21, 50), flags={"argent_sigil_taken"}, heap=("herrans_castle", 19, 81)
        )
        (portal,) = ways_to(city, "herrans_castle")
        assert city.remnant_target() == ((portal.x, portal.z), "exit")


@pytest.mark.parametrize("heap_map", ["verdant_hollow", "cinderhold", "cinder_keep"])
def test_a_way_the_edition_shuts_is_never_taken(heap_map):
    with edition.chosen("full"):
        _game, world = stand("harrowmere", heap=(heap_map, 5, 5))
        assert world.remnant_bearing() is not None
    with edition.chosen("v2"):
        _game, world = stand("harrowmere", heap=(heap_map, 5, 5))
        assert world.remnant_bearing() is None


def test_v2_still_points_through_the_vesper_gate():
    with edition.chosen("v2"):
        _game, world = stand("harrowmere", heap=("vesperholm", 21, 50))
        (gate,) = ways_to(world, "vesperholm")
        assert world.remnant_target() == ((gate.x, gate.z), "exit")


def test_the_cemetery_cannot_be_pointed_at_once_you_have_left_it():
    _game, world = stand("harrowmere", flags={"sexton_dead"}, heap=("ashen_cemetery", 17, 57))
    assert world.remnant_bearing() is None


def _all_maps():
    return sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(MAP_DIR, "*.map")))


def _follow_the_ring(start, heap_map, flags):
    """Walks from `start`'s own start through the exit the ring points at, map after map, as a player
    following it would. Returns the maps passed through, ending on the one where the coin shows, or
    None if the mark ever vanishes."""
    game = JungleGame(flags)
    world = World(game, start)
    game.player.place(*world.start_position(), world.map)
    heap = TileMap.center(*(int(v) for v in MapLoader.load_file(map_path(heap_map)).meta["start"][:2]))
    game.player.remnant = {"map": heap_map, "x": heap[0], "z": heap[1], "gold": 50}
    path = [start]
    for _ in range(len(_all_maps())):
        target = world.remnant_target()
        if target is None:
            return None
        if target[1] == "heap":
            return path
        (way,) = [q for q in world.props if q.kind == "exit" and (q.x, q.z) == target[0]]
        world = World(game, way.props["map"])
        tx, tz, *_ = (int(float(v)) for v in way.props["at"].split(","))
        game.player.place(*TileMap.center(tx, tz), 0.0, world.map)
        path.append(world.name)
    return None


@pytest.mark.parametrize("name", [m for m in _all_maps() if m not in ("ashen_cemetery", "harrowmere")])
def test_following_the_ring_from_every_map_brings_you_to_your_ashes_and_back(name):
    """Every way on every map, unlocked, in the full game: the ring leads from Harrowmere to a heap on
    each map and back, one map change at a time."""
    every_lock = routes._locks()
    with edition.chosen("full"):
        there = _follow_the_ring("harrowmere", name, every_lock)
        back = _follow_the_ring(name, "harrowmere", every_lock)
    assert there and there[-1] == name, there
    assert back and back[-1] == "harrowmere", back
