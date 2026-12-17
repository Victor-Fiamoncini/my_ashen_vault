import itertools
import math
from dataclasses import dataclass, field

from ashen_vault.util import rround
from ashen_vault.world import thin_walls

FLUSH_SEAT = 0.67  # and where chests stand hard against it (`[meta] chests = flush`)
SEAT_DEPTH = 0.6  # how far a chest is pushed back from its tile's centre toward the wall behind it


@dataclass(eq=False)
class Tile:
    """One grid cell. Heights are in meters; ceil None means open sky."""

    solid: bool = False
    walkable: bool = False
    floor: float = 0.0
    ceil: float | None = None
    top: float | None = None
    floor_tex: str | None = None
    wall_tex: str | None = None
    ceil_tex: str | None = None
    liquid: bool = False
    # Deep water (the open sea off the town's quays): no one is cast back ashore from it; you drown.
    deep: bool = False
    # Water you drown in (None: it casts you back ashore), and the key of its words
    # (`world.DROWN_MESSAGES`): "sea" for the sea, or the legend's `drown=` (the town's canal, the
    # drowned city's fountain), which drowns you without being the open sea that `deep` draws.
    drown: str | None = None
    pit: bool = False  # falling in hurts and sends you back to solid ground
    # Hazards: HP lost per tick while standing here, a current (m/s along x, z) that pushes
    # bodies, a walk-speed multiplier (sucking mud), and a sheer chasm (a ravine) that only a
    # ledge or a raft lets you onto.
    hurt: int = 0
    flow: tuple[float, float] | None = None
    slow: float = 1.0
    chasm: bool = False
    # The words for going over a chasm's brink (`world.PLUNGE_MESSAGES`, the legend's `fall=`): Herran's
    # Castle's gorge says you fall into it. None says nothing but the rush of air.
    fall: str | None = None
    # A fouled mire (the Sallow Fen): wading it builds this ailment, (kind, meter points a second),
    # while nothing holds you up out of it (a raised causeway, a stilt-walk). It doesn't count as a
    # hazard: foes wade it too, and you can stand in it.
    afflict: tuple[str, float] | None = None
    # How much of the map's ambient light this tile loses (0 = none, 1 = pitch black): caves and
    # hollows where only torches, glowing fungus and your own light show the way.
    dark: float = 0.0
    # Molten rock: it reads as a pit (you can walk in), but it sears whoever touches it and hauls
    # them back to the last solid ground. It also glows.
    lava: bool = False
    # A thin wall (`world/thin_walls.py`): the slab's thickness in metres; None for a full tile.
    thin: float | None = None
    # The outer face of a ceilinged tile's roof, seen from above on a map with `[meta] roofs = true`
    # (`roof=` in the legend; the mesh builder defaults it to just over the ceiling).
    roof: float | None = None
    roof_tex: str | None = None
    # How a wall is dressed along the faces it turns to open ground (`dress=rampart`: the town's
    # great walls, `world/ramparts.py`), or a floor's ceiling (`dress=roots`, `world/ceiling_roots.py`);
    # None for a bare one.
    dress: str | None = None
    # Ground fog lying over this floor (`mist=<metres>` in the legend: how deep it lies; 0 for none).
    # Only drawn (`world/ground_fog.py`): it hides nothing and stops nothing.
    mist: float = 0.0
    # The light a river at the bottom of its gorge throws up the cliffs over it (`gleam=r,g,b` in the
    # legend): the moon off the water. It fades toward the brinks (`render/mesh_builder.py`).
    gleam: tuple[float, float, float] | None = None
    # What the walls round this floor are faced with, seen from it (`lining=<tex>` in the legend: the
    # prison's ossuary, its skulls only inside), whatever the walls' own texture shows elsewhere.
    lining: str | None = None

    @property
    def hazardous(self):
        return self.liquid or self.pit or self.chasm or self.hurt > 0 or self.flow is not None

    @property
    def needs_footing(self):
        """Water and chasms: only somewhere to stand (a raft, a ledge) lets you onto them."""
        return self.liquid or self.chasm

    @property
    def open_sky(self):
        return self.ceil is None


@dataclass
class EntitySpec:
    """Marker placed in the grid, resolved to an entity at load time."""

    kind: str
    tx: int
    tz: int
    props: dict = field(default_factory=dict)
    marker: str | None = None


class TileMap:
    TILE = thin_walls.TILE

    def __init__(self, name, width, depth, tiles, meta, entities):
        self.name = name
        self.width = width
        self.depth = depth
        self._tiles = tiles
        self._overrides = {}
        self._layouts = {}
        self.meta = meta
        self.entities = entities
        self._edge = Tile(
            solid=True,
            walkable=False,
            floor=0.0,
            ceil=None,
            top=meta.get("edge_top", 4.0),
            wall_tex=meta.get("edge_tex", "stone_brick"),
        )

    def __getitem__(self, key):
        tile = self._overrides.get(key)
        if tile is not None:
            return tile
        tx, tz = key
        if tx < 0 or tz < 0 or tx >= self.width or tz >= self.depth:
            return self._edge
        return self._tiles[tz * self.width + tx]

    def inside(self, tx, tz):
        """Whether (tx, tz) lies on the grid (beyond it is the map's rim)."""
        return 0 <= tx < self.width and 0 <= tz < self.depth

    def set_override(self, key, tile):
        """Swaps the tile at `key` (tx, tz) at runtime, e.g. a floor that crumbles; None restores it."""
        if tile is None:
            self._overrides.pop(key, None)
        else:
            self._overrides[key] = tile
        self._layouts.clear()

    def layout(self, tx, tz):
        """How thin wall tile (tx, tz) is cut into slab and margins (`thin_walls.Layout`); None for any
        other tile."""
        tile = self[tx, tz]
        if not tile.thin:
            return None
        lay = self._layouts.get((tx, tz))
        if lay is None:
            lay = self._layouts[(tx, tz)] = thin_walls.layout(self, tx, tz)
        return lay

    def wall_inset(self, tx, tz, dx, dz):
        """How much farther than its tile's edge the wall at (tx + dx, tz + dz) stands from (tx, tz):
        0 for a full wall, the margin before a thin wall's slab."""
        return thin_walls.inset(self, tx + dx, tz + dz, dx, dz)

    def backed(self, tx, tz, yaw, depth=0.0):
        """Where something facing `yaw` on (tx, tz) stands once set `depth` metres back from its tile's
        centre toward the wall behind it, and on past a thin wall's margin to touch its slab. The
        tile's centre if nothing solid stands behind."""
        x, z = self.center(tx, tz)
        bx, bz = -math.cos(yaw), -math.sin(yaw)
        dx, dz = rround(bx), rround(bz)
        if (dx, dz) == (0, 0) or not self[tx + dx, tz + dz].solid:
            return x, z
        back = depth + self.wall_inset(tx, tz, dx, dz)
        return x + bx * back, z + bz * back

    def wall_behind(self, tx, tz, yaw):
        """The solid tile behind something on (tx, tz) facing `yaw` (the wall a window is set in), or
        None if nothing solid stands there."""
        dx, dz = rround(-math.cos(yaw)), rround(-math.sin(yaw))
        if (dx, dz) == (0, 0):
            return None
        tile = self[tx + dx, tz + dz]
        return tile if tile.solid else None

    def falls(self, tx, tz, least):
        """Where the floor of (tx, tz) falls away more than `least` metres to an open neighbour's floor:
        {(dx, dz): drop}, the four sides and the four corners. Walls, thin ones too, are no fall."""
        floor = self[tx, tz].floor
        out = {}
        for dx, dz in itertools.product((-1, 0, 1), repeat=2):
            nb = self[tx + dx, tz + dz]
            if not nb.solid and floor - nb.floor > least:
                out[(dx, dz)] = floor - nb.floor
        return out

    # yaw for each direction, in the order ties are broken
    FACINGS = (((1, 0), 0.0), ((0, 1), math.pi / 2), ((-1, 0), math.pi), ((0, -1), -math.pi / 2))

    def open_facing(self, tx, tz, reach=3):
        """Yaw pointing toward the most open direction from (tx, tz): how a chest set against a wall
        or tucked into a corner should face."""
        best_yaw, best = 0.0, -1
        for (dx, dz), yaw in self.FACINGS:
            n = 0
            while n < reach and self._standable(tx + dx * (n + 1), tz + dz * (n + 1)):
                n += 1
            if n > best:
                best_yaw, best = yaw, n
        return best_yaw

    WALL_CHECK = (((-1, 0), 0.0), ((1, 0), math.pi), ((0, -1), math.pi / 2), ((0, 1), -math.pi / 2))

    def wall_yaw(self, tx, tz):
        """Yaw facing out of the first solid wall beside (tx, tz), for things hung on walls
        (sconces, banners, shackles); None if the tile stands free."""
        for (dx, dz), yaw in self.WALL_CHECK:
            if self[tx + dx, tz + dz].solid:
                return yaw
        return None

    @property
    def flush_chests(self):
        """Whether this map's chests stand hard against their walls, with no gap behind them."""
        return self.meta.get("chests") == "flush"

    def seated(self, tx, tz, yaw, depth=SEAT_DEPTH):
        """Where something facing `yaw` on (tx, tz) stands once pushed back against the wall behind
        it (a chest's back to the stones), or the tile's centre if nothing solid stands behind."""
        return self.backed(tx, tz, yaw, depth)

    def _standable(self, tx, tz):
        tile = self[tx, tz]
        return tile.walkable and not tile.pit

    def each_tile(self):
        for tz in range(self.depth):
            for tx in range(self.width):
                yield tx, tz, self[tx, tz]

    @staticmethod
    def tile_coord(world):
        return math.floor(world / TileMap.TILE)

    def tile_at(self, wx, wz):
        """The tile under world point (wx, wz). In a thin wall's margin that is the tile lending the
        margin its floor; inside the slab, the wall itself."""
        tx, tz = TileMap.tile_coord(wx), TileMap.tile_coord(wz)
        tile = self[tx, tz]
        if tile.thin:
            owner = self.layout(tx, tz).owner_at(wx - tx * TileMap.TILE, wz - tz * TileMap.TILE)
            if owner is not None:
                return self[owner]
        return tile

    def floor_at(self, wx, wz):
        return self.tile_at(wx, wz).floor

    @staticmethod
    def center(tx, tz):
        return ((tx + 0.5) * TileMap.TILE, (tz + 0.5) * TileMap.TILE)
