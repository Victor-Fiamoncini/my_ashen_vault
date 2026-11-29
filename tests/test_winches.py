"""The lift winches (`world/winches.py`): which lift each works, how its drum turns with the deck and
where its chain runs, headless on the prison's real map."""

import itertools
import math

import pytest

from ashen_vault.world import winches
from ashen_vault.world.terrain import Platform
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import World
from test_prison_world import FakeGame


@pytest.fixture(scope="module")
def prison():
    return World(FakeGame(), "abandoned_prison")


def _lift(x=0.0, z=0.0, deck=0.0, low=0.0, high=6.0):
    return Platform(kind="lift", x=x, z=z, deck=deck, low=low, high=high)


def test_a_winch_works_the_nearest_lift_in_reach():
    near, far = _lift(3.0, 0.0), _lift(0.0, 4.0)
    raft = Platform(kind="raft", x=0.5, z=0.0, deck=0.0)
    assert winches.serving([far, raft, near], 0.0, 0.0) is near
    assert winches.serving([_lift(winches.REACH + 0.1, 0.0)], 0.0, 0.0) is None


def test_the_drum_turns_with_the_deck_and_stands_still_with_it():
    pl = _lift()
    assert winches.drum_turn(pl) == 0.0
    assert winches.wound(pl) == 0.0
    pl.deck = 3.0
    rising = winches.drum_turn(pl)
    assert rising == pytest.approx(-3.0 / winches.DRUM_R)  # one turn winds 2 pi R of chain
    assert winches.wound(pl) == pytest.approx(0.5)
    assert winches.drum_turn(pl) == rising  # the deck at rest, the drum at rest
    pl.deck = 1.0
    assert winches.drum_turn(pl) > rising  # going down, it turns back the other way
    pl.deck = 6.0
    assert winches.wound(pl) == 1.0
    assert winches.wound(_lift(high=0.0)) == 0.0


def test_the_chain_slides_toward_the_drum_as_it_winds_in():
    pts = ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 1.0, 0.0))
    for fed in (0.0, 0.05, 0.3, 2.71):
        links = winches.chain_links(pts, fed)
        assert sum(math.dist(a, b) for a, b, _ in links) == pytest.approx(2.0)  # the whole run, no gaps
        for a, b, _ in links:  # each piece keeps to one run, turning no corner
            assert a[0] == pytest.approx(b[0]) or a[1] == pytest.approx(b[1])

    def first_joint(fed):  # the first join between links up the first run, and the link above it
        a, _b, i = next(link for link in winches.chain_links(pts, fed) if link[0][1] > 1e-6)
        return a[1], i

    y0, i0 = first_joint(0.0)
    y1, i1 = first_joint(0.05)
    assert y1 == pytest.approx(y0 - 0.05)  # the same link, drawn 5 cm nearer the drum
    assert i1 == i0
    _, i2 = first_joint(2 * winches.LINK)  # slid a whole pair of links: the turns match again
    assert i2 % 2 == i0 % 2


def test_every_prison_winch_works_a_lift_beside_it(prison):
    props = [p for p in prison.props if p.kind == "winch"]
    assert len(props) == 4
    for p in props:
        assert p.key in prison.winches, (p.tx, p.tz)
        pl, _ = prison.winches[p.key]
        assert math.hypot(pl.x - p.x, pl.z - p.z) <= winches.REACH
        assert prison.map.wall_yaw(p.tx, p.tz) == pytest.approx(p.yaw)  # its back to a wall


def test_a_winch_chain_runs_square_to_the_walls_from_its_drum_to_the_shaft_head(prison):
    m = prison.map
    reached = 0
    for p in (p for p in prison.props if p.kind == "winch"):
        pl, cable = prison.winches[p.key]
        pts = cable.points
        assert pts[0] == pytest.approx((winches.DRUM_X + winches.DRUM_R, winches.DRUM_Y, 0.0))
        assert pts[1][0] == pytest.approx(pts[0][0]) and pts[1][2] == pytest.approx(0.0)  # straight up
        for a, b in itertools.pairwise(pts):  # every run along one axis only
            assert sum(abs(q - s) > 1e-6 for q, s in zip(a, b, strict=True)) == 1
        ceil = m[p.tx, p.tz].ceil
        if cable.collar:  # up through the ceiling over the winch
            assert len(pts) == 2 and pts[-1][1] == pytest.approx(ceil - p.y)
            continue
        reached += 1
        head = winches.to_world(p.x, p.z, p.yaw, pts[-1][0], pts[-1][2])
        assert head == pytest.approx((pl.x, pl.z))
        run_y = winches.pulley_height(m, pl) - winches.SHEAVE_DROP
        assert all(q[1] + p.y == pytest.approx(run_y) for q in pts[1:])
        for a, b in itertools.pairwise(pts[1:]):  # through no wall, under every ceiling
            steps = 20
            for k in range(steps + 1):
                lx, lz = a[0] + (b[0] - a[0]) * k / steps, a[2] + (b[2] - a[2]) * k / steps
                wx, wz = winches.to_world(p.x, p.z, p.yaw, lx, lz)
                tile = m[TileMap.tile_coord(wx), TileMap.tile_coord(wz)]
                assert not tile.solid
                assert tile.ceil is None or tile.ceil >= run_y
    assert reached == 3  # the lower Warders' winch, under the floor above, runs up into the ceiling


def test_to_local_undoes_to_world():
    for yaw in (0.0, math.pi / 2, math.pi, -math.pi / 2, 0.4):
        wx, wz = winches.to_world(3.0, -2.0, yaw, 0.7, -1.3)
        assert winches.to_local(3.0, -2.0, yaw, wx, wz) == pytest.approx((0.7, -1.3))
    # the wall behind a prop is at its local -X: `TileMap.backed` puts it at (-cos yaw, -sin yaw)
    assert winches.to_world(0.0, 0.0, math.pi / 2, -1.0, 0.0) == pytest.approx((0.0, -1.0))


def test_a_circle_is_pushed_out_of_a_box_the_shortest_way():
    from ashen_vault.world import collision

    box = (0.0, 0.0, 2.0, 0.5)
    assert collision.out_of_box(1.0, 1.5, 0.4, box) == []  # clear of it
    x, z = collision.out_of_box(1.0, 0.7, 0.4, box)[0]  # pressing in from the open side
    assert (x, z) == (1.0, pytest.approx(0.9))


def test_a_winch_stands_against_its_wall_and_you_cant_walk_through_it(prison):
    by_tile = {(p.tx, p.tz): p for p in prison.props if p.kind == "winch"}
    assert len(prison.prop_boxes) == len(by_tile)
    for p in by_tile.values():
        x0, z0, x1, z1 = winches.footprint(p.x, p.z, p.yaw)
        assert x0 <= p.x <= x1 or z0 <= p.z <= z1  # the box runs along the wall through the prop's middle
        assert min(x1 - x0, z1 - z0) == pytest.approx(0.5)
        # The tile keeps room to pass in front of it.
        tx0, tz0 = p.tx * TileMap.TILE, p.tz * TileMap.TILE
        free = max(x0 - tx0, tx0 + TileMap.TILE - x1, z0 - tz0, tz0 + TileMap.TILE - z1)
        assert free >= 1.4
    # The winch in the corridor to the yard's lift: walked into, you are pushed back out of it.
    w = by_tile[(35, 27)]
    box = winches.footprint(w.x, w.z, w.yaw)
    player = prison.player
    player.x, player.z = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    player.y = prison.map.floor_at(player.x, player.z)
    prison._push_player_out_of_boxes()
    x0, z0, x1, z1 = box
    r = player.RADIUS
    assert not (x0 < player.x + r and player.x - r < x1 and z0 < player.z + r and player.z - r < z1)
