"""Procedural low-resolution textures. Each generator returns RGBA bytes."""

import functools
import itertools
import math
from collections.abc import Callable
from typing import NamedTuple

from ashen_vault.util import rround

SIZE = 64


def all_textures():
    return {
        "stone_brick": stone_brick(),
        "prison_brick": prison_brick(),
        "flagstone": flagstone(),
        "cathedral_floor": cathedral_floor(),
        "rough_stone": rough_stone(),
        "hewn_rock": hewn_rock(),
        "wood_plank": wood_plank(),
        "door_wood": door_wood(),
        "plaster": plaster(),
        "timber": timber(),
        "grass": grass(),
        "dirt": dirt(),
        "cobble": cobble(),
        "cobble_moss": cobble_moss(),
        "setts": setts(),
        "stucco": stucco(),
        "ashlar": ashlar(),
        "soot_ashlar": soot_ashlar(),
        "soot_ashlar_tint": soot_ashlar(tinted=True),
        "terracotta": terracotta(),
        "water": water(),
        "glitter": glitter(),
        "roof": roof(),
        "iron_bars": iron_bars(),
        "vine_wall": vine_wall(),
        "bark": bark(),
        "leaf_litter": leaf_litter(),
        "jungle_floor": jungle_floor(),
        "canopy": canopy(),
        "leaf_card": leaf_card(),
        "mud": mud(),
        "bog": bog(),
        "rapids": rapids(),
        "greenwater": greenwater(),
        "river_foam": river_foam(),
        "white_water": white_water(),
        "thorns": thorns(),
        "cliff_rock": cliff_rock(),
        "gorge_rock": gorge_rock(),
        "ravine": ravine(),
        "log_wall": log_wall(),
        "daub_wall": daub_wall(),
        "earth_wall": earth_wall(),
        "cast_stone": cast_stone(),
        "cast_deck": cast_deck(),
        "noble_paving": noble_paving(),
        "ossuary": ossuary(),
        "web_wall": web_wall(),
        "black_brick": black_brick(),
        "iron_plate": iron_plate(),
        "iron_grate": iron_grate(),
        "lava": lava(),
        "slag": slag(),
        "ash_road": ash_road(),
        "slate": slate(),
        "clay_tile": clay_tile(),
        "stone_timber": stone_timber(),
        "clouds": clouds(),
        "cloud_cap": cloud_cap(),
        "mist": mist(),
        "ground_mist": ground_mist(),
        "ground_wisps": ground_wisps(),
        "ripple": ripple(),
        "ward_net": ward_net(),
        "ash_skin": ash_skin(),
        "ash_rock": ash_rock(),
        "ash_stone": ash_stone(),
        "ash_brick": ash_brick(),
        "ash_ground": ash_ground(),
        "ash_grass": ash_grass(),
        "ash_flagstone": ash_flagstone(),
        "sewer_brick": sewer_brick(),
        "sewer_vault": sewer_vault(),
        "sludge": sludge(),
        "moonstone": moonstone(),
        "moon_paving": moon_paving(),
        "silver_slate": silver_slate(),
        "moon_glass": moon_glass(),
        "sunken_brick": sunken_brick(),
        "ochre_flag": ochre_flag(),
        "cavern_rock": cavern_rock(),
        "crystal_rock": crystal_rock(),
        "sallow_mire": sallow_mire(),
        "fen_mud": fen_mud(),
        "dirt_path": dirt_path(),
        "dirt_hill": dirt_hill(),
        "rotten_wood": rotten_wood(),
        "castle_stone": castle_stone(),
        "loom_stone": loom_stone(),
        "limewash": limewash(),
        **{
            f"loom_painting_{design}_{col}{row}": loom_painting(design, col, row)
            for design, canvas in CANVASES.items()
            for col, row in canvas.tiles
        },
        "web_orb": web_orb(),
        "web_corner": web_corner(),
        "web_rag": web_rag(),
        "blue_moss": blue_moss(),
        "moss_fringe": moss_fringe(),
        "tube_glass": tube_glass(),
        "castle_slate": castle_slate(),
        "castle_flags": castle_flags(),
        "mountain_rock": mountain_rock(),
        "lab_stone": lab_stone(),
        "lab_floor": lab_floor(),
        "white": solid(255, 255, 255),
    }


def hash_(x, y, seed):
    """Deterministic hash noise in 0..1."""
    h = (x * 374_761_393 + y * 668_265_263 + seed * 2_147_483_647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1_274_126_177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 4_294_967_295.0


def noise(x, y, cell, seed):
    """Tileable value noise at `cell` pixel scale."""
    n = SIZE // cell
    gx = x / cell
    gy = y / cell
    x0 = math.floor(gx)
    y0 = math.floor(gy)
    fx = gx - x0
    fy = gy - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)

    def v(i, j):
        return hash_((x0 + i) % n, (y0 + j) % n, seed)

    a = v(0, 0) + (v(1, 0) - v(0, 0)) * fx
    b = v(0, 1) + (v(1, 1) - v(0, 1)) * fx
    return a + (b - a) * fy


def fbm(x, y, seed):
    return noise(x, y, 16, seed) * 0.5 + noise(x, y, 8, seed + 1) * 0.3 + noise(x, y, 4, seed + 2) * 0.2


def _c(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def build(fn):
    out = bytearray(SIZE * SIZE * 4)
    i = 0
    for y in range(SIZE):
        for x in range(SIZE):
            px = fn(x, y)
            out[i] = _c(px[0])
            out[i + 1] = _c(px[1])
            out[i + 2] = _c(px[2])
            out[i + 3] = px[3] if len(px) > 3 else 255
            i += 4
    return bytes(out)


def tint(base, k):
    return [rround(c * k) for c in base]


def _rgb_at(tex, x, y):
    i = (y * SIZE + x) * 4
    return [tex[i], tex[i + 1], tex[i + 2]]


def solid(r, g, b):
    return build(lambda x, y: (r, g, b))


def bricks(base, mortar, seed, rows=4, cols=2):
    bh = SIZE // rows
    bw = SIZE // cols

    def px(x, y):
        row = y // bh
        ox = (x + (bw // 2 if row % 2 == 1 else 0)) % SIZE
        col = ox // bw
        edge = y % bh == 0 or ox % bw == 0
        n = fbm(x, y, seed)
        if edge:
            return tint(mortar, 0.8 + n * 0.3)
        k = 0.75 + hash_(col, row, seed) * 0.35 + (n - 0.5) * 0.35
        if y % bh == bh - 1 or ox % bw == bw - 1:
            k *= 0.82
        return tint(base, k)

    return build(px)


def stone_brick():
    return bricks([118, 110, 100], [48, 44, 40], 11)


def prison_brick():
    """The Abandoned Prison's walls, laid in two kinds of brick: a course of big grey-brown dressed
    blocks, then a band of two courses of thin bricks of the same grey stone, the two repeating up the wall; damp
    darkening the bricks here and there and the odd block cracked."""

    def px(x, y):
        n = fbm(x, y, 171)
        band = y % 32
        if band < 16:  # a course of the big dressed blocks
            row = y // 32
            ox = (x + (16 if row % 2 else 0)) % SIZE
            col = ox // 32
            if band == 0 or ox % 32 == 0:
                return tint([40, 36, 34], 0.85 + n * 0.3)  # the mortar
            block = hash_(col, row, 172)
            k = 0.74 + block * 0.24 + (n - 0.5) * 0.3
            if band == 15 or ox % 32 == 31:
                k *= 0.8
            if block > 0.8 and abs((ox % 32) - 8 - (band - 2) * 0.9) < 0.6:
                k *= 0.55  # a crack across the block
            return tint([112, 106, 98], k)
        # The band of thin fired bricks: two courses of short bricks, half-lapped.
        course = (band - 16) // 8
        ox = (x + (6 if course else 0)) % SIZE
        col = ox // 16
        if (band - 16) % 8 == 0 or ox % 16 == 0:
            return tint([34, 30, 28], 0.85 + n * 0.3)
        brick = hash_(col, course + (y // 32) * 2, 173)
        k = 0.66 + brick * 0.3 + (n - 0.5) * 0.3
        if (band - 16) % 8 == 7 or ox % 16 == 15:
            k *= 0.8
        if noise(x, y, 16, 174) > 0.66:
            k *= 0.78  # damp soaked into the brick
        return tint([112, 106, 98], k)

    return build(px)


def flagstone():
    def px(x, y):
        jx = rround(noise(0, y, 16, 5) * 6)
        jy = rround(noise(x, 0, 16, 6) * 6)
        cx = (x + jx) // 32
        cy = (y + jy) // 32
        gap = (x + jx) % 32 < 2 or (y + jy) % 32 < 2
        n = fbm(x, y, 21)
        if gap:
            return tint([40, 38, 36], 0.9 + n * 0.2)
        return tint([104, 98, 90], 0.72 + hash_(cx, cy, 3) * 0.3 + (n - 0.5) * 0.4)

    return build(px)


def cathedral_floor():
    """The cathedral's floor: each tile a panel framed in a band of dark red marble with a pale fillet
    inside it, laid in lozenges of cream limestone and grey-violet slate, worn and faintly veined."""

    def px(x, y):
        n = fbm(x, y, 41)
        edge = min(x, y, SIZE - 1 - x, SIZE - 1 - y)
        if edge < 3:  # the border band
            return tint([112, 52, 48], 0.8 + n * 0.3)
        if edge == 3:  # its pale fillet
            return tint([206, 196, 176], 0.9 + n * 0.1)
        u, v = x + y, x - y + SIZE
        if u % 16 == 0 or v % 16 == 0:  # the joints between the lozenges
            return tint([46, 42, 44], 0.9 + n * 0.2)
        vein = 0.08 * math.sin((x * 0.35 + y * 0.12) + noise(x, y, 8, 42) * 6)
        if (u // 16 + v // 16) % 2:
            return tint([198, 188, 168], 0.86 + (n - 0.5) * 0.24 + vein)
        return tint([74, 70, 86], 0.86 + (n - 0.5) * 0.3 + vein)

    return build(px)


def rough_stone():
    return build(lambda x, y: tint([84, 80, 76], 0.6 + fbm(x, y, 31) * 0.6))


def hewn_rock():
    """The Breach under the gaol yard: grey-brown rock cut out by the gaolers' picks, laid in thin,
    waving beds parted by dark seams, each bed scored with short slanting pick marks (a bright worn
    lip above each groove), the odd block of it pale where a slab split away, and damp seeping down
    from the seams in dark streaks."""
    bed_h = SIZE / 6  # six beds to the tile, so it repeats seamlessly

    def px(x, y):
        n = fbm(x, y, 1501)
        bed = y + 3 * math.sin(x * math.tau / SIZE) + noise(x, y, 16, 1502) * 6  # the beds wave and wander
        row, v = int(bed // bed_h) % 6, bed % bed_h
        if v < 1.2:
            return tint([26, 24, 22], 0.85 + n * 0.3)  # the seam between two beds
        k = 0.6 + hash_(row, 0, 1503) * 0.18 + (n - 0.5) * 0.3
        if v < 2.4:
            k *= 0.8  # the bed's lip, shadowed by the one above
        # The pick marks: short grooves slanting down to the left, staggered along each bed.
        along = (x + row * 3 - v * 0.9) % SIZE
        if 1.5 < v < bed_h - 1.2 and hash_(int(along // 8), row, 1504) > 0.35:
            if along % 8 < 1.1:
                k *= 0.6  # the groove
            elif along % 8 < 2.0:
                k *= 1.16  # its worn lip
        if noise(x, y, 8, 1505) > 0.72:
            k *= 1.18  # a fresh face where a slab split away
        seep = noise(x, 0, 4, 1506) * 0.7 + noise(x, y, 8, 1507) * 0.3
        if seep > 0.62:
            k *= 1 - (seep - 0.62) * 1.1 * (1 - v / (bed_h + 3))  # damp seeping down from the seam
        return tint([100, 92, 84], k)

    return build(px)


def ash_skin():
    """The player's ashen skin: near-white mottled grain (the part's colour sets its grey) shot with
    sparse dark blue-grey streaks running along the limb."""

    def px(x, y):
        k = 0.78 + fbm(x, y, 53) * 0.2 + (hash_(x, y, 54) - 0.5) * 0.16
        if hash_(x, y // 5, 55) < 0.025:  # a faint streak, five pixels long
            return tint([196, 200, 222], 0.72 + hash_(x, y, 56) * 0.1)
        return tint([255, 255, 255], k)

    return build(px)


def dirt():
    return build(lambda x, y: tint([96, 74, 52], 0.65 + fbm(x, y, 41) * 0.5 + (hash_(x, y, 2) - 0.5) * 0.15))


def grass():
    """The Verdant Hollow's ground: dull, sickly olive turf, to sit with its withered `grass_tuft`s."""

    def px(x, y):
        n = fbm(x, y, 51)
        blade = 1.25 if hash_(x, y, 7) > 0.86 else 1.0
        return tint([62, 72, 44], (0.62 + n * 0.5) * blade)

    return build(px)


def wood_plank(base=(112, 78, 48)):
    def px(x, y):
        plank = x // 16
        grain = math.sin((y + hash_(plank, 0, 4) * 64) * 0.35 + noise(x, y, 4, 8) * 3) * 0.08
        k = 0.78 + hash_(plank, 1, 4) * 0.2 + grain + (fbm(x, y, 61) - 0.5) * 0.25
        if x % 16 == 0:
            k *= 0.55
        return tint(base, k)

    return build(px)


def door_wood():
    planks = wood_plank((96, 64, 40))

    def px(x, y):
        if y in (10, 11, 12, 52, 53, 54):
            return (120, 116, 108) if x % 16 == 8 else (54, 52, 50)
        return _rgb_at(planks, x, y)

    return build(px)


def plaster():
    def px(x, y):
        grime = 1.0 - (y - 48) / 40.0 if y > 48 else 1.0
        return tint([186, 176, 150], (0.82 + fbm(x, y, 71) * 0.22) * grime)

    return build(px)


def timber():
    wall = plaster()

    def px(x, y):
        beam = x < 4 or x >= 60 or y < 4 or y >= 60 or abs(x - y) < 3
        if beam:
            return tint([70, 48, 30], 0.8 + fbm(x, y, 81) * 0.3)
        return _rgb_at(wall, x, y)

    return build(px)


def _cobbles(seed, joint, cell=8):
    """Rounded cobbles set close in a tileable Voronoi pattern: each stone domed (lit on its crown,
    darker toward its rim) and of its own shade, the joints between them coloured by `joint(x, y)`."""
    n = SIZE // cell

    def px(x, y):
        cx, cy = x // cell, y // cell
        best, second, owner = 99.0, 99.0, (0, 0)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                hx, hy = (cx + i) % n, (cy + j) % n
                ppx = (cx + i) * cell + (0.2 + hash_(hx, hy, seed) * 0.6) * cell
                ppy = (cy + j) * cell + (0.2 + hash_(hx, hy, seed + 1) * 0.6) * cell
                d = math.hypot(x - ppx, y - ppy)
                if d < best:
                    second, best, owner = best, d, (hx, hy)
                elif d < second:
                    second = d
        edge = second - best
        if edge < 1.4:
            return joint(x, y)
        hue = hash_(*owner, seed + 2)
        base = [128, 122, 112] if hue < 0.55 else [142, 128, 104] if hue < 0.8 else [108, 108, 110]
        dome = 1.08 - min(best / (cell * 0.75), 1.0) ** 2 * 0.35
        rim = 0.82 if edge < 2.4 else 1.0  # the stone rounds down into its joint
        return tint(base, (0.72 + hash_(*owner, seed + 3) * 0.22 + (fbm(x, y, 91) - 0.5) * 0.18) * dome * rim)

    return px


def cobble():
    """Grey-brown cobbles in dark, earthy joints."""
    return build(_cobbles(9, lambda x, y: tint([46, 42, 36], 0.8 + fbm(x, y, 92) * 0.4)))


def cobble_moss():
    """Cobbles going green at the edge of a lawn: grass in the joints, and tufts over some stones."""
    stones = _cobbles(29, lambda x, y: tint([54, 80, 38], 0.6 + fbm(x, y, 93) * 0.4))

    def px(x, y):
        if noise(x, y, 16, 94) > 0.76 and hash_(x, y, 95) > 0.45:
            return tint([62, 96, 44], 0.6 + fbm(x, y, 51) * 0.5)
        return stones(x, y)

    return build(px)


def setts():
    """Squared paving setts laid in courses, joints staggered from row to row: the town's main roads."""
    rows = 8  # px per course (a quarter metre)

    def px(x, y):
        row = y // rows
        shift = (row * 7) % 16
        xx = (x + shift) % SIZE
        col = xx // 16
        if y % rows == 0 or xx % 16 == 0:
            return tint([50, 46, 40], 0.8 + fbm(x, y, 96) * 0.3)
        k = 0.74 + hash_(col, row, 97) * 0.22 + (fbm(x, y, 98) - 0.5) * 0.2
        if y % rows == 1 or xx % 16 == 1:
            k *= 1.12  # the worn upper edge catches the light
        elif y % rows == rows - 1 or xx % 16 == 15:
            k *= 0.82
        return tint([150, 140, 122], k)

    return build(px)


def stucco():
    """Warm ochre render, sun-faded and stained, worn thin here and there over the stones beneath."""

    def px(x, y):
        n = fbm(x, y, 141)
        wear = noise(x, y, 16, 142) * 0.6 + noise(x, y, 8, 145) * 0.4
        if wear > 0.74:  # a worn patch: the coursed rubble shows faintly through
            if y % 8 == 0 or (x + (y // 8) * 5) % 13 == 0:
                return tint([150, 126, 96], 0.9)
            return tint([190, 164, 124], 0.8 + hash_(x // 13, y // 8, 143) * 0.18)
        streak = 0.95 if noise(x, y, 4, 144) > 0.8 else 1.0
        return tint([206, 178, 132], (0.8 + n * 0.25) * streak)

    return build(px)


def ashlar():
    """Dressed tan sandstone in courses of long and short blocks, with pale lime mortar."""

    def px(x, y):
        row = y // 16
        shift = 0 if row % 2 == 0 else 20
        xx = (x + shift) % SIZE
        widths = (24, 40) if row % 2 == 0 else (36, 28)
        col = 0 if xx < widths[0] else 1
        left = 0 if col == 0 else widths[0]
        if y % 16 == 0 or xx == left:
            return tint([196, 186, 160], 0.9)
        k = 0.78 + hash_(col, row, 151) * 0.18 + (fbm(x, y, 152) - 0.5) * 0.22
        if y % 16 == 15 or xx == left + 1:
            k *= 0.85
        return tint([186, 158, 116], k)

    return build(px)


SOOT_STONE = (96, 92, 88)  # Harrowmere's stone, its walls' colour before shading


def soot_ashlar(tinted=False):
    """Harrowmere's stone: the same coursed blocks as `ashlar`, but a cold grey stone blackened by the
    town's burning, its mortar gone dark, some blocks sootier than the rest and soot run down in
    streaks from the joints. `tinted` draws the same blocks at full brightness, for models that tint
    it with the stone's own colour (`town_models.TOWN_STONE`), so they come out as dark as the walls."""
    base = [255, 250, 245] if tinted else list(SOOT_STONE)
    mortar = [rround(c * 0.52) for c in base]

    def px(x, y):
        row = y // 16
        shift = 0 if row % 2 == 0 else 20
        xx = (x + shift) % SIZE
        widths = (24, 40) if row % 2 == 0 else (36, 28)
        col = 0 if xx < widths[0] else 1
        left = 0 if col == 0 else widths[0]
        if y % 16 == 0 or xx == left:
            return tint(mortar, 0.9 + fbm(x, y, 161) * 0.2)  # the mortar, black with soot
        block = hash_(col, row, 162)
        k = 0.72 + block * 0.24 + (fbm(x, y, 163) - 0.5) * 0.26
        if block < 0.3:
            k *= 0.72  # a block the fire blackened
        streak = fbm(x * 3, y // 3, 164)
        if streak > 0.62:
            k *= 0.8  # soot run down the face
        if y % 16 == 15 or xx == left + 1:
            k *= 0.8
        return tint(base, k)

    return build(px)


def terracotta():
    """Barrel tiles of fired clay in rows, each tile rounded and overlapping the one below."""

    def px(x, y):
        row = y // 12
        ox = (x + (4 if row % 2 else 0)) % 8
        curve = math.cos((ox - 3.5) / 4.0 * math.pi / 2)
        lap = (y % 12) / 12.0
        if y % 12 == 11:
            return (60, 26, 16)
        k = 0.58 + curve * 0.42 - lap * 0.12 + hash_((x + (4 if row % 2 else 0)) // 8, row, 161) * 0.18
        k += (fbm(x, y, 162) - 0.5) * 0.15
        return tint([182, 86, 52], k)

    return build(px)


def water():
    def px(x, y):
        w = math.sin(x * 0.3 + noise(x, y, 8, 3) * 4) * math.sin(y * 0.2) * 0.12
        return tint([38, 64, 78], 0.8 + w + fbm(x, y, 101) * 0.25)

    return build(px)


def glitter():
    """The sun's glints on the sea: short bright dashes lying across the swell, cut out against
    nothing (alpha 0 between them), white so the sun's colour tints them."""

    def px(x, y):
        row = y // 4
        if y % 4 > 1 or hash_(x // 6, row, 611) < 0.55:
            return (0, 0, 0, 0)
        if x % 6 == 5:  # a gap between neighbouring dashes
            return (0, 0, 0, 0)
        return (*tint([255, 250, 240], 0.85 + hash_(x // 6, row, 612) * 0.15), 255)

    return build(px)


def roof():
    def px(x, y):
        row = y // 8
        ox = (x + (4 if row % 2 == 1 else 0)) % 8
        curve = (abs(ox - 4) / 4.0) * 0.25
        if y % 8 == 7:
            return (44, 26, 22)
        k = 0.7 + hash_(x // 8, row, 13) * 0.2 - curve + (fbm(x, y, 111) - 0.5) * 0.2
        return tint([120, 58, 44], k)

    return build(px)


def iron_bars():
    def px(x, y):
        if x % 16 < 4 or y % 32 < 4:
            return [*tint([70, 68, 66], 0.8 + fbm(x, y, 121) * 0.4), 255]
        return (0, 0, 0, 0)

    return build(px)


# --- the Verdant Hollow ------------------------------------------------------


def vine_wall():
    """Dense leaves over dark gaps, crossed by hanging vine strands."""

    def px(x, y):
        n = fbm(x, y, 131)
        leaf = noise(x, y, 4, 132)
        k = 0.45 + n * 0.55
        c = tint([52, 92, 40], k)
        if leaf < 0.32:
            c = tint([18, 30, 16], 0.8 + n * 0.4)
        elif leaf > 0.72:
            c = tint([86, 128, 52], 0.8 + n * 0.3)
        for strand in (5, 22, 41, 57):
            wobble = rround(math.sin(y * 0.25 + strand) * 2 + noise(strand, y, 8, 133) * 3)
            if abs(x - strand - wobble) < 1.5:
                return tint([92, 74, 42], 0.75 + hash_(x, y, 134) * 0.35)
        return c

    return build(px)


def web_wall():
    """A thick sheet of old silk: matted grey-white strands with a few dark tears to see through."""

    def px(x, y):
        n = fbm(x, y, 151)
        if noise(x, y, 8, 152) < 0.22:
            return (0, 0, 0, 0)
        k = 0.55 + n * 0.45
        for i, (a, b) in enumerate(((0.9, 3), (-0.7, 17), (0.25, 40), (-1.4, 52))):
            # Strands at a slant across the sheet; they wrap so the texture tiles.
            if abs((x * a + y - b) % SIZE) < 1.2 + i % 2:
                return [*tint([232, 230, 222], 0.85 + hash_(x, y, 153) * 0.15), 255]
        return [*tint([176, 174, 166], k), 255]

    return build(px)


def bark():
    """Vertical ridged bark with dark furrows."""

    def px(x, y):
        ridge = noise(x, y // 4, 8, 141)
        furrow = math.sin(x * 0.9 + noise(x, y, 16, 142) * 6)
        k = 0.55 + ridge * 0.35 + (fbm(x, y, 143) - 0.5) * 0.3
        if furrow > 0.75:
            k *= 0.5
        return tint([98, 70, 46], k)

    return build(px)


def leaf_litter():
    """Brown forest floor strewn with olive and rust leaves."""

    def px(x, y):
        n = fbm(x, y, 151)
        c = tint([70, 56, 36], 0.6 + n * 0.5)
        cell = hash_(x // 3, y // 3, 152)
        if cell > 0.82:
            c = tint([104, 96, 44], 0.7 + n * 0.4)
        elif cell < 0.12:
            c = tint([118, 64, 34], 0.7 + n * 0.4)
        return c

    return build(px)


def jungle_floor():
    """Dark moss and fern over wet soil."""

    def px(x, y):
        n = fbm(x, y, 161)
        if noise(x, y, 8, 162) < 0.35:
            return tint([62, 50, 34], 0.6 + n * 0.5)
        blade = 1.3 if hash_(x, y, 163) > 0.88 else 1.0
        return tint([46, 82, 36], (0.55 + n * 0.5) * blade)

    return build(px)


def canopy():
    """Leaf canopy seen from below, with a few pale gaps."""

    def px(x, y):
        n = fbm(x, y, 171)
        if noise(x, y, 4, 172) > 0.8 and n > 0.55:
            return tint([150, 170, 120], 0.8 + n * 0.3)
        return tint([30, 56, 28], 0.5 + n * 0.6)

    return build(px)


def leaf_card():
    """A spray of leaves cut out against nothing (alpha 0 between them), for the town's trees: each
    card is one clump seen side-on, a ragged oval of small leaves with gaps you can see through.
    Pale, so each tree tints it; leaves catch the light toward the spray's top (high rows, which a
    cube's face maps to its top) and darken into its heart."""
    half = SIZE / 2

    def px(x, y):
        dx, dy = (x + 0.5 - half) / half, (y + 0.5 - half) / half
        d = math.sqrt(dx * dx + dy * dy * 1.15)
        edge = noise(x, y, 8, 571) - 0.5  # a ragged outline
        leaf = noise(x, y, 4, 572)  # single leaves, a few texels across
        if d > 0.97 or 1.0 - d * 1.05 + edge * 0.7 + (leaf - 0.5) * 0.45 < 0.12 or leaf < 0.18:
            return (0, 0, 0, 0)
        k = 0.55 + 0.3 * ((y + 0.5) / SIZE) + 0.25 * d  # lit toward the top and the rim
        if leaf > 0.74:
            k += 0.25  # a leaf turned to the sun
        elif leaf < 0.3:
            k *= 0.6  # the shadow at a leaf's edge
        return (*tint([205, 214, 188], k), 255)

    return build(px)


def mud():
    def px(x, y):
        n = fbm(x, y, 181)
        wet = 1.15 if noise(x, y, 8, 182) > 0.7 else 1.0
        return tint([66, 52, 34], (0.6 + n * 0.45) * wet)

    return build(px)


def bog():
    """Murky green water with floating scum."""

    def px(x, y):
        w = math.sin(x * 0.25 + noise(x, y, 8, 191) * 4) * math.sin(y * 0.18) * 0.1
        n = fbm(x, y, 192)
        if noise(x, y, 4, 193) > 0.74:
            return tint([78, 96, 40], 0.8 + n * 0.3)
        return tint([34, 54, 34], 0.8 + w + n * 0.25)

    return build(px)


def rapids():
    """Fast shallow water: pale streaks of foam running down the current (+y)."""

    def px(x, y):
        streak = noise(x * 4 % SIZE, y, 8, 201)
        n = fbm(x, y, 202)
        if streak > 0.72:
            return tint([190, 214, 206], 0.8 + n * 0.3)
        return tint([46, 86, 92], 0.8 + n * 0.35 + math.sin(y * 0.5 + x * 0.1) * 0.08)

    return build(px)


def greenwater():
    """The Greenwater at the bottom of its gorge, running toward +x: deep green, drawn out in long dark
    strands by its current, a thread of pale water here and there between them."""

    def px(x, y):
        bend = noise(x, y, 16, 2701) * 7
        strand = noise(x, rround(y * 2 + bend) % SIZE, 8, 2702)
        n = fbm(x, y, 2703)
        c = tint([44, 90, 86], 0.78 + strand * 0.55 + (n - 0.5) * 0.3)
        if strand > 0.8 and noise(x, y, 16, 2704) > 0.45:
            return tint([104, 142, 128], 0.75 + n * 0.3)
        return c

    return build(px)


def river_foam():
    """Streaks of foam drawn out along a fast river (+x), see-through between them."""

    def px(x, y):
        row = y // 2
        streak = noise((x + int(hash_(0, row, 2711) * SIZE)) % SIZE, row * 8 % SIZE, 16, 2712 + row)
        if streak > 0.83 and noise(x, y, 16, 2713) > 0.36:
            return (*tint([184, 208, 192], 0.72 + fbm(x, y, 2714) * 0.4), 255)
        return 0, 0, 0, 0

    return build(px)


def white_water():
    """Broken water round a pier and down its wake: torn scraps of foam, see-through between them."""

    def px(x, y):
        torn = (
            noise(x, y, 8, 2721) * 0.45 + noise(x, (y * 2) % SIZE, 8, 2722) * 0.4 + hash_(x, y, 2723) * 0.15
        )
        if torn > 0.61:
            return (*tint([206, 222, 208], 0.74 + fbm(x, y, 2724) * 0.4), 255)
        return 0, 0, 0, 0

    return build(px)


def thorns():
    """Leaf litter overgrown with a mat of dark briars and pale thorns."""

    def px(x, y):
        n = fbm(x, y, 211)
        vine = abs(math.sin((x + noise(x, y, 8, 212) * 20) * 0.35)) < 0.18
        vine2 = abs(math.sin((y + noise(x, y, 8, 213) * 20) * 0.3)) < 0.15
        if hash_(x, y, 214) > 0.96:
            return tint([220, 200, 160], 0.9 + n * 0.2)
        if vine or vine2:
            return tint([92, 40, 34], 0.7 + n * 0.4)
        return tint([70, 58, 36], 0.55 + n * 0.35)

    return build(px)


def cliff_rock():
    """Layered grey-brown rock in sloping strata, with moss in the cracks."""

    def px(x, y):
        n = fbm(x, y, 221)
        band = math.sin((y + x * 0.25 + noise(x, y, 16, 222) * 10) * 0.45)
        k = 0.6 + n * 0.35 + band * 0.08
        if band > 0.88:
            return tint([28, 26, 24], 0.9 + n * 0.2)  # a crack between strata
        if band > 0.7 and hash_(x, y, 223) > 0.55:
            return tint([66, 96, 46], 0.7 + n * 0.4)  # moss growing in it
        return tint([108, 100, 88], k)

    return build(px)


def gorge_rock():
    """The Greenwater's gorge: pale rock the river has cut down through, in broad sloping beds split by
    fine upright cracks, wet shining down it and moss along the beds."""

    def px(x, y):
        n = fbm(x, y, 2801)
        bed = math.sin((y + noise(x, y, 16, 2802) * 11) * math.tau / 32)
        split = abs(x + noise(x, y, 8, 2803) * 9 - 4 - (21 if y < 32 else 47))  # its crack jogs at each bed
        if bed > 0.93:
            return tint([46, 46, 38], 0.8 + n * 0.3)  # the gap under a bed
        if split < 0.9 and noise(x, y, 16, 2804) > 0.3:
            return tint([52, 50, 42], 0.8 + n * 0.3)
        if bed > 0.72 and hash_(x, y, 2805) > 0.4:
            return tint([92, 124, 62], 0.7 + n * 0.45)  # moss on its lip
        c = tint([152, 148, 126], 0.62 + (n - 0.5) * 0.5 + bed * 0.1)
        return tint(c, 0.78) if noise(x, 0, 8, 2806) > 0.68 else c  # wet

    return build(px)


def _soot(x, y, seed):
    """0..1 how sooty a wall is at (x, y): streaks running down from above, broken by noise."""
    streak = noise(x, 0, 4, seed) * 0.7 + noise(x, y, 16, seed + 1) * 0.3
    return max(streak - 0.55, 0.0) / 0.45


def _ashed(c, k):
    """`c` drifted over with pale ash by `k` (0..1)."""
    return [rround(v + (178 - v) * k) for v in c]


def ash_rock():
    """The cemetery's cliffs: pale grey rock in sloping strata, no moss, soot streaked down from its
    cracks and ash settled on every ledge."""

    def px(x, y):
        n = fbm(x, y, 401)
        band = math.sin((y + x * 0.25 + noise(x, y, 16, 402) * 10) * 0.45)
        if band > 0.88:
            return tint([26, 24, 24], 0.9 + n * 0.2)  # a crack between strata
        c = tint([112, 108, 104], 0.62 + n * 0.35 + band * 0.08)
        if 0.62 < band <= 0.88 and hash_(x, y, 403) > 0.35:
            return _ashed(c, 0.55)  # ash on the ledge below the crack
        return tint(c, 1 - 0.45 * _soot(x, y, 404))

    return build(px)


def ash_stone():
    """Rough blocks of grey-white stone, charred dark where they meet."""
    bh, bw = 16, 32

    def px(x, y):
        row = y // bh
        ox = (x + (bw // 2 if row % 2 else 0)) % SIZE
        n = fbm(x, y, 411)
        dy, dx = min(y % bh, bh - 1 - y % bh), min(ox % bw, bw - 1 - ox % bw)
        edge = min(dx, dy)
        if edge == 0:
            return tint([30, 28, 28], 0.8 + n * 0.3)
        char = max(0.0, 1 - edge / 4) * (0.5 + noise(x, y, 8, 412) * 0.5)
        c = tint([150, 146, 140], 0.7 + hash_(ox // bw, row, 413) * 0.2 + (n - 0.5) * 0.35)
        return tint(c, 1 - 0.6 * char)

    return build(px)


def ash_brick():
    """Cold grey brick in soot-black mortar, the lower courses crusted with pale ash."""
    base = bricks([112, 108, 106], [24, 22, 22], 421)

    def px(x, y):
        i = (y * SIZE + x) * 4
        c = [base[i], base[i + 1], base[i + 2]]
        c = tint(c, 1 - 0.35 * _soot(x, y, 422))
        crust = max(0.0, (y - 40) / 24) * noise(x, y, 8, 423)
        return _ashed(c, min(crust * 1.4, 0.7))

    return build(px)


def ash_ground():
    """Loose pale ash underfoot, with darker cinders and the odd fleck of bone."""

    def px(x, y):
        n = fbm(x, y, 431)
        h = hash_(x, y, 432)
        if h > 0.985:
            return [196, 190, 172]  # a fleck of bone
        if h < 0.03:
            return tint([44, 40, 38], 0.9 + n * 0.3)  # a cinder
        return tint([150, 146, 142], 0.62 + n * 0.4 + (hash_(x, y, 433) - 0.5) * 0.1)

    return build(px)


def ash_grass():
    """Dead grass, grey-brown and thin, with ash drifted between the blades."""

    def px(x, y):
        n = fbm(x, y, 441)
        if noise(x, y, 16, 442) > 0.58:
            return tint([140, 136, 132], 0.66 + n * 0.35)  # ash drifted over it
        blade = 1.25 if hash_(x, y, 443) > 0.84 else 1.0
        return tint([92, 86, 70], (0.6 + n * 0.45) * blade)

    return build(px)


def ash_flagstone():
    """Flagstones under a dusting of ash, thickest in the joints."""
    base = flagstone()

    def px(x, y):
        i = (y * SIZE + x) * 4
        c = tint([base[i], base[i + 1], base[i + 2]], 0.95)
        dark = c[0] < 50  # a joint
        return _ashed(c, 0.55 if dark else 0.25 * noise(x, y, 8, 451))

    return build(px)


def ravine():
    """The chasm floor far below: dark scree half lost in mist."""

    def px(x, y):
        n = fbm(x, y, 231)
        if hash_(x // 2, y // 2, 232) > 0.9:
            return tint([70, 70, 66], 0.6 + n * 0.3)
        return tint([26, 30, 28], 0.6 + n * 0.5)

    return build(px)


def log_wall():
    """Stacked round logs of a woodsman's cabin, chinked with dried mud."""

    def px(x, y):
        row = y // 16
        v = (y % 16) / 15.0
        k = 0.55 + math.sin(v * math.pi) * 0.45  # each log is rounded, lit along its middle
        grain = (noise(x, y, 4, 241 + row) - 0.5) * 0.25
        if y % 16 in (0, 15):
            return tint([78, 66, 48], 0.7 + fbm(x, y, 242) * 0.3)  # mud chinking
        c = tint([110, 78, 48], k + grain)
        if hash_(x // 8, row, 243) > 0.85 and abs(v - 0.5) < 0.2:
            return tint([60, 92, 44], 0.7 + grain)  # moss on the weathered logs
        return c

    return build(px)


def daub_wall():
    """An earthen house's wall: daub of mud and straw, smoothed on by hand between rough posts, dried and
    cracked, and fallen away along the foot of one panel from the withies woven under it."""

    def px(x, y):
        n = fbm(x, y, 2601)
        post = 6 + noise(0, y, 8, 2602) * 2
        if x < post:  # a post with its bark on
            grain = (noise(x, y, 4, 2603) - 0.5) * 0.3
            return tint([88, 64, 42], 0.58 + math.sin(x / post * math.pi) * 0.34 + grain)
        fallen = noise(x, y, 16, 2607) * 0.6 + n * 0.4 - abs(y - 46) * 0.016 - abs(x - 40) * 0.006
        if fallen > 0.36:  # the withies, bowed over and under their stakes
            weave = math.sin(x * math.tau / 16 + (y // 4 % 2) * math.pi)
            round_ = (0.55, 1.0, 0.9, 0.6)[y % 4]
            return tint([112, 88, 58], (0.62 + weave * 0.16) * round_ + n * 0.12)
        if fallen > 0.32:
            return tint([92, 68, 46], 0.82 + n * 0.2)  # the daub's broken edge
        hand = math.sin((x * 0.6 + y + noise(x, y, 16, 2604) * 22) * math.tau / 16) * 0.05
        c = tint([138, 106, 74], 0.7 + (n - 0.5) * 0.42 + hand)
        if abs(fbm(x, y, 2605) - 0.5) < 0.012 and noise(x, y, 16, 2608) > 0.5:
            return tint(c, 0.66)  # a crack where it dried
        if hash_(x // 3, y, 2606) > 0.975:
            return tint([160, 134, 88], 0.85)  # straw
        return c

    return build(px)


def earth_wall():
    """A wall cut in the ground itself: packed soil in slumping beds, dark and pale by turns, split where
    it has dried, pebbles and grit in it, threads of root through it and the marks of the spade."""
    pebbles = (
        (14, 22, 3.2, 2.4),
        (44, 9, 2.2, 1.7),
        (52, 43, 3.6, 2.6),
        (27, 54, 2.0, 1.6),
        (33, 30, 2.6, 1.8),
    )

    def px(x, y):
        n = fbm(x, y, 2621)
        bed = (y + noise(x, y, 16, 2622) * 12) * math.tau / 32
        band = math.sin(bed)
        c = tint([122, 88, 60] if band > -0.2 else [96, 70, 52], 0.68 + band * 0.12 + (n - 0.5) * 0.65)
        for cx, cy, rx, ry in pebbles:
            u, v = (x - cx) / rx, (y - cy) / ry
            d = u * u + v * v
            if d < 1:
                return tint([124, 114, 98], 0.82 - v * 0.2 + (n - 0.5) * 0.3)
            if d < 1.7 and v > 0:
                return tint(c, 0.6)  # the shadow it sits in
        # cracks where it dried: the edges between patches of soil, broken off here and there
        if abs(noise(x, y, 16, 2625) - 0.5) < 0.022 and noise(x, y, 8, 2626) > 0.38:
            return tint(c, 0.42)
        thread = min(abs(y - at - noise(x, 0, 16, 2627 + at) * 13) for at in (4, 37))
        if thread < 0.7 and noise(x, y, 16, 2628) > 0.42:
            return tint([158, 130, 92], 0.7 + n * 0.3)  # a thread of root
        if hash_(x, y, 2629) > 0.97:
            return tint(c, 1.35)  # grit
        if noise(x, y, 8, 2624) > 0.74 and y % 8 < 2:
            return tint(c, 0.74)  # where the spade bit
        return c

    return build(px)


CAST_STONE = [158, 156, 140]  # the ancients' cast stone: lime, ash and river gravel, gone pale with age


def _cast(x, y, seed):
    """The cast stone both its textures are made of: pale mortar, pitted where its bubbles broke, the
    river pebbles it was mixed with showing through where the skin has worn away."""
    n = fbm(x, y, seed)
    worn = noise(x, y, 16, seed + 3)
    if worn > 0.42:
        cx, cy = x // 4, y // 4
        ox, oy = hash_(cx, cy, seed + 4) * 2, hash_(cx, cy, seed + 5) * 2
        if hash_(cx, cy, seed + 6) > 0.62 and (x % 4 - 1 - ox) ** 2 + (y % 4 - 1 - oy) ** 2 < 1.7:
            warm = hash_(cx, cy, seed + 7)
            return tint([118 + 38 * warm, 110 + 20 * warm, 98], 0.78 + n * 0.3)
    if hash_(x, y, seed + 8) > 0.965:
        return tint(CAST_STONE, 0.42 + n * 0.2)  # a pit
    return tint(CAST_STONE, 0.66 + (n - 0.5) * 0.4 + (worn - 0.5) * 0.12)


def cast_stone():
    """The Greenwater's old bridges: stone cast in wooden moulds, the print of their boards still across
    it and a seam where each day's pour stopped, streaked dark and green by the wet."""

    def px(x, y):
        c = _cast(x, y, 2641)
        if y % 32 == 0:
            return tint(c, 0.5)  # where one pour stopped and the next began
        if y % 8 == 0 and noise(x, y, 8, 2655) > 0.3:
            c = tint(c, 0.8)  # the edge of a mould's board
        wet = noise(x, 0, 4, 2656) * 0.7 + noise(x, y, 16, 2657) * 0.3
        if wet > 0.74:
            return tint([98, 112, 76], 0.6 + fbm(x, y, 2658) * 0.5)  # green down the wettest streaks
        return tint(c, 0.88) if wet > 0.64 else c

    return build(px)


def cast_deck():
    """The same bridges underfoot: great cast slabs worn down to their gravel, moss in the joints."""

    def px(x, y):
        edge = min(x % 32, y % 32)
        n = fbm(x, y, 2671)
        if edge < 1 + noise(x, y, 8, 2672) * 2.2:
            return tint([66, 92, 44], 0.55 + n * 0.55)
        c = _cast(x, y, 2681)
        if noise(x, y, 16, 2673) * 0.6 + n * 0.4 > 0.63:
            return tint([84, 100, 60], 0.6 + n * 0.45)  # moss creeping in over the slab
        return tint(c, 0.86)

    return build(px)


def noble_paving():
    """The old road to Luciana's Castle: eight-sided slabs of the same cast stone, a small dark square set
    at every corner between them, their edges trowelled smooth; moss in the joints and spreading."""

    def px(x, y):
        u, v = x % 32, y % 32
        du, dv = min(u, 32 - u), min(v, 32 - v)  # how far from the nearest joint either way
        n = fbm(x, y, 2691)
        inset = du + dv
        joint = min(du, dv) < 1 or 9 <= inset < 10.5
        if joint:
            if noise(x, y, 8, 2692) > 0.4:
                return tint([62, 86, 42], 0.55 + n * 0.5)
            return tint([44, 44, 36], 0.8 + n * 0.3)
        if noise(x, y, 16, 2693) * 0.6 + n * 0.4 > 0.64:
            return tint([76, 94, 52], 0.6 + n * 0.45)  # moss over the slab
        if inset < 9:
            return tint([84, 80, 78], 0.7 + n * 0.5)  # the dark squares
        c = _cast(x, y, 2701)
        if min(du, dv) < 3 or inset < 13:
            return tint(c, 1.14)  # the trowelled margin
        return tint(c, 0.88 + hash_(x // 32, y // 32, 2694) * 0.16)

    return build(px)


def _charnel(x, y):
    """The dead packed behind the Ossuary Cells' walls: courses of small skulls between courses of long
    bones stacked end-on, all grey-yellow with age, in dark mortar."""
    n = fbm(x, y, 51)
    course = y // 8
    if course % 2 == 0:  # a course of skulls
        off = 4 if course % 4 == 0 else 0
        cx = (x + off) % 8 - 3.5
        cy = y % 8 - 3.5
        if (cx / 3.4) ** 2 + (cy / 3.2) ** 2 > 1.0:
            return tint([34, 31, 28], 0.8 + n * 0.4)
        if cy in (-1.5, -0.5) and abs(cx) in (1.5, 2.5):
            return tint([22, 18, 15], 1.0)  # deep eye sockets
        if cy == 1.5 and abs(cx) <= 0.5:
            return tint([40, 34, 28], 1.0)  # the nose hole
        if cy == 2.5 and abs(cx) <= 2.5 and (x % 2 == 0):
            return tint([50, 44, 36], 1.0)  # gaps between the teeth
        k = hash_((x + off) // 8, course, 9)
        return tint([150, 138, 112], 0.6 + k * 0.3 + (n - 0.5) * 0.3 - max(cy, 0) * 0.04)
    # A course of long bones seen end-on and side-on: pale bars with knobbed ends.
    seg = hash_(x // 16, course, 4)
    start = rround(seg * 6)
    local = (x - start) % 16
    if y % 8 in (0, 7) or local in (0, 15):
        return tint([34, 31, 28], 0.8 + n * 0.4)
    knob = local in (1, 2, 13, 14)
    if not knob and y % 8 in (1, 6):
        return tint([34, 31, 28], 0.8 + n * 0.4)
    return tint([140, 128, 104], 0.62 + hash_(x // 16, course, 7) * 0.25 + (n - 0.5) * 0.3)


BREACH = 0.6  # where `ossuary_breach` passes this, the brick has fallen out of an ossuary wall


def ossuary_breach(x, y):
    """How far gone the Ossuary Cells' brick is at (x, y): past BREACH it has fallen out, a hole."""
    return noise(x, y, 16, 916) * 0.62 + noise(x, y, 8, 917) * 0.26 + noise(x, y, 4, 918) * 0.12


def ossuary():
    """The Ossuary Cells' walls: the prison's own banded brick, broken. Whole patches of it have fallen
    away, their ragged edges chipped pale, and through each hole the dead packed in behind show, skulls
    and long bones deep in shadow under the brick that still overhangs them. Cracks run out from the
    holes across the sound brick, and thin roots creep down out of the joints."""
    brick = prison_brick()
    breach = ossuary_breach

    def root(x, y):
        """Whether (x, y) lies on one of the two thin roots wandering down the tile."""
        for i in range(2):
            top = rround(hash_(i, 0, 885) * 30)
            length = 22 + rround(hash_(i, 1, 885) * 30)
            dy = (y - top) % SIZE
            if dy > length:
                continue
            cx = 10 + i * 34 + rround(hash_(i, 2, 885) * 12)
            rx = cx + rround(math.sin(dy * 0.21 + i * 2.3) * 2.5 + math.sin(dy * 0.07 + i) * 3)
            if (x - rx) % SIZE == 0 or (dy < length - 8 and (x - rx - 1) % SIZE == 0):
                return True  # thicker near its top, thinning to a single strand
        return False

    def px(x, y):
        b = breach(x, y)
        if b > BREACH:  # through the hole: the dead behind, darker the deeper under the brick above
            shade = 0.6 + min(b - BREACH, 0.1) * 2.5
            for up in (1, 2, 3):
                if breach(x, (y - up) % SIZE) <= BREACH:
                    shade *= 0.3 + up * 0.18  # the overhang's shadow
                    break
            return tint(_charnel(x, y), shade)
        if root(x, y):
            return tint([138, 112, 80], 0.8 + noise(x, y, 4, 886) * 0.35)
        c = _rgb_at(brick, x, y)
        if b > BREACH - 0.035:  # the hole's broken edge: raw stone chipped pale, or crumbled dark
            if hash_(x, y, 884) > 0.45:
                return tint([128, 120, 108], 0.8 + hash_(x, y, 887) * 0.3)
            return tint(c, 0.55)
        if b > BREACH - 0.2 and abs(noise(x, y, 8, 888) - 0.5) < 0.022:
            return tint(c, 0.4)  # a crack running out from a hole
        if b > BREACH - 0.09:
            return tint(c, 0.86)  # loosened brick round a hole, a little sunken
        return c

    return build(px)


# --- the Cinderhold -----------------------------------------------------------------------------


def black_brick():
    """The fortress's soot-black ashlar, with ember-orange glints of slag in the mortar."""
    base = bricks([62, 56, 58], [24, 20, 20], 301, rows=4, cols=2)

    def px(x, y):
        c = _rgb_at(base, x, y)
        if hash_(x, y, 302) > 0.985 and c[0] < 40:
            return [200, 90, 30]
        return c

    return build(px)


def iron_plate():
    """Riveted iron plates, streaked with rust and scorch."""

    def px(x, y):
        n = fbm(x, y, 311)
        seam = x % 32 == 0 or y % 32 == 0
        if seam:
            return tint([30, 28, 30], 0.9 + n * 0.2)
        if (x % 32 in (4, 28)) and (y % 32 in (4, 28)):
            return [130, 126, 130]  # a rivet head
        k = 0.65 + n * 0.4
        c = tint([82, 80, 86], k)
        if noise(x, y, 8, 312) > 0.68:
            c = [rround(c[0] * 1.2 + 20), rround(c[1] * 0.8), rround(c[2] * 0.6)]  # rust
        return c

    return build(px)


def iron_grate():
    """A heavy floor grate over a red glow far below."""

    def px(x, y):
        bar = x % 16 < 4 or y % 16 < 4
        n = fbm(x, y, 321)
        if bar:
            return tint([70, 68, 72], 0.7 + n * 0.4)
        return tint([150, 50, 20], 0.4 + n * 0.5)

    return build(px)


def lava():
    """Molten rock: bright cracks of yellow-white between rafts of dark crust."""

    def px(x, y):
        n = fbm(x, y, 331)
        v = noise(x, y, 8, 332)
        crack = abs(v - 0.5) < 0.07 + n * 0.05
        if crack:
            return [255, rround(200 + n * 50), rround(90 + n * 60)]
        if n > 0.55:
            return [255, rround(110 + n * 60), 30]
        return tint([150, 46, 16], 0.7 + n * 0.6)

    return build(px)


def slag():
    """Cooled slag underfoot: black, glassy, pitted, with a faint red heat in the deepest pits."""

    def px(x, y):
        n = fbm(x, y, 341)
        if hash_(x // 2, y // 2, 342) > 0.94:
            return [110, 34, 14]
        return tint([50, 44, 44], 0.6 + n * 0.6)

    return build(px)


def ash_road():
    """Packed grey ash with cinders trodden into it."""

    def px(x, y):
        n = fbm(x, y, 351)
        if hash_(x, y, 352) > 0.97:
            return [40, 36, 34]
        return tint([104, 98, 94], 0.6 + n * 0.45)

    return build(px)


def slate():
    """Overlapping roof slates, dark blue-grey, edged with soot."""

    def px(x, y):
        row = y // 8
        ox = (x + (8 if row % 2 else 0)) % SIZE
        n = fbm(x, y, 361)
        if y % 8 == 7 or ox % 16 == 0:
            return tint([22, 22, 26], 0.9 + n * 0.2)
        k = 0.7 + hash_(ox // 16, row, 362) * 0.25 + (n - 0.5) * 0.3
        return tint([70, 74, 84], k)

    return build(px)


def clay_tile():
    """Old oxblood barrel tiles in staggered courses (eight across, eight up the slope): each tile
    rounded across its width (lit along its crown, shaded into the pan between), fired its own shade
    of dark red, blackened by soot and smoke toward its foot, with a dark lap shadow where
    the course above overhangs it and a few flecks of grey lichen and green moss. Row 0 is the eaves:
    models' faces map their foot to the texture's first row."""

    def px(x, y):
        row = y // 8
        shift = 4 if row % 2 else 0
        ox = (x + shift) % 8
        tile = (x + shift) // 8 % 8
        dy = y % 8  # 0 at the tile's foot (toward the eaves), 7 under the lap of the course above
        n = fbm(x, y, 381)
        if dy == 7:  # the lap: the course above casts its shadow over this one
            moss = hash_(x, row, 387) > 0.86
            return tint([46, 50, 32] if moss else [34, 16, 14], 0.85 + n * 0.3)
        hue = hash_(tile, row, 382)
        base = [96 + 20 * hue, 30 + 10 * hue, 26 + 6 * hue]
        if hash_(tile, row, 383) > 0.86:  # now and then a tile fired darker, or a newer brighter one
            base = tint(base, 0.66 if hash_(tile, row, 384) > 0.5 else 1.08)
        curve = math.cos((ox - 3.5) / 4.0 * math.pi / 2)  # round across its width
        k = 0.5 + curve * 0.6 + (n - 0.5) * 0.22
        k *= 0.78 + 0.22 * dy / 6  # soot gathered toward its foot
        if dy == 6:
            k *= 0.86  # deepening into the lap's shadow
        if ox in (0, 7):
            k *= 0.8  # the pan between two barrels
        k *= 1.0 - 0.12 * (1 - y / 63) ** 2  # rain-blackened along the eaves
        if hash_(x, y, 385) > 0.982 and noise(x, y, 16, 386) > 0.5:  # a fleck of lichen
            return tint([104, 102, 84] if hash_(x, y, 388) > 0.5 else [62, 72, 46], 0.85 + n * 0.25)
        return tint(base, k)

    return build(px)


def stone_timber():
    """A house wall of two storeys in one: a lower half of coursed ashlar (the stone ground floor) and
    an upper half framed in dark oak (sill beam, posts, a top plate and raking braces) over a lime
    plaster infill. Its last row is the wall's foot, as on the map's walls: on a wall it repeats every
    tile's height."""
    stone = soot_ashlar()
    lime = plaster()

    def px(x, y):
        if y >= 32:  # the ground floor's ashlar, two courses of it
            if y == 32:
                return tint([46, 34, 24], 0.9)  # the shadow under the sill beam
            return _rgb_at(stone, x, y)
        sill = y >= 28
        plate = y < 3
        post = x < 3 or x >= 61 or 30 <= x < 34
        lx = x % 32  # each panel's own coordinates
        brace = 3 <= y < 28 and (abs((lx - 3) - (y - 3)) < 2 if x < 32 else abs((60 - x) - (y - 3)) < 2)
        if sill or plate or post or brace:
            k = 0.78 + fbm(x, y, 391) * 0.3
            if (sill and y == 31) or (plate and y == 2):
                k *= 0.8  # a beam's lower arris in shade
            return tint([70, 48, 30], k)
        return tint(_rgb_at(lime, x, y + 32), 0.8)  # the plaster, sooted, its grime toward the beam below

    return build(px)


# A 4x4 ordered-dither matrix (0..15): the sky textures stipple their soft edges with it, the way
# the PS1 faked transparency, since the shader keeps a texel only when its alpha is at least half.
BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)


def _stipple(x, y, density):
    """Opaque where `density` (0..1) beats this texel's dither threshold."""
    return 255 if density > (BAYER[(y % 4) * 4 + x % 4] + 0.5) / 16 else 0


def clouds():
    """Banks of cloud, tileable left to right: billowing lumps that thin out toward the band's top
    and bottom edges, brighter in their cores. The sky tints them (lit tops, dark undersides)."""

    def px(x, y):
        n = noise(x, y, 16, 402) * 0.55 + noise(x, y, 8, 403) * 0.3 + noise(x, y, 4, 404) * 0.15
        edge = math.sin(math.pi * (y + 0.5) / SIZE)
        density = (n - 0.45) * 7.0 * edge - (1.0 - edge) * 0.5
        k = 0.82 + min(max(density, 0.0), 1.0) * 0.18
        return [rround(255 * k)] * 3 + [_stipple(x, y, density)]

    return build(px)


def cloud_cap():
    """The thin cloud overhead: loose wisps with stippled edges."""

    def px(x, y):
        n = noise(x, y, 16, 412) * 0.6 + noise(x, y, 4, 413) * 0.4
        density = (n - 0.52) * 6.0
        return [240, 240, 240, _stipple(x, y, density)]

    return build(px)


def mist():
    """Horizon haze: long streaks, densest at the bottom and fading to nothing at the top."""

    def px(x, y):
        streak = noise(x, y // 4, 16, 422) * 0.7 + noise(x, y, 8, 423) * 0.3
        density = (y / SIZE) * 1.15 * (0.55 + streak * 0.6)
        return [255, 255, 255, _stipple(x, y, density)]

    return build(px)


def _grain(x, y, density, seed):
    """Opaque where `density` (0..1) beats this texel's own random threshold: a loose grain rather
    than the ordered stipple, so a wide sheet of it reads as mist, not as a chequer."""
    return 255 if density > hash_(x, y, seed) else 0


def ground_mist():
    """Low ground fog (`world/ground_fog.py`), tileable every way: soft banks of mist with clear gaps
    between them, a loose grain so that even where it lies thickest most of the floor shows through."""

    def px(x, y):
        n = noise(x, y, 32, 471) * 0.65 + noise(x, y, 16, 472) * 0.35
        return [255, 255, 255, _grain(x, y, min((n - 0.5) * 1.6, GROUND_MIST_MOST), 474)]

    return build(px)


def ground_wisps():
    """The sparse wisps over the ground fog: thin curling streaks of it, mostly nothing."""

    def px(x, y):
        n = noise(x, y // 2, 16, 476) * 0.7 + noise(x, y, 4, 477) * 0.3
        return [255, 255, 255, _grain(x, y, min((n - 0.6) * 1.6, GROUND_MIST_MOST * 0.6), 478)]

    return build(px)


GROUND_MIST_MOST = 0.26  # the most of a sheet of ground fog that is ever mist, at its thickest


def ripple():
    """One thin ring of light on water, its line broken here and there, on nothing."""

    def px(x, y):
        r = math.hypot((x + 0.5) / SIZE - 0.5, (y + 0.5) / SIZE - 0.5) * 2
        if abs(r - 0.92) > 0.05 or hash_(rround(math.atan2(y - 32, x - 32) * 6), 0, 451) < 0.15:
            return (0, 0, 0, 0)
        return (255, 255, 255, 255)

    return build(px)


def ward_net():
    """A ward's dome of light: a lattice of thin glowing diamonds, with knots where they cross,
    see-through between its strands."""

    def px(x, y):
        a, b = (x + y) % 16, (x - y) % 16
        if a == 0 or b == 0:
            return (*tint([255, 255, 255], 0.85 + 0.15 * noise(x, y, 8, 461)), 255)
        if (a in (1, 15) and b in (1, 15)) or hash_(x, y, 462) > 0.985:
            return (255, 255, 255, 255)
        return (0, 0, 0, 0)

    return build(px)


# --- the Harrow Sewers ---------------------------------------------------------------------------


def _slimed(c, k):
    """`c` filmed over with green-brown slime by `k` (0..1)."""
    return [rround(c[0] + (58 - c[0]) * k), rround(c[1] + (76 - c[1]) * k), rround(c[2] + (36 - c[2]) * k)]


def sewer_brick():
    """Old red-brown sewer brick in black mortar, slime streaked down its face from the vault, a dark
    tide line across its lower courses where the sludge has stood."""
    base = bricks([104, 72, 58], [26, 24, 20], 501, rows=5, cols=2)

    def px(x, y):
        c = _rgb_at(base, x, y)
        streak = noise(x, 0, 4, 502) * 0.7 + noise(x, y, 8, 503) * 0.3
        drip = max(streak - 0.5, 0.0) / 0.5 * (1 - y / SIZE * 0.4)
        c = _slimed(c, min(drip * 1.3, 0.85))
        if y > 44:  # below the tide line: stained dark and greened
            c = _slimed(tint(c, 0.7), 0.35 + 0.2 * noise(x, y, 4, 504))
        elif 41 <= y <= 44:
            c = tint([50, 54, 30], 0.8 + 0.3 * noise(x, y, 4, 505))  # the scum the tide left
        if hash_(x, y, 506) > 0.997:
            c = [118, 132, 80]  # a bead of wet light
        return c

    return build(px)


def sewer_vault():
    """The vault overhead: courses of dark wet brick, beaded with drips and furred with pale nitre."""
    base = bricks([84, 62, 52], [20, 18, 16], 511, rows=4, cols=3)

    def px(x, y):
        c = _rgb_at(base, x, y)
        if noise(x, y, 8, 512) > 0.66:
            c = [rround(v + (150 - v) * 0.35) for v in c]  # nitre bloom
        if hash_(x, y, 513) > 0.985:
            c = [120, 140, 96]  # a drip about to fall
        return _slimed(c, 0.2)

    return build(px)


def sludge():
    """Thick brown-green sewage: swirled murk with rafts of yellow scum and the odd bubble."""

    def px(x, y):
        swirl = math.sin(x * 0.2 + noise(x, y, 8, 521) * 5) * math.sin(y * 0.16 + noise(x, y, 16, 522) * 3)
        n = fbm(x, y, 523)
        if noise(x, y, 4, 524) > 0.76:
            return tint([110, 112, 52], 0.8 + n * 0.3)  # scum
        if hash_(x, y, 525) > 0.99:
            return [150, 150, 96]  # a bubble's glint
        return tint([62, 58, 34], 0.75 + swirl * 0.12 + n * 0.3)

    return build(px)


# --- Vesperholm, the Moonbound City ----------------------------------------------------------------


def moonstone():
    """Vesperholm's walls: dressed blocks of pale blue-grey stone in long courses, veined with silver
    that catches the moon, rimed with frost along the joints and darker where the rime has run."""

    def px(x, y):
        row = y // 16
        xx = (x + (0 if row % 2 == 0 else 22)) % SIZE
        widths = (28, 36) if row % 2 == 0 else (40, 24)
        col = 0 if xx < widths[0] else 1
        left = 0 if col == 0 else widths[0]
        if y % 16 == 0 or xx == left:
            return tint([206, 214, 228], 0.82 + noise(x, y, 4, 601) * 0.18)  # frost in the joint
        n = fbm(x, y, 602)
        k = 0.74 + hash_(col, row, 603) * 0.16 + (n - 0.5) * 0.24
        if y % 16 == 15 or xx == left + 1:
            k *= 0.8
        c = tint([138, 146, 164], k)
        vein = abs(math.sin(x * 0.21 + y * 0.09 + noise(x, y, 16, 604) * 6))
        if vein < 0.06:
            c = [min(v + 52, 255) for v in c]  # a silver vein
        if y % 16 > 11 and noise(x, y, 4, 605) > 0.62:
            c = tint(c, 0.86)  # where the rime has run down from the joint above
        return c

    return build(px)


def moon_paving():
    """The streets' paving: big square flags of pale moonstone, worn smooth, a hoar frost settled in
    the gaps between them and glittering here and there on their faces."""

    def px(x, y):
        jx = rround(noise(0, y, 16, 611) * 4)
        jy = rround(noise(x, 0, 16, 612) * 4)
        cx, cy = (x + jx) // 32, (y + jy) // 32
        if (x + jx) % 32 < 2 or (y + jy) % 32 < 2:
            return tint([196, 206, 222], 0.78 + noise(x, y, 4, 613) * 0.2)  # frost in the gaps
        n = fbm(x, y, 614)
        c = tint([122, 130, 148], 0.76 + hash_(cx, cy, 615) * 0.22 + (n - 0.5) * 0.3)
        if hash_(x, y, 616) > 0.992:
            c = [222, 230, 246]  # a glint of frost
        return c

    return build(px)


def silver_slate():
    """Roof slates and the wall walks' flags: thin, square-cut slate of a silvered blue-grey, in
    staggered courses, each slate's lower edge catching the moon in a pale line."""

    def px(x, y):
        row = y // 8
        ox = (x + (4 if row % 2 else 0)) % 8
        dy = y % 8
        n = fbm(x, y, 621)
        if ox == 0:
            return tint([46, 52, 66], 0.9 + n * 0.2)  # the joint between two slates
        if dy == 7:
            return tint([176, 186, 206], 0.85 + n * 0.2)  # the lit lower edge
        k = 0.7 + hash_((x + (4 if row % 2 else 0)) // 8, row, 622) * 0.24 + (n - 0.5) * 0.26
        return tint([96, 104, 124], k + (dy / 8) * 0.08)

    return build(px)


def moon_glass():
    """Frosted moon-glass: leaded panes of pale blue and silver-white, a few of violet, frost feathering
    across them, the lead dark between. Vesperholm's windows, and the glass bridge underfoot."""
    tints = ([168, 190, 226], [204, 214, 236], [150, 172, 214], [176, 158, 214])

    def px(x, y):
        # Diamond quarries: lead runs along both diagonals every 16 texels.
        a, b = (x + y) % 16, (x - y) % 16
        if a == 0 or b == 0:
            return [44, 46, 56]  # the lead
        cell = ((x + y) // 16 + (x - y) // 16 * 3) % 4
        n = fbm(x, y, 631)
        c = tint(tints[cell], 0.8 + n * 0.25)
        feather = abs(math.sin(x * 0.5 + noise(x, y, 8, 632) * 7) * math.cos(y * 0.45))
        if feather > 0.93:
            c = [min(v + 34, 255) for v in c]  # frost feathering across the pane
        return c

    return build(px)


# --- Old Harrowmere, the sunken city ---------------------------------------------------------------


def sunken_brick():
    """The drowned city's warm sandstone brick in long, low courses, worn soft at the edges, a pale
    crust of old silt in the joints and a dark band low down where the water stood for centuries."""
    base = bricks([150, 118, 84], [70, 58, 44], 601, rows=5, cols=2)

    def px(x, y):
        c = _rgb_at(base, x, y)
        if noise(x, y, 8, 602) > 0.7:
            c = [rround(v + (196 - v) * 0.25) for v in c]  # silt crusted on it
        if y > 46:
            c = tint(c, 0.72 + 0.1 * noise(x, y, 4, 603))  # the old water line
        return c

    return build(px)


def ochre_flag():
    """Big ochre paving slabs, cracked and sunk unevenly, silt and grit drifted in the gaps."""

    def px(x, y):
        jx = rround(noise(0, y, 16, 611) * 5)
        jy = rround(noise(x, 0, 16, 612) * 5)
        cx = (x + jx) // 32
        cy = (y + jy) // 32
        gap = (x + jx) % 32 < 2 or (y + jy) % 32 < 2
        n = fbm(x, y, 613)
        if gap:
            return tint([70, 60, 46], 0.85 + n * 0.25)
        crack = abs(math.sin((x * 0.3 + y * 0.7) * 0.2 + noise(x, y, 8, 614) * 4)) < 0.03
        if crack and hash_(cx, cy, 615) > 0.6:
            return tint([78, 66, 52], 0.9)
        return tint([128, 108, 82], 0.72 + hash_(cx, cy, 616) * 0.24 + (n - 0.5) * 0.3)

    return build(px)


def crystal_rock():
    """The rock of the Glimmering Cave under the Vesper Gate: cold blue-grey stone in broken folds,
    flecked with glinting facets of violet moon-crystal and seamed with veins of it."""

    def px(x, y):
        n = fbm(x, y, 631)
        fold = math.sin((y + noise(x, y, 16, 632) * 12) * 0.4)
        if fold > 0.92:
            return tint([20, 20, 34], 0.9 + n * 0.2)  # a cleft
        if hash_(x // 3, y // 3, 633) > 0.965:
            return tint([196, 182, 255], 0.75 + hash_(x, y, 634) * 0.3)  # a glinting facet
        if abs(noise(x, y, 24, 635) - 0.5) < 0.02:
            return tint([128, 112, 214], 0.8 + n * 0.3)  # a vein of crystal
        return tint([74, 78, 102], 0.6 + n * 0.4 + max(fold, 0) * 0.12)

    return build(px)


def sallow_mire():
    """The Sallow Fen's fouled water: murky violet, an oily sheen swirling over it, rafts of pale
    lilac scum and sodden reed-litter floating on it."""

    def px(x, y):
        n = fbm(x, y, 641)
        swirl = math.sin(x * 0.22 + noise(x, y, 8, 642) * 5) * math.sin(y * 0.17 + noise(x, y, 12, 643) * 3)
        if noise(x, y, 4, 644) > 0.76:
            return tint([150, 120, 170], 0.75 + n * 0.3)  # a raft of scum
        if hash_(x // 2, y // 5, 645) > 0.985:
            return tint([86, 92, 52], 0.8 + n * 0.2)  # a floating reed
        if swirl > 0.55:
            return tint([118, 70, 150], 0.8 + n * 0.25)  # the oily sheen
        return tint([56, 30, 74], 0.75 + swirl * 0.12 + n * 0.3)

    return build(px)


def fen_mud():
    """The fen's banks: dark peaty mud stained violet where the mire seeps up through it, with
    trodden reed stalks pressed into it."""

    def px(x, y):
        n = fbm(x, y, 651)
        if noise(x, y, 6, 652) > 0.72:
            return tint([74, 48, 84], 0.65 + n * 0.35)  # a violet seep
        if abs(noise(x, y, 10, 653) - 0.5) < 0.015:
            return tint([110, 104, 64], 0.7 + n * 0.3)  # a pressed reed
        return tint([58, 46, 40], 0.6 + n * 0.45)

    return build(px)


def dirt_path():
    """A packed earth path through the fen: firm brown dirt, slightly raised, with scattered
    pebbles and the faint impression of wagon ruts. No toxic stain here."""

    def px(x, y):
        n = fbm(x, y, 661)
        rut = math.sin(x * 0.3 + noise(x, y, 6, 662) * 0.5) * 0.05
        if noise(x, y, 8, 663) > 0.92:
            return tint([90, 76, 58], 0.55 + n * 0.3)  # a pebble
        if abs(noise(x, y, 12, 664) - 0.5) < 0.008:
            return tint([130, 110, 86], 0.7 + n * 0.2)  # a highlight
        return tint([106, 88, 66], 0.65 + rut + n * 0.35)

    return build(px)


def dirt_hill():
    """A raised mound of firm earth in the fen: a safe island of packed soil and grass roots,
    standing above the toxic mire. Green-brown with tufts of hardy sedge."""

    def px(x, y):
        n = fbm(x, y, 671)
        if noise(x, y, 5, 672) > 0.88:
            return tint([120, 108, 72], 0.7 + n * 0.25)  # a grass tuft
        if noise(x, y, 7, 673) > 0.95:
            return tint([72, 60, 44], 0.6 + n * 0.3)  # a root
        return tint([98, 84, 58], 0.65 + n * 0.4)

    return build(px)


def rotten_wood():
    """The bridge's deck: ancient blackened timber, warped and cracked by decades of violet mist.
    Deep grey-brown with mossy green stains and violet slime in the cracks."""

    def px(x, y):
        n = fbm(x, y, 681)
        grain = math.sin(x * 0.45 + noise(x, y, 10, 682) * 0.3)
        crack = noise(x, y, 4, 683) > 0.98
        if crack:
            return tint([50, 38, 30], 0.5 + n * 0.3)  # a deep crack
        if grain > 0.85:
            return tint([68, 58, 46], 0.7 + n * 0.2)  # a raised grain
        if noise(x, y, 8, 684) > 0.93:
            return tint([82, 90, 68], 0.6 + n * 0.3)  # moss stain
        if noise(x, y, 12, 685) > 0.97:
            return tint([110, 70, 140], 0.4 + n * 0.2)  # violet slime
        return tint([60, 50, 40], 0.65 + n * 0.35)

    return build(px)


def cavern_rock():
    """The walls of the great cavern the old city sank into: warm brown rock in steep, broken folds,
    lit amber at the ridges, black in the clefts."""

    def px(x, y):
        n = fbm(x, y, 621)
        fold = math.sin((x + noise(x, y, 16, 622) * 14) * 0.35)
        if fold > 0.9:
            return tint([30, 24, 20], 0.9 + n * 0.2)  # a cleft
        k = 0.55 + n * 0.4 + max(fold, 0) * 0.15
        return tint([120, 96, 70], k)

    return build(px)


# --- Herran's Castle, on the Hollow Peak -------------------------------------------------------------


def castle_stone():
    """Herran's walls: big dressed blocks of dark grey stone in deep courses, sooted black by the storm's
    smoke and rain, streaked where the wet runs down them, and pale lichen in the joints."""

    def px(x, y):
        row = y // 21
        xx = (x + (0 if row % 2 == 0 else 19)) % SIZE
        col = 0 if xx < 34 else 1
        left = 0 if col == 0 else 34
        if y % 21 == 0 or xx == left:
            if noise(x, y, 4, 1401) > 0.7:
                return tint([110, 118, 100], 0.7)  # lichen in the joint
            return tint([22, 22, 26], 0.9)  # the joint
        n = fbm(x, y, 1402)
        k = 0.62 + hash_(col, row, 1403) * 0.2 + (n - 0.5) * 0.3
        if y % 21 == 20 or xx == left + 1:
            k *= 0.75  # the block's shadowed lower lip
        c = tint([86, 86, 94], k)
        if abs(math.sin(x * 0.9 + noise(x, 0, 8, 1404) * 5)) < 0.08 and noise(x, y, 16, 1405) > 0.45:
            c = tint(c, 0.7)  # a streak of soot where the wet runs down
        return c

    return build(px)


def loom_stone():
    """Luciana's walls: pale dressed blocks in even courses, gone green with the wood's damp, moss grown
    thick along the joints and down the face under them."""

    def px(x, y):
        row = y // 16
        xx = (x + (0 if row % 2 == 0 else 16)) % SIZE
        n = fbm(x, y, 1701)
        damp = noise(x, y, 16, 1702)
        if y % 16 == 0 or xx % 32 == 0:
            return tint([52, 70, 40], 0.6 + n * 0.5)  # moss packed in the joint
        k = 0.7 + hash_(xx // 32, row, 1703) * 0.18 + (n - 0.5) * 0.28
        if damp > 0.58 and y % 16 < 3 + damp * 9:
            return tint([74, 92, 54], k)  # moss creeping down from it
        if y % 16 == 15 or xx % 32 == 31:
            k *= 0.8
        return tint([124, 124, 108], k)

    return build(px)


def limewash():
    """The servants' walls: her stone under a coat of limewash gone yellow, flaked off in patches down to
    the blocks and the moss in their joints."""
    stone = loom_stone()

    def px(x, y):
        n = fbm(x, y, 1721)
        wear = noise(x, y, 16, 1722) * 0.45 + noise(x, y, 8, 1723) * 0.2 + n * 0.35
        at = (y * SIZE + x) * 4
        if wear > 0.64:
            return list(stone[at : at + 3])
        k = 0.74 + (n - 0.5) * 0.34 - max(wear - 0.54, 0.0) * 1.4  # it greys and thins before it flakes
        if y % 16 == 0 or (x + (0 if y // 16 % 2 == 0 else 16)) % 32 == 0:
            k *= 0.86  # the joints showing through it
        return tint([164, 152, 126], k)

    return build(px)


# The great pictures of Luciana's hall: oils gone brown under their varnish, each painted on four
# textures, two across and two up. In metres: x to the right of the middle, y up from the foot.
PAINTING_HALF = 1.3
PAINTING_HIGH = 3.6
PAINTING_TILES = tuple((col, row) for row in (0, 1) for col in (0, 1))
OIL_SKIN = (190, 158, 126)
OIL_GOLD = (176, 136, 66)
OIL_LINEN = (186, 176, 150)
OIL_DARK = (26, 20, 16)


def _oil(rgb, k):
    return [c * k for c in rgb]


def _round(x, y, cx, cy, rx, ry):
    """How brightly the light from the upper left falls on an oval form at (x, y); None off it."""
    u, v = (x - cx) / rx, (y - cy) / ry
    d2 = u * u + v * v
    if d2 > 1:
        return None
    return 0.34 + 0.78 * max(-0.45 * u + 0.5 * v + 0.74 * math.sqrt(1 - d2), 0.0)


def _oil_face(x, y, skin, beard=None):
    """A sitter's face in three-quarter light, its middle at (0, 2.62); None off it."""
    k = _round(x, y, 0, 2.62, 0.2, 0.28)
    if k is None:
        return None
    for s in (-1, 1):
        ex, ey = x - s * 0.085, y - 2.65
        if abs(ex) < 0.045 and abs(ey) < 0.02:  # the eye, its catch of light toward the window
            return _oil((214, 200, 176), k) if abs(ex + 0.005) > 0.022 else _oil(OIL_DARK, 1.0)
        if abs(ex) < 0.062 and 0.02 <= ey < 0.042:
            return _oil(skin, k * 0.52)  # the lid's shadow
        if abs(ex) < 0.07 and abs(ey - 0.075 + abs(ex) * 0.2) < 0.012:
            return _oil(beard or (84, 62, 48), 0.7)  # the brow
    if 0 < x < 0.035 and 2.53 < y < 2.67:
        return _oil(skin, k * 0.72)  # the nose's shadowed side
    if beard and (y < 2.5 or (y < 2.535 and abs(x) < 0.1)) and not (abs(x) < 0.05 and abs(y - 2.475) < 0.012):
        return _oil(beard, k * (0.85 + 0.2 * math.sin(x * 90)))
    if abs(x) < 0.062 and abs(y - 2.475) < 0.014:
        return _oil((128, 62, 54), k)
    return _oil(skin, k)


def _oil_crown(x, y, wide=0.2):
    """A crown on a sitter's brow: a jewelled band and five points."""
    if abs(x) > wide or y < 2.84:
        return None
    if y < 2.92:
        return (118, 44, 44) if abs((x + 0.5) % 0.1 - 0.05) < 0.014 else _oil(OIL_GOLD, 1.0 - x)
    near = abs((x + wide) % (wide / 2) - wide / 4) / (wide / 4)
    return _oil(OIL_GOLD, 0.9 - x) if y < 3.06 - near * 0.12 else None


def _oil_room(x, y, rgb):
    """The dark behind a sitter, lighter about the head; a heavy curtain hangs down its right side."""
    edge = 0.78 + 0.16 * math.sin(y * 1.3 + 0.4) - 0.3 * max(y - 2.7, 0)
    if x > edge:
        return _oil((104, 46, 42), 0.5 + 0.34 * math.sin((x - edge) * 24 + y * 1.2))
    return _oil(rgb, 0.45 + 0.75 * math.exp(-((x + 0.15) ** 2 + (y - 2.5) ** 2) / 0.7))


def _oil_hand(x, y, cx, cy):
    k = _round(x, y, cx, cy, 0.1, 0.07)
    if k is None:
        return None
    return _oil(OIL_SKIN, k * (0.7 if (x - cx) % 0.045 < 0.012 and y < cy else 1.0))


def _oil_queen(x, y):
    """Luciana before the fever: a wine gown, a high lace collar, a spindle in her hands."""
    hit = _oil_crown(x, y) or _oil_face(x, y, (204, 178, 150))
    if hit:
        return hit
    if abs(x) < 0.075 and 2.2 < y < 2.45:
        return _oil(OIL_SKIN, 0.75 - x * 2)
    k = _round(x, y, 0, 2.66, 0.28, 0.35)
    if k:
        return _oil((92, 62, 44), k * (0.85 + 0.2 * math.sin(x * 70)))
    if abs(y - 2.2 - abs(x) * 0.5) < 0.016 and abs(x) < 0.2:
        return _oil(OIL_GOLD, 1.1)  # a chain at her throat
    d, a = math.hypot(x, y - 2.2), math.atan2(y - 2.2, x)
    if 0.12 < d < 0.62 and a > 0.12 and a < math.pi - 0.12:  # the collar, its lace as fine as a web
        lace = abs(math.sin(a * 11)) < 0.2 or d % 0.14 < 0.03
        return _oil(OIL_LINEN, (1.0 if lace else 0.62) - x * 0.3)
    if abs(x) < 0.022 and 0.98 < y < 1.62:
        return _oil((150, 112, 70), 1.0)  # the spindle's stick
    k = _round(x, y, 0, 1.18, 0.07, 0.13)
    if k:
        return _oil(OIL_LINEN, k * 1.1)
    hit = _oil_hand(x, y, -0.12, 1.38) or _oil_hand(x, y, 0.12, 1.34)
    if hit:
        return hit
    if x > 0 and abs(y - 1.18 + x * 0.9 - x * x * 0.4) < 0.012:
        return _oil(OIL_LINEN, 0.95)  # the thread, running off out of the frame
    wine = (124, 48, 58)
    for s in (-1, 1):  # full sleeves, drawn in to lace cuffs at the wrists
        if abs(x - s * 0.23) < 0.05 and abs(y - 1.4) < 0.09:
            return _oil(OIL_LINEN, 0.95 - x * 0.5)
        k = _round(x, y, s * 0.47, 1.78, 0.22, 0.4) or _round(x, y, s * 0.36, 1.46, 0.2, 0.14)
        if k:
            return _oil(wine, k * (1.15 if math.sin((x + y * 0.4) * 42) > 0.6 else 0.9))
    if 1.3 < y < 2.22 and abs(x) < 0.24 + (y - 1.3) * 0.22:
        if abs(x) < 0.1 - (2.22 - y) * 0.06:
            return _oil(OIL_GOLD, 0.95 if int((y + abs(x)) / 0.06) % 2 else 0.6)  # the stomacher
        return _oil(wine, 0.82 - x * 0.9)
    if y <= 1.3 and abs(x) < 0.3 + (1.3 - y) * 0.62:
        fold = math.sin(x / (0.3 + (1.3 - y) * 0.62) * 13)
        if abs(x) < 0.1 + (1.3 - y) * 0.16:
            return _oil((150, 112, 96), 0.68 + 0.14 * fold - x * 0.3)  # the paler petticoat
        return _oil(wine, 0.66 + 0.3 * fold - x * 0.25)
    return _oil_room(x, y, (74, 66, 46))


def _oil_king(x, y):
    """An old king of Harrowmere: a white beard over ermine and a blue robe, a sceptre in his fist."""
    hair = (168, 160, 144)
    hit = _oil_crown(x, y, 0.22) or _oil_face(x, y, OIL_SKIN, hair)
    if hit:
        return hit
    k = _round(x, y, 0, 2.3, 0.17, 0.36)
    if k:
        return _oil(hair, k * (0.85 + 0.2 * math.sin(x * 80 + y * 6)))
    k = _round(x, y, 0, 2.66, 0.27, 0.3)
    if k:
        return _oil(hair, k * 0.8)
    if abs(x - 0.52 - (y - 1.4) * 0.1) < 0.028 and 0.5 < y < 2.35:
        return _oil(OIL_GOLD, 1.0)
    k = _round(x, y, 0.62, 2.42, 0.09, 0.1)
    if k:
        return _oil(OIL_GOLD, k * 1.2)
    hit = _oil_hand(x, y, 0.5, 1.4) or _oil_hand(x, y, -0.34, 1.1)
    if hit:
        return hit
    if (x / 0.62) ** 2 + ((y - 1.96) / 0.34) ** 2 < 1:  # the ermine, its black tails in rows
        i, j = math.floor(x / 0.15 + (math.floor(y / 0.14) % 2) * 0.5), math.floor(y / 0.14)
        if abs(x / 0.15 + (j % 2) * 0.5 - i - 0.5) < 0.12 and 0.3 < y / 0.14 - j < 0.8:
            return _oil(OIL_DARK, 1.2)
        return _oil(OIL_LINEN, 0.82 - x * 0.45 + (y - 1.96) * 0.5)
    wide = 0.62 + (1.9 - y) * 0.2
    if y < 1.9 and abs(x) < wide:
        if abs(x) < 0.2 + (1.9 - y) * 0.1:  # the robe under the mantle, a gold belt round it
            if abs(y - 1.22) < 0.045:
                return _oil(OIL_GOLD, 0.9 - x)
            return _oil((62, 74, 98), 0.8 + 0.22 * math.sin(x * 34) - x * 0.5)
        if abs(x) < 0.28 + (1.9 - y) * 0.1:
            return _oil(OIL_LINEN, 0.75 - x * 0.35)
        return _oil((112, 48, 44), 0.66 + 0.28 * math.sin(x * 20 + y) - x * 0.3)
    return _oil_room(x, y, (62, 62, 52))


def _oil_marshal(x, y):
    """A marshal in blackened plate, a ruff at the neck and a sash over it, before a sky of smoke."""
    hair = (78, 64, 52)
    hit = _oil_face(x, y, (182, 144, 112), hair)
    if hit:
        return hit
    k = _round(x, y, 0, 2.72, 0.24, 0.25)
    if k:
        return _oil(hair, k)
    if (x / 0.38) ** 2 + ((y - 2.26) / 0.11) ** 2 < 1:
        return _oil(OIL_LINEN, (0.95 if math.sin(x * 60) > -0.2 else 0.55) - x * 0.5)
    steel = (104, 108, 110)
    if abs(x + 0.5 + (y - 1.0) * 0.12) < 0.032 and y < 1.12:
        return _oil((150, 150, 146), 0.85)  # the sword he leans on
    if abs(y - 1.12) < 0.035 and abs(x + 0.5) < 0.19:
        return _oil(OIL_GOLD, 1.0)
    k = _round(x, y, -0.5, 1.28, 0.12, 0.1) or _round(x, y, 0.46, 1.12, 0.11, 0.1)
    if k:
        return _oil(steel, k * 1.15)
    if 1.0 < y < 2.2 and abs(y - 1.62 - x * 0.95) < 0.085 and abs(x) < 0.5:
        return _oil((132, 58, 46), 0.8 + 0.2 * math.sin((y - x) * 40))  # the sash
    for s in (-1, 1):
        for cy, rx, ry in ((2.02, 0.25, 0.2), (1.82, 0.21, 0.2), (1.5, 0.14, 0.26)):
            k = _round(x, y, s * (0.5 + (2.02 - cy) * 0.04), cy, rx, ry)
            if k:
                return _oil(steel, k * 1.1)
    k = _round(x, y, 0, 1.66, 0.42, 0.6)
    if k and y > 1.16:
        return _oil(steel, k * (1.35 if abs(x + 0.12) < 0.03 else 1.0))  # the breastplate's bright ridge
    if 0.7 < y <= 1.2 and abs(x) < 0.4 + (1.2 - y) * 0.3:
        return _oil(steel, (0.85 if y % 0.12 > 0.03 else 0.4) - x * 0.5)  # the tassets
    if y <= 0.7 and 0.04 < abs(x) < 0.46:
        return _oil((84, 58, 48), 0.8 + 0.25 * math.sin(x * 36))
    if y < 0.8 + 0.1 * math.sin(x * 4):
        return _oil((58, 54, 38), 0.6 + 0.3 * math.sin(x * 9 + y * 22))
    glow = math.exp(-((y - 0.95) ** 2) / 0.35)
    smoke = 0.5 + 0.28 * math.sin(x * 3 + y * 5) + 0.2 * math.sin(x * 7 - y * 3)
    return [44 + 96 * glow * smoke, 42 + 56 * glow * smoke, 40 + 24 * glow * smoke]


def _oil_castle(x, y):
    """Her castle over the river at dusk, when its windows were still lit; a tree leans in at the side."""
    trunk = -1.02 + 0.1 * math.sin(y * 1.4)
    if abs(x - trunk) < 0.09 - y * 0.012:
        return _oil((40, 32, 22), 0.9 - (x - trunk) * 3)
    if x < -0.2 and abs(y - 2.5 - (x - trunk) * 0.5) < 0.02:
        return _oil((40, 32, 22), 0.9)  # its one low bough
    leaf = math.sin(x * 11 + y * 5) + math.sin(y * 13 - x * 7) + math.sin(x * 23) * 0.5
    if y > 2.6 and leaf > 1.5 * (x + 0.7) + 1.1 * (3.3 - y):
        return _oil((62, 58, 32), 0.6 + 0.18 * leaf)
    water, up = y < 0.95, y if y >= 0.95 else 0.95 + (0.95 - y) * 1.5  # the river gives it all back
    u = x + (0.03 * math.sin(y * 60) if water else 0)
    k = 0.6 if water else 1.0
    if 0.93 < y < 1.0 + 0.04 * math.sin(x * 9):
        return _oil((44, 42, 26), 0.9)  # the near bank
    for cx, half, high in ((0.2, 0.17, 2.55), (-0.2, 0.11, 2.1), (0.62, 0.12, 2.2), (0.98, 0.1, 1.85)):
        if abs(u - cx) < 0.025 and any(abs(up - high + d) < 0.045 for d in (0.2, 0.5)):
            return _oil((222, 168, 84), k)
        if abs(u - cx) < half and up < high:
            return _oil((108, 98, 80), k * (0.72 - (u - cx) * 2.4))
        if high <= up < high + half * 3 and abs(u - cx) < (half + 0.03) * (1 - (up - high) / (half * 3)):
            return _oil((72, 54, 50), k * (0.85 - (u - cx) * 2))
    if -0.32 < u < 1.08 and up < 1.62 + (0.05 if math.floor(u / 0.06) % 2 else 0):
        return _oil((98, 88, 72), k * (0.6 + 0.12 * math.sin(u * 30)))
    if up < 1.3 + 0.16 * math.sin(u * 2.6 + 1) + 0.05 * math.sin(u * 13):
        return _oil((66, 62, 40), k * 0.8)
    far = min(max((up - 1.2) / 2.2, 0), 1)
    cloud = 0.16 * math.sin(u * 4 + up * 9) + 0.1 * math.sin(u * 9 - up * 14)
    return [
        k * (190 - 112 * far + 60 * cloud),
        k * (142 - 62 * far + 50 * cloud),
        k * (84 - 4 * far + 40 * cloud),
    ]


OIL_ROSES = (  # (x, y, radius, colour), the nearest first
    *((0.02, 2.06, 0.3, 0), (-0.44, 1.9, 0.25, 1), (0.5, 1.98, 0.25, 2), (-0.26, 2.46, 0.25, 2)),
    *((0.3, 2.52, 0.23, 1), (-0.7, 2.28, 0.19, 0), (0.74, 2.36, 0.18, 0), (0.04, 2.84, 0.19, 1)),
    *((-0.5, 0.42, 0.17, 1), (0.28, 1.66, 0.16, 2)),
)


def _oil_roses(x, y):
    """Her roses cut and stood in a bronze urn on a table's edge, one fallen and its petals round it."""
    for cx, cy, rad, which in OIL_ROSES:
        k = _round(x, y, cx, cy, rad, rad)
        if k:
            d, a = math.hypot(x - cx, y - cy) / rad, math.atan2(y - cy, x - cx)
            whorl = (d * 3.2 + a / math.tau * 2 + 0.25 * math.sin(a * 5 + cx * 9)) % 1  # petal on petal
            rgb = ((138, 46, 46), (172, 104, 92), (182, 160, 124))[which]
            return _oil(rgb, k * (0.58 if whorl < 0.22 else 0.86 + whorl * 0.3))
    for cx, cy in ((0.2, 0.3), (0.52, 0.44), (-0.16, 0.24), (0.78, 0.28)):
        k = _round(x, y, cx, cy, 0.075, 0.035)
        if k:
            return _oil((140, 56, 52), k * 1.1)
    for i in range(13):  # leaves thrust out among them
        a = i * 0.5 - 0.1
        cx, cy = math.cos(a) * 0.78, 2.18 + math.sin(a) * 0.62
        u = (x - cx) * math.cos(a) + (y - cy) * math.sin(a)
        v = (y - cy) * math.cos(a) - (x - cx) * math.sin(a)
        if (u / 0.22) ** 2 + (v / 0.085) ** 2 < 1:
            return _oil((74, 82, 46), 0.5 if abs(v) < 0.012 else 0.95 - x * 0.25 + v * 2)
    k = _round(x, y, 0, 1.06, 0.42, 0.5)
    if k and y < 1.46:
        return _oil((122, 92, 54), k * (0.7 if abs(y - 1.1) < 0.02 or abs(y - 1.26) < 0.02 else 1.05))
    if (abs(x) < 0.3 and 1.4 < y < 1.64) or (abs(x) < 0.26 and 0.46 < y < 0.62):
        return _oil((122, 92, 54), 0.75 - x * 1.4)
    if y < 0.58:
        if y < 0.14:
            return _oil((66, 44, 30), 0.55)  # the table's edge
        return _oil((92, 64, 44), 0.62 - x * 0.2 + 0.1 * math.sin(y * 70 + math.sin(x * 3)))
    return _oil((66, 58, 42), 0.4 + 0.7 * math.exp(-((x + 0.7) ** 2 + (y - 2.6) ** 2) / 0.9))


# The Royal Gallery's Line of Monarchs, its pictures and the queen's little portraits. The monarchs are
# painted to the same measure as the great pictures (a face's middle at (0, 2.62)), cut off at the waist.


def _near(x, y, ax, ay, bx, by):
    """How far (x, y) lies from the line drawn from a to b."""
    dx, dy = bx - ax, by - ay
    k = min(max(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0), 1)
    return math.hypot(x - ax - dx * k, y - ay - dy * k)


def _oil_bust(x, y, rgb, wide=0.6, top=2.26, fold=20):
    """A sitter's shoulders and trunk in a cloth of `rgb`, falling in folds; None off them."""
    if y >= top or abs(x) >= wide * min(math.sqrt((top - y) / 0.36), 1) + max(top - 0.36 - y, 0) * 0.14:
        return None
    return _oil(rgb, 0.78 + 0.2 * math.sin(x * fold + y * 2) - x * 0.45)


def _oil_founder(x, y):
    """The Founder: a mason king in an iron circlet, the first stone held before him, his wall rising
    under its scaffold behind."""
    hair = (158, 150, 134)
    if abs(x) < 0.21 and 2.85 < y < 2.92:
        return _oil((150, 148, 142), 1.0 - x * 1.4) if abs(x) > 0.03 else (96, 40, 36)
    hit = _oil_face(x, y, (184, 144, 110), hair)
    if hit:
        return hit
    k = _round(x, y, 0, 2.24, 0.2, 0.34)
    if k:
        return _oil(hair, k * (0.85 + 0.22 * math.sin(x * 75 + y * 8)))
    k = _round(x, y, 0, 2.68, 0.265, 0.28)
    if k:
        return _oil(hair, k * 0.75)
    hit = _oil_hand(x, y, -0.36, 1.58) or _oil_hand(x, y, 0.36, 1.54)
    if hit:
        return hit
    if abs(x) < 0.37 and 1.4 < y < 1.82:  # the stone, a tower cut in its face
        if y > 1.75:
            return _oil((190, 182, 160), 0.95 - x * 0.3)
        tower = (abs(x) < 0.07 and 1.47 < y < 1.66) or (abs(x) < 0.1 and 1.62 < y < 1.68)
        return _oil((150, 142, 122), (0.45 if tower else 0.86) - x * 0.35 + 0.08 * math.sin(x * 60 + y * 47))
    hit = _oil_bust(x, y, (118, 84, 52))
    if hit:
        if y > 1.98 - abs(x) * 0.3 + 0.015 * math.sin(x * 60):  # a mantle of wolf's fur
            tuft = math.sin(x * 60 + math.sin(y * 37) * 2) * math.sin(y * 52 + x * 17)
            return _oil((128, 112, 90), 0.8 + 0.2 * tuft - x * 0.5)
        return hit
    for px in (-0.6, 0.44, 0.64):  # the scaffold's poles and planks
        if abs(x - px) < 0.016:
            return _oil((70, 52, 34), 0.9)
    if any(abs(y - py) < 0.014 for py in (2.3, 2.72)) and abs(x) > 0.3:
        return _oil((84, 62, 40), 0.9)
    if y < 2.58 + 0.14 * math.floor(x / 0.23):  # the wall, unfinished, a step lower at every course
        row = math.floor(y / 0.12)
        joint = y % 0.12 < 0.016 or (x + (row % 2) * 0.1) % 0.2 < 0.014
        return _oil((136, 124, 100), 0.42 if joint else 0.7 - x * 0.2)
    far = min(max((y - 2.2) / 1.1, 0), 1)
    return [186 - 84 * far, 146 - 46 * far, 92 - 4 * far]


# The Founder's house, the nearest first: (x, y, size) of each face, skin, hair, coat and beard.
OIL_SONS = (
    (-0.25, 1.94, 0.64, (208, 170, 136), (112, 80, 50), (70, 98, 132)),
    (0.25, 1.82, 0.58, (220, 186, 154), (172, 126, 70), (92, 112, 76)),
)
OIL_PARENTS = (
    (0.29, 2.6, 0.76, (206, 178, 150), (92, 62, 44), (128, 48, 58), None),
    (-0.28, 2.74, 0.8, (184, 144, 110), (112, 92, 70), (118, 84, 52), (112, 92, 70)),
)


def _oil_family(x, y):
    """The Founder with Luciana beside him, crowned, and their two sons before them, a hand of each parent
    on the shoulder of a boy."""
    hit = _oil_hand(x, y, -0.45, 1.69) or _oil_hand(x, y, 0.42, 1.59)
    if hit:
        return hit
    for cx, cy, size, skin, hair, coat in OIL_SONS:
        hit = _mini_sitter(x, y, cx, cy, size, skin, hair, coat, crown=False)
        if hit:
            return hit
    for cx, cy, size, skin, hair, coat, beard in OIL_PARENTS:
        u, v = (x - cx) / size, 2.62 + (y - cy) / size
        if beard and abs(u) < 0.21 and 2.85 < v < 2.92:  # his iron circlet, as in his own portrait
            return _oil((150, 148, 142), 1.0 - u * 1.4) if abs(u) > 0.03 else (96, 40, 36)
        hit = _mini_sitter(x, y, cx, cy, size, skin, hair, coat, beard, crown=beard is None)
        if hit:
            return hit
    return _oil_room(x, y, (84, 78, 54))


def _oil_widow(x, y):
    """The Widow Queen, Luciana after the Founder died: white wimple, black veil and blacker gown,
    a lily in her hands, and behind her the throne she never sat on."""
    hit = _oil_crown(x, y, 0.19) or _oil_face(x, y, (212, 198, 178))
    if hit:
        return hit
    if (x / 0.26) ** 2 + ((y - 2.58) / 0.36) ** 2 < 1:
        return _oil((206, 200, 182), 0.92 - x * 0.9 + 0.08 * math.sin(y * 50 + x * 14))  # the wimple
    hit = _oil_hand(x, y, -0.07, 1.56) or _oil_hand(x, y, 0.08, 1.5)
    if hit:
        return _oil(hit, 1.12)
    for a in (0.35, 1.0, 1.6, 2.2, 2.85):  # the lily's petals, over its stem
        tip = (-0.24 + math.cos(a) * 0.17, 1.9 + math.sin(a) * 0.17)
        if _near(x, y, -0.24, 1.88, *tip) < 0.034:
            return _oil((226, 222, 200), 1.0 - (x + 0.24) * 0.9)
    if _near(x, y, -0.24, 1.88, 0.02, 1.46) < 0.014:
        return _oil((84, 104, 62), 1.0)
    veil = 0.37 + max(2.66 - y, 0) * 0.34
    hangs = abs(x) > 0.22 + max(2.4 - y, 0) * 0.5 or y > 2.2
    if hangs and y < 3.02 and abs(x) < veil * min(math.sqrt(max(3.02 - y, 0) / 0.3), 1):
        lace = veil - abs(x) < 0.05 and (y * 22) % 1 < 0.6
        return _oil(
            (118, 112, 116) if lace else (50, 47, 56), 0.85 + 0.3 * math.sin(x * 34 + y * 3) - x * 0.5
        )
    if abs(math.hypot(x, y - 2.3) - 0.3) < 0.018 and y < 2.2:  # a string of jet
        return _oil((130, 128, 140), 1.1 if math.sin(math.atan2(y - 2.3, x) * 36) > 0.2 else 0.3)
    hit = _oil_bust(x, y, (58, 52, 62), 0.56)
    if hit:
        return hit
    if 0.34 < x < 0.62 and y < 2.94:  # the throne's tall back, its gilt gone dull
        return _oil(OIL_GOLD, 0.62) if x < 0.38 or x > 0.58 or y > 2.89 else _oil((104, 46, 42), 0.62)
    k = _round(x, y, 0.48, 3.0, 0.075, 0.075)
    if k:
        return _oil(OIL_GOLD, k * 0.7)
    glow = math.exp(-((x + 0.5) ** 2 + (y - 2.7) ** 2) / 0.3)
    return [50 + 66 * glow, 54 + 72 * glow, 58 + 68 * glow]


def _oil_scratched(x, y):
    """Queen Luciana as the hall has her, but for her face: eight thin strokes, down to the canvas."""
    for k in range(8):
        top = -0.26 + k * 0.066
        along = (2.94 - (k * 3 % 4) * 0.03 - y) / (0.6 + (k * 5 % 3) * 0.07)
        if 0 < along < 1 and abs(x - top - along * 0.09) < 0.008 * math.sin(along * math.pi) + 0.002:
            return (204, 190, 156)
    rgb = _oil_queen(x, y)
    if (x / 0.22) ** 2 + ((y - 2.62) / 0.3) ** 2 < 1:  # the paint round them rubbed and bruised
        grey = sum(rgb) / 3
        return [(c * 0.4 + grey * 0.24) * (0.95 + 0.1 * math.sin(x * 50 - y * 31)) for c in rgb]
    return rgb


def _oil_span(x, y):
    """The Old Span over the Greenwater at sunset, a traveller and his mule halfway across."""
    legs = [((px, 0.97), (px, 1.05)) for px in (-0.1, 0.09, 0.17)]
    for a, b in (
        *legs,
        ((-0.1, 1.04), (-0.1, 1.09)),
        ((0.09, 1.06), (0.17, 1.06)),
        ((0.08, 1.07), (0.03, 1.11)),
    ):
        if _near(x, y, *a, *b) < (0.012 if a[1] < 1 else 0.024):
            return _oil((58, 42, 34), 0.9)
    for cliff in (-1.2, 1.2):  # the gorge's two sides, trees along the top of them
        edge = 0.36 + 0.07 * math.sin(y * 11 + cliff) - (0.95 - min(y, 0.95)) * 0.16
        if y < 0.94 and abs(x - cliff) < edge:
            return _oil((92, 78, 56), 0.6 + 0.2 * math.sin(y * 34 + x * 6) - x * 0.12)
        tree = 1.06 + 0.1 * math.sin(x * 17) + 0.05 * math.sin(x * 41)
        if abs(x - cliff) < 0.36 and 0.94 <= y < tree:
            return _oil((62, 66, 36), 0.7 + 0.3 * math.sin(x * 37 + y * 29))
    if abs(y - 0.93) < 0.045:
        return _oil((168, 142, 102), 1.0 if y > 0.94 else 0.66)
    if 0.2 < y < 0.93:
        u = (x + 0.9) % 0.45 - 0.225
        if (y > 0.6 and (u / 0.18) ** 2 + ((y - 0.6) / 0.25) ** 2 > 1) or (y <= 0.6 and abs(u) > 0.18):
            return _oil((140, 114, 82), 0.5 if y % 0.08 < 0.014 else 0.82 - u * 0.8)
    if y < 0.28:
        gleam = math.exp(-((x - 0.3) ** 2) / 0.05)
        wave = math.sin(y * 120 + math.sin(x * 14) * 2)
        return _oil((78, 100, 84), 0.7 + 0.2 * wave + gleam * (0.8 if wave > 0 else 0.2))
    if y < 0.62 + 0.12 * math.sin(x * 3.1 + 0.6) + 0.03 * math.sin(x * 13):
        return _oil((104, 100, 76), 0.8)
    sun = math.hypot(x - 0.3, y - 1.12)
    if sun < 0.075:
        return (238, 204, 132)
    far, cloud = (
        min(max((y - 0.5) / 1.0, 0), 1),
        math.sin(x * 5 + y * 17) * 12 + math.sin(x * 11 - y * 23) * 7,
    )
    glow = 40 * math.exp(-sun * 3.4)
    return [196 - 74 * far + cloud + glow, 132 - 30 * far + cloud + glow, 78 + 22 * far + cloud * 0.6]


def _oil_stag(x, y):
    """A white stag at the edge of a moonlit glade, the black wood closing round it."""
    pale = (206, 200, 180)
    for s in (-1, 1):  # antlers
        beam = ((0.36, 1.0), (0.36 + s * 0.13, 1.14), (0.36 + s * 0.15, 1.34))
        tines = ((beam[1], (0.36 + s * 0.24, 1.22)), ((0.36 + s * 0.14, 1.24), (0.36 + s * 0.05, 1.33)))
        for a, b in (*itertools.pairwise(beam), *tines):
            if _near(x, y, *a, *b) < 0.013:
                return _oil((190, 170, 130), 1.0)
    if math.hypot(x - 0.42, y - 0.965) < 0.014:
        return OIL_DARK
    k = _round(x, y, 0.42, 0.95, 0.12, 0.058) or _round(x, y, 0.28, 0.99, 0.06, 0.025)
    if k:
        return _oil(pale, k * 1.12)
    if _near(x, y, 0.36, 0.92, 0.2, 0.68) < 0.075:
        return _oil(pale, 0.95 - (x - 0.28) * 1.6)
    k = _round(x, y, 0.0, 0.64, 0.3, 0.145) or _round(x, y, -0.3, 0.72, 0.05, 0.035)
    if k:
        return _oil(pale, k * 1.1)
    for a, b in (((0.2, 0.6), (0.22, 0.24)), ((0.12, 0.56), (0.08, 0.22)), ((-0.2, 0.6), (-0.26, 0.24)), ((-0.12, 0.56), (-0.12, 0.2))):  # fmt: skip
        if _near(x, y, *a, *b) < 0.023:
            return _oil(pale, 0.66 if a[0] in (0.12, -0.12) else 0.9)
    for cx, wide in ((-1.04, 0.1), (-0.72, 0.06), (0.8, 0.075), (1.1, 0.11)):  # the near trunks
        bend = cx + 0.03 * math.sin(y * 5 + cx * 9)
        if abs(x - bend) < wide * (1.25 - 0.3 * y):
            return _oil((62, 52, 38), 0.95 - (x - bend) * 5 * (1 if x > 0 else -1) + 0.12 * math.sin(y * 50))
    if y < 0.26 + 0.04 * math.sin(x * 6) + 0.02 * math.sin(x * 43):
        lit = math.exp(-(x * x) / 0.3)
        return _oil((74, 88, 56), 0.45 + 0.7 * lit + 0.16 * math.sin(x * 70 + y * 30))
    leaf = math.sin(x * 13 + y * 7) + math.sin(y * 17 - x * 9) + 0.6 * math.sin(x * 31)
    if y > 1.16 and leaf > 1.5 - abs(x) * 1.6 - (y - 1.16) * 4:
        return _oil((42, 52, 36), 0.8 + 0.12 * leaf)
    if math.hypot(x + 0.36, y - 1.16) < 0.095:
        return (222, 220, 192)
    mist = math.exp(-((x + 0.1) ** 2 + (y - 0.86) ** 2 * 1.6) / 0.34)
    trunks = 0.72 if math.sin(x * 27 + math.sin(x * 5) * 2) > 0.62 else 1.0
    return [(34 + 76 * mist) * trunks, (44 + 84 * mist) * trunks, (42 + 70 * mist) * trunks]


def _oil_vanitas(x, y):
    """A skull, a guttering candle and an hourglass run out, on a book; from above, a spider lets itself
    down toward them."""
    if x > 0 and abs(x - 0.02) < 0.006 and y > 1.17:
        return _oil(OIL_LINEN, 0.7)
    k = _round(x, y, 0.02, 1.12, 0.035, 0.05)
    if k:
        return _oil((90, 76, 64), k * 1.2)
    for i in range(8):
        s, j = (-1, 1)[i % 2], i // 2
        if _near(x, y, 0.02, 1.12, 0.02 + s * (0.09 + 0.012 * j), 1.04 + j * 0.052) < 0.008:
            return _oil((90, 76, 64), 0.9)
    for s in (-1, 1):  # the skull: its sockets, its nose, its teeth
        k = _round(x, y, -0.34 + s * 0.085, 0.64, 0.056, 0.06)
        if k:
            return _oil(OIL_DARK, 0.8)
    if abs(x + 0.34) < 0.028 * (0.6 - y) / 0.06 and 0.52 < y < 0.58:
        return OIL_DARK
    if abs(x + 0.34) < 0.1 and 0.4 < y < 0.465:
        return _oil((212, 196, 154), 0.45 if (x + 0.34) % 0.04 < 0.01 or abs(y - 0.432) < 0.006 else 0.9)
    k = _round(x, y, -0.34, 0.7, 0.21, 0.2) or _round(x, y, -0.34, 0.5, 0.135, 0.13)
    if k:
        return _oil((208, 190, 148), k * 1.1)
    d = math.hypot((x - 0.1) / 0.026, (y - 0.94) / 0.07)
    if d < 1:
        return (250, 226, 160) if d < 0.6 else (226, 148, 66)
    if abs(x - 0.1) < 0.042 + 0.012 * math.sin(y * 40) and 0.36 < y < 0.85:
        return _oil((206, 188, 146), 1.0 - (x - 0.1) * 7)  # the candle, its wax run down
    k = _round(x, y, 0.1, 0.36, 0.15, 0.045)
    if k:
        return _oil((150, 112, 60), k * 1.2)
    u, v = x - 0.6, y - 0.6  # the hourglass, all its sand fallen
    if abs(u) < 0.15 and 0.21 < abs(v) < 0.255:
        return _oil((122, 82, 48), 1.0 - u * 2)
    if abs(v) <= 0.21:
        if abs(abs(u) - 0.125) < 0.012:
            return _oil((122, 82, 48), 0.9 - u * 2)
        if abs(u) < 0.022 + 0.085 * math.sqrt(abs(v) / 0.21):
            return (
                _oil((206, 168, 100), 0.9 - u * 2)
                if v < -0.1 - abs(u) * 0.5
                else _oil((112, 118, 104), 0.8 - u * 3)
            )
    if -0.66 < x < 0.0 and 0.24 < y < 0.4:  # the book the skull sits on
        return (
            _oil((204, 186, 144), 0.6 + 0.2 * math.sin(y * 260))
            if 0.27 < y < 0.37 and x > -0.6
            else (104, 42, 38)
        )
    if y < 0.34:
        if y < 0.07:
            return _oil((70, 46, 32), 0.5)
        fold = math.sin(x * 7 + y * 9)
        return _oil((92, 62, 42), 0.78 + 0.14 * fold)
    glow = math.exp(-((x - 0.1) ** 2 + (y - 0.9) ** 2) / 0.28)
    return [40 + 92 * glow, 34 + 62 * glow, 28 + 32 * glow]


def _oil_sun(x, y):
    """Harrowmere's sun, going down into the sea behind the watchtower as it does on the realm's crest: a
    great gold disc half sunk, its rays fanned up through bars of cloud, the town's roofs and the
    cathedral's spire dark along the shore and its light laid across the water to your feet."""
    sea, cx = 0.56, 0.12
    d, a = math.hypot(x - cx, y - sea), math.atan2(y - sea, x - cx)
    # the shore to the left: the town climbing to its cathedral
    for tx, half, top, roof in ((-0.94, 0.05, 1.0, 0.3), (-0.8, 0.12, 0.82, 0.13), (-1.1, 0.12, 0.76, 0.12),
                                (-0.62, 0.07, 0.72, 0.1), (-0.5, 0.06, 0.66, 0.08)):  # fmt: skip
        if abs(x - tx) < 0.016 and (abs(y - top + 0.08) < 0.022 or abs(y - top + 0.17) < 0.018):
            return (236, 176, 88)  # a window lit already
        if abs(x - tx) < half and 0.4 < y < top:
            return _oil((74, 52, 50), 0.8 + (x - tx) / half * 0.3)
        if top <= y < top + roof and abs(x - tx) < (half + 0.014) * (1 - (y - top) / roof):
            return _oil((92, 50, 44), 0.75 + (x - tx) / half * 0.4)
    # the watchtower on its rock, dark against the disc
    if abs(x - cx) < 0.018 and 0.98 < y < 1.04:
        return (250, 214, 130)
    body = 0.07 - (y - 0.6) * 0.03
    if 0.6 < y < 1.1 and abs(x - cx) < body:
        return _oil((58, 40, 42), 0.75 + (x - cx) * 4)
    if 1.08 <= y < 1.14 and abs(x - cx) < 0.085:
        return _oil((58, 40, 42), 0.9)
    if 1.14 <= y < 1.18 and abs(x - cx) < 0.085 and (x - cx + 0.085) % 0.0567 < 0.036:
        return _oil((58, 40, 42), 0.9)
    if sea - 0.04 < y < 0.64 - (x - cx) ** 2 * 2.6 + 0.012 * math.sin(x * 60):
        return _oil((62, 46, 46), 0.8)
    if y < 0.5 - max(x + 0.4, 0) ** 2 * 1.7 + 0.02 * math.sin(x * 19):  # the near shore
        reed = 0.9 if math.sin(x * 120 + y * 14) > 0.5 else 0.6
        return _oil((70, 58, 42), reed + 0.2 * math.sin(x * 9 + y * 22))
    for gx, gy, size in ((0.62, 1.16, 0.05), (0.76, 1.23, 0.036), (0.5, 1.28, 0.03)):  # gulls
        if abs(y - gy - abs(abs(x - gx) - size * 0.5) * -0.6) < 0.007 and abs(x - gx) < size:
            return (66, 50, 52)
    if y < sea:  # the sea, and the sun's path on it
        wave = math.sin(y * 150 + math.sin(x * 11 + y * 30) * 2.2)
        path = math.exp(-(((x - cx) / (0.1 + (sea - y) * 0.42)) ** 2))
        deep = (sea - y) / sea
        glint = path * (1.0 if wave > -0.1 else 0.35)
        base = (112 - 50 * deep, 92 - 22 * deep, 88 + 2 * deep)
        return [b * (0.86 + 0.1 * wave) + g * glint for b, g in zip(base, (136, 98, 34), strict=True)]
    # the sky: gold at the sea, rose over it, a dusk blue at the top of the canvas
    up = min((y - sea) / 0.94, 1)
    low, high = ((222, 160, 92), (182, 112, 96)) if up < 0.45 else ((182, 112, 96), (84, 88, 114))
    k = up / 0.45 if up < 0.45 else (up - 0.45) / 0.55
    sky = [p + (q - p) * k for p, q in zip(low, high, strict=True)]
    ray = max(math.sin(a * 17), 0) ** 0.6 * math.exp(-d * 1.5)
    glow = math.exp(-d * 2.6)

    def bar(h):
        return math.sin(h * 23 + math.sin(x * 2.3 + 1) * 1.5) + 0.6 * math.sin(x * 5.2 + h * 9)

    if d < 0.36:
        return (250, 218 - d * 60, 140 - d * 90)
    if d < 0.385:
        return (236, 172, 84)
    sky = [c + r * ray + g * glow for c, r, g in zip(sky, (44, 34, 12), (52, 36, 8), strict=True)]
    if bar(y) > 0.95 and y > 0.74:  # bars of cloud, lit from beneath
        lit = (238, 172, 106) if bar(y - 0.022) < 0.95 else (134 + 50 * glow, 90 + 30 * glow, 96)
        return [c * 0.3 + q * 0.7 for c, q in zip(sky, lit, strict=True)]
    return sky


def _mini_sitter(x, y, cx, cy, size, skin, hair, coat, beard=None, crown=True):
    """A sitter's head and shoulders, small, the face's middle at (cx, cy); None off them."""
    u, v = (x - cx) / size, 2.62 + (y - cy) / size
    hit = (_oil_crown(u, v) if crown else None) or _oil_face(u, v, skin, beard)
    if hit:
        return hit
    k = _round(u, v, 0, 2.64, 0.28, 0.34)
    if k:
        return _oil(hair, k * (0.8 + 0.2 * math.sin(u * 60)))
    if abs(u) < 0.09 and 2.2 < v < 2.4:
        return _oil(skin, 0.7 - u * 2)
    if (u / 0.3) ** 2 + ((v - 2.22) / 0.08) ** 2 < 1:
        return _oil(OIL_LINEN, (1.0 if math.sin(u * 60) > -0.2 else 0.62) - u * 0.5)
    return _oil_bust(u, v, coat, 0.54)


def _oil_pair(x, y):
    """Luciana and the king she married, young, shoulder to shoulder."""
    hit = _mini_sitter(x, y, -0.19, 0.74, 0.72, (214, 186, 156), (92, 62, 44), (132, 50, 60))
    hit = hit or _mini_sitter(
        x, y, 0.2, 0.84, 0.76, (194, 156, 122), (70, 50, 36), (66, 84, 104), (70, 50, 36)
    )
    return hit or _oil((84, 80, 56), 0.6 + 0.6 * math.exp(-(x * x + (y - 0.9) ** 2) / 0.2))


def _oil_child(x, y):
    """A solemn child in a lace collar, the queen's spindle in one hand."""
    k = _round(x, y, 0.13, 0.22, 0.07, 0.05)
    if k:
        return _oil((222, 190, 160), k)
    k = _round(x, y, 0.16, 0.36, 0.04, 0.085)
    if k:
        return _oil(OIL_LINEN, k * 1.2)
    if _near(x, y, 0.12, 0.14, 0.18, 0.5) < 0.012:
        return _oil((168, 112, 62), 1.1)
    hit = _mini_sitter(x, y, 0, 0.78, 0.95, (222, 190, 160), (176, 132, 72), (88, 108, 92), crown=False)
    return hit or _oil((96, 74, 56), 0.5 + 0.7 * math.exp(-((x + 0.15) ** 2 + (y - 0.85) ** 2) / 0.2))


def _oil_hound(x, y):
    """The queen's hound, a lean grey head in a red collar."""
    fur = (158, 148, 130)
    if math.hypot(x - 0.07, y - 0.86) < 0.022:
        return OIL_DARK if math.hypot(x - 0.065, y - 0.866) > 0.008 else (220, 210, 190)
    k = _round(x, y, 0.37, 0.765, 0.03, 0.028)
    if k:
        return _oil(OIL_DARK, 1.2)
    if _near(x, y, -0.06, 0.9, -0.17, 0.76) < 0.045:
        return _oil(fur, 0.62)  # a folded ear
    if _near(x, y, 0.1, 0.83, 0.34, 0.76) < 0.062 - x * 0.05:
        return _oil(fur, 0.95 + (y - 0.8) * 4)
    k = _round(x, y, 0.02, 0.85, 0.155, 0.125)
    if k:
        return _oil(fur, k * 1.15)
    if _near(x, y, -0.13, 0.46, 0.02, 0.5) < 0.04 + abs(x) * 0.06:
        return _oil(OIL_GOLD, 1.1) if abs(x + 0.02) < 0.028 else (142, 48, 44)
    if _near(x, y, -0.03, 0.78, -0.1, 0.3) < 0.115:
        return _oil(fur, 0.82 - (x + 0.08) * 1.8)
    k = _round(x, y, -0.1, 0.05, 0.36, 0.34)
    if k:
        return _oil(fur, k)
    return _oil((92, 70, 46), 0.45 + 0.7 * math.exp(-((x + 0.1) ** 2 + (y - 0.8) ** 2) / 0.2))


def _oil_rose(x, y):
    """One red rose in a glass, the first her garden gave."""
    k = _round(x, y, 0.02, 0.88, 0.2, 0.19)
    if k:
        d, a = math.hypot(x - 0.02, y - 0.88) / 0.2, math.atan2(y - 0.88, x - 0.02)
        whorl = (d * 2.6 + a / math.tau * 2 + 0.25 * math.sin(a * 5)) % 1
        return _oil((164, 48, 50), k * (0.55 if whorl < 0.24 else 0.9 + whorl * 0.35))
    for s, cy in ((-1, 0.62), (1, 0.55)):
        u, v = (x - 0.02) * s - 0.11, y - cy - 0.04
        if (u / 0.11) ** 2 + ((v - u * 0.4) / 0.045) ** 2 < 1:
            return _oil((82, 100, 54), 0.95 - x)
    if _near(x, y, 0.02, 0.7, -0.01, 0.2) < 0.014:
        return _oil((82, 100, 54), 0.9)
    if abs(x) < 0.1 + (y - 0.14) * 0.08 and 0.14 < y < 0.44:
        return _oil((138, 150, 132), 1.1 if abs(x + 0.07) < 0.012 or abs(y - 0.43) < 0.012 else 0.62)
    if y < 0.18:
        return _oil((104, 72, 48), 0.8 - x * 0.4)
    return _oil((88, 80, 60), 0.45 + 0.75 * math.exp(-((x + 0.15) ** 2 + (y - 0.8) ** 2) / 0.16))


def _mini_ground(x, y, rgb):
    return _oil(rgb, 0.5 + 0.7 * math.exp(-((x + 0.16) ** 2 + (y - 0.85) ** 2) / 0.2))


def _oil_grandam(x, y):
    """The old queen her mother: a white cap and kerchief, a long jaw, a stick under one hand."""
    u, v = x / 0.92, 2.62 + (y - 0.76) / 0.92
    k = _round(x, y, 0.22, 0.2, 0.075, 0.055)
    if k:
        return _oil((196, 164, 138), k)
    if abs(x - 0.23) < 0.018 and y < 0.24:
        return _oil((122, 88, 54), 1.0)
    hit = _oil_face(u, v, (206, 176, 150))
    if hit:
        lined = abs(u) > 0.06 and v < 2.6 and abs(math.sin(u * 46 + v * 18)) < 0.22
        return _oil(hit, 0.74 if lined else 1.0)
    if (u / 0.31) ** 2 + ((v - 2.72) / 0.32) ** 2 < 1 and v > 2.5:
        return _oil(
            (208, 202, 180), 0.94 - u * 0.8 + (0.1 if math.sin(math.atan2(v - 2.7, u) * 22) > 0 else -0.06)
        )
    if v < 2.36 and abs(u) < 0.14 + (2.36 - v) * 0.8 and v > 1.98:
        return _oil((208, 202, 180), 0.82 - u * 0.6 + 0.1 * math.sin(u * 30 + v * 12))
    return _oil_bust(u, v, (74, 66, 80), 0.56) or _mini_ground(x, y, (86, 78, 56))


def _oil_brother(x, y):
    """Her brother in the steel he was buried in, dark-haired, a blue scarf at his throat."""
    u, v = x / 0.9, 2.62 + (y - 0.82) / 0.9
    hit = _oil_face(u, v, (200, 160, 126), (64, 46, 36))
    if hit:
        return hit
    k = _round(u, v, 0, 2.7, 0.27, 0.29)
    if k:
        return _oil((64, 46, 36), k * (0.9 + 0.3 * math.sin(u * 50 + v * 20)))
    if (u / 0.3) ** 2 + ((v - 2.24) / 0.1) ** 2 < 1:
        return _oil((72, 100, 136), 0.95 + 0.2 * math.sin(u * 30 + v * 40) - u)
    for s in (-1, 1):
        for n, cy in enumerate((2.02, 1.88, 1.74)):
            k = _round(u, v, s * (0.42 + n * 0.03), cy, 0.2, 0.15)
            if k:
                return _oil((128, 132, 134), k * 1.12)
    k = _round(u, v, 0, 1.76, 0.4, 0.46)
    if k:
        return _oil((128, 132, 134), k * (1.4 if abs(u + 0.1) < 0.025 else 1.0))
    return _mini_ground(x, y, (102, 70, 52))


def _oil_sister(x, y):
    """Her sister, red hair let down over a green gown, a goldfinch on her finger."""
    k = _round(x, y, -0.22, 0.47, 0.045, 0.035) or _round(x, y, -0.2, 0.505, 0.026, 0.024)
    if k:
        return (172, 52, 44) if x > -0.19 else _oil((204, 164, 76), k * 1.1)
    if _near(x, y, -0.27, 0.47, -0.33, 0.43) < 0.012:
        return (54, 44, 36)
    k = _round(x, y, -0.18, 0.39, 0.06, 0.045)
    if k or _near(x, y, -0.2, 0.41, -0.24, 0.43) < 0.014:
        return _oil((220, 188, 158), k or 0.9)
    if _near(x, y, -0.17, 0.36, -0.1, 0.1) < 0.06:
        return _oil((78, 112, 82), 1.1 - (x + 0.14) * 4)
    u, v = x / 0.86, 2.62 + (y - 0.84) / 0.86
    hit = _oil_face(u, v, (222, 190, 162))
    if hit:
        return hit
    wave = 0.3 + 0.03 * math.sin(v * 22) + max(2.6 - v, 0) * 0.1
    if (1.95 < v < 2.66 and 0.12 < abs(u) < wave) or _round(u, v, 0, 2.68, 0.29, 0.31):
        return _oil((166, 84, 46), 0.82 + 0.28 * math.sin(u * 48 + math.sin(v * 16) * 2) - u * 0.4)
    if abs(u) < 0.2 and 2.12 - abs(u) * 0.2 < v < 2.6:
        return _oil((222, 190, 162), 0.82 - u)
    if abs(v - 2.1 + abs(u) * 0.2) < 0.025 and abs(u) < 0.24:
        return _oil(OIL_GOLD, 1.1)
    return _oil_bust(u, v, (72, 104, 76), 0.52) or _mini_ground(x, y, (66, 82, 92))


def _oil_uncle(x, y):
    """A stout uncle under a broad black hat with a feather in it, very pleased with his moustache."""
    u, v = x / 0.9, 2.62 + (y - 0.7) / 0.9
    if _near(u, v, 0.18, 2.92, 0.46, 3.1) < 0.05 - abs(u - 0.32) * 0.1:
        return _oil((198, 188, 160), 0.9 + 0.2 * math.sin(u * 60 + v * 60))  # the feather
    if (u / 0.5) ** 2 + ((v - 2.83 - u * 0.1) / 0.065) ** 2 < 1:
        return _oil((46, 40, 44), 1.1 - u * 0.6)
    if 2.84 < v < 3.1 and abs(u) < 0.24 - (v - 2.84) * 0.14:
        return _oil((128, 48, 46), 0.9) if v < 2.9 else _oil((46, 40, 44), 1.25 - u * 1.6)
    for s in (-1, 1):
        if (
            _near(u, v, s * 0.02, 2.51, s * 0.13, 2.49) < 0.026
            or _near(u, v, s * 0.13, 2.49, s * 0.19, 2.55) < 0.016
        ):
            return _oil((120, 82, 48), 1.0 - u)
    k = _round(u, v, 0.0, 2.56, 0.245, 0.24)
    hit = _oil_face(u, v, (214, 158, 126))
    if hit or k:
        return hit or _oil((214, 158, 126), k * 0.92)
    if (u / 0.4) ** 2 + ((v - 2.24) / 0.1) ** 2 < 1:
        return _oil(OIL_LINEN, (1.0 if math.sin(u * 64) > -0.2 else 0.6) - u * 0.5)
    if abs(u) < 0.018 and v < 2.16:
        return _oil(OIL_GOLD, 1.1 if v % 0.1 < 0.05 else 0.4)
    return _oil_bust(u, v, (122, 78, 44), 0.7) or _mini_ground(x, y, (78, 86, 66))


def _oil_twins(x, y):
    """Two small girls in white, cheek to cheek, one ribbon between them."""
    if _near(x, y, -0.16, 0.36, 0.14, 0.33) < 0.018 + 0.006 * math.sin(x * 50):
        return _oil((160, 56, 60), 1.0)
    for cx, cy, hair in ((-0.17, 0.66, (186, 148, 88)), (0.17, 0.63, (92, 64, 42))):
        hit = _mini_sitter(x, y, cx, cy, 0.66, (226, 194, 166), hair, (196, 188, 164), crown=False)
        if hit:
            return hit
    return _mini_ground(x, y, (82, 92, 88))


def _oil_cat(x, y):
    """A black cat bolt upright on a red cushion, one white paw, looking at you."""
    fur = (62, 58, 64)
    for s in (-1, 1):
        ex, ey = x - s * 0.055, y - 0.86
        if (ex / 0.032) ** 2 + (ey / 0.024) ** 2 < 1:
            return OIL_DARK if abs(ex) < 0.008 else (206, 190, 84)
        u = (x - s * 0.09) / 0.055
        if 0.94 < y < 1.08 and abs(u) < 1 - (y - 0.94) / 0.14:
            return _oil(fur, 0.8 - s * 0.2)
    if abs(x) < 0.016 and abs(y - 0.81) < 0.011:
        return (156, 96, 88)
    k = _round(x, y, 0, 0.86, 0.15, 0.13)
    if k:
        return _oil(fur, k * 1.2)
    k = _round(x, y, 0.06, 0.24, 0.05, 0.035)
    if k:
        return _oil((214, 206, 188), k * 1.1)
    for s in (-1, 1):
        if _near(x, y, s * 0.055, 0.6, s * 0.06, 0.26) < 0.045:
            return _oil(fur, 1.1 - (x - s * 0.055) * 7)
    k = _round(x, y, 0, 0.46, 0.2, 0.32)
    if k:
        return _oil(fur, k * 1.1)
    if _near(x, y, 0.16, 0.24, 0.32, 0.3) < 0.035 or _near(x, y, 0.32, 0.3, 0.33, 0.46) < 0.03:
        return _oil(fur, 1.0)
    k = _round(x, y, 0, 0.14, 0.42, 0.13)
    if k:
        return _oil(OIL_GOLD, 0.9) if abs(y - 0.13) < 0.012 else _oil((146, 52, 48), k * 1.1)
    return _mini_ground(x, y, (102, 92, 62))


def _oil_ship(x, y):
    """A ship standing out of Harrowmere's harbour under all her sail, weather coming up behind."""
    hull = 0.36 + 0.5 * x * x
    if hull < y < hull + 0.1 and abs(x) < 0.3 - (hull + 0.1 - y) * 0.6:
        return _oil(OIL_GOLD, 0.9) if abs(y - hull - 0.075) < 0.01 else _oil((104, 68, 42), 0.9 - x * 0.6)
    for mx, top in ((-0.15, 0.96), (0.03, 1.08), (0.19, 0.9)):
        if 0 < x - mx < 0.08 and abs(y - top - 0.02) < 0.016:
            return (150, 52, 46)  # a pennant
        for n in range(3):
            foot = 0.5 + n * (top - 0.5) / 3
            high = (top - 0.5) / 3 - 0.025
            half = 0.082 - n * 0.016
            belly = 0.02 * math.sin((y - foot) / high * math.pi)
            if foot < y < foot + high and abs(x - mx - belly) < half:
                return _oil((206, 194, 160), 0.98 - (x - mx) * 3.4 - 0.12 * n)
        if abs(x - mx) < 0.009 and 0.4 < y < top + 0.04:
            return _oil((84, 60, 42), 1.0)
    if _near(x, y, 0.27, 0.5, 0.42, 0.6) < 0.009:
        return _oil((84, 60, 42), 1.0)
    if y < 0.4 + 0.02 * math.sin(x * 16):
        foam = math.sin(y * 70 + math.sin(x * 12) * 2.4)
        return (170, 178, 168) if foam > 0.93 else _oil((72, 100, 104), 0.72 + 0.2 * foam - (0.4 - y) * 0.6)
    cloud = math.sin(x * 6 + y * 5) + math.sin(y * 11 - x * 4) * 0.7
    far = min((y - 0.4) / 0.85, 1)
    return [174 - 70 * far + 18 * cloud, 160 - 52 * far + 17 * cloud, 128 - 14 * far + 14 * cloud]


def _oil_moth(x, y):
    """A silk moth painted from life on a mulberry leaf, every vein of it, and its cocoon beside it."""
    s, u, v = (-1 if x < 0 else 1), abs(x), y - 0.74
    if _near(u, y, 0.015, 0.86, 0.1, 0.99) < 0.011 + 0.008 * (math.sin(u * 190) > 0):
        return _oil((150, 120, 80), 1.0)
    k = _round(x, y, 0, 0.82, 0.05, 0.06) or _round(x, y, 0, 0.66, 0.048, 0.13)
    if k:
        return _oil((196, 178, 140), k * (0.8 if math.sin(y * 110) > 0.5 else 1.1))
    for cx, cy, rx, ry, turn in ((0.2, 0.1, 0.23, 0.11, 0.5), (0.15, -0.08, 0.16, 0.1, -0.4)):
        c, n = math.cos(turn), math.sin(turn)
        p, q = (u - cx) * c + (v - cy) * n, (v - cy) * c - (u - cx) * n
        d = (p / rx) ** 2 + (q / ry) ** 2
        if d < 1:
            spot = math.hypot(p - rx * 0.15, q) / ry
            if spot < 0.34:
                return (86, 58, 62) if spot < 0.2 else (186, 140, 84)
            if 0.66 < d < 0.8:
                return _oil((150, 112, 84), 1.0)
            vein = abs(math.sin(math.atan2(v - 0.02, u) * 13)) < 0.14
            return _oil((214, 202, 170), (0.76 if vein else 1.0) - x * 0.3)
    k = _round(x, y, 0.24, 0.26, 0.12, 0.065)
    if k:
        return _oil((216, 204, 168), k * (0.86 + 0.16 * math.sin(x * 90 + y * 60)))
    leaf = (x / 0.43) ** 2 + ((y - 0.46) / (0.34 + 0.02 * math.sin(x * 40))) ** 2
    if leaf < 1:
        vein = abs(y - 0.46 - u * 0.5 + round((y - 0.46 - u * 0.5) / 0.13) * -0.13) < 0.008 or u < 0.01
        return _oil((98, 112, 66), (1.15 if vein else 0.8) - x * 0.35 + s * 0.02)
    return _oil((170, 154, 118), 0.82 + 0.08 * math.sin(x * 7 + y * 9))


class Canvas(NamedTuple):
    """What a picture is painted on: its painter (metres on the canvas to a colour), where the canvas's
    left edge and its foot lie in the painter's measure, how wide and high it is, and how many textures
    it takes across and up."""

    paint: Callable
    left: float
    foot: float
    wide: float
    high: float
    cols: int
    rows: int

    @property
    def tiles(self):
        return tuple((col, row) for row in range(self.rows) for col in range(self.cols))


PAINTINGS = {
    "queen": _oil_queen,
    "king": _oil_king,
    "marshal": _oil_marshal,
    "castle": _oil_castle,
    "roses": _oil_roses,
}
# The Line of Monarchs by the order they reigned, the gallery's other pictures, and the little portraits.
MONARCHS = {
    "founder": _oil_founder,
    "family": _oil_family,
    "widow": _oil_widow,
    "scratched": _oil_scratched,
}
GALLERY = {"span": _oil_span, "stag": _oil_stag, "vanitas": _oil_vanitas, "sun": _oil_sun}
LITTLE = {
    **{"pair": _oil_pair, "child": _oil_child, "hound": _oil_hound, "rose": _oil_rose},
    **{"grandam": _oil_grandam, "brother": _oil_brother, "sister": _oil_sister, "uncle": _oil_uncle},
    **{"twins": _oil_twins, "cat": _oil_cat, "ship": _oil_ship, "moth": _oil_moth},
}
CANVASES = {
    **{
        d: Canvas(p, -PAINTING_HALF, 0.0, 2 * PAINTING_HALF, PAINTING_HIGH, 2, 2)
        for d, p in PAINTINGS.items()
    },
    **{d: Canvas(p, -0.69, 1.26, 1.38, 1.96, 2, 2) for d, p in MONARCHS.items()},
    **{d: Canvas(p, -1.2, 0.0, 2.4, 1.5, 2, 1) for d, p in GALLERY.items()},
    "sun": Canvas(_oil_sun, -1.2, 0.0, 2.4, 1.5, 3, 2),  # the finest of them, and painted finer
    **{d: Canvas(p, -0.5, 0.0, 1.0, 1.25, 1, 1) for d, p in LITTLE.items()},
}
SLASHED = ("king",)  # the pictures something has drawn its claws down


def _slashed(x, y):
    """Whether (x, y) lies in one of the four long rents down a slashed canvas."""
    for k in range(4):
        along = (2.5 + k * 0.1 - y) / 1.5
        if 0 < along < 1 and abs(x + 0.5 - k * 0.2 - along * 0.5) < 0.03 * math.sin(along * math.pi) + 0.004:
            return True
    return False


@functools.cache
def _varnish():
    """How dark the old varnish lies on each texel of a canvas: uneven, and crazed. Every canvas shares it."""
    return [
        (1.02 + fbm(i, j, 1731) * 0.38) * (0.8 if abs(noise(i, j, 8, 1734) - 0.5) < 0.018 else 1.0)
        for j in range(SIZE)
        for i in range(SIZE)
    ]


def loom_painting(design, col, row):
    """One texture of a picture: `design` of CANVASES, `col` 0 its left and `row` 0 its lowest. Its
    colours are sunk into brown varnish, darkest at the edges and crazed all over."""
    canvas, varnish = CANVASES[design], _varnish()
    w, h = canvas.wide / canvas.cols / SIZE, canvas.high / canvas.rows / SIZE

    def px(i, j):
        u, v = (i + 0.5 + col * SIZE) * w, (j + 0.5 + row * SIZE) * h
        x, y = u + canvas.left, v + canvas.foot
        if design in SLASHED and _slashed(x, y):
            return [12, 10, 10]
        edge = max(abs(u / canvas.wide * 2 - 1), abs(v / canvas.high * 2 - 1))
        k = varnish[j * SIZE + i] * (1 - 0.45 * max(edge - 0.62, 0) / 0.38)
        rgb = canvas.paint(x, y)
        grey = sum(rgb) / 3
        return [(c * 0.84 + grey * 0.16) * k * t for c, t in zip(rgb, (1.06, 1.0, 0.86), strict=True)]

    return build(px)


MOSS_BLUES = ((24, 60, 92), (40, 98, 138), (66, 140, 176), (128, 196, 214))


def _moss_leaf(x, y):
    """The colour of Blue Moss at a texel: small crowded leaves, each dark at its root and pale at its tip."""
    row = y // 4
    xx = x + (2 if row % 2 else 0) + rround(hash_(x // 5, row, 1751))
    tip = 1 - abs(xx % 4 - 1.5) / 2 - (y % 4) * 0.16
    k = 0.35 + 0.5 * tip + (noise(x, y, 8, 1752) - 0.5) * 0.9 + (hash_(x, y, 1753) - 0.5) * 0.25
    return MOSS_BLUES[min(max(int(k * 4), 0), 3)]


def blue_moss():
    """Blue Moss from above: a dense mat of tiny leaves."""
    return build(_moss_leaf)


def moss_fringe():
    """The edge of a mat of Blue Moss where it has crept over a lip, cut out against nothing: whole along the
    top (the last row: a cube's side face shows that uppermost), torn into broad uneven scallops below."""

    def px(x, y):
        edge = 12 + noise(x, 0, 16, 1754) * 24 + noise(x, 0, 8, 1755) * 12 + hash_(x // 2, 0, 1756) * 5
        if y < edge or (y < edge + 8 and hash_(x // 2, y // 2, 1757) < 0.3):
            return (0, 0, 0, 0)
        return [*tint(_moss_leaf(x, y), 0.62 + 0.38 * min((y - edge) / 30, 1)), 255]

    return build(px)


def tube_glass():
    """Old glass, cut out so what stands in it shows through: a long bright streak, a fainter one, and a
    scatter of scale and scratches."""

    def px(x, y):
        streak = 9 + noise(0, y, 16, 1761) * 3
        if abs(x - streak) < 1.5 and 6 < y < 58 and hash_(0, y // 3, 1762) > 0.12:
            return (208, 220, 190, 255)
        if abs(x - streak - 5) < 0.6 and 14 < y < 46:
            return (150, 164, 130, 255)
        if hash_(x, y, 1763) > 0.985 - 0.05 * (y < 10):
            return (142, 150, 112, 255)
        return (0, 0, 0, 0)

    return build(px)


WEB_SILK = (236, 234, 224)
WEB_GAUZE = (170, 168, 158)


def web_orb():
    """An orb web cut out against nothing: uneven spokes from a hub a little off the middle, rings sagging
    between them, a few torn away."""
    spokes = [k * math.tau / 11 + hash_(k, 0, 1741) * 0.3 for k in range(11)]

    def px(x, y):
        dx, dy = x - 33.5, y - 35.5
        d = math.hypot(dx, dy)
        reach = 29 - hash_(math.floor(math.atan2(dy, dx) * 3), 1, 1742) * 4
        if d < 2.4:
            return [*WEB_SILK, 255]
        a = math.atan2(dy, dx) % math.tau
        near = min(range(11), key=lambda k: abs((a - spokes[k] + math.pi) % math.tau - math.pi))
        off = (a - spokes[near] + math.pi) % math.tau - math.pi
        if abs(math.sin(off)) * d < 0.62 and d < 31:
            return [*tint(WEB_SILK, 0.85 + hash_(x, y, 1743) * 0.15), 255]
        sector = near if off >= 0 else (near - 1) % 11
        ring = d * (1 + 0.16 * math.sin(min(abs(off) * 5.5, math.pi / 2)))
        band = int(ring // 4.2)
        torn = hash_(sector, band, 1744) < 0.16
        if d < reach and ring % 4.2 < 1.05 and not torn:
            return [*tint(WEB_SILK, 0.7 + hash_(x, y, 1745) * 0.2), 255]
        return (0, 0, 0, 0)

    return build(px)


def web_corner():
    """A web filling one corner of its sheet, at x = 0 and the last row (a cube's side face shows that at
    its top, toward +Z): spokes fanned from the corner, rings hung between them, matted at the root."""
    spokes = [0.02, 0.27, 0.5, 0.78, 1.02, 1.3, 1.55]

    def px(x, y):
        if x == 0 or y == SIZE - 1:
            return (0, 0, 0, 0)  # else the sheet's far edges, wrapping round, would show it again
        dx, dy = x - 0.5, SIZE - 1.5 - y
        d, a = math.hypot(dx, dy), math.atan2(dy, dx)
        near = min(range(7), key=lambda k: abs(a - spokes[k]))
        off = a - spokes[near]
        if abs(math.sin(off)) * d < 0.7 and d < 52 + hash_(near, 0, 1751) * 11:
            return [*tint(WEB_SILK, 0.85 + hash_(x, y, 1752) * 0.15), 255]
        if d < 15 and noise(x, y, 4, 1753) > 0.28:
            return [*tint(WEB_GAUZE, 0.75 + fbm(x, y, 1754) * 0.4), 255]
        sector = near if off >= 0 else near - 1
        ring = d * (1 + 0.14 * math.sin(min(abs(off) * 12, math.pi / 2)))
        band = int(ring // 6)
        if d < 50 and ring % 6 < 1.15 and hash_(sector, band, 1755) > 0.14:
            return [*tint(WEB_SILK, 0.7 + hash_(x, y, 1756) * 0.2), 255]
        return (0, 0, 0, 0)

    return build(px)


def web_rag():
    """Old silk hung in rags from its sheet's last row (the top of a cube's side face): matted gauze under
    the rope it hangs by, going to holes, then to threads of every length."""
    ends = [0.45 + hash_(x // 3, 0, 1761) * 0.55 for x in range(SIZE)]

    def px(x, y):
        down = (SIZE - 2 - y) / (SIZE - 2)
        if down > ends[x] or down < 0:  # its last row clear: the bottom edge would wrap round to it
            return (0, 0, 0, 0)
        if down < 0.04:
            return [*WEB_SILK, 255]
        if (x + rround(noise(x // 3, y, 16, 1762) * 2)) % 3 == 0 and hash_(x // 3, 1, 1763) > 0.2:
            return [*tint(WEB_SILK, 0.7 + hash_(x, y, 1764) * 0.25), 255]
        if noise(x, y, 8, 1765) * (1 - down) > 0.27:
            return [*tint(WEB_GAUZE, 0.7 + fbm(x, y, 1766) * 0.45), 255]
        if abs((y + 5 * math.sin(x * 0.2)) % 13) < 1 and down < ends[x] * 0.8:
            return [*tint(WEB_SILK, 0.75), 255]  # a thread across
        return (0, 0, 0, 0)

    return build(px)


def castle_slate():
    """The castle's roofs and its towers' caps: narrow slates of near-black blue in staggered courses,
    wet with rain, a faint grey sheen on each slate's lower edge."""

    def px(x, y):
        row = y // 6
        ox = (x + (3 if row % 2 else 0)) % 6
        dy = y % 6
        n = fbm(x, y, 1411)
        if ox == 0:
            return tint([16, 16, 22], 0.9 + n * 0.2)  # the joint between two slates
        if dy == 5:
            return tint([104, 108, 124], 0.8 + n * 0.2)  # the wet lower edge, catching the lightning
        k = 0.6 + hash_((x + (3 if row % 2 else 0)) // 6, row, 1412) * 0.26 + (n - 0.5) * 0.24
        return tint([50, 52, 64], k + (dy / 6) * 0.1)

    return build(px)


def castle_flags():
    """The castle's floors: long flags of dark stone laid in a running bond, worn hollow down their
    middles, black water standing in the gaps."""

    def px(x, y):
        row = y // 16
        xx = (x + (0 if row % 2 == 0 else 16)) % SIZE
        if y % 16 == 0 or xx % 32 == 0:
            return tint([16, 16, 20], 0.9 + noise(x, y, 4, 1421) * 0.2)  # the gap
        n = fbm(x, y, 1422)
        k = 0.66 + hash_(xx // 32, row, 1423) * 0.2 + (n - 0.5) * 0.28
        worn = 1 - abs((xx % 32) - 16) / 16
        return tint([92, 90, 96], k + worn * 0.06)

    return build(px)


def mountain_rock():
    """The Hollow Peak itself: black rock broken into big angular slabs, slick with rain, a little
    lighter on each slab's upper edge where the weather has worn it, black in the cracks between."""

    def px(x, y):
        n = fbm(x, y, 1431)
        jx = rround(noise(x, y, 16, 1432) * 10)
        sx, sy = (x + jx) // 21, (y + jx // 2) // 13
        ex, ey = (x + jx) % 21, (y + jx // 2) % 13
        if ex == 0 or ey == 0:
            return tint([18, 18, 22], 0.9 + n * 0.2)  # a crack between slabs
        k = 0.5 + hash_(sx, sy, 1433) * 0.22 + (n - 0.5) * 0.22
        if ey == 1:
            k += 0.12  # the worn upper edge
        return tint([82, 82, 90], k)

    return build(px)


def lab_stone():
    """The laboratory's walls, hewn out of the peak's black rock and faced with mortared rubble, sweating
    damp, stained green and rust-brown where the vats have leaked."""

    def px(x, y):
        n = fbm(x, y, 1441)
        cell = (x // 11 + (y // 9) * 7) % 5
        if x % 11 == 0 or y % 9 == 0:
            return tint([20, 22, 18], 0.9 + n * 0.2)  # the mortar
        c = tint([70, 72, 66], 0.6 + hash_(x // 11, y // 9, 1442) * 0.25 + (n - 0.5) * 0.25 + cell * 0.01)
        stain = noise(x, y, 16, 1443)
        if stain > 0.72:
            c = [rround(c[0] * 0.7), rround(c[1] * 1.15), rround(c[2] * 0.7)]  # a green leak
        elif stain < 0.22:
            c = [rround(c[0] * 1.15), rround(c[1] * 0.85), rround(c[2] * 0.7)]  # rust from the iron
        return c

    return build(px)


def lab_floor():
    """The laboratory's floor: square tiles of glazed white gone grey and cracked, a drain-gutter grid
    between them, and old dark stains no scrubbing took out."""

    def px(x, y):
        if x % 16 == 0 or y % 16 == 0:
            return tint([30, 30, 28], 0.9 + noise(x, y, 4, 1451) * 0.2)  # the grouting
        n = fbm(x, y, 1452)
        c = tint([150, 150, 140], 0.62 + hash_(x // 16, y // 16, 1453) * 0.18 + (n - 0.5) * 0.24)
        if noise(x, y, 8, 1454) > 0.8:
            c = [rround(c[0] * 0.55), rround(c[1] * 0.3), rround(c[2] * 0.3)]  # an old stain
        if hash_(x, y, 1455) > 0.985:
            c = tint(c, 0.5)  # a crack
        return c

    return build(px)
