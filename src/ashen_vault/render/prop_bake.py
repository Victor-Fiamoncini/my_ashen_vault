"""Bakes props that never change into world-space triangle batches, lit the way the PS1 shader lights
models, so a whole town of roofs, windows and statues costs a handful of draws a frame instead of a
Python call per part. Pure, no raylib: it stands in for the GPU under a `Rig` and the unit primitives'
triangles come from `tris(kind)` (the real meshes' data, from `Gpu.primitive_tris`)."""

import math
from dataclasses import dataclass

from ashen_vault.render.mesh_builder import MODEL_LIGHT_GRID, Batch

CHUNK = 8  # tiles a side: baked props are grouped, and culled, by squares this big
TILE = 2.0
CHUNK_REACH = CHUNK * TILE * math.sqrt(0.5)  # metres from a chunk's centre to its corner
# The baked colour is halved to fit a byte, and the shader doubles it back (`isModel` -1).
BAKE_SCALE = 0.5
MODEL_LIGHT_FLOOR = 0.12  # as `Gpu.model_light`: models never vanish into the dark
GLOW_LIGHT = 1.5  # as `Gpu.draw_part` with `glow`
_SUN = (0.35, 1.0, 0.25)
_SUN_LEN = math.sqrt(sum(c * c for c in _SUN))
SUN = tuple(c / _SUN_LEN for c in _SUN)  # the light direction `ps1.vs` shades models by


def chunk_of(tx, tz):
    return tx // CHUNK, tz // CHUNK


def chunk_centre(cx, cz):
    return (cx + 0.5) * CHUNK * TILE, (cz + 0.5) * CHUNK * TILE


def batch_bounds(batch):
    """The centre (x, z) of a baked batch's footprint and the metres from it to its farthest corner: a
    prop is baked into the chunk of its own tile, but a long one (a grand stair, a bridge) reaches far
    beyond it, so a batch is culled by what it really covers, not by its chunk's square."""
    xs, zs = batch.verts[0::3], batch.verts[2::3]
    if not xs:
        return 0.0, 0.0, 0.0
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    return (x0 + x1) / 2, (z0 + z1) / 2, math.hypot(x1 - x0, z1 - z0) / 2


@dataclass
class Span:
    """A run of a baked batch's vertices under one light, taken at the point `at`."""

    start: int
    count: int
    at: tuple
    light: tuple


def relight(spans, light_at, lamp):
    """What a Light just lit changes in a baked batch, as (first vertex, how many, the factor on each
    channel of their light): the batch need not be baked again. `light_at(x, y, z)` gives the light with
    the new one in it, and the spans remember it. A glowing part has no span: no light changes it."""
    changes = []
    reach = lamp.radius + MODEL_LIGHT_GRID  # the light is taken at the nearest point of that grid
    for span in spans:
        if math.dist(span.at, (lamp.x, lamp.y, lamp.z)) >= reach:
            continue
        light = tuple(c + MODEL_LIGHT_FLOOR for c in light_at(*span.at))
        if light != span.light:
            changes.append(
                (span.start, span.count, tuple(b / a for a, b in zip(span.light, light, strict=True)))
            )
            span.light = light
    return changes


class PropBaker:
    """A recording GPU: every part drawn through a `Rig` on it lands, transformed and lit, in the batch
    of the current `group` and its texture (`batches[(group, tex)]`).

    A prop is lit with the one light `model_light` sets, unless it is `spread` (a roof, a street arch,
    a tower: big enough for the light to change across it) and a `light_at(x, y, z)` is given: then
    each of its parts takes the light at its own centre."""

    def __init__(self, tris, light_at=None):
        self.tris = tris
        self.batches = {}
        self.spans = {}  # beside each batch, its Spans: what `relight` needs when a fire is lit
        self.group = None
        self.at = None  # where the light `model_light` sets was taken
        self.spread = False
        self._light = (1.0, 1.0, 1.0)
        self._light_at = light_at

    def model_light(self, rgb):
        self._light = tuple(c + MODEL_LIGHT_FLOOR for c in rgb)

    @staticmethod
    def to_matrix(m):
        return m

    @staticmethod
    def _mark(spans, start, count, at, light):
        last = spans[-1] if spans else None
        if last and last.start + last.count == start and (last.at, last.light) == (at, light):
            last.count += count
        else:
            spans.append(Span(start, count, at, light))

    def draw_part(self, kind, m, rgb, tex="white", glow=False):
        batch = self.batches.get((self.group, tex))
        if batch is None:
            batch = self.batches[(self.group, tex)] = Batch()
            self.spans[(self.group, tex)] = []
        at = self.at
        if glow:
            light, at = (GLOW_LIGHT,) * 3, None
        elif self.spread and self._light_at is not None:
            at = (m[3], m[7], m[11])
            light = tuple(c + MODEL_LIGHT_FLOOR for c in self._light_at(*at))
        else:
            light = self._light
        tint = [max(0, min(255, int(c))) / 255 * BAKE_SCALE for c in rgb]
        l0, l1, l2 = light
        m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11 = m[:12]
        verts, normals, uvs = self.tris(kind)
        if at is not None:
            self._mark(self.spans[(self.group, tex)], batch.vertex_count, len(verts) // 3, at, light)
        out_v, out_c, out_l = batch.verts, batch.colors, batch.light
        sx, sy, sz = SUN
        for i in range(0, len(verts), 3):
            x, y, z = verts[i], verts[i + 1], verts[i + 2]
            out_v.extend(
                (
                    m0 * x + m1 * y + m2 * z + m3,
                    m4 * x + m5 * y + m6 * z + m7,
                    m8 * x + m9 * y + m10 * z + m11,
                )
            )
            x, y, z = normals[i], normals[i + 1], normals[i + 2]
            nx, ny, nz = m0 * x + m1 * y + m2 * z, m4 * x + m5 * y + m6 * z, m8 * x + m9 * y + m10 * z
            length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            shade = 0.55 + 0.45 * max((nx * sx + ny * sy + nz * sz) / length, 0.0)
            out_c.extend(tint)
            out_l.extend((l0 * shade, l1 * shade, l2 * shade))
        batch.uvs.extend(uvs)
