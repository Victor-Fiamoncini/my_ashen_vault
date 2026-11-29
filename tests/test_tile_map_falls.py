"""`TileMap.falls`: where a floor falls away to its neighbours'."""

from ashen_vault.world.map_loader import MapLoader

GRID = """[meta]
name = Falls
[legend]
# = wall tex=stone_brick
. = floor tex=flagstone h=0
h = floor tex=dirt h=1.8
s = floor tex=dirt h=0.4
[grid]
#####
#.h.#
#shh#
#####
"""


def test_a_floor_falls_to_lower_open_neighbours_round_it_but_not_to_walls_or_a_step():
    m = MapLoader(GRID, name="falls").parse()
    assert m.falls(2, 1, 0.6) == {(-1, 0): 1.8, (1, 0): 1.8, (-1, 1): 1.4}  # a wall above, a step below
    assert m.falls(1, 1, 0.6) == {}
    assert m.falls(1, 2, 0.6) == {}  # a 0.4 m step is no fall
