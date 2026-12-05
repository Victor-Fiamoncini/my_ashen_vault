"""`--flags` reads a comma-separated list of save flags, though a door's or chest's flag holds a
comma of its own (`door:abandoned_prison:29,38`)."""

import pytest

from ashen_vault.save.save_system import parse_flags


def test_plain_flags_split_on_commas():
    assert parse_flags("boss_dead,sigil_taken") == {"boss_dead", "sigil_taken"}
    assert parse_flags("") == set() and parse_flags(None) == set()


def test_a_flag_ending_in_a_tile_keeps_its_comma():
    text = "door:abandoned_prison:29,38,door:abandoned_prison:29,38:from=e,pall_dead"
    assert parse_flags(text) == {
        "door:abandoned_prison:29,38",
        "door:abandoned_prison:29,38:from=e",
        "pall_dead",
    }
    assert parse_flags("secret_wall:old_harrowmere:4,9") == {"secret_wall:old_harrowmere:4,9"}
    assert parse_flags("ward:old_harrowmere:c,ward_fed:old_harrowmere") == {
        "ward:old_harrowmere:c",
        "ward_fed:old_harrowmere",
    }


def test_edition_picks_the_cut_down_release_and_defaults_to_none():
    """`--edition v2` runs the v2 edition; without it the game keeps the current one (the full game,
    unless the release entry script chose another)."""
    from ashen_vault.__main__ import parse_args

    assert parse_args(["--edition", "v2"]).edition == "v2"
    assert parse_args(["--map", "harrowmere"]).edition is None
    with pytest.raises(SystemExit):
        parse_args(["--edition", "v9"])


def test_remnant_names_the_map_and_tile_of_your_ashes():
    from ashen_vault.__main__ import parse_args

    assert parse_args(["--remnant", "harrowmere,30,21"]).remnant == "harrowmere,30,21"
    assert parse_args([]).remnant is None
