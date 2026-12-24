"""How a World looks: the map's baked mesh and props uploaded to the GPU, and every model drawn each
frame (props, platforms, foes, hazards, projectiles). The World holds the state; this only reads it."""

import math

from ashen_vault.render import (
    castle_props,
    cemetery_models,
    fen_models,
    forge_models,
    fortress_props,
    herran_models,
    loom_chambers,
    loom_dressing,
    loom_models,
    loom_quarters,
    loom_workrooms,
    models,
    moon_models,
    prison_models,
    prop_bake,
    sewer_models,
    sunken_models,
    town_models,
    verdant_models,
)
from ashen_vault.render.mesh_builder import Batch, MeshBuilder
from ashen_vault.render.rig import Rig
from ashen_vault.util import rround
from ashen_vault.world import (
    castle_puzzles,
    currents,
    doors,
    fences,
    gorge,
    great_gate,
    ground_fog,
    sea,
    sky,
    terrain,
    vault,
    villagers,
    winches,
)
from ashen_vault.world.ash import death_phases, rise_phases
from ashen_vault.world.collision import STEP_HEIGHT
from ashen_vault.world.hazards import CrumbleFloor, FlameJet, MagmaVent, SpikeTrap
from ashen_vault.world.tile_map import TileMap
from ashen_vault.world.world import (
    FROG_CROAK,
    LANDMARKS,
    RISE,
    STATIC_PROPS,
    TOWN_PROPS,
    flag,
    hinged,
    maiden_door,
)

CAST_BRIDGES = ("cast", "slab")  # the Verdant Hollow's Old Span and Low Span, baked like props
LADDER_BACK = 0.7  # metres a sewer ladder stands back from its tile's middle, against the wall behind

DOOR_FRAME_SKY = 5.2  # an iron door's masonry under the open sky: tall enough to hide its raised leaf

WOODEN_LIFT_MAPS = ("verdant_hollow",)  # where a plain lift's call plates are rough timber
CASTLE_LIFT_MAPS = ("herrans_castle",)  # where a cage lift's call plates bear Herran's hand

FALL_LIP = 0.4  # metres below the vault a waterfall without its own `top` spills from

SHIMMER_NEAR = 4.0  # metres within which a fake wall's motes give it away

HIT_RED = (2.2, 0.6, 0.5)  # the light a foe glows in the moment a blow lands (Enemy.flashing)

STATUS_TINT = {"poison": (0.45, 1.1, 0.3), "burn": (1.5, 0.7, 0.25)}

DETAIL_RANGE = 14.0  # metres within which fine carving (a statue's claws and fangs) is drawn

MIST_TEX = ("ground_mist", "ground_mist", "ground_wisps")  # each sheet of the ground fog's stipple
MIST_NEAR = 4.0  # metres from the eye within which the ground fog parts round you, so it never fills the view
MIST_RGB = (168, 170, 178)  # the ground fog's own pale ash-grey
MIST_TINT = tuple(c / 255 * prop_bake.BAKE_SCALE for c in MIST_RGB)  # as a baked prop's colour is halved
MIST_GAIN = 1.1  # mist catches the light: a sheet is lit this much over the light baked where it lies
FOAM_TINT = (prop_bake.BAKE_SCALE,) * 3  # a river's foam, in its textures' own colours
FOAM_FLOOR = 0.16  # what light it keeps in the dark, so the river is seen to run at the bottom of its gorge
MIST_FLOOR = 0.06  # and keeps this much of its own pallor in the dark

BEHIND_MARGIN = 3.0  # metres behind the eye a prop may reach and still poke into view (a wide model)


def secret_wall_tex(map_, tx, tz):
    """The texture an illusory wall on tile (tx, tz) takes: that of the real walls beside it (the one
    most of them share; on a tie, north first, then east, south, west), so it passes for one of
    them in any map. With no wall beside it, the side texture of its own tile."""
    texes = [
        map_[tx + dx, tz + dz].wall_tex
        for dx, dz in ((0, -1), (1, 0), (0, 1), (-1, 0))
        if map_[tx + dx, tz + dz].solid and map_[tx + dx, tz + dz].wall_tex
    ]
    if not texes:
        return map_[tx, tz].wall_tex or "stone_brick"
    return max(texes, key=texes.count)


def behind_view(dx, dz, fx, fz, margin=BEHIND_MARGIN):
    """Whether something at (dx, dz) from the eye lies wholly behind it, looking along (fx, fz): the
    view is far narrower than a half turn, so it cannot be seen and need not be drawn."""
    return dx * fx + dz * fz < -margin


class WorldView:
    """The GPU side of a World: its uploaded meshes and baked props, and the drawing of it all."""

    def __init__(self, world, gpu):
        self.world = world
        self.gpu = gpu
        self._meshes = []
        self._sea = None  # the open sea's mesh (`world/sea.py`), drawn with its own thin fog
        self._mist = []  # (mesh, layer) of each sheet of the ground fog (`world/ground_fog.py`)
        self._flows = currents.flows(
            world.map
        )  # the floor textures that run, and how fast (`world/currents.py`)
        self._foam = []  # (mesh, sheet) of the foam over a gorge's river
        self._glitter = None  # (key, mesh) of the sun's path of glints on it
        self._baked = []  # (mesh, tex, chunk, landmark, (cx, cz, reach)) of the static props, `prop_bake`
        self._spans = {}  # ((chunk, landmark), tex): that batch's `prop_bake.Span`s
        self._baking = False
        self.builder = None

    def bake(self):
        """Builds the map's mesh with its light baked in, and uploads it (again, after a fire is lit)."""
        world = self.world
        self.unload()
        lights = MeshBuilder.lights_for(world.map, lit=world._light_on)
        self.builder = MeshBuilder(world.map, lights=lights).build()
        self._meshes = [(self.gpu.upload_batch(b), tex) for tex, b in self.builder.batches.items()]
        if self.builder.sea.vertex_count:
            self._sea = self.gpu.upload_batch(self.builder.sea)
        self._mist = [
            (self.gpu.upload_batch(b), k) for k, b in enumerate(self.mist_batches()) if b.vertex_count
        ]

        self._foam = [
            (self.gpu.upload_batch(b), k) for k, b in enumerate(self.foam_batches()) if b.vertex_count
        ]

    def foam_batches(self):
        """One batch per sheet of foam (`currents.SHEETS`) over the gorge's river: streaks down all of it
        and some way past the grid's edges, white water where it breaks."""
        map_ = self.world.map
        out = [Batch(light=[]) for _ in currents.SHEETS]
        if not currents.river_flow(map_):
            return out
        size = TileMap.TILE
        white = currents.white_tiles(map_)
        for (tx, tz), y in currents.river_tiles(map_).items():
            box = (tx * size, tz * size, (tx + 1) * size, (tz + 1) * size)
            self._foam_quad(out[0], *box, y + currents.FOAM_Y)
            if (tx, tz) in white:
                self._foam_quad(out[1], *box, y + currents.FOAM_Y * 1.6)
        for reach in gorge.reaches(map_):
            for x0, z0, x1, z1 in gorge.river_cells(reach):
                if min(abs(x0 - reach.edge), abs(x1 - reach.edge)) < currents.FAR_FOAM:
                    self._foam_quad(out[0], x0, z0, x1, z1, reach.floor + currents.FOAM_Y)
        return out

    def _foam_quad(self, batch, x0, z0, x1, z1, y):
        pts = [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)]
        for n in (0, 1, 2, 0, 2, 3):
            px, py, pz = pts[n]
            batch.verts.extend(pts[n])
            batch.uvs.extend((px / currents.FOAM_SPAN, pz / currents.FOAM_SPAN))
            batch.colors.extend(FOAM_TINT)
            batch.light.extend(c + FOAM_FLOOR for c in self.builder.model_light_at(px, py, pz))

    def _draw_land(self, gpu):
        """The map's mesh, the water in it sliding the way it runs, and the foam over a gorge's river."""
        t = self.world._time
        for mesh, tex in self._meshes:
            flow = self._flows.get(tex)
            if flow:
                gpu.set_vec2("uvShift", currents.water_shift(flow, t))
            gpu.draw_world_batch(mesh, tex)
            if flow:
                gpu.set_vec2("uvShift", (0.0, 0.0))
        for mesh, k in self._foam:
            gpu.set_vec2("uvShift", currents.foam_shift(k, currents.river_flow(self.world.map), t))
            gpu.draw_baked_batch(mesh, currents.SHEETS[k][0])
        if self._foam:
            gpu.set_vec2("uvShift", (0.0, 0.0))

    def mist_batches(self):
        """One batch per sheet of the map's ground fog (`world/ground_fog.py`): 1 m squares (so the
        affine texturing barely warps) over every misted tile that sheet lies over, at its height,
        lit as a baked prop is (`isModel` -1) by the light baked where it lies, so your torch pales it
        rather than washing it white."""
        world = self.world
        out = [Batch(light=[]) for _ in ground_fog.LAYERS]
        for tx, tz, floor, depth, layers in ground_fog.tiles(world.map):
            x0, z0 = tx * TileMap.TILE, tz * TileMap.TILE
            for k in range(layers):
                batch, span = out[k], ground_fog.LAYERS[k].span
                y = ground_fog.sheet_y(floor, depth, k)
                for i in range(2):
                    for j in range(2):
                        xa, za = x0 + i, z0 + j
                        pts = [(xa, y, za), (xa, y, za + 1), (xa + 1, y, za + 1), (xa + 1, y, za)]
                        for n in (0, 1, 2, 0, 2, 3):
                            px, py, pz = pts[n]
                            batch.verts.extend(pts[n])
                            batch.uvs.extend((px / span, pz / span))
                            batch.colors.extend(MIST_TINT)
                            light = self.builder.model_light_at(px, py, pz)
                            batch.light.extend(c * MIST_GAIN + MIST_FLOOR for c in light)
        return out

    def _draw_mist(self, gpu):
        """The ground fog's sheets, their stippled patterns drifting each its own way."""
        t = self.world._time
        if self._mist:
            gpu.set_float("nearFade", MIST_NEAR)
        for mesh, k in self._mist:
            dx, dz = ground_fog.drift(k, t)
            span = ground_fog.LAYERS[k].span
            gpu.set_vec2("uvShift", (-dx / span, -dz / span))
            gpu.draw_baked_batch(mesh, MIST_TEX[k])
        if self._mist:
            gpu.set_vec2("uvShift", (0.0, 0.0))
            gpu.set_float("nearFade", 0.0)

    def unload(self):
        for mesh, _ in self._meshes:
            self.gpu.unload_mesh(mesh)
        self._meshes = []
        for mesh, _ in self._mist:
            self.gpu.unload_mesh(mesh)
        self._mist = []
        for mesh, _ in self._foam:
            self.gpu.unload_mesh(mesh)
        self._foam = []
        if self._sea is not None:
            self.gpu.unload_mesh(self._sea)
            self._sea = None
        self._unload_glitter()
        self._unload_baked()

    def _unload_baked(self):
        for entry in self._baked:
            self.gpu.unload_mesh(entry[0])
        self._baked = []
        self._spans = {}

    def bake_props(self):
        """Bakes the static props into lit world-space batches, one per chunk, texture and draw range.
        Only a real GPU can: a headless one has no primitives to bake."""
        world = self.world
        tris = getattr(self.gpu, "primitive_tris", None)
        if tris is None:
            return
        self._unload_baked()
        baker = prop_bake.PropBaker(tris, self._bake_light)
        rig = Rig(baker)
        self._baking = True
        try:
            for p in world.props:
                if p.kind not in STATIC_PROPS:
                    continue
                baker.group = (prop_bake.chunk_of(p.tx, p.tz), p.kind in LANDMARKS)
                # big enough for the light to change across it (a colossal pillar, from floor to vault)
                baker.spread = p.kind in (*LANDMARKS, "royal_carpet") or p.props.get("model") == "colossal"
                if p.kind == "earth_face":  # on the wall's face: lit as the room before it is
                    self._model_light(baker, p.x + math.cos(p.yaw), p.y + 1.0, p.z + math.sin(p.yaw))
                elif p.kind == "cliff_growth":  # on the cliff's face: lit as the open gorge before it is
                    self._model_light(baker, p.x + math.cos(p.yaw), p.y + 3.0, p.z + math.sin(p.yaw))
                else:
                    self._model_light(baker, p.x, p.y + 1.0, p.z)
                with rig.entity(p.x, p.y, p.z, p.yaw):
                    self._draw_prop(rig, p)
            self._bake_spans(rig, baker)
        finally:
            self._baking = False
        self._spans = baker.spans
        for ((chunk, landmark), tex), batch in baker.batches.items():
            bounds = prop_bake.batch_bounds(batch)
            self._baked.append((self.gpu.upload_batch(batch), tex, chunk, landmark, bounds))

    def _bake_spans(self, rig, baker):
        """Bakes the Hollow's bridges (CAST_BRIDGES) in with the props, as landmarks over their gorge: they
        stand from the start and never move, and are far too overgrown to draw part by part each frame."""
        for pl in self.world.terrain.platforms:
            if pl.kind != "bridge" or pl.model not in CAST_BRIDGES:
                continue
            tx, tz = TileMap.tile_coord(pl.x), TileMap.tile_coord(pl.z)
            baker.group = (prop_bake.chunk_of(tx, tz), True)
            baker.spread = True
            self._model_light(baker, pl.x, pl.deck + 0.5, pl.z)
            self._draw_cast_bridge(rig, pl)

    def _draw_cast_bridge(self, rig, pl):
        world = self.world
        tile = tx, tz = TileMap.tile_coord(pl.x), TileMap.tile_coord(pl.z)
        with rig.at(pl.x, pl.deck, pl.z, ry=world._bridge_hinge.get(tile, 0.0)):
            if pl.model == "cast":
                verdant_models.cast_span(rig, world._bridge_spans[tile], tx * 7 + tz * 31)
            else:
                verdant_models.low_span(rig, *world._bridge_runs[tile], pl.deck - pl.bottom, tx * 7 + tz * 31)

    def add_light(self, spec):
        """Adds the light of a fire just kindled (the entity `spec`) to the map's mesh and the baked
        props, changing only what it reaches: building either again would stop the game for seconds."""
        light = MeshBuilder.light_for(self.world.map, spec)
        changed = self.builder.add_light(light)
        for mesh, tex in self._meshes:
            if tex in changed:
                self.gpu.recolor(mesh, self.builder.batches[tex], changed[tex])
        for mesh, tex, chunk, landmark, _bounds in self._baked:
            changes = prop_bake.relight(self._spans[(chunk, landmark), tex], self._bake_light, light)
            if changes:
                self.gpu.relight(mesh, changes)

    def _bake_light(self, x, y, z):
        """The light a part of a big baked prop takes at its own centre, as `_model_light` gives it."""
        return [min(c, 1.6) for c in self.builder.model_light_at(x, y, z)]

    def _unload_glitter(self):
        if self._glitter is not None:
            self.gpu.unload_mesh(self._glitter[1])
            self._glitter = None

    def glitter_batch(self, dark=0.0, veil=False):
        """The sun's path of glints on the open sea as an uploadable batch, for where you stand now;
        None without an open sea or a sun over it."""
        world = self.world
        spec = sky.get(world.meta)
        if self._sea is None or spec is None or not spec.sun:
            return None
        z_from = min(tz for _tx, tz, _ in sea.deep_tiles(world.map)) * TileMap.TILE
        frame = int(world._time / sea.GLITTER_FRAME)
        built = sea.glitter(
            rround(world.player.x), rround(world.player.z), z_from, sea.level(world.map), spec.sun_at, frame
        )
        if built is None:
            return None
        verts, uvs, weights = built
        rgb = sky.sun_color(spec, dark, veil)
        batch = Batch(verts=verts, uvs=uvs)
        for w in weights:
            batch.colors.extend(c * w for c in rgb)
        return batch

    def _draw_sea(self, gpu, fog_range, dark, veil):
        """The open sea under its own thin fog, so it runs on to the horizon, and the sun's glints."""
        world = self.world
        if self._sea is None:
            return
        gpu.set_vec2("fogRange", sea.fog_range(fog_range))
        gpu.draw_world_batch(self._sea, "water")
        key = (
            rround(world.player.x),
            rround(world.player.z),
            int(world._time / sea.GLITTER_FRAME),
            rround(dark * 48),
            veil,
        )
        if self._glitter is None or self._glitter[0] != key:
            self._unload_glitter()
            batch = self.glitter_batch(dark, veil)
            if batch is not None:
                self._glitter = (key, gpu.upload_batch(batch))
        if self._glitter is not None:
            gpu.set_vec2("fogRange", sea.glitter_fog_range(fog_range))
            gpu.draw_world_batch(self._glitter[1], "glitter")
        gpu.set_vec2("fogRange", fog_range)

    def draw(self, rig, gpu, fog_range=(8.0, 40.0), dark=0.0, veil=False):
        world = self.world
        player = world.player
        self._draw_land(gpu)
        self._draw_sea(gpu, fog_range, dark, veil)
        gpu.set_float("isModel", 1.0)
        sight = world.meta.get("fog_range", [0, 40])[1] + 2
        # Small models stop being drawn sooner than the fog's end on a map that sees far (the
        # fortress from its bridge); landmarks are drawn as far as the eye can see.
        far = min(float(world.meta.get("model_range", sight)), sight)
        if "indoor_range" in world.meta and world.map.tile_at(player.x, player.z).ceil is not None:
            far = min(far, float(world.meta["indoor_range"]))  # under a roof the far rooms are walled off
        fx, fz = player.forward()
        self._draw_baked(gpu, sight, far, fx, fz)
        gpu.set_float("isModel", 1.0)
        for p in world.props:
            baked = p.kind in STATIC_PROPS and self._baked
            live = LIVE_PARTS.get(p.kind)
            if baked and live is None:
                continue
            if math.hypot(p.x - player.x, p.z - player.z) > (sight if p.kind in LANDMARKS else far):
                continue
            if p.kind not in LANDMARKS and behind_view(p.x - player.x, p.z - player.z, fx, fz):
                continue
            self._model_light(gpu, p.x, p.y + 1.0, p.z)
            with rig.entity(p.x, p.y, p.z, p.yaw):
                if not baked:
                    self._draw_prop(rig, p)
                if live is not None:
                    live(self, rig, p, world._time)
        self._draw_crows(rig, gpu, far, fx, fz)
        for (tx, tz), rise in world._thorns.items():
            x, z = TileMap.center(tx, tz)
            if math.hypot(x - player.x, z - player.z) > far:
                continue
            y = world.map[tx, tz].floor
            self._model_light(gpu, x, y + 0.5, z)
            with rig.at(x, y, z):
                models.thorn_plant(rig, tx * 7 + tz * 3, world._time, rise)
        for pl in world.terrain.platforms:
            cast = pl.kind == "bridge" and pl.model in CAST_BRIDGES
            if cast and self._baked:
                continue
            stone = pl.kind == "bridge" and pl.rise
            # A stone bridge is a landmark over its gorge, drawn as far as the eye can see.
            if math.hypot(pl.x - player.x, pl.z - player.z) > (sight if stone else far):
                continue
            if cast:
                self._model_light(gpu, pl.x, pl.deck + 0.5, pl.z)
                self._draw_cast_bridge(rig, pl)
                continue
            if stone:  # a stone bridge, sunk in its chasm or rising out of it
                y = pl.risen_y
                self._model_light(gpu, pl.x, y + 0.5, pl.z)
                span = world._bridge_spans[TileMap.tile_coord(pl.x), TileMap.tile_coord(pl.z)]
                with rig.at(pl.x, y, pl.z):
                    moon_models.great_bridge(rig, span, world._time, moving=not pl.locked and not pl.afloat)
                continue
            self._model_light(gpu, pl.x, pl.deck + 0.5, pl.z)
            shake = math.sin(world._time * 40) * 0.03 * pl.creaking
            with rig.at(pl.x, pl.deck - pl.sink + shake, pl.z):
                if pl.kind == "lift":
                    chain_h = winches.pulley_height(world.map, pl) - pl.deck
                    models.lift(
                        rig, world._time, pl.moving, chain_h, pl.model, pl.doors, pl.plate_sink, pl.locked
                    )
                elif pl.kind == "raft":
                    models.raft(rig, world._time)
                elif pl.kind == "ledge":
                    models.ledge(rig, pl.creaking, int(pl.x * 3 + pl.z * 7))
                elif pl.kind == "boards":
                    models.boards(rig, pl.creaking, broken=not pl.afloat)
                elif pl.kind == "ward":
                    sunken_models.ward_deck(rig, world._time + pl.x * 0.1, pl.lowered, pl.ward)
                elif pl.kind == "bridge":
                    tile = (TileMap.tile_coord(pl.x), TileMap.tile_coord(pl.z))
                    with rig.at(0, 0, 0, ry=world._bridge_hinge.get(tile, 0.0)):
                        if pl.model == "rotten":
                            fen_models.rotten_drawbridge(rig, pl.lowered, *world._bridge_runs[tile])
                        elif pl.model == "watchtower":
                            fen_models.watchtower_bridge(rig, pl.lowered, *world._bridge_runs[tile])
                        elif pl.model == "lane":
                            loom_dressing.lane_bridge(rig)
                        else:
                            models.bridge(rig, pl.lowered)
                else:
                    models.plank(rig, pl.creaking)
            for c in pl.calls:
                with rig.entity(c.x, c.floor, c.z, math.atan2(c.z - pl.z, c.x - pl.x)):
                    draw_call_plate(rig, world, pl, c)
        for chute in world.terrain.chutes:
            y = world.map.floor_at(chute.x, chute.z)
            self._model_light(gpu, chute.x, y + 0.8, chute.z)
            back = terrain.PILE_BACK
            with rig.at(
                chute.x - chute.ux * back, y, chute.z - chute.uz * back, ry=math.atan2(chute.ux, chute.uz)
            ):
                models.log_pile(rig, chute.stock, world._time, chute.t / chute.every if chute.active else 0.0)
        for log in world.terrain.logs:
            if math.hypot(log.x - player.x, log.z - player.z) > far:
                continue
            self._model_light(gpu, log.x, log.y + 0.5, log.z)
            yaw = math.atan2(log.dx, log.dz)
            with rig.at(log.x, log.y + terrain.LOG_R, log.z, ry=yaw):
                models.rolling_log(rig, log.spin)
        for pod in world.terrain.pods:
            if math.hypot(pod.x - player.x, pod.z - player.z) > far:
                continue
            self._model_light(gpu, pod.x, pod.y + 0.5, pod.z)
            with rig.at(pod.x, pod.y, pod.z):
                models.spore_pod(rig, world._time, pod.cloud, pod.t / pod.every)
        for e in world.enemies:
            if math.hypot(e.x - player.x, e.z - player.z) > far:
                continue
            y = world.enemy_y(e)
            self._model_light(gpu, e.x, y + 1.0, e.z, flash=e.flashing, tint=STATUS_TINT.get(e.afflicted))
            forming = e.state in ("ashes", "rising") and e.type.rise == "ash"
            if forming:  # the heap it waits in, sinking as it rises out of it
                with rig.at(e.x, y, e.z):
                    if e.type.ash_spread:  # a giant's ash, spread wide over the floor, drawn in under it
                        cemetery_models.ash_spread(
                            rig, world._time, e.rise_progress, e.radius * e.type.ash_spread
                        )
                    cemetery_models.ash_heap(rig, world._time, e.rise_progress, max(e.radius, 0.8) * 1.2)
                if e.state == "ashes":
                    continue
            dying = not e.alive or forming
            if dying:
                ashen, dissolve = rise_phases(e.rise_progress) if forming else death_phases(e.death_progress)
                gpu.set_float("ashen", ashen)
                gpu.set_float("dissolve", dissolve)
                gpu.set_vec2("dissolveSpan", world.body_span(e))
            with rig.entity(e.x, y, e.z, e.yaw):
                models.enemy(rig, e)
            if dying:
                gpu.set_float("ashen", 0.0)
                gpu.set_float("dissolve", 0.0)
        for h in world.hazards:
            if math.hypot(h.x - player.x, h.z - player.z) > far:
                continue
            y = world.map[h.tx, h.tz].floor
            if isinstance(h, CrumbleFloor):
                self._model_light(gpu, h.x, h.floor + 0.5, h.z)
                with rig.at(h.x, h.floor, h.z):
                    models.crumble_slab(rig, h.shake, h.drop, h.rise, world._time + h.tx)
            elif isinstance(h, SpikeTrap):
                self._model_light(gpu, h.x, y + 0.5, h.z)
                with rig.at(h.x, y, h.z):
                    models.spikes(rig, h.height)
            elif isinstance(h, FlameJet):
                self._model_light(gpu, h.x, y + 0.5, h.z, flash=h.reach > 0)
                with rig.at(h.x, y, h.z, ry=-math.atan2(h.dz, h.dx)):
                    forge_models.flame_jet(rig, h.glow, h.reach, h.length * TileMap.TILE, world._time)
            elif isinstance(h, MagmaVent):
                gpu.model_light((1.6, 1.2, 1.0))
                with rig.at(h.x, y, h.z):
                    forge_models.magma_vent(rig, world._time + h.tx)
            else:
                self._model_light(gpu, h.x, y + 1.5, h.z)
                with rig.at(h.x, h.pivot_y, h.z, ry=0 if h.axis == "x" else -math.pi / 2):
                    models.pendulum(rig, h.angle, h.length)
        for f in world.eruptions:
            self._model_light(gpu, f.x, f.floor + 0.5, f.z)
            with rig.at(f.x, f.floor, f.z):
                if f.style == "hands":
                    cemetery_models.ash_hands(rig, f.glow, f.flame, world._time + f.x)
                elif f.style == "filth":
                    sewer_models.filth_burst(rig, f.flame, world._time + f.x)
                elif f.style == "moon":
                    moon_models.moonbeam(rig, f.glow, f.flame, world._time + f.x)
                elif f.style == "core":
                    sunken_models.core_burst(rig, f.glow, f.flame, world._time, f.radius)
                elif f.style == "boulder":
                    sunken_models.boulder_mark(rig, f.glow, f.flame, world._time, f.radius)
                elif f.style == "sun":
                    herran_models.sunburst(rig, f.glow, f.flame, world._time, f.radius)
                elif f.style == "grafts":
                    herran_models.graft_hands(rig, f.glow, f.flame, world._time, f.radius)
                elif f.style == "elixir":
                    herran_models.elixir_splash(rig, f.glow, f.flame, world._time, f.radius)
                else:
                    models.eruption(rig, f.glow, f.flame, world._time, f.radius)
            bomb = f.bomb()
            if bomb:
                gpu.model_light((1.6, 1.4, 1.2))
                with rig.at(*bomb):
                    if f.style == "core":
                        sunken_models.core_shard(rig, world._time + f.x)
                    elif f.style == "boulder":
                        sunken_models.boulder(rig, world._time, world._time)
                    elif f.style == "elixir":
                        herran_models.elixir_flask(rig, world._time)
                    else:
                        forge_models.magma_bomb(rig, world._time)
        for w in world.shockwaves:
            if w.style in ("ash", "squeal", "blink"):  # lit by the room rather than glowing
                self._model_light(gpu, w.x, w.floor + 1.0, w.z)
            else:
                gpu.model_light((1.6, 1.4, 1.2))
            with rig.at(w.x, w.floor, w.z):
                if w.style == "ash":
                    cemetery_models.ash_billow(rig, w.progress, w.radius, world._time)
                elif w.style == "squeal":
                    sewer_models.squeal_ring(rig, w.progress, w.radius)
                elif w.style == "blink":
                    moon_models.blink_mist(rig, w.progress, w.radius)
                elif w.style == "core":
                    sunken_models.core_ring(rig, w.progress, w.radius)
                else:
                    models.shockwave_ring(rig, w.progress, w.radius)
        for d in world.devils:
            self._model_light(gpu, d.x, d.floor + 1.0, d.z)
            with rig.at(d.x, d.floor, d.z):
                cemetery_models.dust_devil(rig, d.strength, world._time + d.x)
        self._draw_ash(rig, gpu, far)
        self._draw_mist(gpu)
        gpu.set_float("isModel", 1.0)
        for g in world.gouts:
            if g.style == "ash":
                self._model_light(gpu, g.x, g.y, g.z)
            else:
                gpu.model_light((1.6, 1.4, 1.2))
            for i, (x, y, z, size, heat) in enumerate(g.puffs()):
                with rig.at(x, y, z):
                    if g.style == "ash":
                        cemetery_models.dust_puff(rig, size, heat, world._time, seed=i * 1.7)
                    else:
                        models.gout_puff(rig, size, heat, world._time, seed=i * 1.7)
        for pr_ in world.projectiles:
            gpu.model_light((1.6, 1.4, 1.2))
            if pr_.effect in (
                "arrow",
                "thunder",
                "thorn",
                "mote",
                "lance",
                "crescent",
                "rift",
                "moonray",
            ):  # point first
                heading = -math.atan2(pr_.dz, pr_.dx)
                climb = math.atan2(pr_.dy, math.hypot(pr_.dx, pr_.dz))
                with rig.at(pr_.x, pr_.y, pr_.z, ry=heading, rz=climb):
                    if pr_.effect == "arrow":
                        forge_models.arrow(rig, pr_.rgb)
                    elif pr_.effect == "thorn":
                        models.thorn_shot(rig, pr_.rgb, world._time)
                    elif pr_.effect == "mote":
                        forge_models.mote(rig, world._time + id(pr_) % 7)
                    elif pr_.effect == "lance":
                        moon_models.frost_lance(rig, pr_.rgb, world._time + id(pr_) % 3)
                    elif pr_.effect == "crescent":
                        moon_models.crescent_wave(rig, pr_.rgb, pr_.width, pr_.life, world._time)
                    elif pr_.effect == "rift":
                        sunken_models.rift_lance(rig, pr_.rgb, world._time + id(pr_) % 3)
                    elif pr_.effect == "moonray":  # its tail stops short of the eye it left
                        tail = math.dist((pr_.x, pr_.z), (world.player.x, world.player.z)) - 1.0
                        moon_models.moon_ray(rig, pr_.rgb, pr_.width, pr_.life, world._time, tail)
                    else:
                        forge_models.thunder_spear(rig, world._time)
                continue
            if pr_.effect not in ("web", "flare", "mote") and models.fiery(pr_.rgb):
                speed = math.sqrt(pr_.dx**2 + pr_.dy**2 + pr_.dz**2) or 1.0
                with rig.at(pr_.x, pr_.y, pr_.z):  # a fireball, its embers trailing behind it
                    models.bolt(
                        rig, pr_.rgb, world._time, (-pr_.dx / speed, -pr_.dy / speed, -pr_.dz / speed)
                    )
                continue
            with rig.at(pr_.x, pr_.y, pr_.z, ry=world._time * 6):
                if pr_.effect == "web":
                    models.web_shot(rig, world._time)
                elif pr_.effect == "flare":
                    models.flare(rig, pr_.rgb, min(pr_.life / 0.45, 1.0), world._time)
                elif pr_.effect == "mote":
                    forge_models.mote(rig, world._time)
                elif pr_.effect == "ash":
                    cemetery_models.ash_clod(rig, world._time)
                else:
                    models.bolt(rig, pr_.rgb, world._time)

    def _draw_crows(self, rig, gpu, far, fx, fz):
        """The crows (`world/crows.py`): perched and idling, or flapping away."""
        world = self.world
        player = world.player
        for c in world.crows:
            x, y, z, yaw = c.at()
            if math.hypot(x - player.x, z - player.z) > far or behind_view(
                x - player.x, z - player.z, fx, fz
            ):
                continue
            self._model_light(gpu, x, y + 0.2, z)
            near = math.hypot(x - player.x, z - player.z) < DETAIL_RANGE
            with rig.entity(x, y, z, yaw):
                cemetery_models.crow(rig, world._time, c.seed, c.flown, near)

    def _draw_ash(self, rig, gpu, far):
        world = self.world
        player = world.player
        for f in world.ash:
            if math.hypot(f.x - player.x, f.z - player.z) > far:
                continue
            self._model_light(gpu, f.x, f.y, f.z)
            s = f.size * (0.3 + 0.7 * f.fade)
            rig.part("cube", f.x, f.y, f.z, s, s, s, f.rgb, rx=f.spin, ry=f.spin * 0.7, glow=f.ember)

    def _draw_baked(self, gpu, sight, far, fx, fz):
        """The baked static props, chunk by chunk, culled like single props by range and heading, each
        batch by the ground it really covers (a long stair reaches far out of its chunk)."""
        player = self.world.player
        for mesh, tex, _chunk, landmark, (cx, cz, reach) in self._baked:
            dx, dz = cx - player.x, cz - player.z
            if math.hypot(dx, dz) - reach > (sight if landmark else far):
                continue
            if behind_view(dx, dz, fx, fz, BEHIND_MARGIN + reach):
                continue
            gpu.draw_baked_batch(mesh, tex)

    def _model_light(self, gpu, x, y, z, flash=False, tint=None):
        world = self.world
        light = HIT_RED if flash else [min(c, 1.6) for c in self.builder.model_light_at(x, y, z)]
        if tint and not flash:
            pulse = 0.6 + 0.4 * math.sin(world._time * 6)
            light = [c * (1 - 0.5 * pulse) + t * pulse for c, t in zip(light, tint, strict=True)]
        if self._baking:
            gpu.at = (x, y, z)
        gpu.model_light(light)

    def _ceil_h(self, p):
        """Height of the ceiling above a prop's floor (3.2 m under open sky)."""
        world = self.world
        tile = world.map[p.tx, p.tz]
        return (tile.ceil or tile.floor + 3.2) - tile.floor

    def _draw_prop(self, rig, p):
        draw = PROP_DRAWERS.get(p.kind)
        if draw:
            draw(self, rig, p, self.world._time)

    def _fall_top(self, p):
        """How high over its floor a `waterfall` pours from: its `top=`, else from a fissure just under
        the cavern's vault overhead."""
        world = self.world
        if "top" in p.props:
            return float(p.props["top"])
        if world.vault is None:
            return 12.0
        return world.vault.height_at(p.x, p.z) - FALL_LIP - p.y

    def _draw_town_prop(self, rig, p, k, t):
        world = self.world
        seed = p.tx * 7 + p.tz * 3
        if k == "roof":
            w, d = (int(v) for v in p.props.get("span", "2,2").split(","))
            town_models.roof(
                rig,
                w,
                d,
                ridge=p.props.get("ridge", "x"),
                top=float(p.props.get("top", "4.2")),
                pitch=float(p.props.get("pitch", "2.4")),
                tex=p.props.get("tex", "roof"),
                wall_tex=p.props.get("wall", "timber"),
                eave=float(p.props.get("eave", "0.35")),
                hip=flag(p.props, "hip"),
            )
        elif k == "silent_bell":
            town_models.silent_bell(rig, t)
        elif k == "cathedral_spire":  # `base=` lifts it onto the roof's ridge
            with rig.at(0, float(p.props.get("base", "0")), 0):
                town_models.cathedral_spire(rig, float(p.props.get("height", "18")))
        elif k == "cathedral_tower":  # `shift=dx,dz` centres it over the tiles it stands on
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            with rig.at(dx, 0, dz):
                town_models.cathedral_tower(
                    rig,
                    float(p.props.get("height", "15")),
                    float(p.props.get("width", "3.8")),
                    "turret" not in p.props,
                    float(p.props.get("helm", "7")),
                )
        elif k == "chapel_tower":  # `shift=dx,dz` sets it over the doorway it stands on
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            with rig.at(dx, 0, dz):
                town_models.chapel_tower(rig, float(p.props.get("height", "13.4")))
        elif k == "flying_buttress":
            town_models.flying_buttress(rig, seed, float(p.props.get("top", "9")))
        elif k == "stained_window":
            town_models.stained_window(rig, seed)
        elif k == "stone_vault":  # `size=` its length and span, `shift=` from its tile to its middle
            length, width = (float(v) for v in p.props["size"].split(","))
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            # where its middle lies along the nave, which runs along its yaw: tile edges fall on multiples of
            # TILE whichever way it runs
            cx = p.x * math.cos(p.yaw) + p.z * math.sin(p.yaw) + dx
            edges = range(
                math.floor((cx - length / 2) / TileMap.TILE), math.ceil((cx + length / 2) / TileMap.TILE) + 1
            )
            ribs = [e * TileMap.TILE - cx for e in edges if abs(e * TileMap.TILE - cx) < length / 2 - 0.2]
            with rig.at(dx, 0, dz):
                town_models.stone_vault(rig, length, width, float(p.props.get("spring", "3.4")),
                                        float(p.props.get("crown", "6.4")), ribs,
                                        p.props.get("stone", "town"))  # fmt: skip
        elif k in ("rose_window", "crest_plaque", "shutters", "balcony", "jetty"):  # `rise=`: up the wall
            with rig.at(0, float(p.props.get("rise", RISE[k])), 0):
                if k == "rose_window":
                    town_models.rose_window(rig, seed)
                elif k == "crest_plaque":
                    town_models.crest_plaque(rig, seed)
                elif k == "shutters":  # an oak frame in a half-timbered wall, dressed stone in any other
                    wall = world.map.wall_behind(p.tx, p.tz, p.yaw)
                    look = int(p.props.get("seed", seed))  # `seed=`: the windows of one house alike
                    timber = wall is not None and wall.wall_tex == "timber"
                    town_models.shutters(rig, look, timber=timber, broken=flag(p.props, "broken"))
                elif k == "jetty":
                    town_models.jetty(
                        rig, seed, int(p.props.get("len", "3")), float(p.props.get("height", "2.4"))
                    )
                else:
                    town_models.balcony(rig, seed, p.props.get("roof_tex", "clay_tile"))
        elif k == "door_arch":
            town_models.door_arch(
                rig,
                seed,
                float(p.props.get("height", "3.2")),
                float(p.props.get("spring", "2.2")),
                "rose" in p.props,
                leaf=not hinged(p.props),  # a house's own door is drawn apart, as it swings
            )
        elif k == "cathedral_portal":  # `rose=` sets the height of the great rose over it
            town_models.cathedral_portal(
                rig,
                seed,
                float(p.props.get("height", "9")),
                float(p.props.get("rose", "10.6")),
                float(p.props.get("gable", "3.5")),
                float(p.props.get("span", "14.7")),
            )
        elif k in ("grand_stair", "stair_flight"):  # down along its yaw from its top tile
            town_models.grand_stair(
                rig,
                int(p.props.get("run", "5")),
                int(p.props.get("width", "3")),
                float(p.props.get("rise", "0.4")),
                int(p.props.get("steps", "4")),
                float(p.props.get("offset", "0")),
                cheeks=k == "grand_stair",
            )
        elif k == "nave_runner":
            ends = p.props.get("ends", "head,foot").split(",")
            town_models.nave_runner(rig, int(p.props.get("length", "12")), "head" in ends, "foot" in ends)
        elif k == "house_door":
            town_models.house_door(rig, p.open_t, float(p.props.get("spring", "2.2")), seed)
        elif k == "roof_turret":  # `shift=dx,dz` sets it out on the house's corner
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            with rig.at(dx, float(p.props.get("rise", "4.2")), dz):
                town_models.roof_turret(
                    rig,
                    seed,
                    float(p.props.get("height", "3.2")),
                    float(p.props.get("radius", "0.9")),
                    float(p.props.get("cap", "3.6")),
                    p.props.get("roof_tex", "clay_tile"),
                )
        elif k == "rampart_bay":
            town_models.rampart_bay(
                rig, p.props["kind"], float(p.props["height"]), seed, p.props.get("wall", "rough_stone")
            )
        elif k == "wall_tower":
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            with rig.at(dx, 0, dz):
                town_models.wall_tower(
                    rig,
                    seed,
                    float(p.props.get("height", "10")),
                    float(p.props.get("radius", "2.2")),
                    float(p.props.get("cap", "5")),
                    p.props.get("capped", "true") != "false",
                )
        elif k == "banner_pole":
            town_models.banner_pole(rig, t, seed, p.props.get("style"))
        elif k == "fountain":
            town_models.fountain(rig, t, seed)
        elif k == "bench":
            town_models.bench(rig, seed)
        elif k == "hand_cart":
            town_models.hand_cart(rig, seed)
        elif k == "town_statue":
            town_models.town_statue(rig, seed)
        elif k == "hay_wagon":
            town_models.hay_wagon(rig, seed)
        elif k == "cargo":
            town_models.cargo(rig, seed)
        elif k == "pew":
            town_models.pew(rig, seed)
        elif k == "window":
            town_models.window(rig, seed)
            if "pair" in p.props:  # its twin across a one-tile room, mirrored over the tile's middle
                cx, cz = TileMap.center(p.tx, p.tz)
                with rig.at(2 * math.hypot(p.x - cx, p.z - cz), 0, 0, ry=math.pi):
                    town_models.window(rig, seed + 1)
        elif k == "bed":
            town_models.bed(rig, seed)
        elif k == "cupboard":
            town_models.cupboard(rig, seed)
        elif k == "shelf":
            town_models.shelf(rig, seed)
        elif k == "hearth":
            if "chimney" in p.props:
                verdant_models.hearth(rig, p.props["chimney"], self._ceil_h(p), t + p.tx)
            else:
                town_models.hearth(rig, t + p.tx)
        elif k == "fence":  # its hurdles run on into the fences and walls beside it
            town_models.fence(rig, seed, fences.fence_arms(world.map, p.tx, p.tz, world._fences))
        elif k == "lamp_post":
            town_models.lamp_post(rig, t + p.tx)
        elif k == "boat":
            town_models.boat(rig, t, seed)
        elif k == "shop_sign":
            town_models.shop_sign(rig, p.props.get("emblem", "anvil"))
        elif k == "forge_bellows":
            town_models.forge_bellows(rig, seed)
        elif k == "grindstone":
            town_models.grindstone(rig, seed)
        elif k == "weapon_rack":
            town_models.weapon_rack(rig, seed)
        elif k == "armor_stand":
            town_models.armor_stand(rig, seed)
        elif k == "katana_stand":
            town_models.katana_stand(rig, seed)
        elif k == "bookcase":
            town_models.bookcase(rig, seed, scrolls=p.props.get("style") == "scrolls")
        elif k == "drawers":
            town_models.drawers(rig, seed, apothecary=p.props.get("style") == "apothecary")
        elif k == "dormer":  # `y=` lifts it onto its roof's slope
            with rig.at(0, float(p.props.get("y", "5.6")), 0):
                town_models.dormer(rig, seed, p.props.get("roof_tex", "clay_tile"))
        elif k == "pentice":
            town_models.pentice(
                rig,
                seed,
                int(p.props.get("len", "1")),
                float(p.props.get("height", "2.5")),
                p.props.get("roof_tex", "clay_tile"),
            )
        elif k == "outside_stair":
            town_models.outside_stair(
                rig,
                seed,
                int(p.props.get("run", "2")),
                float(p.props.get("rise", "3")),
                flag(p.props, "flip"),
            )
        elif k == "street_arch":  # `shift=dx,dz` centres it between two tiles, over a street of even width
            dx, dz = (float(v) for v in p.props.get("shift", "0,0").split(","))
            with rig.at(dx, 0, dz):
                town_models.street_arch(
                    rig, seed, int(p.props.get("width", "3")), p.props.get("style", "crenel")
                )


def _draw_pillar(view, rig, p):
    seed = p.tx * 3 + p.tz
    cavern = getattr(view.builder, "vault", None)
    if p.props.get("model") == "colossal" and cavern is not None:  # up to the cavern's vault
        floor = view.world.map[p.tx, p.tz].floor
        sunken_models.colossal_pillar(rig, seed, cavern.column_height(floor, p.x, p.z))
    else:
        models.pillar(rig, seed, view._ceil_h(p))


def _draw_torch(view, rig, p, t):
    if p.props.get("model") == "castle":  # Herran's Castle's: held out from the wall in an iron hand
        castle_props.castle_sconce(rig, t + p.tx)
    elif p.wall:
        models.sconce(rig, t + p.tx)
    else:
        models.torch(rig, t)


def _draw_altar(view, rig, p, t):
    if p.props.get("model") == "moon":  # the vigil chapel's, the Moonbrand planted in it
        moon_models.moon_altar(rig, p.open_t > 0, t)
    elif p.props.get("model") == "lyra":  # Vesperholm's, the old god holding out the Argent Sigil

        def offering(r):
            with r.at(0, 0, 0, ry=math.sin(t * 0.9) * 0.3, s=0.24):
                models.sigil(r, p.props.get("item", "argent_sigil"), t)

        moon_models.lyra_altar(rig, p.open_t > 0, t, offering)
    elif p.props.get("model") == "ash":  # the cemetery chapel's, the Flame Bolt's scroll laid on it

        def scroll(r):
            with r.at(0, 0.02, 0, s=0.42):
                models.scroll(r, p.props.get("item", "scroll_flame"), t)

        cemetery_models.scroll_altar(rig, p.open_t > 0, t, scroll)
    else:
        models.warden_altar(rig, p.open_t > 0, t, p.props.get("model", "warden"))


def _draw_lyra(view, rig, p, t):
    """A colossus of Lyra, broken as its `seed=` (or its tile) has it; `model=overgrown` is the jungle's."""
    seed = int(p.props.get("seed", p.tx * 7 + p.tz))
    draw = verdant_models.lyra_overgrown if p.props.get("model") == "overgrown" else prison_models.lyra_ruin
    draw(rig, seed)


def _draw_door(view, rig, p, t):
    world = view.world
    if p.props.get("boss"):
        a = world.arena_at_door(p)
        great = _great_gate(view, rig, p)
        tile = world.map[p.tx, p.tz]
        frame = None
        if great is None:  # under the sky its masonry rises to the walls either side, if both are walls
            rise = great_gate.wall_rise(world.map, p.tx, p.tz, p.axis)
            frame = (tile.ceil - tile.floor) if tile.ceil is not None else rise
        if a and a.fogged(world.flags):
            height = models.BOSS_DOOR_TOP if great is None else models.GREAT_DOOR_TOP
            if tile.ceil is not None:
                height = min(height, tile.ceil - tile.floor)
            if great is not None:  # its masonry stays round the fog
                models.boss_door(
                    rig, 0.0, p.axis, t, lit=True, boss=p.props["boss"], great=great, leaves=False
                )
            models.fog_gate(rig, t, p.axis, a.sealed, height)
            lit = True
        else:
            lit = not (a and a.cleared(world.flags))
            models.boss_door(rig, p.open_t, p.axis, t, lit=lit, boss=p.props.get("boss"), great=great)
        if frame is not None and frame > models.BOSS_DOOR_TOP:  # the wall over it, up to the ceiling
            _infill_light(view, rig, p, frame)
            models.boss_door_infill(rig, p.axis, p.props["boss"], frame, t, lit)
    elif doors.is_plain(p.props):  # hinged, swinging away from its opener, the wall closed over it
        tile = world.map[p.tx, p.tz]
        frame = (tile.ceil - tile.floor) if tile.ceil is not None else _flank_top(world, p) - tile.floor
        models.door(rig, p.open_t, p.axis, style="plank", frame=frame, swing=door_swing(p),
                    wall_tex=_flank_tex(world, p))  # fmt: skip
    else:
        tile = world.map[p.tx, p.tz]
        style = p.props.get("model", "wood")
        frame = (tile.ceil - tile.floor) if tile.ceil is not None else DOOR_FRAME_SKY
        capped = style == "grille" and tile.ceil is None
        walled = style in ("wood", "withy")  # the wall closed over it, as over a plain one
        if (capped or walled) and tile.ceil is None:  # under the sky, only as high as the walls either side
            frame = _flank_top(world, p) - tile.floor
        eyes = world.seal_eyes(p)
        bar = DOOR_BARS.get((p.axis, p.props.get("from")), 0)
        swing = door_swing(p) if doors.swings_away(p.props) else 1
        portals = ()
        if style == "loom":  # carved stone and gilt, lit as the room you see it from, not its dark doorway
            portals = _portal_sides(world, p)
            _infill_light(view, rig, p, 4.0)
        elif style == "chamber":  # its wood too is lit as the room you see it from
            _infill_light(view, rig, p, 3.0)
        walled = walled or style in ("cell", "loom", "chamber")
        models.door(rig, p.open_t, p.axis, style=style, frame=frame, eyes=eyes, t=t, bar=bar, capped=capped,
                    swing=swing, portals=portals, wall_tex=_flank_tex(world, p) if walled else None,
                    look=p.props.get("style"))  # fmt: skip


def _portal_sides(world, p):
    """The sides (+1, -1 along its slab's local X) of a door of Luciana's Castle with the room for its
    carved portal: open floor before it and before the wall either side, and the height for its gable."""
    sides = []
    for side in (1, -1):
        dx, dz = (side, 0) if p.axis == "x" else (0, -side)  # as DOOR_BARS
        front = [world.map[p.tx + dx + i * dz, p.tz + dz + i * dx] for i in (-1, 0, 1)]
        if all(t.walkable and (t.ceil is None or t.ceil - p.y >= loom_dressing.PORTAL_HIGH) for t in front):
            sides.append(side)
    return tuple(sides)


def _lying(p):
    """How a dead gaoler lies: his `pose=`, or else as his seed has it if a wall is at his back to slump
    or sit against, face down if he fell out in the open."""
    return p.props.get("pose") or (None if p.wall else "face_down")


def door_swing(p):
    """Which way along its slab's local X a hinged door's leaf swings: toward the side the world says
    (`doors.swings_toward`), away from whoever opened it."""
    return DOOR_BARS[p.axis, doors.swings_toward(p.axis, p.opened_from)]


# A one-way door's barred side (`door from=`) along its slab's local X: an "x" door's X is the world's,
# a "z" door's is turned a quarter, so its +X faces north (-Z).
DOOR_BARS = {("x", "e"): 1, ("x", "w"): -1, ("z", "n"): 1, ("z", "s"): -1}


def _flanks(world, p):
    """The wall tiles a door stands between."""
    pair = ((p.tx, p.tz - 1), (p.tx, p.tz + 1)) if p.axis == "x" else ((p.tx - 1, p.tz), (p.tx + 1, p.tz))
    return [world.map[x, z] for x, z in pair if world.map[x, z].solid]


def _flank_top(world, p):
    """The lower top of the two walls a door stands between, or DOOR_FRAME_SKY over its floor."""
    tops = [w.top for w in _flanks(world, p) if w.top is not None]
    return min(tops) if tops else world.map[p.tx, p.tz].floor + DOOR_FRAME_SKY


def _flank_tex(world, p):
    """The texture of the walls a door stands between, for the masonry over it."""
    texes = [w.wall_tex for w in _flanks(world, p) if w.wall_tex]
    return texes[0] if texes else world.map[p.tx, p.tz].wall_tex or "stone_brick"


def _infill_light(view, rig, p, frame):
    """The masonry over a boss door is a wall seen from the room you stand in: it takes that room's
    light, partway up, rather than the dim light down in the doorway."""
    player = view.world.player
    d = TileMap.TILE if (player.x - p.x if p.axis == "x" else player.z - p.z) > 0 else -TileMap.TILE
    x, z = (p.x + d, p.z) if p.axis == "x" else (p.x, p.z + d)
    view._model_light(rig.gpu, x, p.y + min(frame, 8.0) / 2, z)


def _draw_gate(view, rig, p, t):
    """A gate of iron bars filling its tile, rising into the masonry over it; under the open sky, with
    nothing over it to rise into, it stands in an iron frame and sinks into its sill instead
    (`models.sky_gate`). `model=great` is the slice of a great gate's portcullis (`world.gate_runs`),
    the run's first tile also drawing the gatehouse centred over the whole row."""
    if p.props.get("model") != "great":
        tile = view.world.map[p.tx, p.tz]
        if tile.ceil is None:
            models.sky_gate(rig, p.open_t, p.axis)
        else:
            models.gate(rig, p.open_t, p.axis, tile.ceil - tile.floor)
        return
    i, n = view.world._gate_runs.get((p.tx, p.tz), (0, 1))
    with rig.at(0, 0, 0, ry=0 if p.axis == "x" else math.pi / 2):
        fen_models.great_portcullis(rig, p.open_t, i, n)
        if i == 0:
            with rig.at(0, 0, TileMap.TILE * (n - 1) / 2):
                fen_models.fen_great_gate(rig, n, t)


def _great_gate(view, rig, p):
    """Where a `door ... great=<side>` stands, as `models.GreatGate`: its facade turned to that side.
    It takes the light out before its facade, where it is seen from, not the dark of its doorway."""
    step = great_gate.outward(p.props, p.axis)
    if step is None:
        return None
    world = view.world
    porch = TileMap.TILE * great_gate.porch(world.map, p.tx, p.tz, step)
    reach = TileMap.TILE + porch
    view._model_light(rig.gpu, p.x + step[0] * reach, p.y + 4.0, p.z + step[1] * reach)
    front = step[0] if p.axis == "x" else -step[1]  # a door's frame turns local +x onto world -z
    return models.GreatGate(front, porch, great_gate.wall_rise(world.map, p.tx, p.tz, p.axis))


def _draw_winch(view, rig, p, t):
    """A winch turned by the lift it works (`World.winches`): its drum's angle, the chain wound on it
    and the links running to the shaft head all follow the lift's deck."""
    served = view.world.winches.get(p.key)
    if served is None:
        models.winch(rig)
        return
    pl, cable = served
    models.winch(rig, winches.drum_turn(pl), winches.wound(pl), cable, winches.fed(pl))


def _draw_tree(view, rig, p, t):  # `kind=cypress|pine|olive`, or one picked by the tile
    world = view.world
    seed = p.tx * 7 + p.tz
    kind = p.props.get("kind", town_models.TREE_KINDS[seed % len(town_models.TREE_KINDS)])
    near = view._baking or math.hypot(p.x - world.player.x, p.z - world.player.z) < DETAIL_RANGE
    town_models.town_tree(rig, kind, seed, t, near)


def _draw_far_tree(view, rig, p, t):  # a tree past the grid's edge, along the open gorge: always far off
    seed = int(p.props["seed"])
    town_models.town_tree(
        rig, town_models.TREE_KINDS[seed % len(town_models.TREE_KINDS)], seed, t, near=False
    )


PEW_SEAT_X = 0.06  # a seated villager sits this far forward of the pew's middle, clear of its back


def _draw_npc(view, rig, p, t):
    world = view.world
    npc_id = p.props.get("id")
    if npc_id == "enthroned":
        models.enthroned(rig, t)
    else:
        near = view._baking or math.hypot(p.x - world.player.x, p.z - world.player.z) < DETAIL_RANGE
        if "pew" in p.props:  # sat in a pew of their own, `pew=` metres along it from its middle
            town_models.pew(rig, p.tx * 7 + p.tz * 3)
            with rig.at(PEW_SEAT_X, 0, float(p.props["pew"] or 0.0)):
                models.npc(rig, villagers.look(npc_id), t + p.tx, near, seated=True)
        else:
            models.npc(rig, villagers.look(npc_id), t + p.tx, near)


def _draw_secret_wall(view, rig, p, t):
    world = view.world
    tile = world.map[p.tx, p.tz]
    top = float(p.props["top"]) if "top" in p.props else tile.ceil or tile.floor + 4.0
    if p.props.get("model") == "web":
        models.burning_web(rig, top - tile.floor, p.open_t, t)
    else:
        tex = "vine_wall" if p.props.get("model") == "vines" else secret_wall_tex(world.map, p.tx, p.tz)
        near = math.hypot(p.x - world.player.x, p.z - world.player.z) < SHIMMER_NEAR
        models.secret_wall(rig, top - tile.floor, p.open_t, tex=tex, t=t, shimmer=True, near=near)


def _draw_chains(view, rig, p, t):
    world = view.world
    tile = world.map[p.tx, p.tz]
    models.chains(rig, t + p.tx, (tile.ceil or tile.floor + 3.2) - tile.floor)


# The tones a great crack takes in a stone other than the cavern's (`sunken_models.wall_crack`).
CRACK_TONES = {
    "moonstone": moon_models.MOON_CRACK,
    "black_brick": fortress_props.BRICK_CRACK,
    "cliff_rock": fortress_props.ROCK_CRACK,
    "gorge": verdant_models.GORGE_CRACK,
}


def _draw_exit(view, rig, p, t):
    world = view.world
    if not world.exit_revealed(p):  # a way that is not there until its flag is set
        if p.props.get("model") == "argent_portal":  # Lyra's apse: the arch stands dormant till the sigil
            moon_models.argent_portal(rig, t, lit=False)
        return
    if p.props.get("model") == "well":
        models.well(rig, t)
    elif p.props.get("model") == "vine_door":
        models.vine_door(rig, t)
    elif p.props.get("model") == "cave_mouth":
        models.cave_mouth(rig, t)
    elif p.props.get("model") == "road_gate":
        forge_models.road_gate(rig, t)
    elif p.props.get("model") == "keep_door":
        forge_models.keep_door(rig, t)
    elif p.props.get("model") == "cemetery_gate":  # it swings open once its keeper falls
        cemetery_models.cemetery_gate(rig, 1.0 if world.exit_open(p) else 0.0)
    elif p.props.get("model") == "sewer_grate":
        sewer_models.sewer_grate(rig, t)
    elif p.props.get("model") == "gaol_grate":
        town_models.gaol_grate(rig, t)
    elif p.props.get("model") == "vesper_gate":  # it stands open whenever its way out is open
        moon_models.vesper_gate(rig, 1.0 if world.exit_open(p) else 0.0, t)
    elif p.props.get("model") == "cistern_breach":
        sunken_models.cistern_breach(rig, t)
    elif p.props.get("model") == "chapel_door":
        moon_models.chapel_door(rig, t)
    elif p.props.get("model") == "argent_portal":
        moon_models.argent_portal(rig, t)
    elif p.props.get("model") == "sunken_stair":
        sunken_models.sunken_stair(rig, t)
    elif p.props.get("model") == "iron_stair":
        prison_models.iron_stair(rig, view._ceil_h(p))
    elif p.props.get("model") == "sewer_ladder":  # set back against the wall behind it, if any
        behind = world.map[p.tx - rround(math.cos(p.yaw)), p.tz - rround(math.sin(p.yaw))]
        sewer_models.sewer_ladder(rig, t, view._ceil_h(p), LADDER_BACK if behind.solid else 0.0)
    else:  # a rope hung from a beam just under the ceiling (high up a well's shaft)
        models.rope(rig, t, view._ceil_h(p) - 0.3)


def _draw_spire(view, rig, p, t):
    width = float(p.props["width"]) if "width" in p.props else None
    roof = p.props.get("roof", "cone")
    forge_models.spire(rig, p.tx * 7 + p.tz * 13, float(p.props.get("height", "12")), width, roof)


def _draw_bastion(view, rig, p, t):
    forge_models.bastion(
        rig,
        p.tx * 7 + p.tz * 13,
        float(p.props.get("top", "6")),
        float(p.props.get("radius", "2.2")),
        float(p.props.get("base", "0")),
    )


def _draw_lavafall(view, rig, p, t):
    top = float(p.props.get("top", "18"))
    forge_models.lavafall(rig, t, top, p.tx)
    if p.props.get("spout") == "gargoyle":  # a stone head on the wall face, spewing it
        with rig.at(0, top - 1.75, 0):
            fortress_props.lava_spout(rig, t, p.tx)


def _draw_gargoyle_statue(view, rig, p, t):
    world = view.world
    near = view._baking or math.hypot(p.x - world.player.x, p.z - world.player.z) < DETAIL_RANGE
    fortress_props.gargoyle_statue(rig, t, p.tx * 7 + p.tz * 3, p.props.get("pose", "hunched"), near)


def _draw_great_window(view, rig, p, t):  # set high in a great wall's face, over the moat it stands in
    with rig.at(0, float(p.props.get("rise", "0")), 0):
        fortress_props.great_window(rig, t, p.tx * 7 + p.tz * 3)


def _draw_moon_window(
    view, rig, p, t
):  # `rise=` hangs it up its wall, `size=` scales it about the wall's face
    size = float(p.props.get("size", "1"))
    with (
        rig.at(-0.95, float(p.props.get("rise", "0")), 0),
        rig.at(0, 0, 0, s=size),
        rig.at(0.95, 0, 0),
    ):
        draw = moon_models.moon_great_window if p.kind == "moon_great_window" else moon_models.moon_window
        draw(rig, p.tx * 7 + p.tz * 3)


def _draw_anatomy_dome(view, rig, p, t):  # on the theatre's -X/-Z floor tile, `span=` tiles across
    w, d = (int(v) for v in p.props.get("span", "6,6").split(","))
    with rig.at((w - 1) * TileMap.TILE / 2, 0, (d - 1) * TileMap.TILE / 2):
        herran_models.anatomy_dome(
            rig,
            w * TileMap.TILE,
            d * TileMap.TILE,
            spring=float(p.props.get("spring", "4.8")),
            rise=float(p.props.get("rise", "6")),
            walled=p.props.get("walled", ""),
            seed=p.tx * 7 + p.tz * 3,
        )


def _wall_top(view, p):
    """The top of the wall tile a prop stands on (a rim of the gorge)."""
    return view.world.map[p.tx, p.tz].top or 0.0


def _wall_foot(view, p):
    """The ground a wall's face falls to, out along the prop's facing (the moat under the great wall)."""
    dx, dz = round(math.cos(p.yaw)), round(math.sin(p.yaw))
    return view.world.map[p.tx + dx, p.tz + dz].floor


def _on_wall_top(view, rig, p, model, *args):
    """Draw `model(rig, *args)` standing on top of the wall tile the prop is placed on."""
    with rig.at(0, _wall_top(view, p), 0):
        model(rig, *args)


def _draw_wall_face(model):
    """A drawer for a piece built down a great wall's face, from its top to the ground it falls to."""
    return lambda view, rig, p, t: model(rig, p.tx * 7 + p.tz * 3, _wall_top(view, p), _wall_foot(view, p))


def _draw_moon_townhouse(view, rig, p, t):  # a terrace along its wall top, hung out over the drop
    moon_models.moon_townhouse(
        rig,
        p.tx * 7 + p.tz * 3,
        int(p.props.get("span", "3")),
        _wall_top(view, p),
        float(p.props.get("drop", "8")),
        int(p.props.get("storeys", "2")),
    )


def _draw_moon_oriel(view, rig, p, t):  # hung on the wall behind it, `rise=` up from its tile's floor
    with rig.at(-TileMap.TILE / 2, float(p.props.get("rise", "0")), 0):
        moon_models.moon_oriel(rig, p.tx * 7 + p.tz * 3)


def _draw_moon_roof(view, rig, p, t):
    w, d = (int(v) for v in p.props.get("span", "2,2").split(","))
    moon_models.moon_roof(
        rig,
        w,
        d,
        ridge=p.props.get("ridge", "x"),
        top=float(p.props.get("top", "5.5")),
        pitch=float(p.props.get("pitch", "3")),
        eave=float(p.props.get("eave", "0.4")),
        seed=p.tx * 7 + p.tz * 3,
        grand="grand" in p.props,
    )


def _draw_hanging_crystal(view, rig, p, t):  # hung upside down from its tile's ceiling
    tile = view.world.map[p.tx, p.tz]
    drop = (tile.ceil if tile.ceil is not None else tile.floor + 4.0) - tile.floor
    with rig.at(0, drop, 0, rx=math.pi):
        moon_models.crystal_cluster(rig, p.tx * 5 + p.tz * 11, float(p.props.get("size", "0.7")))


def _draw_moon_portal(view, rig, p, t):  # `rose=` sets the height of the great rose over it
    moon_models.moon_portal(
        rig,
        p.tx * 7 + p.tz * 3,
        float(p.props.get("height", "14")),
        float(p.props.get("rose", "17.6")),
    )


def _draw_sun_shaft(view, rig, p, t):  # only the rift in the vault it would fall from: no beam
    sunken_models.vault_rift(
        rig,
        float(p.props.get("height", "14")),
        vault.rift_of(p),
        math.radians(float(p.props.get("rift_yaw", "0"))),
    )


def _draw_energy_core(view, rig, p, t):
    world = view.world
    quenched = world.core_quenched()
    tethers = (
        []
        if quenched or view._baking
        else [(e.x - p.x, world.enemy_y(e) - p.y, e.z - p.z) for e in world.core_sustained(p)]
    )
    sunken_models.energy_core(
        rig,
        t + p.tx,
        float(p.props.get("height", "1.2")),
        quenched=quenched,
        shielded=world.core_shielded(p) and not quenched,
        tethers=tethers,
        yaw=p.yaw,
        scale=float(p.props.get("scale", "1")),
    )


def _draw_waterfall(view, rig, p, t):
    sunken_models.waterfall(
        rig,
        t + p.tx * 0.37,
        view._fall_top(p),
        float(p.props.get("width", "3")),
        float(p.props.get("foot", "0")),
    )


def draw_call_plate(rig, world, pl, call):
    """A lift's call plate `call` on one of its landings, by the lift's `model=`: for a `cage` the
    prison's grate (Herran's slate in `CASTLE_LIFT_MAPS`), a rune disc for a `rune`, and otherwise
    riveted iron (the jungle's planks in `WOODEN_LIFT_MAPS`)."""
    if pl.model == "rune":
        sunken_models.rune_call_plate(rig, call.sink, cold=pl.fastened_at(call.end))
    elif pl.model == "cage" and world.name in CASTLE_LIFT_MAPS:
        castle_props.castle_call_plate(rig, call.sink)
    elif pl.model == "cage":
        prison_models.cage_call_plate(rig, call.sink)
    else:
        models.call_plate(rig, call.sink, wood=world.name in WOODEN_LIFT_MAPS)


# How each kind of prop is drawn: (view, rig, prop, time) -> None. Harrowmere's own (`TOWN_PROPS`) go
# to `WorldView._draw_town_prop`.
def _draw_lever(view, rig, p, t):
    """A lever by its `model=`: the prison's iron, the jungle's `wood`, the fen moot's `rotten`
    windlass, which stands free in the middle of its square, or the `prop` the Drowned Hamlet's leaning
    watchtower rests on."""
    model = p.props.get("model")
    if model == "rotten":
        fen_models.rotten_lever(rig, p.open_t)
    elif model == "prop":
        fen_models.tower_prop(rig, p.open_t)
    else:
        models.lever(rig, p.open_t, p.wall, wood=model == "wood")


def _draw_watchman(rig, p):
    """One of the watch, dead against the wall; a `loot` one died over what he stole beside him."""
    prison_models.watchman_remains(rig, p.tx + p.tz * 2)
    if "loot" in p.props:
        verdant_models.looters_share(rig, p.tx + p.tz * 2)


# A brazier's look by its `model=`: Herran's iron hand (`castle`), the gilt hearths of Luciana's Three Hearths
# (`noble`), or the plain bowl on its post.
BRAZIERS = {"castle": castle_props.castle_brazier, "noble": loom_dressing.noble_brazier}


PROP_DRAWERS = {
    "torch": _draw_torch,
    "banner": lambda view, rig, p, t: models.banner(
        rig, t + p.tz, p.tx * 3 + p.tz, burnt="burnt" in p.props, torn="torn" in p.props
    ),
    "rack": lambda view, rig, p, t: models.rack(rig, p.tx + p.tz),
    "table": lambda view, rig, p, t: models.table(rig, t, p.tx * 5 + p.tz),
    "candles": lambda view, rig, p, t: models.candles(rig, t + p.tx, p.tx * 7 + p.tz * 3),
    "rubble": lambda view, rig, p, t: models.rubble(rig, p.tx * 11 + p.tz * 5),
    "scree": lambda view, rig, p, t: prison_models.scree(
        rig, p.tx * 11 + p.tz * 5, view.world.map.falls(p.tx, p.tz, STEP_HEIGHT)
    ),
    "urn": lambda view, rig, p, t: models.urn(rig, p.tx * 3 + p.tz * 7, broken=p.open_t > 0, t=p.break_t),
    "altar": _draw_altar,
    "brazier": lambda view, rig, p, t: BRAZIERS.get(p.props.get("model"), models.brazier)(
        rig, t + p.tx, view.world.is_lit(p)
    ),
    "bonfire": lambda view, rig, p, t: models.bonfire(rig, t + p.tx, lit=view.world.is_lit(p)),
    "giant_mushroom": lambda view, rig, p, t: models.giant_mushroom(rig, p.tx * 5 + p.tz * 3, t),
    "shelf_fungus": lambda view, rig, p, t: models.shelf_fungus(rig, p.tx * 3 + p.tz * 7, t),
    "mushrooms": lambda view, rig, p, t: models.mushrooms(
        rig, p.tx * 7 + p.tz * 5, p.props.get("style") == "faded"
    ),
    "chest": lambda view, rig, p, t: models.chest(
        rig,
        p.open_t > 0,
        p.props.get("model", "wood"),
        models.CHEST_LID_FLUSH if view.world.map.flush_chests else models.CHEST_LID,
    ),
    "door": _draw_door,
    "gate": _draw_gate,
    "lever": _draw_lever,
    "pillar": lambda view, rig, p, t: _draw_pillar(view, rig, p),
    "sarcophagus": lambda view, rig, p, t: models.sarcophagus(rig, p.tx * 5 + p.tz),
    "prisoner_remains": lambda view, rig, p, t: prison_models.prisoner_remains(rig, p.tx * 5 + p.tz * 3),
    "watchman_remains": lambda view, rig, p, t: _draw_watchman(rig, p),
    "gaoler_remains": lambda view, rig, p, t: prison_models.gaoler_remains(
        rig, p.tx * 5 + p.tz * 7, _lying(p)
    ),
    "skeleton": lambda view, rig, p, t: prison_models.skeleton(
        rig, p.tx * 3 + p.tz * 5, p.props.get("pose", "sprawled")
    ),
    "carcass": lambda view, rig, p, t: prison_models.carcass(rig, p.tx * 7 + p.tz * 3),
    "old_idol": lambda view, rig, p, t: prison_models.old_idol(rig, p.tx * 7 + p.tz),
    "lyra_statue": _draw_lyra,
    "noble_fence": lambda view, rig, p, t: verdant_models.noble_fence(
        rig, p.tx * 7 + p.tz * 3, p.props.get("style")
    ),
    "paving_growth": lambda view, rig, p, t: verdant_models.paving_growth(rig, p.tx * 7 + p.tz * 3),
    "cage": lambda view, rig, p, t: (
        models.beam_cage(rig, t, p.tx * 3 + p.tz, p.beam, p.props.get("state"))
        if p.beam
        else models.cage(
            rig,
            t,
            p.tx * 3 + p.tz,
            view._ceil_h(p),
            float(p.props.get("bottom", "1.0")),
            p.props.get("state"),
        )
    ),
    "cobweb": lambda view, rig, p, t: _draw_cobweb(view, rig, p),
    "skull_niche": lambda view, rig, p, t: models.skull_niche(rig, t + p.tx, p.tx + p.tz),
    "grate": lambda view, rig, p, t: models.grate(rig, t + p.tx),
    "roots": lambda view, rig, p, t: models.roots(rig, t, p.tx * 5 + p.tz * 3, view._ceil_h(p)),
    "wall_roots": lambda view, rig, p, t: models.wall_roots(  # its rent under the ceiling, or `rise=` up
        rig, t, p.tx * 5 + p.tz * 3, float(p.props["rise"]) if "rise" in p.props else view._ceil_h(p)
    ),
    "ground_roots": lambda view, rig, p, t: models.ground_roots(rig, p.tx * 7 + p.tz * 3),
    "winch": _draw_winch,
    "headsman_block": lambda view, rig, p, t: models.headsman_block(rig, p.tx + p.tz),
    "meat_hooks": lambda view, rig, p, t: models.meat_hooks(rig, t, p.tx * 3 + p.tz, view._ceil_h(p)),
    "save_statue": lambda view, rig, p, t: models.save_statue(rig, t),
    "tree": _draw_tree,
    "far_tree": _draw_far_tree,
    "jungle_tree": lambda view, rig, p, t: models.jungle_tree(rig, p.tx * 7 + p.tz, t),
    "fungus": lambda view, rig, p, t: models.fungus(rig, p.tx * 5 + p.tz, t, p.props.get("style") == "faded"),
    "pickup": lambda view, rig, p, t: models.pickup(rig, t, p.props.get("item")),
    "remnant": lambda view, rig, p, t: cemetery_models.remnant(rig, t),
    "npc": _draw_npc,
    "barrel": lambda view, rig, p, t: models.barrel(rig, p.tx * 7 + p.tz, broken=p.open_t > 0, t=p.break_t),
    "secret_wall": _draw_secret_wall,
    "cocoon": lambda view, rig, p, t: models.cocoon(
        rig, p.tx * 7 + p.tz * 3, broken=p.open_t > 0, t=p.break_t
    ),
    "frog_idol": lambda view, rig, p, t: models.frog_idol(
        rig, p.open_t / FROG_CROAK if p.open_t > 0 else 0.0
    ),
    "crate": lambda view, rig, p, t: models.crate(rig, p.tx * 5 + p.tz * 3, broken=p.open_t > 0, t=p.break_t),
    "bones": lambda view, rig, p, t: models.bones(rig, p.tx * 3 + p.tz * 11),
    "chains": _draw_chains,
    "shackles": lambda view, rig, p, t: models.shackles(rig),
    "iron_maiden": lambda view, rig, p, t: models.iron_maiden(rig, maiden_door(p.open_t)),
    "exit": _draw_exit,
    "spire": _draw_spire,
    "bastion": _draw_bastion,
    "smokestack": lambda view, rig, p, t: forge_models.smokestack(
        rig, t + p.tx, float(p.props.get("height", "12"))
    ),
    "gatehouse": lambda view, rig, p, t: forge_models.gatehouse(
        rig, t, p.tx + p.tz, float(p.props.get("base", "6.2"))
    ),
    "keep": lambda view, rig, p, t: forge_models.keep(rig, t, p.tx + p.tz),
    "lavafall": _draw_lavafall,
    "battlement": lambda view, rig, p, t: fortress_props.battlement(
        rig, t, p.tx * 5 + p.tz, float(p.props.get("span", "8"))
    ),
    "gargoyle_statue": _draw_gargoyle_statue,
    "great_window": _draw_great_window,
    "wall_buttress": _draw_wall_face(fortress_props.wall_buttress),
    "slag_runnel": _draw_wall_face(fortress_props.slag_runnel),
    "gibbet_cages": lambda view, rig, p, t: fortress_props.gibbet_cages(
        rig, p.tx * 7 + p.tz * 3, _wall_top(view, p)
    ),
    "chimney_cluster": lambda view, rig, p, t: fortress_props.chimney_cluster(
        rig, t + p.tx, p.tx * 7 + p.tz * 3
    ),
    "barred_window": lambda view, rig, p, t: fortress_props.barred_window(rig, t, p.tx * 7 + p.tz * 3),
    "forge_hearth": lambda view, rig, p, t: fortress_props.forge_hearth(rig, t, p.tx * 7 + p.tz * 3),
    "quench_trough": lambda view, rig, p, t: fortress_props.quench_trough(rig, t + p.tx),
    "crucible": lambda view, rig, p, t: fortress_props.crucible(rig, t + p.tx),
    "tool_rack": lambda view, rig, p, t: fortress_props.tool_rack(rig, t, p.tx * 7 + p.tz * 3),
    "ingot_pile": lambda view, rig, p, t: fortress_props.ingot_pile(rig, p.tx * 7 + p.tz * 3),
    "slag_heap": lambda view, rig, p, t: fortress_props.slag_heap(rig, p.tx * 7 + p.tz * 3),
    "impaler": lambda view, rig, p, t: fortress_props.impaler(rig, t, p.tx * 7 + p.tz * 3),
    "forge_statue": lambda view, rig, p, t: fortress_props.forge_statue(rig, p.tx * 7 + p.tz * 3),
    "ore_cart": lambda view, rig, p, t: fortress_props.ore_cart(rig, p.tx * 7 + p.tz * 3),
    "anvil": lambda view, rig, p, t: forge_models.anvil(rig, t + p.tx),
    "chimney": lambda view, rig, p, t: forge_models.chimney(
        rig, t + p.tx, float(p.props.get("height", "2.6"))
    ),
    "embers": lambda view, rig, p, t: forge_models.embers_rain(rig, t, p.tx * 3 + p.tz),
    "gravestone": lambda view, rig, p, t: cemetery_models.gravestone(rig, p.tx * 7 + p.tz * 3),
    "open_grave": lambda view, rig, p, t: cemetery_models.open_grave(rig, p.tx * 3 + p.tz),
    "cemetery_gate": lambda view, rig, p, t: cemetery_models.cemetery_gate(
        rig, sentinels=p.props.get("sentinels") != "false"
    ),
    "mourning_statue": lambda view, rig, p, t: cemetery_models.mourning_statue(rig, p.tx * 7 + p.tz * 3),
    "grave_railing": lambda view, rig, p, t: cemetery_models.grave_railing(rig, p.tx * 7 + p.tz * 3),
    "ash_mound": lambda view, rig, p, t: cemetery_models.ash_mound(rig, p.tx * 7 + p.tz * 3),
    "drain_pipe": lambda view, rig, p, t: sewer_models.drain_pipe(rig, t + p.tx, p.tx * 7 + p.tz * 3),
    "sluice_wheel": lambda view, rig, p, t: sewer_models.sluice_wheel(rig, p.tx * 7 + p.tz * 3),
    "outfall_grate": lambda view, rig, p, t: sewer_models.outfall_grate(rig, p.tx * 7 + p.tz * 3),
    "rat_nest": lambda view, rig, p, t: sewer_models.rat_nest(rig, p.tx * 7 + p.tz * 3),
    "inkcaps": lambda view, rig, p, t: sewer_models.inkcaps(rig, p.tx * 7 + p.tz * 3),
    "sump_caps": lambda view, rig, p, t: sewer_models.sump_caps(rig, p.tx * 7 + p.tz * 3),
    "moon_lamp": lambda view, rig, p, t: moon_models.moon_lamp(rig, p.tx * 7 + p.tz * 3),
    "castle_tower": lambda view, rig, p, t: herran_models.castle_tower(
        rig,
        p.tx * 7 + p.tz * 3,
        float(p.props.get("height", "24")),
        p.props.get("style", "round"),
        float(p.props.get("width", "5")),
    ),
    "hollow_peak": lambda view, rig, p, t: herran_models.hollow_peak(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "90")), float(p.props.get("width", "60"))
    ),
    "anatomy_dome": _draw_anatomy_dome,
    "telescope": lambda view, rig, p, t: herran_models.telescope(rig, p.tx * 7 + p.tz * 3),
    "candelabra": lambda view, rig, p, t: herran_models.candelabra(rig, p.tx * 7 + p.tz * 3, t),
    "gate_statue": lambda view, rig, p, t: herran_models.gate_statue(rig, p.tx * 7 + p.tz * 3),
    "vat": lambda view, rig, p, t: herran_models.vat(rig, p.tx * 7 + p.tz * 3, t),
    "dissecting_table": lambda view, rig, p, t: herran_models.dissecting_table(rig, p.tx * 7 + p.tz * 3),
    "specimen_cage": lambda view, rig, p, t: herran_models.specimen_cage(rig, p.tx * 7 + p.tz * 3),
    "hand_rack": lambda view, rig, p, t: herran_models.hand_rack(rig, p.tx * 7 + p.tz * 3),
    "lab_bench": lambda view, rig, p, t: herran_models.lab_bench(rig, p.tx * 7 + p.tz * 3),
    "moon_stair": lambda view, rig, p, t: moon_models.moon_stair(  # down along its yaw from its top tile
        rig,
        int(p.props.get("run", "12")),
        int(p.props.get("width", "3")),
        float(p.props.get("rise", "0.5")),
        int(p.props.get("steps", "5")),
    ),
    "veiled_statue": lambda view, rig, p, t: moon_models.veiled_statue(rig, p.tx * 7 + p.tz * 3),
    "silver_tree": lambda view, rig, p, t: moon_models.silver_tree(rig, p.tx * 7 + p.tz * 3),
    "moon_window": _draw_moon_window,
    "moon_great_window": _draw_moon_window,
    "fen_beacon": lambda view, rig, p, t: fen_models.fen_beacon(
        rig, t + p.tx, lit=not view.world.is_doused(p)
    ),
    "dead_cypress": lambda view, rig, p, t: fen_models.dead_cypress(rig, p.tx * 7 + p.tz * 3),
    "huge_rotten_tree": lambda view, rig, p, t: fen_models.huge_rotten_tree(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("size", "1"))
    ),
    "fen_reeds": lambda view, rig, p, t: fen_models.fen_reeds(rig, p.tx * 7 + p.tz * 3),
    "ceiling_roots": lambda view, rig, p, t: verdant_models.ceiling_roots(
        rig, p.props["tuft"], view._ceil_h(p)
    ),
    "chimney_stack": lambda view, rig, p, t: verdant_models.chimney(
        rig, p.props["style"], float(p.props["roof"])
    ),
    "earth_face": lambda view, rig, p, t: verdant_models.earth_face(
        rig, p.props["look"], float(p.props["height"]), int(p.props["seed"])
    ),
    "broken_pier": lambda view, rig, p, t: verdant_models.broken_pier(
        rig, _wall_top(view, p) - p.y, p.tx * 7 + p.tz * 3
    ),
    "cliff_growth": lambda view, rig, p, t: verdant_models.cliff_growth(
        rig, p.props["style"], float(p.props["height"]), int(p.props["seed"])
    ),
    "grass_tuft": lambda view, rig, p, t: verdant_models.grass_tuft(rig, p.tx * 7 + p.tz * 3),
    "sunken_hut": lambda view, rig, p, t: fen_models.sunken_hut(rig, p.tx * 7 + p.tz * 3),
    "stilt_posts": lambda view, rig, p, t: fen_models.stilt_posts(rig, p.tx * 7 + p.tz * 3),
    "moon_crystal": lambda view, rig, p, t: moon_models.moon_crystal(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("size", "1"))
    ),
    "hanging_crystal": _draw_hanging_crystal,
    "crystal_arch": lambda view, rig, p, t: moon_models.crystal_arch(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "12"))
    ),
    "moon_spire": lambda view, rig, p, t: moon_models.moon_spire(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "14"))
    ),
    "moon_roof": _draw_moon_roof,
    "moon_townhouse": _draw_moon_townhouse,
    "moon_tower": lambda view, rig, p, t: moon_models.moon_tower(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "18")), p.props.get("style", "clock")
    ),
    "gorge_buttress": lambda view, rig, p, t: moon_models.gorge_buttress(
        rig, p.tx * 7 + p.tz * 3, _wall_top(view, p), float(p.props.get("drop", "14"))
    ),
    "moon_oriel": _draw_moon_oriel,
    "distant_city": lambda view, rig, p, t: moon_models.distant_city(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "34")), float(p.props.get("width", "56"))
    ),
    "moon_portal": _draw_moon_portal,
    "runoff_sluice": lambda view, rig, p, t: fen_models.runoff_sluice(
        rig, t, p.tx * 7 + p.tz * 3, _wall_top(view, p), _wall_foot(view, p)
    ),
    "marsh_lights": lambda view, rig, p, t: fen_models.marsh_lights(rig, t, p.tx * 7 + p.tz * 3),
    "fallen_watchtower": lambda view, rig, p, t: fen_models.fallen_watchtower(rig, p.tx * 7 + p.tz * 3),
    "rotten_palisade": lambda view, rig, p, t: fen_models.rotten_palisade(rig, p.tx * 7 + p.tz * 3),
    "lighthouse": lambda view, rig, p, t: town_models.lighthouse(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "16"))
    ),
    "windmill": lambda view, rig, p, t: _on_wall_top(
        view, rig, p, town_models.windmill, t, p.tx * 7 + p.tz * 3
    ),
    "house_chimney": lambda view, rig, p, t: town_models.house_chimney(
        rig, t, p.tx * 7 + p.tz * 3, float(p.props.get("height", "7.4"))
    ),
    "market_stall": lambda view, rig, p, t: town_models.market_stall(rig, p.tx * 7 + p.tz * 3),
    "washing_line": lambda view, rig, p, t: town_models.washing_line(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("span", "6")), float(p.props.get("height", "4.2"))
    ),
    "net_rack": lambda view, rig, p, t: town_models.net_rack(rig, p.tx * 7 + p.tz * 3),
    "wreck": lambda view, rig, p, t: town_models.wreck(rig, p.tx * 7 + p.tz * 3),
    "founder_altar": lambda view, rig, p, t: town_models.founder_altar(rig, t + p.tx, p.tx * 7 + p.tz * 3),
    "ground_torch": lambda view, rig, p, t: town_models.ground_torch(rig, t + p.tx, p.tx * 7 + p.tz * 3),
    "chain_post": lambda view, rig, p, t: town_models.chain_post(rig, p.tx * 7 + p.tz * 3),
    "burning_tree": lambda view, rig, p, t: town_models.burning_tree(rig, t + p.tx, p.tx * 7 + p.tz * 3),
    "town_debris": lambda view, rig, p, t: town_models.town_debris(
        rig, p.tx * 7 + p.tz * 3, p.props.get("style", "tiles")
    ),
    "milestone": lambda view, rig, p, t: town_models.milestone(rig, p.tx * 7 + p.tz * 3, "carved" in p.props),
    "withered_bloom": lambda view, rig, p, t: models.withered_bloom(rig, p.tx * 7 + p.tz * 3),
    "sunken_tower": lambda view, rig, p, t: sunken_models.sunken_tower(
        rig, p.tx * 7 + p.tz * 3, float(p.props.get("height", "18"))
    ),
    "crenels": lambda view, rig, p, t: cemetery_models.crenels(
        rig,
        int(p.props["seed"]),
        float(p.props["lo"]),
        float(p.props["hi"]),
        p.props.get("wall", "ash_brick"),
        tuple(side in p.props.get("caps", "").split(",") for side in ("lo", "hi")),
    ),
    "crenel_corner": lambda view, rig, p, t: cemetery_models.crenel_corner(
        rig, int(p.props["seed"]), p.props.get("wall", "ash_brick")
    ),
    "corner_turret": lambda view, rig, p, t: cemetery_models.corner_turret(
        rig, int(p.props["seed"]), float(p.props["drop"]), p.props.get("wall", "ash_stone")
    ),
    "grave_lantern": lambda view, rig, p, t: cemetery_models.grave_lantern(rig, p.tx * 7 + p.tz * 3),
    "wall_crack": lambda view, rig, p, t: sunken_models.wall_crack(
        rig,
        int(p.props["seed"]),
        float(p.props["height"]),
        float(p.props.get("reach", "2")),
        p.props.get("seep") == "true",
        CRACK_TONES.get(p.props.get("stone", "")),
    ),
    "sun_shaft": _draw_sun_shaft,
    "ward_crystal": lambda view, rig, p, t: sunken_models.ward_crystal(rig, t + p.tx, view.world.ward_set),
    "energy_core": _draw_energy_core,
    "waterfall": _draw_waterfall,
}

# The moving part of a baked prop (`world.STATIC_PROPS`), drawn each frame over its baked body: kind ->
# function of the view, rig, prop and time, like `PROP_DRAWERS`.
LIVE_PARTS = {
    "grave_lantern": lambda view, rig, p, t: cemetery_models.lantern_flame(rig, t, p.tx * 7 + p.tz * 3),
}
for _kind in TOWN_PROPS:
    PROP_DRAWERS.setdefault(_kind, lambda view, rig, p, t: view._draw_town_prop(rig, p, p.kind, t))


# Herran's Castle's dressing (`render/castle_props.py`, `world.CASTLE_DRESSING`), in this one block.
def _castle_seed(p):
    return p.tx * 7 + p.tz * 3


def _castle_rise(p, default):
    return float(p.props.get("rise", default))


def _draw_castle_window(view, rig, p, t):  # its sill `rise=` metres up its wall
    with rig.at(0, _castle_rise(p, "2.4"), 0):
        castle_props.castle_window(
            rig, _castle_seed(p), p.props.get("light", "candle"), p.props.get("style", "lancet")
        )


PROP_DRAWERS.update(
    {
        "castle_buttress": lambda view, rig, p, t: castle_props.castle_buttress(
            rig,
            _castle_seed(p),
            _wall_top(view, p) - p.y,
            _wall_foot(view, p) - p.y,
            float(p.props.get("span", "2")),
        ),
        "castle_window": _draw_castle_window,
        "hand_banner": lambda view, rig, p, t: castle_props.hand_banner(
            rig,
            _castle_seed(p),
            _castle_rise(p, "3.4"),
            float(p.props.get("length", "2.4")),
            p.props.get("style", "banner"),
        ),
        "hand_standard": lambda view, rig, p, t: castle_props.hand_standard(
            rig, _castle_seed(p), _wall_top(view, p) - p.y
        ),
        "anatomy_chart": lambda view, rig, p, t: castle_props.anatomy_chart(rig, _castle_seed(p)),
        "specimen_jars": lambda view, rig, p, t: castle_props.specimen_jars(rig, _castle_seed(p)),
        "surgical_trolley": lambda view, rig, p, t: castle_props.surgical_trolley(rig, _castle_seed(p)),
        "hung_cadaver": lambda view, rig, p, t: castle_props.hung_cadaver(
            rig, _castle_seed(p), p.props.get("style", "hook")
        ),
        "wall_chains": lambda view, rig, p, t: castle_props.wall_chains(rig, _castle_seed(p)),
        "broken_statue": lambda view, rig, p, t: castle_props.broken_statue(rig, _castle_seed(p)),
        "breach_rubble": lambda view, rig, p, t: castle_props.breach_rubble(rig, _castle_seed(p)),
        "castle_bench": lambda view, rig, p, t: castle_props.castle_bench(rig, _castle_seed(p)),
    }
)
CRACK_TONES["castle_stone"] = castle_props.CASTLE_CRACK


# Luciana's Castle's (`render/loom_models.py`, `loom_dressing.py`, `loom_chambers.py` and `loom_workrooms.py`,
# `world.LOOM_DRESSING` and `world.LOOM_PUZZLES`).
def _draw_cobweb(view, rig, p):
    """A cobweb up the wall behind it; `model=loom` is the castle's, filling the corner if a second wall
    meets that one beside it."""
    if p.props.get("model") != "loom":
        models.cobweb(rig, p.tx * 7 + p.tz)
        return
    dx, dz = -round(math.sin(p.yaw)), round(math.cos(p.yaw))  # along the wall, its local +Z
    corner = next((s for s in (1, -1) if view.world.map[p.tx + s * dx, p.tz + s * dz].solid), 0)
    loom_dressing.loom_web(rig, _castle_seed(p), view._ceil_h(p), corner, p.props.get("style"))


def _draw_great_painting(view, rig, p, t):  # its foot `rise=` metres up its wall
    with rig.at(0, _castle_rise(p, "0"), 0):
        loom_dressing.great_painting(rig, _castle_seed(p), p.props.get("style", "queen"))


def _banquet_place(world, p):
    """(i, n): which tile of its table `p` is, along the row of `banquet_table`s it stands in, west to
    east, and how many the row has."""
    row = {q.tx for q in world.props if q.kind == p.kind and q.tz == p.tz}
    first, last = p.tx, p.tx
    while first - 1 in row:
        first -= 1
    while last + 1 in row:
        last += 1
    return p.tx - first, last - first + 1


def _draw_silk_strand(view, rig, p, t):
    """The strand runs to the very load it holds up (`castle_puzzles.load`), so what you trace with your
    eyes is what will fall."""
    held = castle_puzzles.load(view.world.props, p)
    dx, dz = held.x - p.x, held.z - p.z
    c, s = math.cos(p.yaw), math.sin(p.yaw)
    to = (dx * c + dz * s, dz * c - dx * s)  # into the prop's own frame, which faces `yaw`
    # each crosses at a height of its own, so no two run together under the rafters
    loom_models.silk_strand(rig, to, p.open_t, t, loom_models.THREAD_HIGH - _castle_seed(p) % 4 * 0.3)


PROP_DRAWERS.update(
    {
        "loom_tower": lambda view, rig, p, t: loom_models.loom_tower(
            rig,
            _castle_seed(p),
            float(p.props.get("height", "22")),
            float(p.props.get("width", "4.4")),
            p.props.get("style", "round"),
        ),
        "great_painting": _draw_great_painting,
        "gallery_painting": lambda view, rig, p, t: loom_dressing.gallery_painting(
            rig, _castle_seed(p), p.props.get("style", "span")
        ),
        "little_portraits": lambda view, rig, p, t: loom_chambers.little_portraits(
            rig, _castle_seed(p), p.props.get("style", "family")
        ),
        "noble_bed": lambda view, rig, p, t: loom_chambers.noble_bed(rig, _castle_seed(p)),
        "bed_bench": lambda view, rig, p, t: loom_chambers.bed_bench(rig, _castle_seed(p)),
        "royal_carpet": lambda view, rig, p, t: loom_chambers.royal_carpet(rig, _castle_seed(p)),
        "dressing_table": lambda view, rig, p, t: loom_chambers.dressing_table(rig, _castle_seed(p)),
        "noble_wardrobe": lambda view, rig, p, t: loom_chambers.noble_wardrobe(rig, _castle_seed(p)),
        "moss_shelf": lambda view, rig, p, t: loom_workrooms.moss_shelf(rig, _castle_seed(p)),
        "specimen_tube": lambda view, rig, p, t: loom_workrooms.specimen_tube(
            rig, _castle_seed(p), p.props.get("style", "curled"), view._ceil_h(p)
        ),
        "pinned_spider": lambda view, rig, p, t: loom_workrooms.pinned_spider(rig, _castle_seed(p)),
        "gown_stand": lambda view, rig, p, t: loom_workrooms.gown_stand(rig, _castle_seed(p)),
        "dress_form": lambda view, rig, p, t: loom_workrooms.dress_form(
            rig, _castle_seed(p), p.props.get("style", "court")
        ),
        "spinning_wheel": lambda view, rig, p, t: loom_workrooms.spinning_wheel(rig, _castle_seed(p)),
        "cutting_table": lambda view, rig, p, t: loom_workrooms.cutting_table(rig, _castle_seed(p)),
        "cloth_shelves": lambda view, rig, p, t: loom_workrooms.cloth_shelves(rig, _castle_seed(p)),
        "lyra_shrine": lambda view, rig, p, t: loom_workrooms.lyra_shrine(rig, _castle_seed(p)),
        "curtain_bay": lambda view, rig, p, t: loom_dressing.curtain_bay(
            rig, _castle_seed(p), p.props["kind"], float(p.props["height"])
        ),
        "banquet_table": lambda view, rig, p, t: loom_dressing.banquet_table(
            rig, *_banquet_place(view.world, p)
        ),
        "chandelier": lambda view, rig, p, t: loom_dressing.chandelier(rig, _castle_seed(p), view._ceil_h(p)),
        "rose_bed": lambda view, rig, p, t: loom_models.rose_bed(rig, _castle_seed(p)),
        "dry_fountain": lambda view, rig, p, t: loom_models.dry_fountain(rig, _castle_seed(p)),
        "web_span": lambda view, rig, p, t: loom_models.web_span(
            rig, _castle_seed(p), float(p.props.get("span", "12"))
        ),
        "silk_guest": lambda view, rig, p, t: loom_models.silk_guest(
            rig, _castle_seed(p), "crowned" in p.props
        ),
        "silk_watchman": lambda view, rig, p, t: loom_models.silk_watchman(
            rig, _castle_seed(p), "seated" in p.props
        ),
        "great_loom": lambda view, rig, p, t: loom_workrooms.great_loom(rig, _castle_seed(p)),
        "silk_strand": _draw_silk_strand,
        "counterweight": lambda view, rig, p, t: loom_models.counterweight(rig, p.open_t, t),
        "brood_sack": lambda view, rig, p, t: loom_models.brood_sack(rig, p.open_t, t, _castle_seed(p)),
        "royal_portrait": lambda view, rig, p, t: loom_dressing.royal_portrait(
            rig, int(p.props["reign"]), view.world.candle_lit(p), t
        ),
    }
)


def _draw_painting_flames(view, rig, p, t):
    with rig.at(0, _castle_rise(p, "0"), 0):
        loom_dressing.painting_flames(rig, t)


LIVE_PARTS["great_painting"] = _draw_painting_flames
LIVE_PARTS["lyra_shrine"] = lambda view, rig, p, t: loom_workrooms.shrine_flames(rig, t)
LIVE_PARTS["chandelier"] = lambda view, rig, p, t: loom_dressing.chandelier_flames(rig, view._ceil_h(p), t)
LIVE_PARTS["banquet_table"] = lambda view, rig, p, t: loom_dressing.banquet_flames(
    rig, *_banquet_place(view.world, p), t
)


# Its servants' wing (`render/loom_quarters.py`, `world.QUARTERS_FLOOR` and `world.QUARTERS_WALL`) and the
# furniture of the Hollow's earthen houses (`render/verdant_models.py`).
PROP_DRAWERS.update(
    {
        "loom_table": lambda view, rig, p, t: loom_quarters.loom_table(
            rig, _castle_seed(p), p.props.get("style")
        ),
        "loom_chair": lambda view, rig, p, t: loom_quarters.loom_chair(
            rig, _castle_seed(p), "fallen" in p.props
        ),
        "servant_bed": lambda view, rig, p, t: loom_quarters.servant_bed(rig, _castle_seed(p)),
        "servant_drawers": lambda view, rig, p, t: loom_quarters.servant_drawers(rig, _castle_seed(p)),
        "servant_trunk": lambda view, rig, p, t: loom_quarters.servant_trunk(rig, _castle_seed(p)),
        "wash_stand": lambda view, rig, p, t: loom_quarters.wash_stand(rig, _castle_seed(p)),
        "peg_rail": lambda view, rig, p, t: loom_quarters.peg_rail(rig, _castle_seed(p)),
        "bell_board": lambda view, rig, p, t: loom_quarters.bell_board(rig, _castle_seed(p)),
        "hollow_table": lambda view, rig, p, t: verdant_models.hollow_table(rig, _castle_seed(p)),
        "hollow_chair": lambda view, rig, p, t: verdant_models.hollow_chair(rig, _castle_seed(p)),
        "hollow_shelf": lambda view, rig, p, t: verdant_models.hollow_shelf(rig, _castle_seed(p)),
        "boot_bench": lambda view, rig, p, t: loom_quarters.boot_bench(rig, _castle_seed(p)),
        "rag_runner": lambda view, rig, p, t: loom_quarters.rag_runner(
            rig, _castle_seed(p), int(p.props.get("length", "4"))
        ),
        "sampler": lambda view, rig, p, t: loom_quarters.sampler(rig, _castle_seed(p)),
        "rota_board": lambda view, rig, p, t: loom_quarters.rota_board(rig, _castle_seed(p)),
        "broom_corner": lambda view, rig, p, t: loom_quarters.broom_corner(rig, _castle_seed(p)),
        "treasure_hoard": lambda view, rig, p, t: verdant_models.treasure_hoard(
            rig, _castle_seed(p), p.props.get("style")
        ),
        "spilt_coins": lambda view, rig, p, t: verdant_models.spilt_coins(rig, _castle_seed(p)),
    }
)
LIVE_PARTS["loom_table"] = lambda view, rig, p, t: loom_quarters.loom_table_flame(
    rig, _castle_seed(p), t, p.props.get("style")
)
LIVE_PARTS["chimney_stack"] = lambda view, rig, p, t: verdant_models.chimney_smoke(
    rig, t + p.tx, float(p.props["roof"])
)
LIVE_PARTS["hollow_table"] = lambda view, rig, p, t: verdant_models.hollow_table_flame(rig, t + p.tx)
