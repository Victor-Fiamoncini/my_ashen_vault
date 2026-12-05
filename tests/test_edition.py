"""The edition: a release switch that lets the player into only part of the realm (ADR 0001). The full
edition opens every map; v2 shuts Harrowmere's ways out to the Verdant Hollow, the Cinderhold and
Vesperholm, each with its own line."""

import os

import pytest

from ashen_vault import map_path
from ashen_vault.world import edition
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.world import World
from test_verdant_world import JungleGame

V2_SHUT = {
    "verdant_hollow": "The cave has fallen in. Its stones will not shift.",
    "vesperholm": "The gate's three sockets are dark. It will not open.",
    "cinderhold": "Rockfall chokes the north road.",
}


def _exits(world):
    return [p for p in world.props if p.kind == "exit"]


def test_v2_shuts_harrowmere_three_outer_ways_each_with_its_own_line():
    with edition.chosen("v2"):
        world = World(JungleGame(), "harrowmere")
        for p in _exits(world):
            dest = p.props["map"]
            if dest in V2_SHUT:
                assert not world.exit_open(p)
                assert world.shut_line(p) == V2_SHUT[dest]
            else:  # the gaol grate, the four sewer grates
                assert world.exit_open(p), dest
                assert world.shut_line(p) is None
        assert {p.props["map"] for p in _exits(world)} >= {*V2_SHUT, "abandoned_prison", "harrow_sewers"}
        assert sum(p.props["map"] == "harrow_sewers" for p in _exits(world)) == 4


def test_the_full_edition_opens_every_way_out_of_harrowmere():
    with edition.chosen("full"):
        world = World(JungleGame(), "harrowmere")
        assert all(world.exit_open(p) for p in _exits(world))


@pytest.mark.parametrize("name", ["full", "v2"])
@pytest.mark.parametrize(
    ("map_name", "dest", "flag", "says"),
    [
        ("harrow_sewers", "old_harrowmere", "pall_dead", "cistern"),
        ("old_harrowmere", "vigil_chapel", "keystone_dead", "chapel door"),
    ],
)
def test_an_exit_still_waits_on_its_flag_within_the_edition(name, map_name, dest, flag, says):
    with edition.chosen(name):
        game = JungleGame()
        world = World(game, map_name)
        (door,) = [p for p in _exits(world) if p.props["map"] == dest]
        assert not world.exit_open(door) and says in world.shut_line(door)
        game.flags.add(flag)
        assert world.exit_open(door) and world.shut_line(door) is None


def test_every_way_out_of_a_v2_map_leads_to_a_v2_map_or_says_why_it_is_shut():
    """Catches a map added later without a decision on it."""
    v2 = edition.EDITIONS["v2"]
    for name in v2.maps:
        assert os.path.exists(map_path(name)), name
        for spec in MapLoader.load_file(map_path(name)).entities:
            if spec.kind == "exit":
                dest = spec.props["map"]
                assert v2.opens(dest) or dest in v2.shut, f"{name} -> {dest}"
