"""Chests (and the mimics that ape them) sit with their backs to the wall, not dropped mid-tile."""

import math

import pytest

from ashen_vault.render import bounds, loom_dressing, models, town_models
from ashen_vault.render.rig import Rig
from ashen_vault.world import ramparts
from ashen_vault.world.tile_map import FLUSH_SEAT, SEAT_DEPTH, TileMap
from ashen_vault.world.world import World
from test_prison_world import FakeGame

MAPS = (
    "ashen_cemetery",
    "abandoned_prison",
    "verdant_hollow",
    "cinderhold",
    "cinder_keep",
    "harrow_sewers",
    "vesperholm",
    "old_harrowmere",
    "herrans_castle",
    "herran_laboratory",
)  # the town has no chests


def _tile(x, z):
    return int(x // TileMap.TILE), int(z // TileMap.TILE)


def test_seated_pushes_back_only_against_a_wall():
    m = World(FakeGame(), "cinderhold").map
    tx, tz = next((tx, tz) for tx, tz, t in m.each_tile() if t.walkable and m[tx - 1, tz].solid)
    cx, cz = TileMap.center(tx, tz)
    assert m.seated(tx, tz, 0.0) == pytest.approx((cx - SEAT_DEPTH, cz))
    tx, tz = next((tx, tz) for tx, tz, t in m.each_tile() if t.walkable and not m[tx - 1, tz].solid)
    assert m.seated(tx, tz, 0.0) == TileMap.center(tx, tz)


@pytest.mark.parametrize("name", MAPS)
def test_every_chest_backs_onto_its_wall_and_can_still_be_opened(name):
    game = FakeGame()
    world = World(game, name)
    chests = [p for p in world.props if p.kind == "chest"] + [e for e in world.enemies if e.dormant]
    assert chests
    flush = FLUSH_SEAT if world.map.flush_chests else SEAT_DEPTH
    bays = {(p.tx, p.tz, round(p.yaw, 3)): p for p in world.props if p.kind in ramparts.BAYS.values()}
    for c in chests:
        tx, tz = _tile(c.x, c.z)
        cx, cz = TileMap.center(tx, tz)
        bx, bz = -math.cos(c.yaw), -math.sin(c.yaw)
        bay = bays.get((tx + round(bx), tz + round(bz), round(c.yaw, 3)))
        seat = flush - (ramparts.DEPTH[bay.props["kind"]] if bay else 0.0)  # out against a buttress
        if world.map[tx + round(bx), tz + round(bz)].solid:
            assert (c.x - cx) * bx + (c.z - cz) * bz == pytest.approx(seat), (name, tx, tz)
        # walked up to from the open side, the chest is the thing in front of you
        px, pz = c.x - bx * 1.4, c.z - bz * 1.4
        game.player.place(px, pz, math.atan2(bz, bx), world.map)
        assert world.focus() is c, (name, tx, tz)


def test_every_chest_in_the_verdant_hollow_stands_hard_against_a_wall():
    """None stands free or sideways to its wall, the Reed Islet's too, which has the stump of an old pier
    at its back. Open, its lid stops short of upright, so none of its inside is lost in the wall."""
    world = World(FakeGame(), "verdant_hollow")
    chests = [p for p in world.props if p.kind == "chest"]
    for c in chests:
        assert world.map.wall_behind(c.tx, c.tz, c.yaw) is not None, (c.tx, c.tz)
        gap = TileMap.TILE / 2 - FLUSH_SEAT
        style = c.props.get("model", "wood")
        (lo_x, _, _), _ = bounds.measure(lambda r, s=style: models.chest(r, False, s))
        assert -lo_x > gap - 0.03, (c.tx, c.tz)  # its back meets the stones
    assert models.CHEST_LID_FLUSH < math.pi / 2 < models.CHEST_LID
    (islet,) = [c for c in chests if c.props["item"] == "blue_moss"]
    (stump,) = [p for p in world.props if p.kind == "broken_pier"]
    assert (stump.tx, stump.tz) == (islet.tx, islet.tz - 1) and world.map[stump.tx, stump.tz].solid


@pytest.mark.parametrize("draw", [loom_dressing.curtain_bay, town_models.rampart_bay])
def test_no_buttress_or_column_swallows_a_chest_backed_onto_it(draw):
    """Every bay stands out of its wall no farther than `ramparts.DEPTH`, which a chest before it keeps."""
    for kind, depth in ramparts.DEPTH.items():
        for seed in range(3):

            def low(r, k=kind, s=seed):
                draw(r, seed=s, kind=k, height=6.6)

            gpu = bounds.BoundsGpu()
            low(Rig(gpu))
            assert max(x for x, y, _ in gpu.points if y < 0.7) <= depth + 0.011, (draw.__name__, kind)
    world = World(FakeGame(), "verdant_hollow")
    (chest,) = [p for p in world.props if p.kind == "chest" and (p.tx, p.tz) == (60, 31)]
    assert chest.z - 0.33 >= 31 * TileMap.TILE + ramparts.DEPTH["pier"] - 0.01  # the forecourt's last one


def test_props_wholly_behind_the_eye_are_not_drawn():
    from ashen_vault.render.world_view import BEHIND_MARGIN, behind_view

    assert behind_view(0.0, -(BEHIND_MARGIN + 0.1), 0.0, 1.0)
    assert not behind_view(0.0, -(BEHIND_MARGIN - 0.1), 0.0, 1.0)  # a wide model reaching past you
    assert not behind_view(5.0, 0.0, 0.0, 1.0)  # beside you, at the edge of a wide view


def test_harrowmere_windows_take_the_frame_of_the_wall_they_are_set_in():
    world = World(FakeGame(), "harrowmere")
    m = world.map
    tx, tz = next((tx, tz) for tx, tz, t in m.each_tile() if t.walkable and not m[tx - 1, tz].solid)
    assert m.wall_behind(tx, tz, 0.0) is None
    walls = {m.wall_behind(p.tx, p.tz, p.yaw).wall_tex for p in world.props if p.kind == "shutters"}
    assert walls == {
        "soot_ashlar",
        "stone_timber",
    }  # every window is backed by a wall, both kinds of house have them
