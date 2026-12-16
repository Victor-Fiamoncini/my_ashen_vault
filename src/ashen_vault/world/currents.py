"""Running water. A river's texture slides over it the way it flows: where its floor carries you
(`flow=` in its legend, the Greenwater Ford on the Green Trail) at the very speed it pushes you, and for
the river at the bottom of a gorge (`fall=river`), where nobody wades, as `[meta] river_flow = <x> <z>`
says, in metres a second. Over a gorge's river lie two sheets of foam that run faster than the water under
them: streaks down all of it, and white water round whatever stands in its way and in the wake behind.

Pure: this says what moves and how fast; `render/world_view.py` slides the textures."""

from ashen_vault.world.terrain import bridge_spans, build_platforms
from ashen_vault.world.tile_map import TileMap

T = TileMap.TILE
FOAM_Y = 0.07  # metres over the river its foam lies: enough that no depth fight shows from the brink
FOAM_SPAN = 4.5  # metres one tile of a foam sheet's pattern covers, so it never beats with the water's own
WAKE = 3  # tiles downstream of something standing in the river that the water runs white
FAR_FOAM = 70.0  # metres past the grid's edges the foam runs on: beyond, it is too far down to make out
SHEETS = (("river_foam", 1.5), ("white_water", 1.9))  # each sheet's texture, and how much faster it runs


def river_flow(map_):
    """(x, z) metres a second the gorge's river runs at; None on a map that doesn't say."""
    said = map_.meta.get("river_flow")
    if not said:
        return None
    x, z = (float(v) for v in str(said).split())
    return x, z


def _shift(flow, t, span):
    """How far a texture whose tile covers `span` metres has slid after `t` seconds, as a UV offset. Kept
    under one whole tile, so it stays exact however long you play."""
    return tuple((-v * t / span) % 1.0 for v in flow)


def flows(map_):
    """{texture: (x, z) metres a second} of every floor texture that runs."""
    out = {}
    gorge = river_flow(map_)
    for _, _, tile in map_.each_tile():
        if tile.solid or not tile.floor_tex:
            continue
        if tile.flow:
            out[tile.floor_tex] = tile.flow
        elif gorge and tile.fall == "river":
            out[tile.floor_tex] = gorge
    return out


def water_shift(flow, t):
    """The UV offset of a running floor's own texture (one tile of it a map tile) at time `t`."""
    return _shift(flow, t, T)


def foam_shift(sheet, flow, t):
    """The UV offset of foam sheet `sheet` (an index into SHEETS) at time `t`."""
    fast = SHEETS[sheet][1]
    return _shift((flow[0] * fast, flow[1] * fast), t, FOAM_SPAN)


def river_tiles(map_):
    """{(tx, tz): height} of the gorge's river wherever its surface shows: its own tiles, and the roofs
    and caps it is drawn over (the Undertunnel's, sunk beneath it)."""
    tex = {t.floor_tex: t.floor for _, _, t in map_.each_tile() if not t.solid and t.fall == "river"}
    out = {}
    for tx, tz, tile in map_.each_tile():
        if tile.solid:
            if tile.floor_tex in tex:  # (a wall's cap is its floor texture)
                out[tx, tz] = tile.top
        elif tile.fall == "river":
            out[tx, tz] = tile.floor
        elif tile.roof_tex in tex:
            out[tx, tz] = tile.roof
    return out


def white_tiles(map_):
    """The river's tiles where it runs white: beside whatever stands in it (a bridge's piers, an islet)
    and for WAKE tiles downstream of it."""
    flow = river_flow(map_)
    river = river_tiles(map_)
    if not flow or not river:
        return set()
    rows = range(min(z for _, z in river), max(z for _, z in river) + 1)
    stands = {(x, z) for z in rows for x in range(map_.width) if (x, z) not in river}
    platforms = [p for p in build_platforms(map_) if p.kind == "bridge"]
    stands |= {tile for tile, span in bridge_spans(platforms).items() if span.piers and tile in river}
    down = ((flow[0] > 0) - (flow[0] < 0), (flow[1] > 0) - (flow[1] < 0))
    white = set()
    for x, z in stands:
        white.update((x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
        white.update((x + down[0] * k, z + down[1] * k) for k in range(1, WAKE + 1))
    return white & set(river)
