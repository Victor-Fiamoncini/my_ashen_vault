import glob
import math
import numbers
import os

import pytest

from ashen_vault import MAP_DIR, map_path
from ashen_vault.world import collision, gorge, terrain
from ashen_vault.world.hazards import CrumbleFloor
from ashen_vault.world.map_loader import MapError, MapLoader
from ashen_vault.world.tile_map import Tile, TileMap
from ashen_vault.world.world import BRIDGE_HINGE_DIR, LANDMARKS, bridge_runs
from conftest import ROOM


def test_parses_grid_and_meta(room):
    assert room.width == 6
    assert room.depth == 5
    assert room.meta["name"] == "Test Room"
    assert room.meta["start"] == [1.0, 1.0, 0.0]
    assert room[0, 0].solid
    assert room[3, 1].floor == pytest.approx(0.5)
    assert room[1, 3].liquid


def test_out_of_bounds_is_solid(room):
    assert room[-1, 2].solid
    assert room[99, 2].solid


def test_entity_markers_become_specs_on_default_floor(room):
    spec = room.entities[0]
    assert spec.kind == "bone_walker"
    assert (spec.tx, spec.tz) == (2, 2)
    assert spec.props["yaw"] == "90"
    assert room[2, 2].walkable


def test_unknown_tile_raises():
    bad = ROOM.replace("#..,^#", "#..?^#", 1)
    with pytest.raises(MapError):
        MapLoader(bad).parse()


def test_shipped_maps_load():
    paths = glob.glob(os.path.join(MAP_DIR, "*.map"))
    assert paths
    for path in paths:
        m = MapLoader.load_file(path)
        sx, sz = m.meta["start"][:2]
        assert m[int(sx), int(sz)].walkable, f"{path}: start tile must be walkable"
        torch = m.meta.get("torch", [0, 0, 0, 0])
        assert len(torch) == 4, f"{path}: torch is radius r g b"
        assert all(isinstance(v, numbers.Number) for v in torch), f"{path}: torch values must be numbers"


def test_walls_stop_movement(room):
    x, z = TileMap.center(1, 1)
    nx, _ = collision.move(room, x, z, -5.0, 0, radius=0.4)
    assert nx == pytest.approx(2.0 + 0.4, abs=0.01)


def test_small_step_is_climbable_but_tall_step_is_not(room):
    x, z = TileMap.center(2, 1)
    nx, _ = collision.move(room, x, z, 2.0, 0, radius=0.4)
    assert TileMap.tile_coord(nx) == 3, "should step up 0.5m"

    x, z = TileMap.center(3, 1)
    nx, _ = collision.move(room, x, z, 2.0, 0, radius=0.4)
    assert TileMap.tile_coord(nx + 0.4 - 0.01) == 3, "1.0m step blocks"


def test_water_blocks(room):
    x, z = TileMap.center(1, 2)
    _, nz = collision.move(room, x, z, 0, 2.0, radius=0.4)
    assert TileMap.tile_coord(nz) == 2


def test_dynamic_blocker(room):
    x, z = TileMap.center(1, 2)
    nx, _ = collision.move(room, x, z, 2.0, 0, radius=0.4, blocked=lambda tx, tz: tx == 2 and tz == 2)
    assert TileMap.tile_coord(nx) == 1


def test_line_of_sight(room):
    ax, az = TileMap.center(1, 1)
    bx, bz = TileMap.center(3, 2)
    assert collision.line_of_sight(room, ax, az, bx, bz)
    cx, cz = TileMap.center(1, 1)
    assert not collision.line_of_sight(room, cx, cz, cx, cz - 6)


def test_separate_pushes_apart():
    x, z = collision.separate(0.0, 0.0, 0.5, 0.5, 0.0, 0.5)
    assert x == pytest.approx(-0.5)
    assert z == pytest.approx(0.0)


STATIC_BLOCKERS = (
    *("barrel", "crate", "urn", "iron_maiden", "save_statue", "well", "npc"),
    *("altar", "table", "rack", "rubble", "cocoon", "frog_idol"),
    *("pillar", "sarcophagus", "headsman_block", "bonfire", "giant_mushroom"),
    *("anvil", "chimney", "gargoyle_statue", "forge_hearth", "quench_trough", "crucible", "impaler"),
    *("pew", "bed", "cupboard", "fence", "lamp_post", "tree"),
    *("banner_pole", "fountain", "bench", "hand_cart", "hay_wagon", "cargo", "flying_buttress"),
    *("gravestone", "cemetery_gate", "grave_lantern", "dead_cypress", "huge_rotten_tree"),
    *("moon_lamp", "veiled_statue", "silver_tree"),
    *("candelabra", "gate_statue", "vat", "dissecting_table", "specimen_cage", "lab_bench", "bookcase"),
    *("telescope", "mourning_statue", "broken_statue", "surgical_trolley", "drawers", "withered_bloom"),
    *("dry_fountain", "silk_guest", "silk_watchman", "great_loom", "counterweight", "cage"),
    *("specimen_tube", "gown_stand", "dress_form", "spinning_wheel", "cutting_table", "lyra_shrine"),
    *("loom_table", "loom_chair", "servant_bed", "servant_drawers", "servant_trunk", "wash_stand"),
    *("hollow_table", "hollow_chair"),
)


def _prison_reach(m, lifts):
    """Flood fill over the prison from its start (doors and gates count as open). Each lift in
    `lifts` links the landings at its two ends; a lift chained fast is just a hole in the floor."""
    solid = {(e.tx, e.tz) for e in m.entities if e.kind in STATIC_BLOCKERS}
    links = {}
    for p in lifts:
        sx, sz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        sides = [(sx + dx, sz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        ends = [
            [t for t in sides if not m[t].solid and abs(m[t].floor - h) <= collision.STEP_HEIGHT]
            for h in (p.low, p.high)
        ]
        assert all(ends), f"lift at {sx},{sz} needs a landing at each end"
        for a in ends[0]:
            links.setdefault(a, []).extend(ends[1])
        for b in ends[1]:
            links.setdefault(b, []).extend(ends[0])
    sx, sz = (int(v) for v in m.meta["start"][:2])
    seen = {(sx, sz)}
    todo = [(sx, sz)]
    while todo:
        tx, tz = todo.pop()
        steps = [(tx + 1, tz), (tx - 1, tz), (tx, tz + 1), (tx, tz - 1)]
        for nx, nz in steps + links.get((tx, tz), []):
            if (nx, nz) in seen or (nx, nz) in solid:
                continue
            ridden = (nx, nz) in links.get((tx, tz), [])
            if not ridden and (not collision.passable(m, nx, nz, m[tx, tz].floor) or m[nx, nz].pit):
                continue
            seen.add((nx, nz))
            todo.append((nx, nz))
    return seen


def _prison():
    m = MapLoader.load_file(os.path.join(MAP_DIR, "abandoned_prison.map"))
    for e in m.entities:  # crumbling floors start solid
        if e.kind == "crumble":
            m.set_override(
                (e.tx, e.tz), CrumbleFloor(e.tx, e.tz, float(e.props["floor"]), m[e.tx, e.tz]).solid_tile()
            )
    return m


def test_abandoned_prison_decor_never_cuts_off_anything():
    """Flood fill from the start (doors and gates count as open, lifts chained fast count as
    shut): every chest, door, lever, exit and the iron maiden must stay reachable, so no barrel
    plugs a corridor and no shortcut is ever needed."""
    m = _prison()
    lifts = [p for p in terrain.build_platforms(m) if p.kind == "lift"]
    seen = _prison_reach(m, [p for p in lifts if not p.locked])

    def touched(tx, tz):
        return any((tx + dx, tz + dz) in seen for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))

    kinds = ("chest", "door", "gate", "lever", "exit", "iron_maiden", "mimic", "barrel", "altar")
    targets = [e for e in m.entities if e.kind in kinds]
    assert {"iron_maiden", "mimic"} <= {e.kind for e in targets}
    for e in targets:
        assert touched(e.tx, e.tz), f"{e.kind} at {e.tx},{e.tz} is unreachable"
    # Both ends of every chained lift can be reached, so freeing it really is a shortcut.
    for p in lifts:
        sx, sz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        near = {(sx + dx, sz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))} & seen
        assert {round(m[t].floor, 1) for t in near} >= {p.low, p.high}, (sx, sz)


def test_abandoned_prison_lifts_join_its_two_floors():
    """The Spindle, the warders' lift and the Keepers' lift run free; the Warden's lift is the one
    shortcut, fastened at the top. Even with every door and gate open, the north yard and the upper
    east wing are cut off without the lifts."""
    m = _prison()
    lifts = [p for p in terrain.build_platforms(m) if p.kind == "lift"]
    assert len(lifts) == 4 and all(p.high - p.low == 6.0 for p in lifts)
    (locked,) = [p for p in lifts if p.locked]
    assert (TileMap.tile_coord(locked.x), TileMap.tile_coord(locked.z)) == (25, 11)
    (west_lever,) = _spec(m, "lever", id="west_cells")
    (altar,) = [s for s in m.entities if s.kind == "altar"]
    no_lifts = _prison_reach(m, [])
    assert not _near(no_lifts, west_lever) and not _near(no_lifts, altar)
    free = _prison_reach(m, [p for p in lifts if not p.locked])
    assert _near(free, west_lever) and _near(free, altar)


def test_abandoned_prison_lies_on_two_floors_round_a_well_open_to_its_vault():
    """Nearly every tile is on the lower floor (h 0) or the upper (h 6), a stair and a few heaps of
    fallen masonry between. The Well's yards and galleries have no ceiling, only the rock vault far
    above, and wherever the upper floor looks down into a yard a low rail stands at its edge, or a
    heap of masonry breaks the fall."""
    m = _prison()
    assert float(m.meta["vault"]) >= 20
    floors = [m[x, z].floor for x in range(m.width) for z in range(m.depth) if m[x, z].walkable]
    assert sum(f in (0.0, 6.0) for f in floors) >= 0.9 * len(floors)
    yard = m[22, 20]
    assert yard.floor == 0.0 and yard.ceil is None
    for x in range(1, m.width - 1):
        for z in range(1, m.depth - 1):
            t = m[x, z]
            if not (t.walkable and t.floor == 6.0 and t.ceil is None):
                continue
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = m[x + dx, z + dz]
                if n.walkable and not n.chasm:  # a cage's shaft is the only bare drop
                    assert n.floor >= 6.0 - 2.4, (x, z, x + dx, z + dz)
            rails = [m[x + dx, z + dz] for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            for r in rails:
                if r.solid and r.thin:
                    assert r.top == 7.0  # a rail a metre high, never a wall


def _near(seen, e):
    return any((e.tx + dx, e.tz + dz) in seen for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def test_abandoned_prison_opens_in_order_from_the_gaol_shaft_to_the_wardens_door():
    """You climb down the iron stair into the gaol's shaft, come in through the breach to the gatehouse,
    go down to the yards and through the Spindle's cage to the north yard, raise the West Range's bars
    for the Cell Key, open the Warders' Quarters with it and ride their lift up to Brother Marrow's
    gallery and the chapel, where the Warden's Key lies on the altar. Only the Warden's lift goes on
    down to the antechamber and the great door; its lever and the walk gate's are shortcuts back."""
    m = _prison()
    sx, sz = (int(v) for v in m.meta["start"][:2])
    shaft = m[sx, sz]
    assert shaft.ceil - shaft.floor >= 5 and shaft.dark == 0  # the Breach, its roof over the stair's hatch
    (stair,) = _spec(m, "exit", map="harrowmere")
    assert stair.props["model"] == "iron_stair" and abs(stair.tx - sx) + abs(stair.tz - sz) == 1
    (cell_key,) = _spec(m, "chest", item="cell_key")
    (quarters,) = _spec(m, "door", key="cell_key")
    (boss,) = _spec(m, "door", key="warden_key")
    (altar,) = [s for s in m.entities if s.kind == "altar"]
    west = [(s.tx, s.tz) for s in _spec(m, "gate", lever="west_cells")]
    assert len(west) >= 4
    (west_lever,) = _spec(m, "lever", id="west_cells")
    (north_lever,) = _spec(m, "lever", id="north_lever")
    (walk_lever,) = _spec(m, "lever", id="walk_gate")
    (cell_lever,) = _spec(m, "lever", id="marrow_cell")
    (marrow,) = _spec(m, "npc", id="marrow")
    (marrow_gate,) = _spec(m, "gate", lever="marrow_cell")
    (north_gate,) = _spec(m, "gate", lever="north_lever")
    (walk_gate,) = _spec(m, "gate", lever="walk_gate")

    # Doors with no key and no boss open to anyone: the Keepers' Walk's cell door, the chapel's door.
    free = [(s.tx, s.tz) for s in m.entities if s.kind == "door" and not {"key", "boss"} & set(s.props)]
    start = _reachable(m, (sx, sz), open_tiles=free)
    assert _near(start, west_lever) and not _near(start, cell_key)  # behind the west cells' bars
    assert not _near(start, walk_lever) and not _near(start, marrow_gate)
    cells = _reachable(m, (sx, sz), open_tiles=[*free, *west])
    assert _near(cells, cell_key) and not _near(cells, cell_lever) and not _near(cells, altar)
    warders = _reachable(m, (sx, sz), open_tiles=[*free, *west, (quarters.tx, quarters.tz)])
    assert _near(warders, cell_lever) and _near(warders, marrow_gate)  # spoken to through his bars
    assert _near(warders, walk_lever) and _near(warders, altar) and altar.props["item"] == "warden_key"
    assert not _near(warders, north_lever) and (boss.tx, boss.tz) not in warders
    down = _reachable(m, (sx, sz), open_tiles=[*free, *west, (quarters.tx, quarters.tz)], shortcuts=True)
    assert _near(down, north_lever) and _near(down, boss)
    # Both gates open from the far side only: each lever stands beyond its gate from the start.
    assert _near(_reachable(m, (sx, sz), open_tiles=[*free, (walk_gate.tx, walk_gate.tz)]), altar)
    assert _near(down, north_gate) and not _near(start, north_lever)
    assert (marrow.tx, marrow.tz) == (marrow_gate.tx + 1, marrow_gate.tz)  # right behind his cell's bars
    assert float(marrow.props["reach"]) >= 3.3


def test_abandoned_prison_is_dark_but_for_its_lights():
    """The cell block's aisles lose most of the little light there is; the chapel and the shaft don't."""
    m = _prison()
    assert sum(m.meta["ambient"]) < 0.25
    (cell_door,) = [d for d in _spec(m, "door", model="cell") if (d.tx, d.tz) == (15, 15)]  # Keepers' Walk
    assert m[cell_door.tx - 1, cell_door.tz].dark >= 0.4
    (altar,) = [s for s in m.entities if s.kind == "altar"]
    assert m[altar.tx - 1, altar.tz].dark == 0


def test_wall_yaw_faces_out_of_the_nearest_wall(room):
    assert room.wall_yaw(1, 2) == pytest.approx(0.0)  # wall to the west: face east
    assert room.wall_yaw(4, 2) == pytest.approx(math.pi)  # wall to the east
    assert room.wall_yaw(2, 1) == pytest.approx(math.pi / 2)  # wall to the north
    assert room.wall_yaw(2, 3) == pytest.approx(-math.pi / 2)  # wall to the south
    assert room.wall_yaw(2, 2) is None  # the middle of the room touches no wall


def test_open_facing_turns_away_from_walls(room):
    # (1,1) is the room's NW corner: east runs 3 tiles to the raised step, south 2.
    assert room.open_facing(1, 1) == pytest.approx(0.0)
    m = MapLoader(ROOM.replace("#..,^#", "#.####", 1)).parse()
    assert m.open_facing(1, 1) == pytest.approx(math.pi / 2)  # only south is open


def test_open_facing_ignores_pits():
    text = ROOM.replace("^ = floor h=1.5 ceil=3", "^ = floor h=-3 ceil=3 pit").replace("#..,^#", "#.^^^#", 1)
    m = MapLoader(text).parse()
    assert m[2, 1].pit
    assert m.open_facing(1, 1) == pytest.approx(math.pi / 2)


def test_overrides_swap_and_restore_tiles(room):
    original = room[2, 1]
    stand_in = Tile(walkable=True, floor=2.5)
    room.set_override((2, 1), stand_in)
    assert room[2, 1] is stand_in
    assert room.floor_at(*TileMap.center(2, 1)) == pytest.approx(2.5)
    room.set_override((2, 1), None)
    assert room[2, 1] is original


def _spec(m, kind, **props):
    return [s for s in m.entities if s.kind == kind and all(s.props.get(k) == v for k, v in props.items())]


def test_harrowmere_every_villager_shop_and_road_is_reachable_from_the_cemetery_gate():
    """From the cemetery's gate, where the Ashen come into town, you can walk to every villager, the
    shrine, the gaol's grate, the cave trail, the north gate and the throne; the cathedral stands on its
    hill above the square."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    sx, sz = (int(v) for v in m.meta["start"][:2])
    (gate,) = _spec(m, "cemetery_gate")
    assert (gate.tx + 1, gate.tz) == (sx, sz) and m[gate.tx - 1, gate.tz].solid  # in the wall, behind you
    reach = _reachable(m, (sx, sz))
    beside = ((1, 0), (-1, 0), (0, 1), (0, -1))
    ids = set()
    for s in m.entities:
        if s.kind in ("npc", "save_statue", "exit"):
            ids.add(s.props.get("id"))
            assert any((s.tx + dx, s.tz + dz) in reach for dx, dz in beside), (s.kind, s.props, s.tx, s.tz)
    assert {
        "odrin",
        "pell",
        "hollis",
        "maeve",
        "corvane",
        "brannoc",
        "garrick",
        "tamsin",
        "ilse",
        "wren",
        "aldous",
        "tobin",
        "fenn",
        "reyna",
        "wynn",
        *("hedda", "aubrey", "lisbet", "osric", "merrit", "tilde", "barnaby", "ottilie", "hamund", "sefa"),
        *("jorun", "cobb", "berthe"),
    } <= ids
    (throne,) = _spec(m, "npc", id="enthroned")
    (bell,) = _spec(m, "silent_bell")
    assert m[throne.tx, throne.tz].floor >= m[bell.tx, bell.tz - 2].floor + 2.0  # up on the hill
    assert all(s.props.get("span") for s in _spec(m, "roof"))  # no flat-topped boxes left
    assert len(_spec(m, "roof")) >= 12  # the cathedral's, the six shops and halls, and the five homes


def test_every_harrowmere_gate_has_a_watchman_beside_it():
    """The north road's gate, the cemetery's gate, the Vesper Gate and the gap in the east wall each
    have one of the town watch standing by them."""
    from ashen_vault import dialogue

    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    watch = [(s.tx, s.tz) for s in _spec(m, "npc") if s.props.get("id") in dialogue.WATCH]
    (north,) = _spec(m, "exit", model="road_gate")
    (cemetery,) = _spec(m, "cemetery_gate")
    (vesper,) = _spec(m, "exit", model="vesper_gate")
    gap = next((46, z) for z in range(m.depth) if m[46, z].walkable)  # the east wall runs down x=46
    for gx, gz in ((north.tx, north.tz), (cemetery.tx, cemetery.tz), (vesper.tx, vesper.tz), gap):
        assert any(abs(gx - x) + abs(gz - z) <= 3 for x, z in watch), (gx, gz)


def test_harrowmere_wall_is_towered_and_its_houses_turreted():
    """Round towers stand in the town wall, at its corners and along it, never beside a way out;
    turrets sit on the houses' walls; the houses' roofs and turrets are of clay tile, and only the
    cathedral's too, all of one old oxblood tile."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    towers = {(s.tx, s.tz) for s in _spec(m, "wall_tower")}
    assert all(m[x, z].solid for x, z in towers)
    ways = [(s.tx, s.tz) for s in m.entities if s.kind in ("exit", "cemetery_gate")]
    gap = next((46, z) for z in range(m.depth) if m[46, z].walkable)
    for x, z in towers:
        assert all(abs(x - gx) + abs(z - gz) > 2 for gx, gz in [*ways, gap]), (x, z)
    assert {(0, 0), (46, 0)} <= towers and len(towers) >= 10
    turrets = _spec(m, "roof_turret")
    assert len(turrets) >= 5 and all(m[s.tx, s.tz].thin for s in turrets)
    assert all(s.props.get("roof_tex") == "clay_tile" for s in turrets)
    roofs = _spec(m, "roof")
    assert {s.props["wall"] for s in roofs} == {"soot_ashlar", "timber"}  # the town's one stone, or timbering
    assert all(s.props["tex"] == "clay_tile" for s in roofs)  # one dark red over the whole town
    signs = {s.props["emblem"]: s for s in _spec(m, "shop_sign")}
    for keeper, emblem in (
        ("brannoc", "anvil"),
        ("pell", "scroll"),
        ("tamsin", "flask"),
        ("corvane", "blades"),
    ):
        (npc,) = _spec(m, "npc", id=keeper)  # each shop's sign hangs by its keeper's house
        assert abs(signs[emblem].tx - npc.tx) + abs(signs[emblem].tz - npc.tz) <= 8, keeper


def test_every_harrowmere_turret_is_seated_on_a_corner_of_its_house():
    """A roof turret is corbelled out of a house's corner: its tile is an L of two walls, its `shift`
    leans out toward the corner those walls turn round (both its faces open to the sky), its axis stands
    on the slab there and its drum rests on both arms of the L. A turret on the end of a lone wall (the
    forge's open front) hangs in the air."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    for s in _spec(m, "roof_turret"):
        dx, dz = (float(v) for v in s.props["shift"].split(","))
        sx, sz = (1 if dx > 0 else -1), (1 if dz > 0 else -1)
        where = (s.tx, s.tz)
        assert m[s.tx - sx, s.tz].solid and m[s.tx, s.tz - sz].solid, where  # the L's two arms
        for nb in ((s.tx + sx, s.tz), (s.tx, s.tz + sz)):
            assert not m[nb].solid and m[nb].open_sky, where  # the outer corner, open to the sky
        cx, cz = TileMap.center(s.tx, s.tz)
        x, z = cx + dx, cz + dz
        slabs = m.layout(s.tx, s.tz).boxes()
        assert any(x0 <= x <= x1 and z0 <= z <= z1 for x0, z0, x1, z1 in slabs), where
        radius = float(s.props.get("radius", "0.9"))
        for ax, az in ((-sx * radius, 0), (0, -sz * radius)):  # the drum reaches back over each arm
            px, pz = x + ax, z + az
            assert any(x0 <= px <= x1 and z0 <= pz <= z1 for x0, z0, x1, z1 in slabs), where


def test_harrowmeres_cathedral_rises_up_a_grand_stair_to_a_great_door_three_tiles_wide():
    """The cathedral stands on its terrace at the top of the town, its great door opening three tiles wide
    on a porch that faces south; the grand stair runs straight down from the porch to the plaza and the
    bell, a step at a time, between cheek walls whose tops step down with it; and its floor is marble."""
    m = MapLoader.load_file(map_path("harrowmere"))
    (portal,) = _spec(m, "cathedral_portal")
    assert portal.props["yaw"] == "90"  # facing south, down onto the plaza
    for dx in (-1, 0, 1):
        tile = m[portal.tx + dx, portal.tz]
        assert not tile.solid and tile.ceil is not None and tile.floor_tex == "cathedral_floor", dx
    for side in (-2, 2):
        assert m[portal.tx + side, portal.tz].solid  # walled either side of the doorway
    porch = m[portal.tx, portal.tz + 1].floor
    (stair,) = _spec(m, "grand_stair")
    run, rise = int(stair.props["run"]), float(stair.props.get("rise", "0.4"))
    assert stair.tx == portal.tx and stair.props["yaw"] == "90"  # on the door's axis, coming down from it
    for tz in range(portal.tz + 1, stair.tz):  # across the porch before it
        assert all(m[portal.tx + dx, tz].floor == porch for dx in (-1, 0, 1)), tz
    for i in range(run):
        for dx in (-1, 0, 1):
            tile = m[stair.tx + dx, stair.tz + i]
            assert tile.floor == pytest.approx(porch - (i + 1) * rise), (i, dx)
        for side in (-2, 2):  # a cheek wall, its top the floor of the stair tile above it
            cheek = m[stair.tx + side, stair.tz + i]
            assert cheek.solid and cheek.top == pytest.approx(porch - i * rise), (i, side)
    foot = (stair.tx, stair.tz + run)
    assert m[foot].floor == pytest.approx(0) and m[foot].floor_tex == "flagstone"  # the plaza at its foot
    (bell,) = _spec(m, "silent_bell")
    assert bell.tx == stair.tx and bell.tz > foot[1]  # straight down the stair to the bell
    reach = _reachable(m, foot)
    assert (portal.tx, portal.tz) in reach and (portal.tx, portal.tz - 1) in reach  # up into the nave


def test_every_harrowmere_house_roof_covers_a_house_with_someone_living_in_it():
    """No empty houses: each roof (on its building's north-west corner, `span` tiles across) covers a
    roofed room where one of the townsfolk stands."""
    m = MapLoader.load_file(map_path("harrowmere"))
    npcs = _spec(m, "npc")
    for roof in _spec(m, "roof"):
        w, d = (int(v) for v in roof.props["span"].split(","))
        inside = [
            s
            for s in npcs
            if roof.tx <= s.tx < roof.tx + w
            and roof.tz <= s.tz < roof.tz + d
            and m[s.tx, s.tz].ceil is not None
        ]
        assert inside, (roof.tx, roof.tz)


def test_the_gaol_grate_and_the_prisons_iron_stair_lead_to_each_other():
    """The barred pit in the gaol yard drops you at the foot of the prison's iron stair; the stair climbs
    back up to stand you in the yard beside the grate. The yard is walled, its one gate opening on the
    west avenue, and Hollis keeps it."""
    town, prison = MapLoader.load_file(map_path("harrowmere")), _prison()
    (grate,) = _spec(town, "exit", map="abandoned_prison")
    (ladder,) = _spec(prison, "exit", map="harrowmere")
    assert grate.props["model"] == "gaol_grate" and ladder.props["model"] == "iron_stair"
    tx, tz = (int(v) for v in grate.props["at"].split(",")[:2])
    assert prison[tx, tz].walkable and abs(tx - ladder.tx) + abs(tz - ladder.tz) == 1
    bx, bz = (int(v) for v in ladder.props["at"].split(",")[:2])
    assert abs(bx - grate.tx) + abs(bz - grate.tz) == 1
    start = tuple(int(v) for v in town.meta["start"][:2])
    assert (bx, bz) in _reachable(town, start)
    ring = [
        (grate.tx + dx, grate.tz + dz)
        for dx in range(-2, 3)
        for dz in range(-2, 3)
        if 2 in (abs(dx), abs(dz))
    ]
    gates = [t for t in ring if not town[t].solid]
    assert len(gates) == 1 and town[gates[0]].walkable  # walled round, but for its gate
    (hollis,) = _spec(town, "npc", id="hollis")
    assert abs(hollis.tx - grate.tx) + abs(hollis.tz - grate.tz) <= 2
    (bell,) = _spec(town, "silent_bell")
    assert grate.tx < bell.tx  # on the town's west side


def test_harrowmere_lies_flat_but_for_the_cathedral_and_no_step_is_too_tall():
    """The town lies flat inside its walls, kerbs and doorsteps aside; only the cathedral stands up on its
    terrace, two metres over the plaza, reached by the grand stair half a metre a tile. Wherever two
    walkable tiles meet, the step between them is one a walker can take. The sea gate's arch spans the
    south street between two walls."""
    m = MapLoader.load_file(map_path("harrowmere"))
    reach = _reachable(m, tuple(int(v) for v in m.meta["start"][:2]))
    heights = {round(m[t].floor, 2) for t in reach}
    assert {0.0, 0.15, 0.5, 1.0, 1.5, 2.0} <= heights
    (portal,) = _spec(m, "cathedral_portal")
    for tx, tz in reach:
        if m[tx, tz].floor > 0.2:  # up on the terrace or its stair, north of the plaza
            assert abs(tx - portal.tx) <= 7 and tz <= portal.tz + 5, (tx, tz)
    for ax, az in reach:
        for nx, nz in ((ax + 1, az), (ax, az + 1)):
            if (nx, nz) in reach:
                assert abs(m[ax, az].floor - m[nx, nz].floor) <= collision.STEP_HEIGHT + 0.01, (ax, az)
    (arch,) = _spec(m, "street_arch")
    assert m[arch.tx, arch.tz - 1].walkable and m[arch.tx, arch.tz + 1].walkable  # a way through the wall
    w = int(arch.props["width"])
    across = (0, 1) if arch.props["yaw"] == "0" else (1, 0)
    for side in (-1, 1):
        k = side * (w + 1) // 2
        assert m[arch.tx + across[0] * k, arch.tz + across[1] * k].solid, (arch.tx, arch.tz)
    assert all(
        (arch.tx + across[0] * i, arch.tz + across[1] * i) in reach for i in range(-(w // 2), w // 2 + 1)
    )


def test_the_grate_behind_the_founders_chapel_stands_in_the_middle_of_its_lane():
    """The lane between the chapel's south wall and the town wall is two tiles wide, so its sewer grate
    is shifted onto the line between them (`exit shift=`): equally far from either wall, and still taken
    from whichever row of the lane you stand in."""
    from ashen_vault.world.world import World
    from test_prison_world import FakeGame

    game = FakeGame()
    world = World(game, "harrowmere")
    (grate,) = [p for p in world.props if p.kind == "exit" and p.props.get("at") == "3,39,-90"]
    tx = grate.tx
    north = next(z for z in range(grate.tz, -1, -1) if world.map[tx, z].solid)
    south = next(z for z in range(grate.tz, world.map.depth) if world.map[tx, z].solid)
    assert south - north - 1 == 2  # a lane two tiles wide
    assert grate.z == pytest.approx(((north + 1) * TileMap.TILE + south * TileMap.TILE) / 2)
    for z in range(north + 1, south):  # from the next tile east along the lane, in either row, facing west
        x, z_mid = TileMap.center(tx + 1, z)
        game.player.place(x, z_mid, math.pi, world.map)
        assert world.focus() is grate


def test_harrowmere_is_laid_out_as_its_plan_has_it():
    """A walled square of a town, one gate to each road: the north road's in the north wall's west end and
    the Vesper Gate in its east end, the cemetery's in the west wall, the trail's in the east wall and
    the sea gate in the south wall, onto the quay. The plaza and its bell lie at the heart of town, the
    cathedral north of it, the craftsmen and the watch west of it, the traders east of it, and the
    neighbourhood's homes south-east. A sewer grate stands in each corner."""
    m = MapLoader.load_file(map_path("harrowmere"))
    (bell,) = _spec(m, "silent_bell")
    x0, x1 = 0, 46  # the town wall's west and east sides
    assert all(m[x0, z].solid or m[x0 + 1, z].walkable for z in range(m.depth))
    assert abs(bell.tx - (x0 + x1) / 2) <= 1  # at the middle of the town
    (north,) = _spec(m, "exit", map="cinderhold")
    (vesper,) = _spec(m, "exit", map="vesperholm")
    assert north.tz == vesper.tz == 1 and north.tx < bell.tx - 8 and vesper.tx > bell.tx + 8
    (cemetery,) = _spec(m, "cemetery_gate")
    assert cemetery.tx == x0 + 1 and abs(cemetery.tz - bell.tz) <= 2
    gap = [z for z in range(m.depth) if m[x1, z].walkable]
    assert gap and all(abs(z - bell.tz) <= 2 for z in gap)  # the east gate, level with the bell
    sea = [x for x in range(x0, x1) if m[x, 41].walkable]
    assert sea and all(abs(x - bell.tx) <= 1 for x in sea) and m[bell.tx, 42].walkable
    (portal,) = _spec(m, "cathedral_portal")
    assert portal.tx == bell.tx and portal.tz < bell.tz
    east, west = {"pell", "tamsin"}, {"corvane", "brannoc", "garrick", "hollis"}
    homes = {"tilde", "barnaby", "ottilie", "hamund", "sefa"}
    for s in _spec(m, "npc"):
        npc = s.props["id"]
        if npc in east:
            assert s.tx > bell.tx + 6, npc
        if npc in west:
            assert s.tx < bell.tx - 6, npc
        if npc in homes:
            assert s.tx > bell.tx and s.tz > bell.tz and m[s.tx, s.tz].ceil is not None, npc
    grates = _spec(m, "exit", map="harrow_sewers")
    corners = {(s.tx < bell.tx, s.tz < bell.tz) for s in grates}
    assert len(grates) == 4 and len(corners) == 4
    assert all(min(s.tx - x0, x1 - s.tx) <= 3 and min(s.tz, 41 - s.tz) <= 4 for s in grates)
    (maeve,) = _spec(m, "npc", id="maeve")
    assert m[maeve.tx, maeve.tz].floor_tex == "wood_plank" and maeve.tz > 41  # out on the pier


def test_harrowmere_has_the_jungle_cave():
    """The jungle is reached by the Green Trail out of the town's east gate, ending at a cave mouth at
    the far east of the map (the Verdant Hollow's way home lands in front of it, at 104,22)."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    assert m.width == 107
    (exit_,) = _spec(m, "exit", map="verdant_hollow")
    assert exit_.props["model"] == "cave_mouth"
    assert (exit_.tx, exit_.tz) == (105, 22)
    assert m[exit_.tx, exit_.tz].walkable and m[exit_.tx, exit_.tz].floor_tex == "rough_stone"
    assert m[exit_.tx + 1, exit_.tz].solid  # rock behind the mouth
    assert m[exit_.tx - 1, exit_.tz].walkable  # the trail in front of it
    sx, sz = (int(v) for v in m.meta["start"][:2])
    assert (exit_.tx - 1, exit_.tz) in _reachable(m, (sx, sz))
    assert not _spec(m, "exit", model="vine_door")  # the overgrown house is shut


def _green_trail(m):
    """The Green Trail's parts, west to east: the gap in the east wall, the road's tiles, the hedgerow's,
    the stream's and its log, the gorge's and the cave mouth's."""
    (exit_,) = _spec(m, "exit", map="verdant_hollow")
    gap = [(46, z) for z in range(m.depth) if m[46, z].walkable]  # the east wall runs down x=46
    tiles = [(tx, tz) for tx, tz, tile in m.each_tile() if tx > 46 and tile.walkable]
    stream = {t for t in tiles if m[t].floor_tex == "rapids"}
    ford = min(tx for tx, _ in stream)
    return {
        "exit": exit_,
        "gap": gap,
        "road": {t for t in tiles if m[t].floor_tex == "dirt_path"},
        "hedge": {t for t in tiles if m[t].floor_tex == "jungle_floor" and t[0] < ford},
        "stream": stream,
        "log": {t for t in tiles if m[t].floor_tex == "bark"},
        "gorge": {t for t in tiles if m[t].floor_tex == "jungle_floor" and m[t].dark >= 0.4},
        "cave": {t for t in tiles if m[t].floor_tex == "rough_stone"},
    }


def test_the_green_trail_runs_from_the_road_through_the_hedgerow_and_the_ford_to_the_gorge():
    """Out of the east gate the Carters' Road runs under the open dusk; then the Hedgerow winds on, a
    corridor never more than two tiles across, hedged in by vines as the canopy closes over it; the
    Greenwater Ford's stream crosses the way north to south, wadeable but with a current, a fallen log
    over it; and the Gorge, tall cliffs either side under the darkest canopy, closes in to the cave
    mouth, so the light fails on the way."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    trail = _green_trail(m)
    exit_ = trail["exit"]
    road, hedge = trail["road"], trail["hedge"]
    assert all((x + 1, z) in road for x, z in trail["gap"])  # the road starts at the gate
    assert len({x for x, _ in road}) >= 12 and all(m[t].open_sky for t in road)  # a long road, open sky
    assert all(m[t].dark == 0 for t in road)
    trees = [s for s in _spec(m, "tree") if 47 <= s.tx <= 59 and 20 <= s.tz <= 24]
    assert len(trees) >= 4 and all(s.props["kind"] == "dead" for s in trees)  # dead trees by the road
    assert _spec(m, "milestone")
    # The hedgerow: a winding corridor, hedged in, darkening under the canopy.
    assert len({x for x, _ in hedge}) >= 14
    for tx, tz in hedge:  # no open clearing: no 3x3 block of it anywhere
        assert not all((tx + dx, tz + dz) in hedge for dx in range(3) for dz in range(3)), (tx, tz)
    assert len({z for _, z in hedge}) >= 5  # it winds north and south, not straight along a row
    roofed = [t for t in hedge if not m[t].open_sky]
    assert len(roofed) > len(hedge) * 0.8  # under the canopy but for its mouth
    assert all(m[t].ceil_tex == "canopy" and m[t].dark > 0 for t in roofed)
    walls = {m[x + dx, z + dz].wall_tex for x, z in hedge for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    assert "vine_wall" in walls
    hint, *_ = lanes = _spec(m, "hint", text="Words cut deep in the waystone:|Fire answers the green.")
    assert len(lanes) == 2  # across both lanes of the way
    assert any(
        "carved" in s.props and abs(s.tx - hint.tx) + abs(s.tz - hint.tz) <= 2 for s in _spec(m, "milestone")
    )
    # The ford: a stream right across the way, with a current, and a log to cross it dry.
    stream = trail["stream"]
    assert all(m[t].flow and m[t].slow < 1 for t in stream)
    trail_row = {z for _, z in trail["log"]}
    assert min(z for _, z in stream) < min(trail_row) and max(z for _, z in stream) > max(trail_row)
    for lx, lz in trail["log"]:
        assert m[lx, lz].floor > m[lx, lz + 1].floor  # standing over the water beside it
    near = (exit_.tx - 1, exit_.tz)
    sx, sz = trail["gap"][0]
    dry = _reachable(m, (sx, sz), avoid=stream)
    assert near in dry  # crossed dry, over the log
    assert near in _reachable(m, (sx, sz), avoid=trail["log"])  # or waded
    # The gorge and the cave: cliffs close in, the darkest of it at the cave.
    gorge = trail["gorge"]
    assert len({x for x, _ in gorge}) >= 8
    cliffs = [m[x, z + dz] for x, z in gorge for dz in (-1, 1) if m[x, z + dz].solid]
    assert cliffs and all(c.wall_tex == "cliff_rock" for c in cliffs)
    assert max(c.top for c in cliffs) > max(m[x, z + dz].top or 0 for x, z in hedge for dz in (-1, 1))
    assert any(s.kind == "shelf_fungus" and (s.tx, s.tz) in gorge for s in m.entities)
    darks = [m[t].dark for t in hedge]
    assert min(m[t].dark for t in gorge) > max(darks) > min(darks)  # darker toward the cave...
    assert max(m[t].dark for t in trail["cave"]) > min(m[t].dark for t in gorge)  # ...darkest in its mouth
    assert len(_spec(m, "withered_bloom")) >= 1


def test_the_green_trails_side_areas_and_all_its_way_lie_open_from_the_town():
    """Every tile of the Green Trail is walked to from the cemetery's gate. Off the way lie two side
    areas, each with a chest: the dead orchard north of the road, behind its field wall, and the
    Trappers' Rest south of the trail past the ford, where Sorrel sits by his fire in a log hut whose roof fell in.
    Neither lies on the way from the gate to the cave."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    trail = _green_trail(m)
    start = tuple(int(v) for v in m.meta["start"][:2])
    reach = _reachable(m, start)
    for part in ("road", "hedge", "stream", "log", "gorge", "cave"):
        assert trail[part] <= reach, part
    beside = ((1, 0), (-1, 0), (0, 1), (0, -1))
    (orchard,) = _spec(m, "chest", item="bitter_root")
    (rest,) = _spec(m, "chest", item="red_tonic")
    (sorrel,) = _spec(m, "npc", id="sorrel")
    for s in (orchard, rest, sorrel):
        assert any((s.tx + dx, s.tz + dz) in reach for dx, dz in beside), (s.kind, s.props)
    assert orchard.tz < min(z for _, z in trail["road"]) and orchard.tx < min(x for x, _ in trail["hedge"])
    trees = [s for s in _spec(m, "tree") if abs(s.tx - orchard.tx) <= 6 and s.tz < orchard.tz + 5]
    assert len(trees) >= 6  # its rows of dead trees
    ford = min(x for x, _ in trail["stream"])
    assert rest.tx > ford and sorrel.tx > ford and rest.tz > max(z for _, z in trail["log"]) + 2
    assert m[sorrel.tx, sorrel.tz].ceil_tex == "canopy"  # its roof fell in, the green grown over it
    assert any(s.kind == "bonfire" and abs(s.tx - sorrel.tx) + abs(s.tz - sorrel.tz) == 1 for s in m.entities)
    # The shortest way from the gate to the cave passes neither side area by.
    exit_ = trail["exit"]
    goal = (exit_.tx - 1, exit_.tz)
    prev, todo = {trail["gap"][0]: None}, [trail["gap"][0]]
    for x, z in todo:  # breadth first, over the tiles you can reach
        for dx, dz in beside:
            n = (x + dx, z + dz)
            if n in reach and n not in prev:
                prev[n] = (x, z)
                todo.append(n)
    way, t = set(), goal
    while t is not None:
        way.add(t)
        t = prev[t]
    for s in (orchard, rest, sorrel):
        assert min(abs(s.tx - x) + abs(s.tz - z) for x, z in way) >= 3, (s.kind, s.props)


def test_verdant_hollow_loads_with_start_exit_boss_and_enemies():
    m = MapLoader.load_file(os.path.join(MAP_DIR, "verdant_hollow.map"))
    assert m.meta["name"] == "The Verdant Hollow"
    assert (m.width, m.depth) == (64, 94)
    sx, sz = (int(v) for v in m.meta["start"][:2])
    assert m[sx, sz].walkable
    (back,) = _spec(m, "exit", map="harrowmere")
    assert (back.tx, back.tz) == (sx + 1, sz)  # you arrive just inside the cave mouth
    tx, tz, _ = (int(v) for v in back.props["at"].split(","))
    town = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    assert town[tx, tz].walkable
    (cave,) = _spec(town, "exit", map="verdant_hollow")
    assert (tx, tz) == (cave.tx - 1, cave.tz)  # lands in front of the cave
    assert [int(v) for v in cave.props["at"].split(",")[:3]] == [sx, sz, 180]  # facing west, into Mossmouth
    kinds = [s.kind for s in m.entities]
    assert kinds.count("loom_mother") == 1 and kinds.count("save_statue") == 1
    assert "snare_bloom" in kinds and "bark_husk" in kinds and "mire_slime" in kinds
    # The boss door needs a key that a chest on the map provides.
    keys = {s.props["key"] for s in m.entities if s.kind == "door" and s.props.get("key")}
    chest_items = {s.props.get("item") for s in m.entities if s.kind == "chest"}
    assert keys and keys <= chest_items
    # Its weapons are still to be found: the hammer in a chest, the flamberge on a stump in wait.
    assert "great_iron_hammer" in chest_items
    assert _spec(m, "stump_mimic", item="flamberge")


def _walker(m, open_tiles=(), shortcuts=False, avoid=()):
    """How a walker gets about `m`: (blocked tiles, moves), where `moves(tile)` lists the tiles one step
    or one lift ride away, honoring step heights; doors count as closed unless listed. Fixed platforms
    (planks, ledges, floorboards, bridges) count as footing at their deck height. Locked platforms
    (shortcut lifts, drawbridges) only count with `shortcuts`; a lift links the landings at its two ends."""
    # Doors, gates and hidden walls block until opened; decor and breakables always count as
    # solid, so a crate or a cocoon can never be what cuts a path off.
    blocked = {
        (s.tx, s.tz) for s in m.entities if s.kind in ("door", "gate", "secret_wall", *STATIC_BLOCKERS)
    }
    blocked -= set(open_tiles)
    blocked |= set(avoid)
    platforms = [p for p in terrain.build_platforms(m) if p.kind != "raft" and (shortcuts or not p.locked)]
    decks = {
        (TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)): p.deck for p in platforms if p.kind != "lift"
    }
    links = {}
    for p in platforms:
        if p.kind != "lift":
            continue
        sx, sz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        sides = [(sx + dx, sz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        ends = [
            [t for t in sides if m[t].walkable and abs(m[t].floor - h) <= collision.STEP_HEIGHT]
            for h in (p.low, p.high)
        ]
        for a in ends[0]:
            links.setdefault(a, []).extend(ends[1])
        for b in ends[1]:
            links.setdefault(b, []).extend(ends[0])

    # A deck over dry floor you can also walk under (`bridge model=lane`): the tile itself counts as the
    # deck, and whoever comes to it from below crosses to the first tile past it, never up onto it.
    spans = {t for t, deck in decks.items() if deck - m[t].floor >= collision.BODY_HEIGHT + 0.5
             and m[t].walkable and not m[t].needs_footing}  # fmt: skip

    def floating(tx, tz):
        return (tx, tz) in decks

    def below(tile, n):
        """The tile past the span that begins at `n`, walking on from `tile` at its own floor."""
        dx, dz = n[0] - tile[0], n[1] - tile[1]
        while n in spans:
            if not collision.passable(m, *n, m[tile].floor):
                return None
            n = (n[0] + dx, n[1] + dz)
        return n if collision.passable(m, *n, m[tile].floor) else None

    def moves(tile):
        x, z = tile
        out = list(links.get(tile, []))
        if tile not in spans:
            near = [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
            low = [n for n in near if n in spans and decks[n] - m[tile].floor > collision.STEP_HEIGHT + 1e-6]
            out += [past for past in (below(tile, n) for n in low) if past]
        else:
            low = []
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n not in low and collision.passable(m, *n, decks.get(tile, m[tile].floor), floating=floating):
                out.append(n)
        return [n for n in out if n not in blocked]

    return blocked, moves


def _reachable(m, start, open_tiles=(), shortcuts=False, avoid=()):
    """Tiles a walker can reach from `start` (`_walker`)."""
    _blocked, moves = _walker(m, open_tiles, shortcuts, avoid)
    seen = {start}
    todo = [start]
    while todo:
        for n in moves(todo.pop()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


def _verdant():
    return MapLoader.load_file(os.path.join(MAP_DIR, "verdant_hollow.map"))


def _climbs_back_to(m, goal, open_tiles=()):
    """Every tile from which a walker can make its way to `goal` (the reverse of `_reachable`)."""
    blocked, moves = _walker(m, open_tiles)
    seen, todo = {goal}, [goal]
    while todo:
        x, z = todo.pop()
        # Whatever can step or ride here: its neighbours, and the far landing of a lift beside it.
        near = [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
        near += [t for t in moves((x, z)) if t not in near]
        for n in near:
            if n not in seen and n not in blocked and m[n].walkable and (x, z) in moves(n):
                seen.add(n)
                todo.append(n)
    return seen


def _hollow_places(m):
    """The Hollow's places, found by what stands there: the shrine, the castle's gatehouse door (and the
    forecourt before it), the Undertunnel's barred gate, the Old Span (its arches and the open-sky
    stone of its pier and ramps) and the river at the bottom of its gorge."""
    (shrine,) = _spec(m, "save_statue")
    (door,) = _spec(m, "door", key="briar_key")
    (gate,) = _spec(m, "door", model="withy")
    (postern,) = [s for s in _spec(m, "door") if s.props.get("from") and s is not gate]
    river = {(tx, tz) for tx, tz, t in m.each_tile() if t.fall == "river"}
    span = {
        (tx, tz) for tx, tz, t in m.each_tile() if t.walkable and t.open_sky and t.floor_tex == "cast_deck"
    } | {(s.tx, s.tz) for s in _spec(m, "bridge", model="cast")}
    front = (door.tx, door.tz + 1)  # the forecourt, outside the gatehouse
    assert m[front].open_sky
    return {
        "shrine": (shrine.tx, shrine.tz),
        "door": door,
        "front": front,
        "gate": gate,
        "postern": postern,
        "river": river,
        "span": span,
    }


def test_verdant_hollow_is_solvable():
    """The honest way through: every chest and the boss can be reached with both shortcuts (the
    Undertunnel's gate and the castle's postern) still barred, the Veil only once its web burns. Each
    shortcut joins two places you can already reach. Wherever you can go, you can climb back out."""
    m = _verdant()
    start = tuple(int(v) for v in m.meta["start"][:2])
    reach = _reachable(m, start)
    (key,) = _spec(m, "chest", item="briar_key")
    assert (key.tx, key.tz) in reach
    (boss,) = _spec(m, "loom_mother")
    assert (boss.tx, boss.tz) not in reach  # behind the locked door
    doors = [(s.tx, s.tz) for s in m.entities if s.kind in ("door", "gate", "secret_wall")]
    barred = [(s.tx, s.tz) for s in _spec(m, "door") if s.props.get("from")]
    assert len(barred) == 2 and not _spec(m, "lever")
    honest = [d for d in doors if d not in barred]
    opened = _reachable(m, start, open_tiles=honest)
    assert (boss.tx, boss.tz) in opened
    (veil,) = _spec(m, "chest", item="scroll_veil")
    (web,) = [s for s in _spec(m, "secret_wall", model="web") if s.tz > veil.tz - 8]
    assert (veil.tx, veil.tz) not in reach
    assert (veil.tx, veil.tz) in _reachable(m, start, open_tiles=[(web.tx, web.tz)])
    for s in _spec(m, "chest"):
        assert (s.tx, s.tz) in opened, s.props
    for tx, tz in barred:
        assert {(tx, tz - 1), (tx, tz + 1)} <= opened or {(tx - 1, tz), (tx + 1, tz)} <= opened
    assert not [p for p in terrain.build_platforms(m) if p.locked]  # no lift or bridge waits on a lever
    # Every tile you can get to, you can climb back out of.
    full = _reachable(m, start, open_tiles=doors)
    back = _climbs_back_to(m, start, open_tiles=doors)
    assert full <= back, full - back


def test_lucianas_castle_opens_step_by_step_and_never_traps_you():
    """The castle in the order it is meant to be walked: the Briar Key opens the gatehouse, fire its web,
    the three hearths the grand stair's silk, the right thread the bolt on her door. What
    each step needs lies within reach before it, the next place does not, and at every step you can walk
    back to the shrine."""
    m = _verdant()
    start = tuple(int(v) for v in m.meta["start"][:2])
    at = _hollow_places(m)
    (queen,) = _spec(m, "loom_mother")
    (lair,) = _spec(m, "door", boss="spider_dead")
    (weight,) = _spec(m, "counterweight", lever=lair.props["lever"])
    (treasury,) = _spec(m, "secret_wall", line="monarchs")
    (web,) = [
        s for s in _spec(m, "secret_wall", model="web") if s.tz < at["door"].tz and "seal" not in s.props
    ]
    silk = _spec(m, "secret_wall", seal="grand_stair")
    hearths = _spec(m, "brazier", seal="grand_stair")
    strands = _spec(m, "silk_strand")
    assert len(silk) == 3 and len(hearths) == 3 and len(strands) == 4
    assert sum(s.props["to"] == f"{weight.tx},{weight.tz}" for s in strands) == 1
    loads = {f"{s.tx},{s.tz}" for s in (*_spec(m, "brood_sack"), weight)}
    assert {s.props["to"] for s in strands} == loads and len(loads) == 4  # each holds its own

    def touch(reach, s):  # you can stand beside it
        return any((s.tx + dx, s.tz + dz) in reach for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    (key,) = _spec(m, "chest", item="briar_key")
    steps = [  # (what opens, what it takes, what it lets you reach)
        ([at["door"]], [key], [web]),
        ([web], [web], hearths),
        (silk, hearths, [*strands, *_spec(m, "royal_portrait")]),
        ([treasury], _spec(m, "royal_portrait"), _spec(m, "chest", item="lucianas_needle")),
        ([lair], [*strands, lair], [queen]),
    ]
    opened = []
    for opens, needs, beyond in steps:
        before = _reachable(m, start, open_tiles=opened)
        assert all(touch(before, s) for s in needs), opens[0].props
        assert not any(touch(before, s) for s in beyond), opens[0].props
        opened += [(s.tx, s.tz) for s in opens]
        after = _reachable(m, start, open_tiles=opened)
        assert all(touch(after, s) for s in beyond), opens[0].props
        assert after <= _climbs_back_to(m, start, open_tiles=opened)


def test_the_castles_postern_is_barred_from_inside_and_makes_the_walk_back_to_her_short():
    """The postern opens only from the thread room's side, by the queen's door, and lets out on the
    forecourt, so with the Undertunnel's gate open too the walk back from the shrine is short."""
    m = _verdant()
    at = _hollow_places(m)
    postern, gate = at["postern"], at["gate"]
    (lair,) = _spec(m, "door", boss="spider_dead")
    goal = (lair.tx, lair.tz + 1)
    outside = (postern.tx, postern.tz + 1)
    assert postern.props["from"] == "n"
    start = tuple(int(v) for v in m.meta["start"][:2])
    shut = _reachable(m, start)
    assert outside in shut and (postern.tx, postern.tz - 1) not in shut
    assert abs(postern.tx - lair.tx) + abs(postern.tz - lair.tz) <= 12
    ways = [(s.tx, s.tz) for s in m.entities if s.kind in ("door", "gate", "secret_wall")]
    shortcuts = {(postern.tx, postern.tz), (gate.tx, gate.tz)}
    through = [w for w in ways if w not in shortcuts]
    long_way = _steps(m, at["shrine"], goal, through)
    by_postern = _steps(m, at["shrine"], goal, [*through, (postern.tx, postern.tz)])
    by_both = _steps(m, at["shrine"], goal, ways)
    assert by_both < by_postern < long_way, (by_both, by_postern, long_way)
    assert by_both * 3 <= long_way * 2, "at least a third shorter"


def test_the_castles_towers_stand_over_the_trees_seen_from_the_shrines_knoll():
    """Nothing as tall stands between the shrine and at least three of the towers."""
    m = _verdant()
    (shrine,) = _spec(m, "save_statue")
    eye = m[shrine.tx, shrine.tz].floor + 1.6
    seen = 0
    for s in _spec(m, "loom_tower"):
        top = float(s.props["height"])
        n = abs(shrine.tz - s.tz)
        clear = True
        for k in range(1, n):
            x, z = shrine.tx + (s.tx - shrine.tx) * k / n, shrine.tz + (s.tz - shrine.tz) * k / n
            t = m[round(x), round(z)]
            clear &= (t.top or 0 if t.solid else t.floor) < eye + (top - eye) * k / n
        seen += clear
    assert seen >= 3


def test_the_sporefold_is_a_glade_of_staggered_spore_pods_under_giant_mushrooms():
    """The mushroom part of the Hollow: a glade off the field's south-west corner, crowded with spore
    pods bursting on beats of their own, so a way through always opens somewhere, under giant mushrooms,
    and a passage down from it to a deeper, darker hollow, a plain wooden chest at its far end."""
    m = _verdant()
    glade = {(tx, tz) for tx in range(2, 11) for tz in range(69, 87)}
    pods = [s for s in _spec(m, "spore_pod") if (s.tx, s.tz) in glade]
    giants = [s for s in _spec(m, "giant_mushroom") if (s.tx, s.tz) in glade]
    assert len(pods) >= 10 and len(giants) >= 8
    beats = {(s.props.get("every"), s.props.get("phase", "0")) for s in pods}
    assert len(beats) >= 4  # never all at once
    (chest,) = [s for s in _spec(m, "chest") if (s.tx, s.tz) in glade]
    reach = _reachable(m, tuple(int(v) for v in m.meta["start"][:2]))
    assert (chest.tx, chest.tz) in reach and chest.tz > 82  # deep, past the field's forest edge
    assert chest.props.get("model", "wood") == "wood" and m[chest.tx, chest.tz].dark >= 0.5
    assert sum(1 for tz in range(69, 77) if (9, tz) in reach) >= 2  # open to the field on two sides
    # The scenery mushrooms still dot the rest of the Hollow.
    assert sum(1 for s in _spec(m, "mushrooms") if (s.tx, s.tz) not in glade) > 20


def test_verdant_hollow_undertunnel_cuts_the_way_back_to_the_loom():
    """From the shrine the castle is a long walk at first: north over the Old Span, past the House and
    east along the bank path. Once its gate is opened from the bank path, the Undertunnel runs
    under the Greenwater's gorge from the field to the castle's forecourt, a lift down to it and another up
    out of it, and the walk back is short."""
    m = _verdant()
    at = _hollow_places(m)
    gate = at["gate"]
    web = [(s.tx, s.tz) for s in _spec(m, "secret_wall")]
    long_way = _steps(m, at["shrine"], at["front"], web)
    short_way = _steps(m, at["shrine"], at["front"], [*web, (gate.tx, gate.tz)])
    assert long_way > 80 and long_way - short_way > 25, (long_way, short_way)
    # The gate stands at the castle's forecourt, across the river from the field.
    door = at["door"]
    assert abs(gate.tx - door.tx) + abs(gate.tz - door.tz) <= 12
    assert gate.props["from"] == "n" and gate.tz < min(z for _, z in at["river"])
    # The culvert runs under the river: its roof is drawn as the water over it, never above it.
    under = [(tx, tz) for tx, tz, t in m.each_tile() if t.walkable and t.roof_tex == "greenwater"]
    assert len(under) >= 10
    water_h = {m[t].floor for t in at["river"]}
    assert len(water_h) == 1
    for t in under:
        assert m[t].ceil <= m[t].floor + 2.2 and m[t].ceil + 0.6 <= min(water_h) + 1e-6
        assert m[t].dark > 0
    # A lift at each end of it: down from the field's shore, and up to the gate.
    lifts = [p for p in terrain.build_platforms(m) if p.kind == "lift"]
    assert len(lifts) == 2 and all(p.low < min(water_h) for p in lifts)
    assert {TileMap.tile_coord(p.x) for p in lifts} == {t[0] for t in under}


def test_the_greenwater_is_crossed_only_by_the_old_span():
    """The Greenwater runs across the map's north part, about ten tiles wide, at the bottom of a gorge
    ten metres deep that runs on past both edges: going over its brink is a fall to your death. Only
    the Old Span, a long bridge of cast stone on arches held by a husk sentry on the pier in its middle, crosses
    it; the Low Span runs out to the Reed Islet with its chest of Blue Moss, and no farther."""
    m = _verdant()
    at = _hollow_places(m)
    river, span = at["river"], at["span"]
    rows = {z for _, z in river}
    assert len(rows) >= 10 and all(m[t].chasm for t in river)
    floor = max(m[t].floor for t in river)
    banks = [  # the ground along both brinks (the culvert under the river is no bank)
        m[n].floor
        for x, z in river
        for n in ((x, z - 1), (x, z + 1))
        if m[n].walkable and m[n].open_sky and n not in river
    ]
    assert banks and all(h - floor >= 9.5 for h in banks)  # a sheer gorge, never a wade
    assert {r.side for r in gorge.reaches(m)} == {-1, 1}  # running on past the west and east edges
    assert max(z for _, z in span) - min(z for _, z in span) + 1 >= 10  # about twelve tiles, end to end
    widths = {z: sum(1 for _, sz in span if sz == z) for z in rows}
    assert max(widths.values()) > min(widths.values())  # it widens at its pier
    (pier_z,) = {z for z, w in widths.items() if w == max(widths.values())} & {
        s.tz for s in _spec(m, "bark_husk") if (s.tx, s.tz) in span
    }
    assert min(rows) < pier_z < max(rows)
    pier = [t for t in span if t[1] == pier_z]
    assert all(not m[t].chasm and m[t].walkable for t in pier)  # solid stone, out of the river
    arches = {(s.tx, s.tz) for s in _spec(m, "bridge", model="cast")}
    assert arches and arches <= river and not any("lever" in s.props for s in _spec(m, "bridge"))
    shrine = at["shrine"]
    door = at["front"]
    assert door in _reachable(m, shrine, open_tiles=[(at["gate"].tx, at["gate"].tz)])
    # Without the span you never reach the far bank (the Undertunnel's gate is barred on this side);
    # only the islet's chest, out along the Low Span.
    shore = _reachable(m, shrine, avoid=span)
    assert door not in shore
    (islet,) = _spec(m, "chest", item="blue_moss")
    assert (islet.tx, islet.tz) in shore and min(rows) < islet.tz < max(rows)
    low = {(s.tx, s.tz) for s in _spec(m, "bridge", model="slab")}
    assert low <= river and (islet.tx, islet.tz) not in _reachable(m, shrine, avoid=span | low)
    far_bank = _reachable(m, door, avoid=span | {(at["gate"].tx, at["gate"].tz)})
    assert not far_bank & shore


def test_the_great_field_falls_from_the_shrines_knoll_to_the_river_walled_by_forest():
    """The shrine stands on a knoll at the field's south end, open sky over it and the field. North of it
    the meadow only ever falls toward the river; dense forest walls the field's east and west sides,
    and the view north from the shrine is clear of trees. Seven standing stones ring its middle, and
    their hint reads: fire answers the green. Trails lead off from the shrine."""
    m = _verdant()
    sx, sz = _hollow_places(m)["shrine"]
    assert m[sx, sz].floor == pytest.approx(1.2) and m[sx, sz].open_sky
    grass = {(tx, tz) for tx, tz, t in m.each_tile() if t.floor_tex == "grass" and t.walkable and tz < sz}
    meadow = {t for t in grass if m[t].dark == 0}  # the same grass runs on, shaded, under the forest
    meadow = {t for t in meadow if t[1] > min(z for _, z in _hollow_places(m)["river"])}
    assert len(meadow) > 600 and all(m[t].open_sky and m[t].dark == 0 for t in meadow)
    for tx, tz in meadow:
        if (tx, tz - 1) in meadow:
            assert m[tx, tz - 1].floor <= m[tx, tz].floor, (tx, tz)
    trees = _spec(m, "tree")
    assert len(trees) > 200
    west = min(x for x, _ in meadow)
    east = max(x for x, _ in meadow)
    assert sum(1 for s in trees if s.tx < west and s.tz > 52) > 40  # the forest either side
    assert sum(1 for s in trees if s.tx > east and s.tz > 52) > 40
    assert not [s for s in trees if s.tz < sz and abs(s.tx - sx) <= 1 and s.tz > 50]  # the view north
    stones = _spec(m, "milestone")
    assert len(stones) == 7
    cx = sum(s.tx for s in stones) / 7
    cz = sum(s.tz for s in stones) / 7
    hints = _spec(m, "hint")
    ring = [h for h in hints if "Fire answers the green" in h.props["text"]]
    assert ring and all(math.hypot(h.tx - cx, h.tz - cz) < 3 for h in ring)
    trail = {(tx, tz) for tx, tz, t in m.each_tile() if t.floor_tex == "dirt_path"}
    assert any(abs(x - sx) + abs(z - sz) <= 3 for x, z in trail)
    blooms = _spec(m, "snare_bloom")
    reeds = {(s.tx, s.tz) for s in _spec(m, "fen_reeds")}
    hidden = [s for s in blooms if any((s.tx + dx, s.tz + dz) in reeds for dx in (-1, 1) for dz in (-1, 1))]
    assert len(hidden) >= 3  # snare blooms lie hidden in the tall grass


def test_verdant_hollow_caves_are_dark_but_readable_with_a_cold_fire_and_new_spells():
    """Mossmouth eases from about 0.6 in its depths to about 0.35 at its mouth, and the Burrow, the
    Grotto and the Undertunnel are about 0.55: dark, but none as dark as the old caves' 0.85."""
    m = _verdant()
    caves = [
        t for _, _, t in m.each_tile() if t.walkable and t.ceil is not None and t.floor_tex != "wood_plank"
    ]
    assert caves and all(0.3 <= t.dark <= 0.6 for t in caves)
    sx, sz = (int(v) for v in m.meta["start"][:2])
    assert 0.3 <= m[sx, sz].dark <= 0.6
    assert max(t.dark for _, _, t in m.each_tile()) <= 0.6
    cold = [s for s in m.entities if s.kind in ("brazier", "bonfire") and "unlit" in s.props]
    castle = [s for s in cold if "seal" in s.props]  # Luciana's three hearths, across the river
    assert len(castle) == 3 and all(m[s.tx, s.tz].dark >= 0.3 for s in castle)
    cold = [s for s in cold if s not in castle]
    assert len(cold) == 1 and m[cold[0].tx, cold[0].tz].dark >= 0.5
    scrolls = {s.props.get("item") for s in _spec(m, "chest")}
    assert {"scroll_pyre", "scroll_venom", "scroll_veil"} <= scrolls
    (pyre,) = _spec(m, "chest", item="scroll_pyre")
    assert abs(pyre.tx - cold[0].tx) + abs(pyre.tz - cold[0].tz) <= 3  # the scroll by its cold brazier


def _steps(m, start, goal, open_tiles):
    """Fewest tile steps (a lift ride counts as one) from `start` to `goal`, walking as `_reachable`
    does (no shortcuts)."""
    _blocked, moves = _walker(m, open_tiles)
    dist = {start: 0}
    frontier = [start]
    while frontier:
        nxt = []
        for tile in frontier:
            for n in moves(tile):
                if n not in dist:
                    dist[n] = dist[tile] + 1
                    nxt.append(n)
        frontier = nxt
    return dist.get(goal)


AUTO = """[meta]
name = Auto
start = 1 1 0
default = .
{auto}

[legend]
# = wall
. = floor h=0
_ = floor h=-4
o = floor h=-6 pit

[grid]
#######
#..#__#
#.b#b_#
#####c#
#__ooo#
#######

[entities]
b = barrel
c = crate
"""


def test_entities_take_their_neighbours_floor_when_asked():
    m = MapLoader(AUTO.replace("{auto}", "entity_floor = auto"), name="auto").parse()
    assert m[2, 2].floor == 0.0  # among the room's floor
    assert m[4, 2].floor == -4.0  # boxed in by walls and a crate, but beside the low floor
    assert m[5, 3].floor == -4.0  # safe floor wins over the pit below it
    plain = MapLoader(AUTO.replace("{auto}", ""), name="plain").parse()
    assert plain[4, 2].floor == 0.0 and plain[5, 3].floor == 0.0  # the old rule: the default


def test_an_entity_walled_in_on_every_side_keeps_the_default():
    text = AUTO.replace("{auto}", "entity_floor = auto")
    text = text.replace("#..#__#\n#.b#b_#\n#####c#", "#..####\n#.b#b##\n#####b#")
    m = MapLoader(text, name="walled").parse()
    assert m[4, 2].floor == 0.0
    assert m[5, 3].floor == -6.0  # only a pit beside it: a hazard is better than nothing


def test_auto_floor_looks_past_the_edge_of_the_grid():
    text = AUTO.replace("{auto}", "entity_floor = auto").replace("#######\n#..#__#", "##b####\n#..#__#", 1)
    m = MapLoader(text, name="edge").parse()
    assert m[2, 0].floor == 0.0  # nothing above it, the room below it


# --- the Cinderhold ---------------------------------------------------------------------------------


def _cinder():
    return MapLoader.load_file(os.path.join(MAP_DIR, "cinderhold.map"))


def _lava(m):
    """Lava tiles: you can step in, but only to be seared and hauled back out, so a walker avoids them."""
    return {(tx, tz) for tx, tz, tile in m.each_tile() if tile.lava}


def test_harrowmere_has_the_north_road():
    """The Cinderhold is reached by a gate in the town's north wall; each side lands you at the other."""
    town = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    (gate,) = _spec(town, "exit", map="cinderhold")
    assert gate.props["model"] == "road_gate"
    assert town[gate.tx, gate.tz - 1].solid  # the town wall behind it
    sx, sz = (int(v) for v in town.meta["start"][:2])
    assert (gate.tx, gate.tz + 1) in _reachable(town, (sx, sz))
    m = _cinder()
    (back,) = _spec(m, "exit", map="harrowmere")
    tx, tz, _ = (int(v) for v in back.props["at"].split(","))
    assert (tx, tz) == (gate.tx, gate.tz + 1)  # you come back through the gate, onto the track
    # The Cinderhold's end stands out in the open before the cliff, never sunk between its rock.
    assert m[back.tx, back.tz + 1].solid
    assert m[back.tx - 1, back.tz].walkable and m[back.tx + 1, back.tz].walkable
    ax, az, _ = (int(v) for v in gate.props["at"].split(","))
    assert (ax, az) == (back.tx, back.tz - 1)  # you arrive just before it, not inside it
    start = tuple(int(v) for v in m.meta["start"][:2])
    assert tuple(int(v) for v in gate.props["at"].split(",")[:2]) == start
    assert (back.tx, back.tz) == (start[0], start[1] + 1)  # the gate out is right behind you


def _cinder_keep():
    return MapLoader.load_file(os.path.join(MAP_DIR, "cinder_keep.map"))


def test_cinderhold_loads_with_its_bridge_fortress_and_the_way_up_to_its_keep():
    m = _cinder()
    assert m.meta["name"] == "The Cinderhold"
    kinds = [s.kind for s in m.entities]
    assert "brand" not in kinds and "bellows" not in kinds  # they perch on the keep's roof
    for foe in ("forge_golem", "iron_bowman", "slag_hound"):
        assert foe in kinds
    for hazard in ("flame_jet", "magma_vent"):
        assert hazard in kinds
    assert kinds.count("save_statue") == 3  # the fen's watch-post, the wayside and the gatehouse
    assert {"spire", "anvil"} <= set(kinds)
    assert any(t.lava for _, _, t in m.each_tile())
    # The long bridge: a deck at least twenty tiles long running north over the lava gorge.
    start = tuple(int(v) for v in m.meta["start"][:2])
    deck = [z for z in range(m.depth) if m[29, z].floor_tex == "flagstone" and m[29, z].floor == 0]
    gorge = [z for z in deck if m[27, z].chasm and m[27, z].floor_tex == "lava"]
    assert len(gorge) >= 20
    assert start[1] > max(gorge)  # you arrive south of it and cross northward
    # The tower stair ends high above everything, at the door into the keep.
    (door,) = _spec(m, "exit", map="cinder_keep")
    assert m[door.tx, door.tz].floor >= 11 and door.props["boss"] == "gargoyles_dead"
    # Every chest in the fortress is iron, and so is the mimic hiding among them; the fen's are worn.
    fen_gate = _spec(m, "gate", lever="fen_beacons")[0]
    fort = [s for s in _spec(m, "chest") + _spec(m, "mimic") if s.tz < fen_gate.tz]
    assert {s.props.get("model") for s in fort} == {"iron"}
    # The new loot is in its chests.
    items = {s.props.get("item") for s in _spec(m, "chest")}
    assert {"scroll_thunder", "scroll_motes", "stormbrand", "slagbreaker", "forge_key"} <= items


def test_cinderhold_skyline_has_no_two_towers_alike_and_stands_out_of_reach():
    """The fortress's silhouette: no landmark repeats another's shape, and every one stands where no
    one walks (on the wall tops, in the moat, or above a passage's roof)."""
    m = _cinder()
    marks = [s for s in m.entities if s.kind in LANDMARKS]
    assert {"keep", "gatehouse", "bastion", "smokestack", "lavafall", "spire"} <= {s.kind for s in marks}
    # the wall's dressing repeats down its face; its towers never do
    repeated = ("lavafall", "great_window", "wall_buttress", "slag_runnel", "gibbet_cages", "runoff_sluice")
    towers = [(s.kind, tuple(sorted(s.props.items()))) for s in marks if s.kind not in repeated]
    assert len(towers) == len(set(towers))
    reach = _reachable(m, tuple(int(v) for v in m.meta["start"][:2]), avoid=_lava(m))
    for s in marks:
        tile = m[s.tx, s.tz]
        roofed = tile.ceil is not None  # a passage: the landmark rises above its roof
        assert (s.tx, s.tz) not in reach or roofed, (s.kind, s.tx, s.tz)


def test_cinderhold_is_solvable():
    """Every chest, lever and the door up into the keep can be reached with only the honest doors and
    the false wall opened, and the fen gate once its beacons are out: the forge key's chest without its
    door. The main gate, the smelter lift and the fen's drawbridge are shortcuts, each joining two places
    you can already reach. Nowhere strands you."""
    m = _cinder()
    lava = _lava(m)
    start = tuple(int(v) for v in m.meta["start"][:2])
    reach = _reachable(m, start, avoid=lava)
    fen_gates = _spec(m, "gate", lever="fen_beacons")
    assert [(g.tx, g.tz) for g in fen_gates] == [(29, 70), (30, 70), (31, 70)]  # the great gate, 3 wide
    beacons = _spec(m, "fen_beacon", gate="fen_beacons")
    assert len(beacons) == 3
    for b in beacons:  # solid: you smother it from beside it, before the gate opens
        assert {(b.tx + dx, b.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))} & reach, b
    assert not {(g.tx, g.tz - 1) for g in fen_gates} & reach
    (key_chest,) = [s for s in _spec(m, "chest") if s.props.get("item") == "forge_key"]
    (key_door,) = _spec(m, "door", key="forge_key")
    (postern,) = [s for s in _spec(m, "door") if not s.props.get("key") and not s.props.get("boss")]
    secrets = [(s.tx, s.tz) for s in _spec(m, "secret_wall")]
    bosses = [(s.tx, s.tz) for s in _spec(m, "door") if s.props.get("boss")]  # the roof's great door
    fen_gate_tiles = [(g.tx, g.tz) for g in fen_gates]
    honest = [(postern.tx, postern.tz), *fen_gate_tiles, *secrets, *bosses]
    before_key = _reachable(m, start, open_tiles=honest, avoid=lava)
    assert (key_chest.tx, key_chest.tz) in before_key
    (keep,) = _spec(m, "exit", map="cinder_keep")
    assert (keep.tx, keep.tz) not in before_key  # up past the locked rampart door
    opened = _reachable(m, start, open_tiles=[*honest, (key_door.tx, key_door.tz)], avoid=lava)
    assert (postern.tx, postern.tz) not in reach  # the postern is shut until you open it
    for s in m.entities:
        if s.kind in ("chest", "lever", "mimic", "exit"):
            assert (s.tx, s.tz) in opened, (s.kind, s.props)
        if s.kind in ("save_statue", "anvil"):  # solid: you stand beside them
            around = {(s.tx + dx, s.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            assert around & opened, (s.kind, s.tx, s.tz)
    (store,) = [s for s in _spec(m, "chest") if s.props.get("item") == "stormbrand"]
    gates = [(postern.tx, postern.tz), *fen_gate_tiles]
    assert (store.tx, store.tz) not in _reachable(m, start, open_tiles=gates, avoid=lava)
    # The main gate joins the bridge to the gatehouse; the lift joins the pits to the guardroom.
    (gate,) = _spec(m, "gate", lever="hold_gate")
    assert {(gate.tx, gate.tz - 1), (gate.tx, gate.tz + 1)} <= opened
    for p in terrain.build_platforms(m):
        if not p.locked or p.kind != "lift":
            continue
        sx, sz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        near = {(sx + dx, sz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        assert {round(m[t].floor, 1) for t in near & opened} >= {p.low, p.high}, (sx, sz)
    # The fen's rotten drawbridges: each span joins the bank it hangs from to a landing past its tip.
    runs = bridge_runs(m.entities)
    for s in _spec(m, "bridge"):
        i, n = runs[s.tx, s.tz]
        dx, dz = BRIDGE_HINGE_DIR[s.props["hinge"]]
        bank = (s.tx + dx * (i + 1), s.tz + dz * (i + 1))
        landing = (s.tx - dx * (n - i), s.tz - dz * (n - i))
        assert {bank, landing} <= opened, (s.tx, s.tz)
    # Every tile you can drop into, you can climb back out of.
    doors = [(s.tx, s.tz) for s in m.entities if s.kind in ("door", "gate", "secret_wall")]
    full = _reachable(m, start, open_tiles=doors, shortcuts=True, avoid=lava)
    for tile in full:
        assert start in _reachable(m, tile, open_tiles=doors, shortcuts=True, avoid=lava), tile


def test_the_keep_door_joins_the_tower_stair_to_the_keep_both_ways():
    """Through the door at the top of the tower stair you arrive on the keep's postern landing, its door
    behind you; going back out puts you on the stair, facing down it."""
    hold, keep = _cinder(), _cinder_keep()
    (up,) = _spec(hold, "exit", map="cinder_keep")
    (down,) = _spec(keep, "exit", map="cinderhold")
    assert up.props["model"] == down.props["model"] == "keep_door"
    tx, tz = (int(v) for v in up.props["at"].split(",")[:2])
    assert (tx, tz) == tuple(int(v) for v in keep.meta["start"][:2])
    assert abs(tx - down.tx) + abs(tz - down.tz) == 1  # the door is right behind you
    bx, bz = (int(v) for v in down.props["at"].split(",")[:2])
    assert abs(bx - up.tx) + abs(bz - up.tz) == 1 and hold[bx, bz].walkable


def test_cinder_keep_is_solvable():
    """From the postern landing the great hall, the switchback stair and the antechamber's shrine lead
    up to the great door; both gargoyles are behind it, and every chest is in reach."""
    m = _cinder_keep()
    assert m.meta["name"] == "The Cinderhold Keep"
    start = tuple(int(v) for v in m.meta["start"][:2])
    (door,) = _spec(m, "door", boss="gargoyles_dead")
    before = _reachable(m, start)
    for boss in _spec(m, "brand") + _spec(m, "bellows"):
        assert (boss.tx, boss.tz) not in before  # the lair lies behind its great door
    opened = _reachable(m, start, open_tiles=[(door.tx, door.tz)])
    for s in m.entities:
        if s.kind in ("chest", "brand", "bellows", "exit"):
            assert (s.tx, s.tz) in opened, (s.kind, s.tx, s.tz)
        if s.kind in ("chest",):
            assert (s.tx, s.tz) in before and s.props.get("model") == "iron"
    (shrine,) = _spec(m, "save_statue")
    around = {(shrine.tx + dx, shrine.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    assert around & before
    assert m[door.tx, door.tz].floor == 12 and m[shrine.tx, shrine.tz].floor == 12
    for tile in opened:
        assert start in _reachable(m, tile, open_tiles=[(door.tx, door.tz)]), tile


def test_cinder_keep_roof_is_walled_in():
    """The rooftop is open to the sky, but battlements and turrets close it in: every wall around it
    rises well above your head, so the fight never looks out over the fortress."""
    m = _cinder_keep()
    (brand,) = _spec(m, "brand")
    roof = m[brand.tx, brand.tz]
    assert roof.open_sky and roof.floor == 12
    arena = {(x, z) for x, z, t in m.each_tile() if t.walkable and t.open_sky and t.floor == roof.floor}
    assert len(arena) >= 100
    for x, z in arena:
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n not in arena and m[n].solid:
                assert m[n].top >= roof.floor + 6, n
    # Everything else in the keep is under a roof.
    assert all(t.ceil is not None for x, z, t in m.each_tile() if t.walkable and (x, z) not in arena)


def test_cinderhold_gate_shortcut_cuts_the_way_back_to_the_bridge():
    """Through the postern it is a long way round from the gatehouse shrine to the bridge; the main
    gate, once raised, opens straight onto it."""
    m = _cinder()
    shrine = min(_spec(m, "save_statue"), key=lambda s: s.tz)
    (gate,) = _spec(m, "gate", lever="hold_gate")
    (postern,) = [s for s in _spec(m, "door") if not s.props.get("key") and not s.props.get("boss")]
    here = (shrine.tx - 1, shrine.tz)
    bridge = (gate.tx, gate.tz + 2)
    long_way = _steps(m, here, bridge, [(postern.tx, postern.tz)])
    short_way = _steps(m, here, bridge, [(postern.tx, postern.tz), (gate.tx, gate.tz)])
    assert long_way > 2 * short_way, (long_way, short_way)


def test_a_save_from_before_the_town_was_rebuilt_wakes_beside_the_new_shrine():
    from ashen_vault.world.world import SHRINE_REACH, beside_shrine

    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    (shrine,) = _spec(m, "save_statue")
    sx, sz = TileMap.center(shrine.tx, shrine.tz)
    near = (sx + TileMap.TILE, sz, 1.0)
    assert beside_shrine(m, *near) == near  # a save made at this shrine stands
    x, z, yaw = beside_shrine(m, *TileMap.center(15, 21), 0.0)  # the old shrine's spot: in the bell's plinth
    assert math.hypot(x - sx, z - sz) <= SHRINE_REACH
    assert m.tile_at(x, z).walkable
    assert yaw == pytest.approx(math.atan2(sz - z, sx - x))  # facing the shrine


def test_waking_where_there_is_no_open_tile_beside_a_shrine_keeps_the_saved_spot():
    from ashen_vault.world.world import beside_shrine

    m = MapLoader("[meta]\nstart = 1 1 0\n[legend]\n# = wall\n. = floor\n[grid]\n###\n#S#\n###\n"
                  "[entities]\nS = save_statue on=.\n").parse()  # fmt: skip
    far = (40.0, 40.0, 0.5)
    assert beside_shrine(m, *far) == far  # boxed in: nowhere better to stand
    bare = MapLoader("[meta]\nstart = 1 1 0\n[legend]\n. = floor\n[grid]\n...\n").parse()
    assert beside_shrine(bare, *far) == far  # no shrine at all


def test_the_title_camera_circles_the_silent_bell():
    from ashen_vault import game

    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    (bell,) = _spec(m, "silent_bell")
    assert (bell.tx, bell.tz) == game.TITLE_ORBIT


def test_harrowmere_trees_cut_off_no_part_of_the_town():
    """Trees fill their tiles: none may stand in the only way to anywhere (the lane behind the
    cathedral once held one, sealing off its hill)."""
    m = MapLoader.load_file(map_path("harrowmere"))
    kinds = ("tree", "burning_tree")
    trees = {(e.tx, e.tz) for e in m.entities if e.kind in kinds}
    others = {(e.tx, e.tz) for e in m.entities if e.kind in STATIC_BLOCKERS and e.kind not in (*kinds, "npc")}

    def reach(solid):
        start = tuple(int(float(v)) for v in m.meta["start"][:2])
        seen, todo = {start}, [start]
        while todo:
            x, z = todo.pop()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, z + dz)
                if n in seen or n in solid or m[n].solid:
                    continue
                if abs(m[n].floor - m[x, z].floor) > collision.STEP_HEIGHT + 0.01:
                    continue
                seen.add(n)
                todo.append(n)
        return seen

    assert len(trees) > 15
    assert reach(others) - trees == reach(others | trees)


def test_wall_props_hang_on_a_wall_tall_enough_to_hold_them():
    """A sconce, a banner or a barred window hangs on stone that rises past it: on a low parapet it
    would float in the air above the wall's top."""
    from ashen_vault.world.world import WALL_PROPS

    for path in glob.glob(os.path.join(MAP_DIR, "*.map")):
        m = MapLoader.load_file(path)
        for s in m.entities:
            if s.kind not in WALL_PROPS:
                continue
            tile = m[s.tx, s.tz]
            for (dx, dz), _ in m.WALL_CHECK:
                wall = m[s.tx + dx, s.tz + dz]
                if wall.solid:
                    rise = (tile.ceil if tile.ceil is not None else wall.top) - tile.floor
                    assert rise >= WALL_MOUNT_RISE, (os.path.basename(path), s.kind, s.tx, s.tz, rise)
                    break


WALL_MOUNT_RISE = 2.5  # the top of a sconce's flame over its floor


# --- the Cemetery of Ashes ------------------------------------------------------------------------


def test_ashen_cemetery_is_solvable_in_order():
    """The cemetery is one way, taught in order: from the grave you reach the first shrine and the
    Rusted Sword before any foe; the Flame Bolt's scroll before the silk that only fire burns; past it
    the second shrine and the great door; and the gate out to Harrowmere only behind the Sexton."""
    m = MapLoader.load_file(map_path("ashen_cemetery"))
    assert m.meta["name"] == "The Cemetery of Ashes"
    start = tuple(int(v) for v in m.meta["start"][:2])
    beside = ((1, 0), (-1, 0), (0, 1), (0, -1))
    (sword,) = _spec(m, "chest", item="rusted_sword")
    (scroll,) = _spec(m, "altar", item="scroll_flame")
    (web,) = _spec(m, "secret_wall", model="web")
    (door,) = _spec(m, "door", boss="sexton_dead")
    (gate,) = _spec(m, "exit")
    (boss,) = _spec(m, "sexton")
    shrines = sorted(_spec(m, "save_statue"), key=lambda s: -s.tz)
    assert len(shrines) == 2
    before_fire = _reachable(m, start)
    assert (sword.tx, sword.tz) in before_fire
    assert any((scroll.tx + dx, scroll.tz + dz) in before_fire for dx, dz in beside)  # its altar's side
    assert any((shrines[0].tx + dx, shrines[0].tz + dz) in before_fire for dx, dz in beside)
    assert (web.tx, web.tz) not in before_fire
    foes = [s for s in m.entities if s.kind in ("ashen_husk", "bone_walker")]
    assert foes and all(s.tz < sword.tz for s in foes)  # the sword lies before the first foe
    burnt = _reachable(m, start, open_tiles=[(web.tx, web.tz)])
    assert any((shrines[1].tx + dx, shrines[1].tz + dz) in burnt for dx, dz in beside)
    assert (door.tx, door.tz) not in burnt
    assert (gate.tx, gate.tz) not in burnt and (boss.tx, boss.tz) not in burnt
    through = _reachable(m, start, open_tiles=[(web.tx, web.tz), (door.tx, door.tz)])
    assert {(gate.tx, gate.tz), (boss.tx, boss.tz)} <= through
    assert gate.props["map"] == "harrowmere" and "oneway" in gate.props
    assert gate.props["requires"] == "sexton_dead"
    assert len(_spec(m, "exit")) == 1  # no other way out, and none back in from the town
    town = MapLoader.load_file(map_path("harrowmere"))
    assert not _spec(town, "exit", map="ashen_cemetery")


def test_the_cemeterys_detours_and_its_one_shortcut():
    """Off the one way through: the fallen crypt, the ossuary and the belfry each hold a chest you
    reach before the silk burns; the belfry's balcony drops onto the terrace with no climb back; and
    the wicket door, barred on its north side, joins the field back to the first shrine, opened only
    from the field's side."""
    from ashen_vault.world import doors

    m = MapLoader.load_file(map_path("ashen_cemetery"))
    start = tuple(int(v) for v in m.meta["start"][:2])
    reach = _reachable(m, start)
    for item in ("red_tonic", "leather_gloves", "grave_lily"):
        (chest,) = _spec(m, "chest", item=item)
        assert (chest.tx, chest.tz) in reach, item
    # The terrace rises 0.8 m over the lower field: only its steps climb it.
    terrace, field = m[17, 33].floor, m[17, 38].floor
    assert terrace - field > collision.STEP_HEIGHT
    # The balcony's end drops onto the terrace, safely, and can't be climbed from it.
    drop = next(s for s in m.entities if s.kind == "hint" and "no climbing back" in s.props["text"])
    end = (drop.tx, drop.tz + 1)
    below = (end[0], end[1] + 1)
    assert end in reach and below in reach
    assert not collision.passable(m, *end, m[below].floor)  # no climbing straight back up
    assert 0 < m[end].floor - m[below].floor <= terrain.FALL_SAFE
    # The wicket: shut, the hollow can't reach the path behind it; opened, it joins the two.
    wicket = next(s for s in m.entities if s.kind == "door" and "from" in s.props)
    assert wicket.props["from"] == "n"
    above, under = (wicket.tx, wicket.tz - 1), (wicket.tx, wicket.tz + 1)
    assert under in reach and above in reach  # both sides lie on the one way, by the field and the hollow
    assert doors.opens_from("n", wicket.tx, wicket.tz, *above) and not doors.opens_from(
        "n", wicket.tx, wicket.tz, *under
    )
    hollow_only = _reachable(m, under, avoid=[(17, 51), (18, 51)])  # no lane: the hollow alone
    assert above not in hollow_only
    assert above in _reachable(m, under, open_tiles=[(wicket.tx, wicket.tz)], avoid=[(17, 51), (18, 51)])


# --- the Harrow Sewers ----------------------------------------------------------------------------


def _sewers():
    return MapLoader.load_file(map_path("harrow_sewers"))


BESIDE = ((1, 0), (-1, 0), (0, 1), (0, -1))


def test_the_sewer_grates_and_ladders_join_town_and_sewers_both_ways():
    """Four grates in the town's streets drop into the sewers, each onto the foot of the ladder right
    under it; each ladder climbs back up to step out beside its grate. The four lie far apart."""
    town, sewers = MapLoader.load_file(map_path("harrowmere")), _sewers()
    grates = _spec(town, "exit", map="harrow_sewers")
    ladders = _spec(sewers, "exit", map="harrowmere")
    assert len(grates) == len(ladders) == 4
    start = tuple(int(v) for v in town.meta["start"][:2])
    streets = _reachable(town, start)
    for grate in grates:
        assert grate.props["model"] == "sewer_grate"
        assert "boss" not in grate.props  # the compass points nowhere in town
        (ladder,) = [s for s in ladders if (s.tx, s.tz) == (grate.tx, grate.tz)]  # right under it
        assert ladder.props["model"] == "sewer_ladder"
        shaft = sewers[ladder.tx, ladder.tz]  # a tall shaft up to the street, walled as high as it climbs
        assert shaft.ceil - shaft.floor >= 9
        for nx, nz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            side = sewers[ladder.tx + nx, ladder.tz + nz]
            assert not side.solid or side.top >= shaft.ceil, (ladder.tx + nx, ladder.tz + nz)
        tx, tz = (int(v) for v in grate.props["at"].split(",")[:2])
        assert abs(tx - ladder.tx) + abs(tz - ladder.tz) == 1 and sewers[tx, tz].walkable
        bx, bz = (int(v) for v in ladder.props["at"].split(",")[:2])
        assert abs(bx - grate.tx) + abs(bz - grate.tz) == 1 and (bx, bz) in streets
    for a in grates:
        for b in grates:
            assert a is b or abs(a.tx - b.tx) + abs(a.tz - b.tz) >= 12  # each to its own district


def test_harrow_sewers_is_solvable():
    """From the market's ladder every district, chest, lever and ladder and both bosses can be reached
    with only the false walls and the bosses' great doors opened: Mother Gnawl's nest, midway, behind
    one at each of its two mouths, and the Pall behind its own. The barred door, the drawbridge and the
    lift are shortcuts, each joining two places you can already reach. Nowhere you can get to strands
    you."""
    m = _sewers()
    assert m.meta["name"] == "The Harrow Sewers"
    start = tuple(int(v) for v in m.meta["start"][:2])
    secrets = [(s.tx, s.tz) for s in _spec(m, "secret_wall")]
    (door,) = _spec(m, "door", boss="pall_dead")
    (pall,) = _spec(m, "sodden_pall")
    (matron,) = _spec(m, "rat_matron")
    nest = [(s.tx, s.tz) for s in _spec(m, "door", boss="matron_dead")]
    assert len(nest) == 2
    before = _reachable(m, start, open_tiles=secrets)
    assert (matron.tx, matron.tz) not in before  # her nest lies behind its great doors
    through = _reachable(m, start, open_tiles=[*secrets, *nest])
    assert (matron.tx, matron.tz) in through
    assert (pall.tx, pall.tz) not in through  # its cistern lies behind its own great door
    opened = _reachable(m, start, open_tiles=[*secrets, *nest, (door.tx, door.tz)])
    for s in m.entities:
        if s.kind in ("chest", "lever", "exit", "rat_matron", "sodden_pall"):
            assert (s.tx, s.tz) in opened, (s.kind, s.props, s.tx, s.tz)
        if s.kind == "chest":
            assert (s.tx, s.tz) in through
    (shrine,) = _spec(m, "save_statue")
    assert {(shrine.tx + dx, shrine.tz + dz) for dx, dz in BESIDE} & before
    for s in _spec(m, "door", **{"from": "n"}):  # the barred short way down from the sluices
        assert {(s.tx, s.tz - 1), (s.tx, s.tz + 1)} <= opened
    (bridge,) = _spec(m, "bridge")
    assert {(bridge.tx - 1, bridge.tz), (bridge.tx + 1, bridge.tz)} <= opened
    (lever,) = _spec(m, "lever", id=bridge.props["lever"])
    assert (lever.tx, lever.tz) in opened
    lifts = [p for p in terrain.build_platforms(m) if p.kind == "lift"]
    assert lifts and all(p.locked for p in lifts)
    for p in lifts:
        sx, sz = TileMap.tile_coord(p.x), TileMap.tile_coord(p.z)
        near = {(sx + dx, sz + dz) for dx, dz in BESIDE}
        assert {round(m[t].floor, 1) for t in near & opened} >= {p.low, p.high}, (sx, sz)
        assert p.high - p.low >= 8  # the Sump lies deep: the ride up to the cistern feels like one
    doors = [(s.tx, s.tz) for s in m.entities if s.kind in ("door", "secret_wall")]
    full = _reachable(m, start, open_tiles=doors, shortcuts=True)
    for tile in full:
        assert start in _reachable(m, tile, open_tiles=doors, shortcuts=True), tile
    assert m[pall.tx, pall.tz].floor < min(m[s.tx, s.tz].floor for s in _spec(m, "exit"))  # the deepest


def test_the_sewers_drowned_and_leeches_lie_in_the_sludge():
    """Foes never wade into a channel, so the ones that lurk in the muck are set in wadeable sludge:
    slow going, and never a channel that casts you back out."""
    m = _sewers()
    lurkers = _spec(m, "drowned") + _spec(m, "bilge_leech")
    assert len(lurkers) >= 6
    for s in lurkers:
        tile = m[s.tx, s.tz]
        assert tile.walkable and tile.floor_tex == "sludge" and tile.slow < 1, (s.kind, s.tx, s.tz)
    leeches = _spec(m, "bilge_leech")
    assert any(
        m[s.tx + dx, s.tz + dz].liquid or m[s.tx + dx, s.tz + dz].floor_tex == "sludge"
        for s in leeches
        for dx, dz in BESIDE
    )


# --- Vesperholm -----------------------------------------------------------------------------------


def _vesperholm():
    return MapLoader.load_file(map_path("vesperholm"))


def test_the_vesper_gate_joins_town_and_vesperholm_both_ways():
    """The Vesper Gate stands open in the east end of Harrowmere's north wall: from the gate a straight
    walk south runs down the Vesper street to the east avenue. You come through it into Vesperholm's
    Glimmering Cave, just before the gate home, and that one leads back out just south of the town's
    gate. Neither is ever shut."""
    town, city = MapLoader.load_file(map_path("harrowmere")), _vesperholm()
    (gate,) = _spec(town, "exit", map="vesperholm")
    (home,) = _spec(city, "exit", map="harrowmere")
    assert gate.props["model"] == home.props["model"] == "vesper_gate"
    assert "requires" not in gate.props and "shut" not in gate.props
    assert "requires" not in home.props and "oneway" not in gate.props
    assert town[gate.tx, gate.tz - 1].solid and gate.tz == 1  # in the north wall
    (bell,) = _spec(town, "silent_bell")
    for tz in range(gate.tz + 1, bell.tz + 1):  # the Vesper street, straight down to the avenue
        assert town[gate.tx, tz].walkable and town[gate.tx, tz].floor < 0.2, tz
    tx, tz = (int(v) for v in gate.props["at"].split(",")[:2])
    assert (tx, tz) == tuple(int(v) for v in city.meta["start"][:2])
    assert abs(tx - home.tx) + abs(tz - home.tz) == 1 and city[tx, tz].walkable
    bx, bz = (int(v) for v in home.props["at"].split(",")[:2])
    assert abs(bx - gate.tx) + abs(bz - gate.tz) == 1
    assert (bx, bz) in _reachable(town, tuple(int(v) for v in town.meta["start"][:2]))


def test_vesperholm_is_solvable():
    """From the Vesper Gate, up through the Glimmering Cave, every street, chest and the lever can be
    reached with only the false wall opened, over the Glass Bridge; the Duchess waits behind her great
    door. Lyra's altar, with the Argent Sigil, in her chapel on the crag behind the cathedral, is reached
    only through the choir and out of its back door, up the stair in the cathedral's wall and the
    flying stair beyond: neither door alone, nor any way round, gets you there.
    The great bridge is a shortcut, three tiles abreast across the gorge: both its ends are
    reachable before it rises. Nowhere you can get to strands you."""
    m = _vesperholm()
    assert m.meta["name"] == "Vesperholm" and m.meta["sky"] == "moonlit"
    start = tuple(int(v) for v in m.meta["start"][:2])
    secrets = [(s.tx, s.tz) for s in _spec(m, "secret_wall")]
    great, back = sorted(_spec(m, "door", boss="duchess_dead"), key=lambda d: d.tx)  # her choir's two mouths
    (duchess,) = _spec(m, "moon_duchess")
    (altar,) = _spec(m, "altar", item="argent_sigil")
    before = _reachable(m, start, open_tiles=secrets)
    assert (duchess.tx, duchess.tz) not in before  # her choir lies behind its great door
    near_altar = {  # beside it on its own floor: the chapel's, not the drop below
        (altar.tx + dx, altar.tz + dz)
        for dx, dz in BESIDE
        if m[altar.tx + dx, altar.tz + dz].floor == m[altar.tx, altar.tz].floor
    }
    assert near_altar
    assert not near_altar & _reachable(m, start, open_tiles=[*secrets, (great.tx, great.tz)])
    assert not near_altar & _reachable(m, start, open_tiles=[*secrets, (back.tx, back.tz)])  # no way round
    opened = _reachable(m, start, open_tiles=[*secrets, (great.tx, great.tz), (back.tx, back.tz)])
    assert near_altar & opened  # Lyra's altar: through the choir and out of its back door, up the stair
    for s in m.entities:
        if s.kind in ("chest", "lever", "exit", "moon_duchess", "save_statue", "altar"):
            near = {(s.tx + dx, s.tz + dz) for dx, dz in BESIDE} | {(s.tx, s.tz)}
            assert near & opened, (s.kind, s.props, s.tx, s.tz)
        if s.kind == "chest":
            assert (s.tx, s.tz) in before
    (shrine,) = _spec(m, "save_statue")
    (mouth,) = _spec(m, "crystal_arch")
    assert abs(shrine.tx - mouth.tx) + abs(shrine.tz - mouth.tz) <= 5  # a shrine where the cave comes out
    bridges = _spec(m, "bridge")
    assert len(bridges) == 12 and {b.props["lever"] for b in bridges} == {"vesper_bridge"}
    assert all(float(b.props["rise"]) == 18 for b in bridges)  # sunk on the gorge floor
    north, south = min(b.tz for b in bridges) - 1, max(b.tz for b in bridges) + 1
    assert {(b.tx, south) for b in bridges} <= before  # the Landing's side
    assert {(b.tx, north) for b in bridges} <= opened  # the castle's postern, three wide
    (lever,) = _spec(m, "lever", id="vesper_bridge")
    assert (lever.tx, lever.tz) in before
    glass = {(tx, tz) for tz in range(m.depth) for tx in range(m.width) if m[tx, tz].floor_tex == "moon_glass"
             and m[tx, tz].ceil is None}  # fmt: skip
    assert glass and (lever.tx, lever.tz) not in _reachable(m, start, open_tiles=secrets, avoid=glass)
    doors = [(s.tx, s.tz) for s in m.entities if s.kind in ("door", "secret_wall")]
    full = _reachable(m, start, open_tiles=doors, shortcuts=True)
    assert (lever.tx, lever.tz) in full
    for tile in full:
        assert start in _reachable(m, tile, open_tiles=doors, shortcuts=True), tile


def test_the_vesper_gate_opens_into_a_crystal_cave_that_climbs_to_an_overlook():
    """Through the Vesper Gate you come into the Glimmering Cave, under its roof of crystal rock; it
    climbs half a metre at a time, never a step too tall, past Glassmites folded among its crystals,
    to its mouth onto the overlook, 6 m over the court under the open moon. The shrine is there, and a
    grand stair goes down from it into the court."""
    m = _vesperholm()
    start = tuple(int(v) for v in m.meta["start"][:2])
    assert m[start].ceil is not None and m[start].floor_tex == "crystal_rock"
    (mouth,) = _spec(m, "crystal_arch")
    (shrine,) = _spec(m, "save_statue")
    overlook = m[mouth.tx, mouth.tz]
    assert overlook.ceil is None and overlook.floor == 6 and m[shrine.tx, shrine.tz].floor == 6
    assert m[mouth.tx, mouth.tz + 1].ceil is not None  # the cave's last tile, behind the arch
    reach = _reachable(m, start)
    assert (mouth.tx, mouth.tz) in reach
    cave = {t for t in reach if m[t].floor_tex == "crystal_rock"}
    for tx, tz in cave:
        for dx, dz in BESIDE:
            nb = (tx + dx, tz + dz)
            if nb in reach:
                assert abs(m[nb].floor - m[tx, tz].floor) <= 0.5 + 1e-6, ((tx, tz), nb)
    assert any(m[t].ceil is None for t in cave)  # the moon-pool grotto, open to the sky
    mites = _spec(m, "glassmite")
    assert len(mites) == 3 and all(m[s.tx, s.tz].ceil is not None for s in mites)
    stair = max(_spec(m, "moon_stair"), key=lambda s: s.tz)  # the overlook's, not the chapel's
    assert int(stair.props["run"]) * float(stair.props["rise"]) == pytest.approx(6.0)
    foot = (stair.tx, stair.tz - int(stair.props["run"]))
    assert m[foot].floor == 0 and foot in reach  # down into the court


def test_vesperholms_cathedral_front_is_a_great_gate_under_victorian_roofs():
    """The cathedral's front on the bailey is its great gate, standing in a doorway three tiles wide
    that you can walk straight through into the nave, its windows hung clear of it; every roof in the
    city is a Victorian one of polychrome slate, and the grand ones are the cathedral's and, higher still
    on its crag behind it, Lyra's Chapel's."""
    m = _vesperholm()
    portal, chapel = sorted(_spec(m, "moon_portal"), key=lambda s: -s.tz)  # the cathedral's; Lyra's Chapel's
    assert chapel.tz < portal.tz - 20  # the chapel's, on its crag far behind the cathedral
    for dx in (-1, 0, 1):
        tile = m[portal.tx + dx, portal.tz]
        assert not tile.solid and tile.ceil is not None, dx  # under the arch, three tiles wide
        assert not m[portal.tx + dx, portal.tz + 1].solid and not m[portal.tx + dx, portal.tz - 1].solid
    for side in (-2, 2):
        assert m[portal.tx + side, portal.tz].solid  # walled either side of the doorway
    for w in _spec(m, "moon_window"):
        if w.tz == portal.tz + 1:
            assert abs(w.tx - portal.tx) >= 6, (w.tx, w.tz)  # clear of the portal's buttresses
    assert not _spec(m, "roof") and len(_spec(m, "moon_roof")) >= 10
    grand, lyras = sorted((s for s in _spec(m, "moon_roof") if "grand" in s.props), key=lambda s: -s.tz)
    assert grand.props["span"] == "22,18" and float(grand.props["pitch"]) > 7
    ridges = [float(roof.props["top"]) + float(roof.props["pitch"]) for roof in (grand, lyras)]
    assert ridges[1] > ridges[0] + 6  # Lyra's Chapel's roof stands high over the cathedral's


def test_vesperholms_gorge_is_a_sheer_drop_under_the_open_moon():
    """The gorge between the lower town and the castle is a chasm too deep to live through, the
    streets lie under the open sky, and the moon's own light floods them: the ambient light is pale
    and blue and the fog reaches far."""
    m = _vesperholm()
    gorge = [m[tx, tz] for tz in range(m.depth) for tx in range(m.width) if m[tx, tz].chasm]
    assert len(gorge) > 100
    assert all(t.floor <= -terrain.FALL_LETHAL for t in gorge)
    r, g, b = m.meta["ambient"]
    assert b > g > r and r > 0.3  # moonlight: bright, pale and cold
    _near, far = m.meta["fog_range"]
    assert far >= 80
    (shrine,) = _spec(m, "save_statue")
    assert m[shrine.tx, shrine.tz].ceil is None  # the overlook, the city spread out under the moon


def test_harrowmeres_skyline_and_harbour_life_stand_where_they_belong():
    """The harbour light and the wrecks stand out in the deep bay, the windmill on the cliffs east of the
    wall, the chimney stacks on the houses' walls, and the stalls, nets and washing on open ground,
    leaving every way through the town open."""
    m = MapLoader.load_file(os.path.join(MAP_DIR, "harrowmere.map"))
    for kind in ("lighthouse", "wreck"):
        for s in _spec(m, kind):
            assert m[s.tx, s.tz].deep, (kind, s.tx, s.tz)
    (mill,) = _spec(m, "windmill")
    assert m[mill.tx, mill.tz].solid and m[mill.tx, mill.tz].wall_tex == "cliff_rock"
    assert len(_spec(m, "house_chimney")) >= 4
    for s in _spec(m, "house_chimney"):
        assert m[s.tx, s.tz].solid and m[s.tx, s.tz].top >= 5.0
    for kind in ("market_stall", "net_rack", "washing_line"):
        for s in _spec(m, kind):
            assert m[s.tx, s.tz].walkable, (kind, s.tx, s.tz)
    start = tuple(int(v) for v in m.meta["start"][:2])
    reach = _reachable(m, start)
    for s in m.entities:
        if s.kind == "exit" and "sewer" not in s.props.get("model", ""):
            sides = [(s.tx + dx, s.tz + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            assert (s.tx, s.tz) in reach or any(t in reach for t in sides), s.props.get("map")


def test_the_sallow_fen_is_ringed_by_low_crags_and_fouled_by_the_fortress():
    """The fen's flanks and south are broken crags, lowest by the mire, so its skyline shows over them;
    it stays shut in all the same. Culverts in the curtain wall pour runoff out over the mire."""
    m = _cinder()
    crags = {"Ą": 3.6, "ą": 4.6, "Ć": 5.6}  # their legend's tops
    fen_rows = range(71, 121)
    lowered = [(tx, tz) for tx, tz, tile in m.each_tile() if tile.solid and tile.top in crags.values()]
    assert len(lowered) > 300
    for tx, tz in lowered:
        assert tz >= 71 and m[tx, tz].wall_tex == "cliff_rock"
    reach = _reachable(m, tuple(int(v) for v in m.meta["start"][:2]), avoid=_lava(m))
    for tz in fen_rows:  # the crag next to the mire is never the high one
        for tx in range(1, m.width - 1):
            tile = m[tx, tz]
            if tile.solid and tile.top == crags["Ć"]:
                assert (tx - 1, tz) not in reach and (tx + 1, tz) not in reach, (tx, tz)
    for tx, tz in reach:  # nowhere you can walk lies on the map's rim
        assert 0 < tx < m.width - 1 and 0 < tz < m.depth - 1, (tx, tz)
    sluices = _spec(m, "runoff_sluice")
    assert len(sluices) >= 3
    for s in sluices:
        assert m[s.tx, s.tz].wall_tex == "black_brick"
        assert m[s.tx, s.tz + 1].walkable  # facing out over the mire (yaw 90: +Z)
    assert _spec(m, "fallen_watchtower") and _spec(m, "rotten_palisade") and _spec(m, "marsh_lights")
