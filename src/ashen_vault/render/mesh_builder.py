"""Turns a TileMap into triangle soup grouped by texture, with lighting baked
into vertex colors. Pure Python: the GPU upload lives in Gpu."""

import math
from collections import defaultdict
from dataclasses import dataclass, field

from ashen_vault.util import rround
from ashen_vault.world import gorge, lintels, sea
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.vault import Vault
from ashen_vault.world.world import KINDLING


@dataclass
class Light:
    x: float
    y: float
    z: float
    radius: float
    color: list


@dataclass
class Batch:
    verts: list = field(default_factory=list)
    uvs: list = field(default_factory=list)
    colors: list = field(default_factory=list)
    # Per vertex, what a light added later needs: shade factor, normal and the unclamped light.
    lit: list = field(default_factory=list)
    # Baked props only (`prop_bake`): per vertex, the light (rgb) that falls on it; uploaded in the
    # normals, so the shader can light the colour and the player's torch alike, as it lights a model.
    light: list = field(default_factory=list)

    @property
    def vertex_count(self):
        return len(self.verts) // 3


SEG = 1.0  # max quad size in meters, keeps affine warping tolerable
# Light-emitting entities and their defaults; a map can override them with y=, color= and radius=.
LIGHT_KINDS = (
    "torch",
    "brazier",
    "light",
    "candles",
    "fungus",
    "bonfire",
    "giant_mushroom",
    "shelf_fungus",
    "hearth",
    "lamp_post",
    "grand_stair",
    "moon_stair",
    "window",
    "barred_window",
    "great_window",
    "forge_hearth",
    "crucible",
    "rose_window",
    "save_statue",
    "moon_lamp",
    "moon_window",
    "moon_great_window",
    "moon_crystal",
    "sump_caps",
    "energy_core",
    "street_arch",
    "fen_beacon",
    "candelabra",
    "vat",
    "founder_altar",
    "ground_torch",
    "burning_tree",
    "grave_lantern",
    "great_painting",
    "moss_shelf",
    "specimen_tube",
    "lyra_shrine",
    "hollow_table",
    "chandelier",
)
LIGHT_Y = {
    "grave_lantern": "2.3",
    "founder_altar": "1.3",
    "ground_torch": "2.3",
    "burning_tree": "3.0",
    "fen_beacon": "3.1",
    "energy_core": "2.4",
    "save_statue": "2.4",
    "lamp_post": "2.6",
    "grand_stair": "3.2",
    "street_arch": "3.4",
    "moon_lamp": "2.95",
    "candelabra": "2.0",
    "vat": "1.2",
    "specimen_tube": "1.5",
    "lyra_shrine": "1.9",
    "hollow_table": "1.3",
    "chandelier": "3.7",
    "moon_stair": "4.2",
    "moon_crystal": "1.4",
    "light": "2.0",
    "candles": "0.6",
    "fungus": "0.7",
    "sump_caps": "0.5",
    "bonfire": "0.9",
    "giant_mushroom": "2.2",
    "forge_hearth": "1.2",
    "crucible": "1.0",
}
LIGHT_Y_WALL = {
    "shelf_fungus": "1.4",
    "hearth": "0.6",
    "window": "3.0",
    "barred_window": "2.4",
    "great_window": "1.6",
    "rose_window": "0",
    "moon_window": "2.2",
    "moon_great_window": "5.0",
    "great_painting": "1.4",
    "moss_shelf": "1.2",
}
LIGHT_COLOR = {
    "grave_lantern": "1.0,0.64,0.34",  # a candle behind no glass, warmer than a lamp's horn panes
    "founder_altar": "1.3,0.8,0.45",  # candlelight, as the castle's candelabra
    "ground_torch": "1.0,0.6,0.28",
    "burning_tree": "1.4,0.6,0.25",
    "fen_beacon": "0.8,0.35,1.1",
    "energy_core": "0.45,1.25,1.0",
    "fungus": "0.3,0.85,0.65",
    "sump_caps": "0.62,0.74,0.3",
    "giant_mushroom": "0.46,0.4,0.48",  # a dull mauve, as its gills
    "shelf_fungus": "0.25,0.7,0.75",
    "bonfire": "1.0,0.55,0.25",
    "hearth": "1.0,0.6,0.3",
    "lamp_post": "1.0,0.78,0.45",
    "street_arch": "1.0,0.78,0.45",  # the lantern under its crown, as a lamp post's
    "grand_stair": "0.9,0.76,0.58",
    "window": "0.55,0.62,0.8",
    "barred_window": "1.0,0.5,0.2",
    "great_window": "1.0,0.5,0.2",
    "forge_hearth": "1.0,0.55,0.22",
    "crucible": "1.0,0.5,0.2",
    "rose_window": "0.95,0.55,0.62",
    "moon_lamp": "1.7,0.72,0.22",  # the city's lamps burn warm under the cold moon, a flame's orange
    "moon_stair": "1.7,0.72,0.22",  # the lamps at the head of the grand stair
    "moon_crystal": "0.72,0.62,1.0",
    "moon_window": "0.58,0.68,0.98",
    "moon_great_window": "0.66,0.66,1.0",  # moon-glass, a little violet from its stained panes
    "candelabra": "1.3,0.8,0.45",  # candlelight, warm and small in the castle's cold halls
    "great_painting": "1.05,0.7,0.42",  # the candles either side of it
    "moss_shelf": "0.28,0.62,0.95",
    "specimen_tube": "0.46,0.48,0.24",  # the stale yellow-green of the fluid in it
    "lyra_shrine": "1.0,0.82,0.62",  # candles on pale stone
    "chandelier": "1.3,0.8,0.45",  # as the candelabra's
    "vat": "0.4,1.0,0.45",  # the green of what floats in the vats
}
LIGHT_RADIUS = {
    "grave_lantern": "5",
    "founder_altar": "5",
    "ground_torch": "6",
    "burning_tree": "10",
    "fen_beacon": "10",
    "energy_core": "9",
    "save_statue": "6",
    "hearth": "6",
    "lamp_post": "7",
    "street_arch": "5",
    "grand_stair": "7",
    "window": "8",
    "barred_window": "5",
    "great_window": "10",
    "forge_hearth": "9",
    "crucible": "5",
    "candles": "3",
    "shelf_fungus": "4",
    "giant_mushroom": "6",
    "bonfire": "9",
    "rose_window": "10",
    "moon_lamp": "8",
    "moon_stair": "8",
    "moon_crystal": "6",
    "moon_window": "8",
    "moon_great_window": "11",
    "great_painting": "8",
    "moss_shelf": "5",
    "specimen_tube": "4.5",
    "lyra_shrine": "6",
    "hollow_table": "5",
    "chandelier": "10",
    "candelabra": "7",
    "vat": "4",
}
# Lights hung on a wall when one stands beside them: they shine from against it.
WALL_LIGHTS = (
    *("torch", "shelf_fungus", "hearth", "window", "barred_window", "great_window", "rose_window"),
    "moon_window",
    "moon_great_window",
    "great_painting",
    "moss_shelf",
)
QUENCHABLE = (
    "energy_core",
    "fen_beacon",
)  # lights that go out for good: `lights_for`'s `lit` says whether they burn
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
# On a map with `[meta] roofs = true`, how far a roof stands over its ceiling at the least: the slab
# a doorway's lintel is cut from.
ROOF_SLAB = 0.6
# Metres a doorway's lintel laps into the thin walls either side of it, over the seam between them.
LINTEL_LAP = 0.06
T = TileMap.TILE
# Floors that shine by themselves: drawn at full brightness, and they light what is around them.
GLOWING_FLOORS = ("lava",)
LAVA_LIGHT = (1.0, 0.45, 0.15)
LAVA_LIGHT_RADIUS = 6.0
LAVA_LIGHT_SPACING = 3  # tiles between the lights a lava field casts
MODEL_LIGHT_GRID = 0.5  # metres: models are lit from the nearest point of a grid this fine
LIGHT_CELL = 4.0  # metres: lights are filed by the squares this big they reach, so a point weighs only those


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _shine(l, rgb, x, y, z, nx, ny, nz):
    """Adds light `l`'s share at a point (with normal n) to `rgb`, in place."""
    dx = l.x - x
    dy = l.y - y
    dz = l.z - z
    d2 = dx * dx + dy * dy + dz * dz
    if d2 >= l.radius * l.radius:
        return
    d = math.sqrt(d2)
    f = (1.0 - d / l.radius) ** 2
    facing = 1.0 if d < 1e-3 else max((dx * nx + dy * ny + dz * nz) / d, 0.0) * 0.7 + 0.3
    k = f * facing * 1.4
    rgb[0] += l.color[0] * k
    rgb[1] += l.color[1] * k
    rgb[2] += l.color[2] * k


def _side(x0, z0, x1, z1, di, dj):
    """The ends of a rectangle's side facing (di, dj), as (x, z) points."""
    if di > 0:
        return (x1, z0), (x1, z1)
    if di < 0:
        return (x0, z0), (x0, z1)
    if dj > 0:
        return (x0, z1), (x1, z1)
    return (x0, z0), (x1, z0)


def _next_cell(lay, i, j, di, dj):
    """The cell of a thin tile's layout beside (i, j) toward (di, dj), stepping over empty ones; None
    past the tile's edge."""
    while True:
        i, j = i + di, j + dj
        if not (0 <= i <= 2 and 0 <= j <= 2):
            return None
        if (i, j) in lay.cells:
            return i, j


def _cell(x, z):
    return math.floor(x / LIGHT_CELL), math.floor(z / LIGHT_CELL)


def _cells_reached(light):
    """Every LIGHT_CELL square the radius of `light` could reach."""
    i0, j0 = _cell(light.x - light.radius, light.z - light.radius)
    i1, j1 = _cell(light.x + light.radius, light.z + light.radius)
    return [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]


GLEAM_TOP = 10.6  # metres over a river where the light it throws up its gorge (a `gleam`) is gone
GLEAM_FADE = 5.0  # metres below that over which it fades


class MeshBuilder:
    def __init__(self, map_, lights=()):
        self.map = map_
        self.lights = []
        self._light_cells = defaultdict(list)  # each LIGHT_CELL square's lights, in the order added
        for light in lights:
            self._file_light(light)
        self.ambient = map_.meta.get("ambient", [0.2, 0.2, 0.2])
        self.batches = defaultdict(Batch)
        # The quads with a corner in each LIGHT_CELL square, as (texture, first vertex): where a light
        # added later looks for what it reaches.
        self._quad_cells = defaultdict(list)
        self.roofs = map_.meta.get("roofs") == "true"
        # `[meta] walled_lintels = true`: openings cut through a wall are walled over to its top
        # (`world/lintels.py`), never left a slot of open dark over their lintels.
        self.walled_lintels = map_.meta.get("walled_lintels") == "true"
        self.vault = Vault.of(map_)  # a cavern's roof of rock over the whole map (`world/vault.py`)
        # On a map whose sea is open (`world/sea.py`), the deep water and the far water past the grid's
        # edge go into a batch of their own, which `World` draws with the sea's thinner fog.
        self.open_sea = sea.is_open(map_)
        self.sea = Batch()
        # On a map whose gorge is open (`world/gorge.py`), its chasm runs on past the grid's edges.
        self.open_gorge = gorge.is_open(map_)
        self._open_rim = gorge.open_rim(map_)  # edge tiles the gorge and its banks run on past
        self._gleams = any(
            tile.gleam for _, _, tile in map_.each_tile()
        )  # whether any river lights its gorge
        self._into = None  # the batch quads go into instead of their texture's, while it is set
        self._model_light = {}  # light for models, by spot on a MODEL_LIGHT_GRID

    @staticmethod
    def light_for(map_, e):
        """The Light an emitting entity casts (see LIGHT_KINDS), ignoring whether it is lit."""
        x, z = TileMap.center(e.tx, e.tz)
        height = LIGHT_Y.get(e.kind, "1.6")
        wall = map_.wall_yaw(e.tx, e.tz) if e.kind in WALL_LIGHTS else None
        if wall is not None:  # a sconce, a bracket fungus, a hearth or a window: up against the wall
            x, z = map_.backed(e.tx, e.tz, wall, 0.6)
            height = LIGHT_Y_WALL.get(e.kind, "1.9")
        if e.kind == "chandelier" and "shift" in e.props:  # hung off its tile's middle, as over a table
            dx, dz = (float(v) for v in e.props["shift"].split(","))
            x, z = x + dx, z + dz
        y = map_[e.tx, e.tz].floor + float(e.props.get("rise", "0")) + float(e.props.get("y", height))
        color = [float(c) for c in e.props.get("color", LIGHT_COLOR.get(e.kind, "1.0,0.62,0.32")).split(",")]
        # The energy core's `radius=` is the reach it sustains golems within; its light's is `light_radius=`.
        key = "light_radius" if e.kind in QUENCHABLE else "radius"
        radius = e.props.get(key, LIGHT_RADIUS.get(e.kind, "7"))
        return Light(x, y, z, float(radius), color)

    @staticmethod
    def lights_for(map_, lit=None):
        """Lights from the map's entities. A cold (`unlit`) brazier or bonfire only counts once
        `lit(spec)` says it has been kindled, and a quenched energy core once `lit(spec)` says it is out."""
        lights = []
        for e in map_.entities:
            if e.kind not in LIGHT_KINDS:
                continue
            if e.kind in KINDLING and "unlit" in e.props and not (lit and lit(e)):
                continue
            if e.kind in QUENCHABLE and lit and not lit(e):  # the energy core, once quenched
                continue
            lights.append(MeshBuilder.light_for(map_, e))
        vault = Vault.of(map_)
        if vault is not None and (crack := vault.crack_light()) is not None:
            x, y, z, radius, color = crack
            lights.append(Light(x, y, z, radius, color))  # the daylight on the rock round the crack
        return lights + MeshBuilder.lava_lights(map_)

    @staticmethod
    def lava_lights(map_):
        """A glow along the shores of every lava field, where it lights something you walk on: one
        light per patch of shore, spread at least LAVA_LIGHT_SPACING tiles apart, so a wide gorge
        doesn't cost hundreds of lights nobody would see."""
        lights = []
        taken = []
        for tx, tz, tile in map_.each_tile():
            if tile.solid or tile.floor_tex not in GLOWING_FLOORS:
                continue
            shore = any(
                (nb := map_[tx + dx, tz + dz]).walkable and not nb.hazardous and not nb.needs_footing
                for dx in (-1, 0, 1)
                for dz in (-1, 0, 1)
            )
            if not shore:
                continue
            if any(abs(tx - x) < LAVA_LIGHT_SPACING and abs(tz - z) < LAVA_LIGHT_SPACING for x, z in taken):
                continue
            taken.append((tx, tz))
            x, z = TileMap.center(tx, tz)
            lights.append(Light(x, tile.floor + 1.0, z, LAVA_LIGHT_RADIUS, list(LAVA_LIGHT)))
        return lights

    def light_at(self, x, y, z, nx=0.0, ny=1.0, nz=0.0):
        """Light reaching a point, without shadows. Used for models too. A dark tile keeps only part
        of the ambient light; the point is nudged along its normal so a wall face takes the
        darkness of the tile it faces."""
        gleam = self._gleam(x + nx * 0.05, y, z + nz * 0.05) if self._gleams else None
        if gleam is not None:
            rgb = [c + g for c, g in zip(self.ambient, gleam, strict=True)]
        else:
            keep = 1.0 - self.map.tile_at(x + nx * 0.05, z + nz * 0.05).dark
            rgb = [c * keep for c in self.ambient]
        for l in self._light_cells.get(_cell(x, z), ()):
            _shine(l, rgb, x, y, z, nx, ny, nz)
        return rgb

    def _gleam(self, x, y, z):
        """The moonlight a river throws up its gorge (a tile's `gleam`) at a point over it: whole up the
        cliffs, fading out over GLEAM_FADE below GLEAM_TOP. None anywhere else, under the river
        too, in a culvert. Past the grid's edges the gorge runs on as it left them, and so does its
        light."""
        tx = min(max(TileMap.tile_coord(x), 0), self.map.width - 1)
        tile = self.map[tx, TileMap.tile_coord(z)]
        if tile.gleam is None:
            return None
        # where the river is drawn over a culvert: over the wall's cap or the passage's roof
        river = tile.top if tile.solid else tile.floor if tile.roof is None else tile.roof
        if y < river - 0.01:
            return None
        k = min(max((GLEAM_TOP - (y - river)) / GLEAM_FADE, 0.0), 1.0)
        return [c * k for c in tile.gleam]

    def _file_light(self, light):
        """Adds `light` to the lights and to every LIGHT_CELL square its radius could reach."""
        self.lights.append(light)
        for cell in _cells_reached(light):
            self._light_cells[cell].append(light)

    def model_light_at(self, x, y, z):
        """Light falling on a model at (x, y, z), looked up on a coarse grid and remembered: models
        are lit every frame, and the baked lights only change when a fire is kindled."""
        g = MODEL_LIGHT_GRID
        # built-in round, not rround: the key picks the grid point sampled, and rround would move it at quarter metres
        key = (round(x / g), round(y / g), round(z / g))
        rgb = self._model_light.get(key)
        if rgb is None:
            rgb = self._model_light[key] = self.light_at(key[0] * g, key[1] * g, key[2] * g)
        return rgb

    def add_light(self, light):
        """Adds a light after the build (a brazier kindled) by brightening only the vertices it
        reaches. Returns those vertices, by the texture of their batch: what needs uploading again."""
        self._file_light(light)
        self._model_light.clear()
        changed = defaultdict(list)
        r2 = light.radius * light.radius
        for tex, first in {quad for cell in _cells_reached(light) for quad in self._quad_cells.get(cell, ())}:
            batch = self.batches[tex]
            verts, colors = batch.verts, batch.colors
            for i in range(first, first + 6):
                x, y, z = verts[i * 3], verts[i * 3 + 1], verts[i * 3 + 2]
                if (light.x - x) ** 2 + (light.y - y) ** 2 + (light.z - z) ** 2 >= r2:
                    continue
                k, nx, ny, nz, raw = batch.lit[i]
                _shine(light, raw, x, y, z, nx, ny, nz)
                colors[i * 3 : i * 3 + 3] = [min(max(ch * k, 0.0), 1.0) for ch in raw]
                changed[tex].append(i)
        return changed

    def build(self):
        self._exposed = self._exposed_walls()
        for tx, tz, tile in self.map.each_tile():
            if tile.thin:
                self._build_thin(tx, tz, tile)
            elif tile.solid:
                self._build_solid(tx, tz, tile)
            else:
                self._build_open(tx, tz, tile)
        if self.open_sea:
            self._build_far_sea()
        if self.open_gorge:
            self._build_far_gorge()
        if self.vault is not None:
            self._build_vault()
        return self

    def _build_vault(self):
        """The cavern's vault: a ceiling of rock in SEG cells over every tile it covers, each corner
        at the vault's height there (lumps, stalactites), the cells in its crack left open."""
        v = self.vault
        n = rround(T / SEG)
        for tx, tz, tile in self.map.each_tile():
            if not v.covers(tile):
                continue
            for i in range(n):
                for j in range(n):
                    ax, az = tx * T + i * SEG, tz * T + j * SEG
                    if v.in_crack(ax + SEG / 2, az + SEG / 2):
                        continue
                    corners = ((ax, az), (ax, az + SEG), (ax + SEG, az + SEG), (ax + SEG, az))
                    pts = [(x, v.height_at(x, z), z) for x, z in corners]
                    uvs = [(x / T, z / T) for x, z in corners]
                    self._quad(v.tex, pts, uvs, (0.0, -1.0, 0.0), 0.75)

    def _build_far_sea(self):
        """The open water past the grid's edge, lit by the ambient light alone (no lamp reaches it)."""
        y = sea.level(self.map)
        self._into = self.sea
        try:
            for x0, z0, x1, z1 in sea.far_cells(self.map):
                pts = [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)]
                uvs = [(p[0] / T, p[2] / T) for p in pts]
                self._quad("water", pts, uvs, (0.0, 1.0, 0.0), 0.85, flat=self.ambient)
        finally:
            self._into = None

    def _build_far_gorge(self):
        """The gorge past the grid's edges: its river, its cliffs, its banks and the forest on them,
        each face cut as fine as its distance from the edge allows."""
        for reach in gorge.reaches(self.map):
            for x0, z0, x1, z1 in gorge.river_cells(reach):
                self._far_flat(reach.tex, x0, z0, x1, z1, reach.floor, shade=0.85)
            for c in gorge.cliffs(reach):
                self._far_face(
                    reach.wall_tex, (c.x0, c.z), (c.x1, c.z), c.low, c.high, (0.0, 0.0, float(c.facing))
                )
            stands = gorge.stands(reach)
            for g in gorge.bank_strips(reach, stands):
                self._far_flat(g.tex, g.x0, g.z0, g.x1, g.z1, g.y)
            for st in stands:
                self._far_flat(gorge.FOREST_TOP, st.x0, st.z0, st.x1, st.z1, st.top)
                for a, b, normal in (
                    ((st.x0, st.z0), (st.x1, st.z0), (0.0, 0.0, -1.0)),
                    ((st.x0, st.z1), (st.x1, st.z1), (0.0, 0.0, 1.0)),
                    ((st.x0, st.z0), (st.x0, st.z1), (-1.0, 0.0, 0.0)),
                    ((st.x1, st.z0), (st.x1, st.z1), (1.0, 0.0, 0.0)),
                ):
                    self._far_face(gorge.FOREST_SIDE, a, b, st.base, st.top, normal)

    def _far_flat(self, tex, x0, z0, x1, z1, y, shade=1.0):
        """A level face past the grid, in squares about as large as its shorter side."""
        size = max(2 * SEG, min(x1 - x0, z1 - z0))
        nx, nz = max(1, round((x1 - x0) / size)), max(1, round((z1 - z0) / size))
        for i in range(nx):
            for j in range(nz):
                ax, bx = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                az, bz = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                pts = [(ax, y, az), (ax, y, bz), (bx, y, bz), (bx, y, az)]
                uvs = [(p[0] / T, p[2] / T) for p in pts]
                self._quad(tex, pts, uvs, (0.0, 1.0, 0.0), shade)

    def _far_face(self, tex, a, b, y0, y1, normal):
        """An upright face past the grid from `a` to `b` (x, z), y0 to y1, in squares about as large
        as its shorter side."""
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        size = max(2 * SEG, min(length, y1 - y0))
        cols, rows = max(1, round(length / size)), max(1, math.ceil((y1 - y0) / size))
        shade = 0.9 if normal[0] == 0 else 0.78
        for i in range(cols):
            pa = (a[0] + (b[0] - a[0]) * i / cols, a[1] + (b[1] - a[1]) * i / cols)
            pb = (a[0] + (b[0] - a[0]) * (i + 1) / cols, a[1] + (b[1] - a[1]) * (i + 1) / cols)
            for r in range(rows):
                ya, yb = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
                pts = [(pa[0], ya, pa[1]), (pb[0], ya, pb[1]), (pb[0], yb, pb[1]), (pa[0], yb, pa[1])]
                uvs = [((p[0] + p[2]) / T, -p[1] / T) for p in pts]
                self._quad(tex, pts, uvs, normal, shade)

    def roof(self, tile):
        """Height of a ceilinged open tile's roof seen from above, on a map with `[meta] roofs = true`
        (its legend's `roof=`, never less than `ROOF_SLAB` over its ceiling); None anywhere else."""
        if not self.roofs or tile.solid or tile.ceil is None:
            return None
        return max(tile.roof if tile.roof is not None else tile.ceil, tile.ceil + ROOF_SLAB)

    def _build_open(self, tx, tz, tile):
        x0 = tx * T
        z0 = tz * T
        glow = tile.floor_tex in GLOWING_FLOORS
        open_sea = self.open_sea and tile.deep
        self._into = self.sea if open_sea else None
        self._horizontal(tile.floor_tex, x0, z0, tile.floor, 1, 0.85 if tile.liquid else 1.0, glow=glow)
        self._into = None
        if tile.ceil is not None:
            self._horizontal(tile.ceil_tex, x0, z0, tile.ceil, -1, 0.75)
        roof = self.roof(tile)
        if roof is not None:
            self._build_roof(tx, tz, tile, roof)

        for dx, dz in DIRS:
            nb = self.map[tx + dx, tz + dz]
            if nb.thin:
                continue  # the slab draws its own faces, out at its margin
            if (open_sea or (tx, tz) in self._open_rim) and not self.map.inside(tx + dx, tz + dz):
                continue  # the sea or the gorge runs on past the edge: no lip of the map's rim stands there
            if nb.solid:
                top = tile.ceil if tile.ceil is not None else nb.top
                if top > tile.floor:
                    self._wall(tile.lining or nb.wall_tex, tx, tz, dx, dz, tile.floor, top)
                elif nb.top < tile.floor:
                    # A floor raised over a lower wall (a tower's footing on the wall top): its side.
                    self._wall(tile.wall_tex, tx, tz, dx, dz, nb.top, tile.floor, face_out=True)
            elif nb.floor < tile.floor:
                # Step face: drawn by the higher tile, facing down into the neighbor.
                self._wall(tile.wall_tex, tx, tz, dx, dz, nb.floor, tile.floor, face_out=True)
            if nb.solid:
                continue
            if tile.ceil is not None and nb.ceil is not None and nb.ceil > tile.ceil:
                self._wall(tile.wall_tex, tx, tz, dx, dz, tile.ceil, nb.ceil, face_out=True)
            elif tile.ceil is not None and nb.ceil is None:
                # A lintel over the way out; in a thin-walled house it rises with the walls beside it.
                jambs = [j for j in (self.map[tx + dz, tz + dx], self.map[tx - dz, tz - dx]) if j.thin]
                top = max([tile.ceil + 0.6] + [j.top for j in jambs])
                if roof is not None:
                    top = max(top, roof)
                elif (
                    self.walled_lintels and (wall := lintels.wall_over(self.map, tx, tz, dx, dz)) is not None
                ):
                    top = max(top, wall)  # cut through a wall: built up to its top, no slot over it
                tex = jambs[0].wall_tex if jambs else tile.wall_tex
                # Lapped into the thin jambs: their faces are cut into rows at other heights, and
                # where the two only met edge to edge the snapped vertices opened a crack up each side.
                lap = LINTEL_LAP if jambs else 0.0
                self._wall(tex, tx, tz, dx, dz, tile.ceil, top, face_out=True, widen=lap)

    def _build_roof(self, tx, tz, tile, roof):
        """A ceilinged tile's outside, seen from the walls and stairs above it: its roof, and the
        faces stepping down from it to a lower roof or wall beside it."""
        tex = tile.roof_tex or tile.wall_tex
        self._horizontal(tex, tx * T, tz * T, roof, 1, 0.9)
        for dx, dz in DIRS:
            nb = self.map[tx + dx, tz + dz]
            if nb.thin:
                continue
            if nb.solid:
                low = nb.top
            else:
                low = self.roof(nb)
                if low is None:
                    continue  # open sky: the lintel over the way out closes it
            if low < roof:
                self._wall(tile.wall_tex, tx, tz, dx, dz, low, roof, face_out=True)

    def _exposed_walls(self):
        """The solid tiles seen from under the open sky: those beside an open-sky floor, and any wall
        rising behind a lower one already seen (a curtain wall behind its cliff, a tower behind its
        parapet), stepping back as far as the walls keep climbing."""
        seen = set()
        todo = []
        for tx, tz, tile in self.map.each_tile():
            if tile.solid and any(self._opens_above(tile, self.map[tx + dx, tz + dz]) for dx, dz in DIRS):
                seen.add((tx, tz))
                todo.append((tx, tz))
        while todo:
            tx, tz = todo.pop()
            top = self.map[tx, tz].top
            for dx, dz in DIRS:
                key = (tx + dx, tz + dz)
                if key in seen or not (0 <= key[0] < self.map.width and 0 <= key[1] < self.map.depth):
                    continue
                nb = self.map[key]
                # Under roofs every wall can be looked down on, so a whole block gets its caps.
                if nb.solid and (nb.top > top or (self.roofs and nb.top == top)):
                    seen.add(key)
                    todo.append(key)
        return seen

    def _opens_above(self, wall, nb):
        """Whether the wall's side toward `nb` can be seen from out under the sky: an open-sky floor
        beside it, or (with roofs) a roof lower than its top."""
        if nb.solid:
            return False
        if nb.ceil is None:
            return True
        roof = self.roof(nb)
        return roof is not None and roof < wall.top

    def _build_solid(self, tx, tz, tile):
        if (tx, tz) not in self._exposed:
            return
        self._horizontal(tile.floor_tex, tx * T, tz * T, tile.top, 1, 0.9)
        for dx, dz in DIRS:
            nb = self.map[tx + dx, tz + dz]
            if nb.solid and nb.top < tile.top:
                self._wall(tile.wall_tex, tx, tz, dx, dz, nb.top, tile.top, face_out=True)
            elif not nb.solid and not nb.thin and (roof := self.roof(nb)) is not None and roof < tile.top:
                self._wall(tile.wall_tex, tx, tz, dx, dz, roof, tile.top, face_out=True)  # over a roof

    def _build_thin(self, tx, tz, tile):
        """A thin wall (`world/thin_walls.py`): its slab's faces and cap, and its margins' floors and
        ceilings in the textures of the tiles that lend them."""
        lay = self.map.layout(tx, tz)
        for (i, j), owner in lay.cells.items():
            x0, z0, x1, z1 = lay.rect(i, j)
            if owner is None:
                self._rect(tile.floor_tex, x0, z0, x1, z1, tile.top, 1, 0.9)
            else:
                o = self.map[owner]
                self._rect(o.floor_tex, x0, z0, x1, z1, o.floor, 1, 0.85 if o.liquid else 1.0)
                if o.ceil is not None:
                    self._rect(o.ceil_tex, x0, z0, x1, z1, o.ceil, -1, 0.75)
            for di, dj in DIRS:
                a, b = _side(x0, z0, x1, z1, di, dj)
                beyond = _next_cell(lay, i, j, di, dj)
                if owner is None:
                    self._slab_side(tile, tx, tz, lay, beyond, a, b, di, dj)
                elif beyond is None:  # the tile's edge
                    self._margin_edge(self.map[owner], self.map[tx + di, tz + dj], a, b, di, dj)

    def _slab_side(self, tile, tx, tz, lay, beyond, a, b, di, dj):
        """One side of a slab cell, facing (di, dj): against a margin, or out of the tile."""
        if beyond is not None:
            owner = lay.cells[beyond]
            if owner is None:
                return  # more slab
            nb = self.map[owner]
        else:
            nb = self.map[tx + di, tz + dj]
            if nb.solid:
                if nb.top < tile.top:
                    self._face(tile.wall_tex, a, b, nb.top, tile.top, (di, dj))
                return
        top = nb.ceil if nb.ceil is not None else tile.top
        if top > nb.floor:
            self._face(tile.wall_tex, a, b, nb.floor, top, (di, dj))

    def _margin_edge(self, own, nb, a, b, di, dj):
        """Where a margin meets the next tile: a full wall rises there, or the floor steps down or up.
        A higher floor's step face is drawn here too: that tile leaves every edge it shares with a thin
        wall's tile to the slab, so it would otherwise leave a slit open down to the margin."""
        if nb.thin:
            return
        if nb.solid:
            top = own.ceil if own.ceil is not None else nb.top
            if top > own.floor:
                self._face(own.lining or nb.wall_tex, a, b, own.floor, top, (-di, -dj))
        elif nb.floor < own.floor:
            self._face(own.wall_tex, a, b, nb.floor, own.floor, (di, dj))
        elif nb.floor > own.floor:
            self._face(nb.wall_tex, a, b, own.floor, nb.floor, (-di, -dj))

    def _face(self, tex, a, b, y0, y1, facing):
        """A vertical face from point a to point b (each (x, z)), between heights y0 and y1, facing
        along `facing` (dx, dz)."""
        dx, dz = facing
        normal = (float(dx), 0.0, float(dz))
        shade = 0.9 if dx == 0 else 0.78
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        cols = max(math.ceil(length / SEG - 1e-6), 1)
        rows = max(math.ceil((y1 - y0) / SEG - 1e-6), 1)
        for c in range(cols):
            u0, u1 = c / cols, (c + 1) / cols
            p0 = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
            p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
            for r in range(rows):
                ya = y0 + (y1 - y0) * r / rows
                yb = y0 + (y1 - y0) * (r + 1) / rows
                pts = [(p0[0], ya, p0[1]), (p1[0], ya, p1[1]), (p1[0], yb, p1[1]), (p0[0], yb, p0[1])]
                uvs = [((p[0] + p[2]) / T, -p[1] / T) for p in pts]
                self._quad(tex, pts, uvs, normal, shade, ao_floor=y0)

    def _rect(self, tex, x0, z0, x1, z1, y, up, shade):
        """A floor (up = 1) or ceiling (up = -1) over any rectangle, split into SEG squares or less."""
        nx = max(math.ceil((x1 - x0) / SEG - 1e-6), 1)
        nz = max(math.ceil((z1 - z0) / SEG - 1e-6), 1)
        for i in range(nx):
            for j in range(nz):
                ax, bx = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                az, bz = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                pts = [(ax, y, az), (ax, y, bz), (bx, y, bz), (bx, y, az)]
                uvs = [(p[0] / T, p[2] / T) for p in pts]
                self._quad(tex, pts, uvs, (0.0, float(up), 0.0), shade)

    def _horizontal(self, tex, x0, z0, y, up, shade, glow=False):
        """Floor (up = 1) or ceiling (up = -1) of one tile, split into SEG squares. A glowing floor
        (lava) ignores the light and shows at full brightness."""
        n = rround(T / SEG)
        for i in range(n):
            for j in range(n):
                ax = x0 + i * SEG
                az = z0 + j * SEG
                pts = [(ax, y, az), (ax, y, az + SEG), (ax + SEG, y, az + SEG), (ax + SEG, y, az)]
                uvs = [(p[0] / T, p[2] / T) for p in pts]
                self._quad(tex, pts, uvs, (0.0, float(up), 0.0), shade, glow=glow)

    def _wall(self, tex, tx, tz, dx, dz, y0, y1, face_out=False, widen=0.0):
        """Vertical face on the edge of tile (tx, tz) toward (dx, dz). Faces into the tile unless face_out;
        `widen` runs it on that far past the tile's corners at both ends."""
        cx = (tx + 0.5) * T
        cz = (tz + 0.5) * T
        ex = cx + dx * T / 2
        ez = cz + dz * T / 2
        # Edge endpoints run perpendicular to the direction.
        half = T / 2 + widen
        ax = ex - abs(dz) * half
        az = ez - abs(dx) * half
        bx = ex + abs(dz) * half
        bz = ez + abs(dx) * half
        normal = (float(dx), 0.0, float(dz)) if face_out else (float(-dx), 0.0, float(-dz))
        shade = 0.9 if dx == 0 else 0.78
        cols = rround(T / SEG)
        rows = math.ceil((y1 - y0) / SEG)
        for i in range(cols):
            u0 = i / cols
            u1 = (i + 1) / cols
            px0 = ax + (bx - ax) * u0
            pz0 = az + (bz - az) * u0
            px1 = ax + (bx - ax) * u1
            pz1 = az + (bz - az) * u1
            for r in range(rows):
                ya = y0 + (y1 - y0) * r / rows
                yb = y0 + (y1 - y0) * (r + 1) / rows
                pts = [(px0, ya, pz0), (px1, ya, pz1), (px1, yb, pz1), (px0, yb, pz0)]
                uvs = [((p[0] + p[2]) / T, -p[1] / T) for p in pts]
                self._quad(tex, pts, uvs, normal, shade, ao_floor=y0)

    def _quad(self, tex, pts, uvs, normal, shade, ao_floor=None, glow=False, flat=None):
        a, b, c = pts[0], pts[1], pts[2]
        if _dot(_cross(_sub(b, a), _sub(c, a)), normal) < 0:
            pts = pts[::-1]
            uvs = uvs[::-1]
        batch = self._into if self._into is not None else self.batches[tex]
        if self._into is None:
            for cell in {_cell(p[0], p[2]) for p in pts}:
                self._quad_cells[cell].append((tex, batch.vertex_count))
        colors = []
        lit = []
        for p in pts:
            k = shade
            if ao_floor is not None:
                k *= 0.7 + 0.3 * min((p[1] - ao_floor) / 0.8, 1.0)
            raw = (
                [1.0, 1.0, 1.0] if glow else list(flat) if flat else self.light_at(p[0], p[1], p[2], *normal)
            )
            colors.append([min(max(ch * k, 0.0), 1.0) for ch in raw])
            lit.append((k, *normal, raw))
        for i in (0, 1, 2, 0, 2, 3):
            batch.verts.extend(pts[i])
            batch.uvs.extend(uvs[i])
            batch.colors.extend(colors[i])
            batch.lit.append((lit[i][0], *lit[i][1:4], list(lit[i][4])))
