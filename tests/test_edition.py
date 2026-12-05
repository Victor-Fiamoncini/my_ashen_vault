"""The edition: a release switch that lets the player into only part of the realm (ADR 0001). The full
edition opens every map; v2 shuts Harrowmere's ways out to the Verdant Hollow and the Cinderhold, and
Lyra's portal to Herran's Castle, each with its own line."""

import math
import os

import pytest

from ashen_vault import map_path
from ashen_vault.world import edition
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_verdant_world import JungleGame

V2_SHUT = {
    "verdant_hollow": "The cave has fallen in. Its stones will not shift.",
    "cinderhold": "Rockfall chokes the north road.",
}
PORTAL_SHUT = "The moonlight gutters at the threshold and will not carry you."


def _exits(world):
    return [p for p in world.props if p.kind == "exit"]


def test_v2_shuts_harrowmere_cave_and_north_road_each_with_its_own_line():
    with edition.chosen("v2"):
        world = World(JungleGame(), "harrowmere")
        for p in _exits(world):
            dest = p.props["map"]
            if dest in V2_SHUT:
                assert not world.exit_open(p)
                assert world.shut_line(p) == V2_SHUT[dest]
            else:  # the gaol grate, the four sewer grates, the Vesper Gate
                assert world.exit_open(p), dest
                assert world.shut_line(p) is None
        assert {p.props["map"] for p in _exits(world)} >= {
            *V2_SHUT,
            "abandoned_prison",
            "harrow_sewers",
            "vesperholm",
        }
        assert sum(p.props["map"] == "harrow_sewers" for p in _exits(world)) == 4


def test_v2_opens_the_vesper_gate_with_no_sigil_taken_and_the_way_back_from_vesperholm():
    with edition.chosen("v2"):
        world = World(JungleGame(), "harrowmere")
        (gate,) = [p for p in _exits(world) if p.props["map"] == "vesperholm"]
        assert world.exit_open(gate) and world.shut_line(gate) is None
        city = World(JungleGame(), "vesperholm")
        (back,) = [p for p in _exits(city) if p.props["map"] == "harrowmere"]
        assert city.exit_open(back)


def _face(game, world, prop):
    """Stands on the tile south of `prop` (the portal, at the head of Lyra's apse), facing it."""
    game.player.place(*TileMap.center(prop.tx, prop.tz + 1), -math.pi / 2, world.map)


def _portal(world):
    (portal,) = [p for p in _exits(world) if p.props["map"] == "herrans_castle"]
    return portal


def test_v2_shows_lyras_portal_once_the_argent_sigil_is_taken_but_it_will_not_carry_you():
    with edition.chosen("v2"):
        game = JungleGame()
        world = World(game, "vesperholm")
        portal = _portal(world)
        _face(game, world, portal)
        assert not world.exit_revealed(portal) and world.focus() is not portal
        game.flags.add("argent_sigil_taken")
        assert world.exit_revealed(portal) and world.focus() is portal  # you can step up to it
        assert not world.exit_open(portal)
        assert world.shut_line(portal) == PORTAL_SHUT


def test_the_full_edition_opens_lyras_portal_once_the_argent_sigil_is_taken():
    with edition.chosen("full"):
        game = JungleGame(flags={"argent_sigil_taken"})
        world = World(game, "vesperholm")
        portal = _portal(world)
        assert world.exit_revealed(portal) and world.exit_open(portal)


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
