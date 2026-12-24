"""Runtime state of one loaded map: GPU meshes, props, enemies and projectiles."""

import math
import random
from dataclasses import dataclass, field

from ashen_vault import map_path
from ashen_vault.ai.enemy import (
    ASH_SPREAD_BURST,
    ASH_SPREAD_GATHER,
    ASHFALL_RADIUS,
    BEAST_RAKE_ARC,
    BEAST_RAKE_REACH,
    BURROW_RADIUS,
    CRADLE_RADIUS,
    EMBRACE_REACH,
    EXHALE_CONE,
    EXHALE_REACH,
    GRASP_SWEEP_REACH,
    LEAPS,
    MOVES,
    PILLAR_RADIUS,
    PILLAR_REACH,
    QUAKE_RADIUS,
    QUAKE_SAFE,
    SKY_REND_RADIUS,
    SLAB_REACH,
    SLAM_RADIUS,
    SQUEAL_RADIUS,
    STATUE_BURST,
    TOLL_RADIUS,
    WHIRLWIND_REACH,
    Enemy,
    ash_rise,
)
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.ai.spawns import spawn_enemies
from ashen_vault.player import ailments, remnant
from ashen_vault.player.player import Player
from ashen_vault.player.spells import Spells
from ashen_vault.util import rround
from ashen_vault.world import (
    castle_puzzles,
    ceiling_roots,
    collision,
    crenels,
    crows,
    doors,
    earth_dressing,
    edition,
    elements,
    gibbets,
    gorge,
    gorge_dressing,
    hints,
    loot,
    ramparts,
    regions,
    relics,
    routes,
    seals,
    shots,
    terrain,
    vault,
    villagers,
    wall_cracks,
    winches,
)
from ashen_vault.world.arena import Arena, flood
from ashen_vault.world.ash import AshCloud
from ashen_vault.world.hazards import (
    CrumbleFloor,
    DustDevil,
    Eruption,
    FlameJet,
    MagmaVent,
    Pendulum,
    Shockwave,
    SpikeTrap,
)
from ashen_vault.world.map_loader import MapLoader
from ashen_vault.world.tile_map import FLUSH_SEAT, SEAT_DEPTH, TileMap


def _faces_along(a, b):
    """Whether two yaws point the same way."""
    return math.cos(a - b) > 0.99


@dataclass(eq=False)
class Prop:
    kind: str
    x: float
    z: float
    y: float
    tx: int
    tz: int
    props: dict
    key: str
    yaw: float = 0.0
    open_t: float = 0.0
    axis: str | None = None
    wall: bool = False  # hung on the wall behind it (at local -X)
    goal: float = 0.0  # the open_t a house door is swinging toward (0 shut, 1 open)
    break_t: float = 1.0  # a smashed container's pieces flying out (0 the blow) and settling (1)
    opened_from: str | None = None  # the side ("n", "s", "e", "w") a door was opened from (`doors.py`)
    beam: gibbets.Beam | None = None  # a cage under open sky hangs from it (`gibbets.beam`), else its chain


@dataclass(eq=False)
class Projectile:
    x: float
    y: float
    z: float
    dx: float
    dz: float
    life: float
    damage: int
    hostile: bool
    rgb: tuple
    source: str = ""
    # "web": slows whoever it hits; "venom": poisons it; "flame": kindles cold fires it passes;
    # "flare": a spark of Pyre's fire that only shows; "thunder": a lightning spear; "mote": an arcane
    # spark; "arrow": an iron bowman's arrow; "thorn": a barbed thorn (a Snare Bloom's, or Thornlash's
    # Thorn Volley, which poisons what it strikes).
    effect: str | None = None
    dy: float = 0.0  # climb (or drop) per second: spells follow the view up and down
    homing: bool = False  # steers itself toward the nearest foe it can see (Arcane Motes)
    inflicts: tuple = ()  # a foe's shot: the ailments it builds in you (`EnemyType.inflicts`)
    # A piercing shot (the Moonless Tachi's Pale Crescent, effect "crescent") cuts through the foes it
    # meets instead of stopping at the first, each only once (`hit_ids`), and only a wall ends it.
    pierce: bool = False
    hit_ids: set = field(default_factory=set)
    width: float = 0.0  # metres across: a wide shot strikes a body this far to either side of its path


@dataclass(eq=False)
class HookDrag:
    """A gaoler's hooked chain reeling you in: over DRAG_TIME you are hauled `pull` metres along (dx, dz)
    toward him, fast as the chain bites and slowing as you come in, rather than all at once."""

    enemy: object
    dx: float  # unit direction toward the thrower
    dz: float
    pull: float  # metres the whole haul carries you, at most
    age: float = 0.0
    done: float = 0.0  # metres hauled so far
    DRAG_TIME = 0.5  # seconds the haul takes

    def share(self, age):
        """How much of the haul is done `age` seconds in: the chain snaps taut and yanks, easing off."""
        u = min(age / self.DRAG_TIME, 1.0)
        return 1.0 - (1.0 - u) ** 2


@dataclass(eq=False)
class Gout:
    """Pyre's gout of fire, only for show: from your hand along where you aimed, it rushes out to
    its full reach, roils there, then gutters."""

    x: float
    y: float
    z: float
    dx: float  # unit direction it was breathed in
    dy: float
    dz: float
    reach: float
    age: float = 0.0
    style: str = "fire"  # or "ash": the Sexton's breath of grave dust
    LIFE = 0.45  # seconds it burns
    RUSH = 0.12  # seconds its front takes to reach full length
    PUFFS = 9  # balls of flame along its length
    START = 0.8  # metres out from your eyes where the first one burns, clear of the view

    @property
    def alive(self):
        return self.age < self.LIFE

    def puffs(self):
        """(x, y, z, size, heat) of each ball of flame out to the front: they swell with distance and
        shrink as it gutters; `heat` runs from 1 (white-hot, at your hand) to 0 (the red front)."""
        front = self.reach * min(self.age / self.RUSH, 1.0)
        fade = 1.0 - max(0.0, (self.age / self.LIFE - 0.5) / 0.5)
        out = []
        for i in range(self.PUFFS):
            d = self.START + i / (self.PUFFS - 1) * (self.reach - self.START)
            if d > front:
                break
            k = d / self.reach
            rise = 0.25 * k * k + 0.6 * self.age * k  # heat lifts the far end
            size = (0.3 + 1.05 * k) * fade
            out.append((self.x + self.dx * d, self.y + self.dy * d + rise, self.z + self.dz * d, size, 1 - k))
        return out


INTERACT_RANGE = 2.6
# Props you reach from further away: the Silent Bell hangs in the middle of a plinth you can't climb.
INTERACT_REACH = {"silent_bell": 3.8}
# Metres a prop may stand above or below your feet and still be in reach: no taking the Argent Sigil off
# Lyra's altar from the bailey under the bridge it stands on.
INTERACT_RISE = 2.0
WEB_TIME = 2.5  # seconds a web shot slows you
WEB_BURN_RATE = 0.45  # a web wall that fire has caught burns away over 1 / this many seconds
THORN_SENSE = 3.4  # metres at which thorn plants bristle as you approach
FALL_MESSAGES = {
    "river": "The river drags you under and casts you back ashore.",
}
FALL_DEATH = "You fall to your death."
DROP_MESSAGE = "You step off into empty air, and fall!"  # an edge over a lethal drop
# Going over a chasm's brink, keyed by its `fall=` (the legend's); a chasm without one says nothing.
PLUNGE_MESSAGES = {
    "gorge": "You fall from the mountain into the gorge, and the storm swallows your cry.",
    "river": "You fall into the Greenwater's gorge, and the river bears you away.",
}
# Going into deep water, and dying in it, keyed by the water's `drown=` (the legend's; "sea" if unset).
DROWN_MESSAGES = {
    "sea": "You plunge into the sea, and it will not let you go.",
    "mire": "You step into a sink-hole, and the mire sucks you under.",
}
DROWN_DEATHS = {
    "sea": "The sea drags you under.",
    "mire": "The mire closes over you.",
}
HAZARD_MESSAGES = {
    "landed": "You land hard.",
    "logs_first": "A rotten rope snaps above, and the woodpile starts to roll!",
    "logs_last": "The last log tumbles down. The woodpile is spent.",
    "spores": "Choking spores fill your lungs.",
    "lift_unlocked": "The lift's chain grinds free. It will answer from either end now.",
}
LIFT_LOCKED = "It won't budge. The lift is fastened from the other end."
# A lift with no chain says it otherwise when its first ride frees it (by `Platform.model`).
LIFT_FREED = {"rune": "The lift's glyphs wake to the teal light. It will answer from either end now."}
PRISON_SIGIL = (21, 4)  # where the Ember Sigil lies in the Warden's Hall once its Executioner has fallen
# Lifts that a lever unchained in older saves (before they were freed by riding them).
LEGACY_LIFT_LEVERS = {
    ("cinderhold", 19, 24): "smelt_lift",
}

# Props that fill their whole tile: nothing walks or flies through them.
BLOCKING_PROPS = (
    "ward_crystal",
    "fen_beacon",
    "dead_cypress",
    "huge_rotten_tree",
    "energy_core",
    "well",
    "save_statue",
    "npc",
    "iron_maiden",
    "altar",
    "table",
    "rack",
    "rubble",
    "frog_idol",
    "pillar",
    "sarcophagus",
    "headsman_block",
    "bonfire",
    "giant_mushroom",
    "anvil",
    "chimney",
    "gargoyle_statue",
    "forge_hearth",
    "quench_trough",
    "crucible",
    "impaler",
    "pew",
    "bed",
    "cupboard",
    "fence",
    "lamp_post",
    "banner_pole",
    "fountain",
    "tree",
    "bench",
    "hand_cart",
    "hay_wagon",
    "cargo",
    "flying_buttress",
    "gravestone",
    "cemetery_gate",
    "mourning_statue",
    "grave_railing",
    "forge_bellows",
    "grindstone",
    "town_statue",
    "forge_statue",
    "ore_cart",
    "armor_stand",
    "katana_stand",
    "bookcase",
    "drawers",
    "moon_lamp",
    "veiled_statue",
    "silver_tree",
    "moon_crystal",
    "old_idol",
    "lyra_statue",
    *("candelabra", "gate_statue", "vat", "dissecting_table", "specimen_cage", "lab_bench", "telescope"),
    "lighthouse",
    "windmill",
    "market_stall",
    "net_rack",
    "wreck",
    "fallen_watchtower",
    "rotten_palisade",
)
# Ways to another map that fill their tile, so you take them by facing them and interacting: the well
# and the gaol's grate in Harrowmere's plaza, and the iron stair up out of the prison (which fills the
# tile behind it too: `iron_stair_footprint`).
BLOCKING_EXITS = ("well", "gaol_grate", "iron_stair")
# How high a low blocking prop reaches above its floor, in metres: a shot flying higher passes over it
# (a bolt over a table, a casket or a barrel). Anything not listed stands full height.
PROP_TOP = {
    "table": 0.85,
    "altar": 1.1,
    "rubble": 0.5,
    "frog_idol": 1.0,
    "sarcophagus": 0.9,
    "gravestone": 1.1,
    "grave_railing": 1.15,
    "headsman_block": 0.7,
    "anvil": 0.95,
    "gargoyle_statue": 2.2,
    "quench_trough": 0.65,
    "crucible": 1.1,
    "pew": 1.3,
    "bed": 0.9,
    "fence": 1.1,
    "rack": 1.5,
    "barrel": 1.1,
    "crate": 1.5,  # sometimes a second crate stands on the first
    "urn": 0.85,
    "cocoon": 0.95,
    "bench": 0.55,
    "hand_cart": 1.2,
    "hay_wagon": 1.8,
    "cargo": 1.2,
    "ore_cart": 1.2,
    "forge_bellows": 1.1,
    "grindstone": 1.2,
    "katana_stand": 1.2,
    "drawers": 1.05,
    "old_idol": 2.6,
    "lab_bench": 1.0,
    "dissecting_table": 0.95,
    "vat": 1.6,
    "gate_statue": 3.0,
}
# Props that block only until they are broken or revealed.
BREAKABLE_PROPS = ("barrel", "crate", "urn", "cocoon", "secret_wall")
# Containers among the breakables: smashing one may spill a little loot.
SPILLING_PROPS = ("barrel", "crate", "urn", "cocoon")
# Props that hang on a wall when they stand beside one.
WALL_PROPS = (
    "torch",
    "banner",
    "shackles",
    "rack",
    "lever",
    "cobweb",
    "skull_niche",
    "wall_roots",
    "ground_roots",
    "winch",
    "shelf_fungus",
    "shelf",
    "hearth",
    "window",
    "barred_window",
    "tool_rack",
    "great_window",
    "crest_plaque",
    "shutters",
    "balcony",
    "jetty",
    "pentice",
    "outside_stair",
    "stained_window",
    "rose_window",
    "flying_buttress",
    "shop_sign",
    "weapon_rack",
    "drain_pipe",
    "sluice_wheel",
    "outfall_grate",
    "moon_window",
    "moon_great_window",
    "moon_oriel",
    "prisoner_remains",
    "watchman_remains",
    "gaoler_remains",
    "skeleton",
    "hand_rack",
)
# Props drawn as far as the fog lets you see, however far that is: they make a skyline.
LANDMARKS = (
    "spire",
    "keep",
    "bastion",
    "smokestack",
    "gatehouse",
    "lavafall",
    "battlement",
    "great_window",
    "roof",
    "silent_bell",
    "cathedral_spire",
    "cathedral_tower",
    "chapel_tower",
    "banner_pole",
    "roof_turret",
    "wall_tower",
    "rampart_bay",
    "crenels",
    "crenel_corner",
    "jetty",
    "dormer",
    "street_arch",
    "moon_spire",
    "moon_roof",
    "moon_portal",
    "moon_stair",
    "cathedral_portal",
    "grand_stair",
    "sunken_tower",
    "sun_shaft",
    "waterfall",
    "wall_crack",
    "castle_tower",
    "hollow_peak",
    "anatomy_dome",
    "moon_townhouse",
    "moon_tower",
    "gorge_buttress",
    "moon_oriel",
    "distant_city",
    "wall_buttress",
    "slag_runnel",
    "gibbet_cages",
    "chimney_cluster",
    "lighthouse",
    "windmill",
    "house_chimney",
    "wreck",
    "runoff_sluice",
)
# Props that never move, open, break or flicker: they are baked once into world-space batches
# (`render/prop_bake.py`) instead of being drawn part by part every frame. A prop drawn with the time
# `t`, or one whose look follows its state, must not be listed (`tests/test_prop_bake.py`).
STATIC_PROPS = frozenset(
    {
        *("roof", "cathedral_spire", "cathedral_tower", "chapel_tower", "flying_buttress", "door_arch"),
        "stone_vault",
        "shutters",
        *("balcony", "window", "stained_window", "rose_window", "crest_plaque", "pew", "shelf"),
        *("bed", "cupboard", "fence", "bench", "hand_cart", "hay_wagon", "cargo", "tree"),
        *("gargoyle_statue", "pillar", "sarcophagus", "headsman_block", "rack", "rubble", "scree", "bones"),
        *(
            "shackles",
            "cobweb",
            "mushrooms",
            "ground_roots",
            "slag_heap",
            "ingot_pile",
            "gatehouse",
            "bastion",
        ),
        *("gravestone", "open_grave", "cemetery_gate", "mourning_statue", "grave_railing"),
        *("shop_sign", "forge_bellows", "grindstone", "town_statue", "forge_statue", "ore_cart"),
        *("roof_turret", "wall_tower", "rampart_bay", "crenels", "crenel_corner"),
        *("jetty", "dormer", "pentice", "outside_stair", "street_arch"),
        *("cathedral_portal", "grand_stair", "stair_flight", "nave_runner"),
        *("weapon_rack", "armor_stand", "katana_stand", "bookcase", "drawers"),
        *("sluice_wheel", "outfall_grate", "rat_nest", "inkcaps", "sump_caps"),
        *(
            "moon_lamp",
            "veiled_statue",
            "silver_tree",
            "moon_window",
            "moon_great_window",
            "moon_spire",
            "moon_roof",
            "moon_portal",
            "moon_stair",
            "moon_crystal",
            "hanging_crystal",
            "crystal_arch",
            "dead_cypress",
            "huge_rotten_tree",
            "fen_reeds",
            "grass_tuft",
            "sunken_hut",
            "stilt_posts",
        ),
        *("prisoner_remains", "watchman_remains", "old_idol", "sunken_tower", "lyra_statue"),
        *("gaoler_remains", "skeleton", "carcass"),
        *("castle_tower", "hollow_peak", "anatomy_dome", "gate_statue", "dissecting_table"),
        *("specimen_cage", "hand_rack", "lab_bench", "telescope"),
        *("moon_townhouse", "moon_tower", "gorge_buttress", "moon_oriel", "distant_city"),
        *("wall_buttress", "slag_runnel", "gibbet_cages"),
        *("lighthouse", "market_stall", "washing_line", "net_rack", "wreck", "town_debris"),
        *("fallen_watchtower", "rotten_palisade"),
        "wall_crack",
        "ceiling_roots",
        "ash_mound",
        "spire",
    }
)
# How far up its wall a hung town prop is set, in metres, unless its entity says `rise=`.
RISE = {"rose_window": "6", "crest_plaque": "3", "shutters": "1.7", "balcony": "3.6", "jetty": "3"}
# Props that turn to face into the room.
FACING_PROPS = (
    *("chest", "altar", "table", "bed", "cupboard", "gargoyle_statue", "forge_hearth"),
    *("bench", "hand_cart", "hay_wagon", "mourning_statue", "forge_bellows", "town_statue", "forge_statue"),
    *("ore_cart", "armor_stand", "katana_stand", "bookcase", "drawers", "old_idol", "lyra_statue"),
    *("lab_bench", "dissecting_table", "gate_statue"),
)
# Ways through a wall that its rampart bays keep clear of (`World._dress_ramparts`).
RAMPART_GATES = ("exit", "cemetery_gate", "door", "gate", "door_arch", "moon_portal", "cathedral_portal")
# What the cracks down a cavern's walls keep two tiles clear of (`World._dress_cracks`), besides gates.
CRACK_CLEAR = ("lift", "secret_wall", "waterfall", "lavafall")
# Wall props hung high on a great wall that the cracks keep clear of only on their own tile, so the bays
# between a row of them still crack (the Cinderhold's great windows over the moat).
CRACK_SNUG = ("great_window",)
# Pieces built down a wall's face from the wall's own tile (the fen's runoff sluices): the rampart bays and
# the cracks keep clear of them and of the tiles round them.
WALL_FACE_PROPS = ("runoff_sluice",)
# Herran's Castle's dressing (`render/castle_props.py`), joined to the tables above in this one block:
# its great walls' buttresses, its windows, banners, standards and tapestries, charts, specimen jars,
# trolleys, the hung dead, chains, broken statues and the storm's rubble. All are baked.
CASTLE_DRESSING = (
    *("castle_buttress", "castle_window", "hand_banner", "hand_standard", "anatomy_chart", "specimen_jars"),
    *("surgical_trolley", "hung_cadaver", "wall_chains", "broken_statue", "breach_rubble", "castle_bench"),
)
BLOCKING_PROPS = (*BLOCKING_PROPS, "surgical_trolley", "hung_cadaver", "broken_statue", "castle_bench")
PROP_TOP = {**PROP_TOP, "surgical_trolley": 1.05, "broken_statue": 1.3, "castle_bench": 0.55}
WALL_PROPS = (*WALL_PROPS, "castle_window", "hand_banner", "anatomy_chart", "specimen_jars", "hung_cadaver")
WALL_PROPS = (*WALL_PROPS, "wall_chains")
LANDMARKS = (*LANDMARKS, "castle_buttress")
STATIC_PROPS = STATIC_PROPS | frozenset(CASTLE_DRESSING)
FACING_PROPS = (*FACING_PROPS, "surgical_trolley", "broken_statue", "castle_bench")
# Harrowmere's darker corners (`render/town_models.py`): the faithful's altar at the founder's feet, the
# torches planted round the gaol yard, its whipping post and the dead tree burning by the east gate. Only
# the post never flickers, so only it is baked.
TOWN_DARK = ("founder_altar", "ground_torch", "chain_post", "burning_tree")
BLOCKING_PROPS = (*BLOCKING_PROPS, *TOWN_DARK)
PROP_TOP = {**PROP_TOP, "founder_altar": 1.1}
FACING_PROPS = (*FACING_PROPS, "founder_altar")
LANDMARKS = (*LANDMARKS, "burning_tree")
STATIC_PROPS = STATIC_PROPS | frozenset({"chain_post"})
# The Green Trail out of Harrowmere's east gate: the milestones along it (`render/town_models.py`; the
# hedgerow's waystone is a `milestone carved`, facing the path) and the snare blooms long dead on the
# far bank of its ford (`models.withered_bloom`), decor that never wakes. Both stand in their tiles and
# are baked.
# The Verdant Hollow's trees past the grid's edges, along its open gorge (`world/gorge.py`): baked, and
# drawn as far as the eye can see, so the forest runs on beside the river into the fog.
FAR_TREE = "far_tree"
LANDMARKS = (*LANDMARKS, FAR_TREE)
STATIC_PROPS = STATIC_PROPS | frozenset({FAR_TREE})
# The chimney over a hearth that has one (`hearth chimney=<style>`): its stack over the roof, baked
# and seen from afar, its smoke drawn live (its breast, indoors, is drawn with the hearth).
CHIMNEY = "chimney_stack"
LANDMARKS = (*LANDMARKS, CHIMNEY)
STATIC_PROPS = STATIC_PROPS | frozenset({CHIMNEY})
# The stump of an older bridge's pier behind the Reed Islet's chest, standing on its wall: baked.
STATIC_PROPS = STATIC_PROPS | frozenset({"broken_pier"})
# The old road from the Old Span to Luciana's Castle: the cast-stone and iron fence along it, whose hedge
# fills the rest of its tile, and what has broken up its paving. Both are baked.
BLOCKING_PROPS = (*BLOCKING_PROPS, "noble_fence")
PROP_TOP = {**PROP_TOP, "noble_fence": 1.2}
FACING_PROPS = (*FACING_PROPS, "noble_fence")
STATIC_PROPS = STATIC_PROPS | frozenset({"noble_fence", "paving_growth"})
# The cracks, stones, roots and clods in walls of bare earth (`world/earth_dressing.py`): baked.
STATIC_PROPS = STATIC_PROPS | frozenset({"earth_face"})
# What grows on that gorge's cliffs (`world/gorge_dressing.py`): baked.
STATIC_PROPS = STATIC_PROPS | frozenset({"cliff_growth"})
GREEN_TRAIL = ("milestone", "withered_bloom")
BLOCKING_PROPS = (*BLOCKING_PROPS, *GREEN_TRAIL)
PROP_TOP = {**PROP_TOP, "milestone": 1.5, "withered_bloom": 1.3}
FACING_PROPS = (*FACING_PROPS, "milestone")
STATIC_PROPS = STATIC_PROPS | frozenset(GREEN_TRAIL)
# Luciana's Castle (`render/loom_models.py`, `loom_dressing.py`, `loom_chambers.py`), in this one block:
# its towers, pictures, furniture and its guests in silk, the dead garden, the laboratory's tubes and shelf
# of moss, the sewing hall's gowns and cloth (`loom_workrooms.py`), the chapel's little altar, and the pieces
# of its puzzles (`castle_puzzles`), which are drawn live.
LOOM_DRESSING = (
    *("loom_tower", "rose_bed", "dry_fountain", "web_span", "silk_guest", "silk_watchman", "great_loom"),
    *("great_painting", "banquet_table", "curtain_bay", "gallery_painting", "little_portraits"),
    *("noble_bed", "bed_bench", "royal_carpet", "dressing_table", "noble_wardrobe", "moss_shelf"),
    *("specimen_tube", "pinned_spider", "gown_stand", "dress_form", "spinning_wheel", "cutting_table"),
    *("cloth_shelves", "lyra_shrine", "chandelier"),
)
LOOM_PUZZLES = ("silk_strand", "counterweight", "brood_sack", "royal_portrait")
BLOCKING_PROPS = (
    *BLOCKING_PROPS,
    "dry_fountain",
    "silk_guest",
    "silk_watchman",
    "great_loom",
    "counterweight",
    "banquet_table",
    *("noble_bed", "bed_bench", "dressing_table", "noble_wardrobe"),
    *("specimen_tube", "gown_stand", "dress_form", "spinning_wheel", "cutting_table", "lyra_shrine"),
)
PROP_TOP = {
    **PROP_TOP,
    **{"dry_fountain": 1.0, "silk_guest": 1.4, "silk_watchman": 1.4, "great_loom": 2.2, "counterweight": 0.7},
    **{"banquet_table": 0.95, "bed_bench": 0.65, "spinning_wheel": 1.3, "cutting_table": 0.95},
}
WALL_PROPS = (*WALL_PROPS, "silk_strand", "royal_portrait", "great_painting", "gallery_painting")
WALL_PROPS = (*WALL_PROPS, "little_portraits", "moss_shelf", "pinned_spider", "cloth_shelves")
FACING_PROPS = (*FACING_PROPS, "silk_guest", "silk_watchman", "great_loom", "noble_bed", "bed_bench")
FACING_PROPS = (
    *FACING_PROPS,
    "dressing_table",
    "noble_wardrobe",
    "specimen_tube",
    "gown_stand",
    "dress_form",
)
FACING_PROPS = (*FACING_PROPS, "spinning_wheel", "cutting_table", "lyra_shrine")
LANDMARKS = (*LANDMARKS, "loom_tower", "curtain_bay")
STATIC_PROPS = STATIC_PROPS | frozenset(LOOM_DRESSING)
# Its servants' wing (`render/loom_quarters.py`), with the castle's own plain table and chair, and the
# furniture of the Hollow's earthen houses (`render/verdant_models.py`). All are baked; a table's candle is
# drawn live (`world_view.LIVE_PARTS`).
QUARTERS_FLOOR = ("loom_table", "loom_chair", "servant_bed", "servant_drawers", "servant_trunk", "wash_stand")
QUARTERS_WALL = ("peg_rail", "bell_board")
HOLLOW_FURNITURE = ("hollow_table", "hollow_chair")
BLOCKING_PROPS = (*BLOCKING_PROPS, *QUARTERS_FLOOR, *HOLLOW_FURNITURE)
FACING_PROPS = (*FACING_PROPS, *QUARTERS_FLOOR, *HOLLOW_FURNITURE)
WALL_PROPS = (*WALL_PROPS, *QUARTERS_WALL, "hollow_shelf")
STATIC_PROPS = STATIC_PROPS | {*QUARTERS_FLOOR, *QUARTERS_WALL, *HOLLOW_FURNITURE, "hollow_shelf"}
PROP_TOP = {
    **PROP_TOP,
    **{"loom_table": 0.85, "loom_chair": 1.05, "servant_bed": 0.95, "servant_drawers": 1.1},
    **{"servant_trunk": 1.0, "wash_stand": 1.0, "hollow_table": 0.85, "hollow_chair": 1.1},
}
# The servants' corridor, as they left it: the bench at its end, the rag runner down it (`length=` tiles
# toward local -X from its tile, as a `nave_runner`) and what hangs on its walls. All are baked.
CORRIDOR_WALL = ("sampler", "rota_board", "broom_corner")
BLOCKING_PROPS = (*BLOCKING_PROPS, "boot_bench")
FACING_PROPS = (*FACING_PROPS, "boot_bench")
WALL_PROPS = (*WALL_PROPS, *CORRIDOR_WALL)
STATIC_PROPS = STATIC_PROPS | {"boot_bench", "rag_runner", *CORRIDOR_WALL}
PROP_TOP = {**PROP_TOP, "boot_bench": 0.5}
# The watch's hoard in the House's cellar (`render/verdant_models.py`): heaps, a chest and sacks of what it
# carried off from Luciana's Castle, which fill their tiles, and coin strewn where you walk. Both are baked.
BLOCKING_PROPS = (*BLOCKING_PROPS, "treasure_hoard")
FACING_PROPS = (*FACING_PROPS, "treasure_hoard")
STATIC_PROPS = STATIC_PROPS | {"treasure_hoard", "spilt_coins"}
PROP_TOP = {**PROP_TOP, "treasure_hoard": 0.6}
# The Cemetery of Ashes' ambience (`render/cemetery_models.py`): the iron lanterns on posts along its
# sunken lane, whose posts block their tiles and whose bodies are baked while the flame in each is drawn
# live (`world_view.LIVE_PARTS`), and the round turrets crowning the corners of the Sexton's yard
# (`world/crenels.py`). Its crows (`world/crows.py`) and ground fog (`world/ground_fog.py`) are no props.
CEMETERY_AMBIENCE = ("grave_lantern", "corner_turret")
BLOCKING_PROPS = (*BLOCKING_PROPS, "grave_lantern")
FACING_PROPS = (*FACING_PROPS, "grave_lantern")
LANDMARKS = (*LANDMARKS, "corner_turret")
STATIC_PROPS = STATIC_PROPS | frozenset(CEMETERY_AMBIENCE)
# Markers laid out by the map's dressing rather than spawned where they stand: a crow perches on the
# wall beside its marker, and a turret is seated in its corner.
DRESSING_MARKERS = (crows.CROW, crenels.TURRET)
# Harrowmere's buildings, furniture and street dressing (`render/town_models.py`).
TOWN_PROPS = (
    "rampart_bay",
    "roof",
    "silent_bell",
    "cathedral_spire",
    "pew",
    "window",
    "bed",
    "cupboard",
    "shelf",
    "hearth",
    "fence",
    "lamp_post",
    "boat",
    "banner_pole",
    "crest_plaque",
    "shutters",
    "balcony",
    "door_arch",
    "cathedral_tower",
    "chapel_tower",
    "stone_vault",
    "flying_buttress",
    "stained_window",
    "rose_window",
    "fountain",
    "bench",
    "hand_cart",
    "hay_wagon",
    "cargo",
    "town_statue",
    "shop_sign",
    "forge_bellows",
    "grindstone",
    "roof_turret",
    "wall_tower",
    "house_door",
    "weapon_rack",
    "armor_stand",
    "katana_stand",
    "bookcase",
    "drawers",
    "cathedral_portal",
    "grand_stair",
    "stair_flight",
    "nave_runner",
    "jetty",
    "dormer",
    "pentice",
    "outside_stair",
    "street_arch",
)
ANVIL_SOUND = (0.35, 14.0)
WINGS_SOUND = (
    0.5,
    18.0,
)  # (volume, metres to silence) of a crow clattering up into the air  # (volume, metres to silence) of the smith's hammer on his anvil
HAZARD_KINDS = ("spikes", "pendulum", "crumble", "flame_jet", "magma_vent")
FALL_DAMAGE = 25
FALL_DEPTH = 1.5  # metres below the pit's rim before a fall counts
LAVA_SHARE = 0.35  # share of your max HP a dip in lava burns away
BREAK_TIME = 0.6  # seconds a smashed container's pieces take to fly out and settle
SWING_HEIGHT = 2.4  # metres over your feet a swing reaches: a flyer above it is out of reach
RIFT_GOLD = (255, 226, 150)  # a rift lance: daylight from the vault's rift
BELL_PALE = (236, 222, 170)  # the motes of a Bellward's toll
BELL_MOTES = 16
BELL_RING_TIME = 0.45  # seconds the toll's ring takes to reach its edge
MORTAR_TEAL = (70, 235, 190)  # the mortar-light a sexton's staff flares with as it tolls
TOLL_RING_TIME = 0.9  # seconds a sexton's ring of mortar-light takes to run out to TOLL_RADIUS
SECRET_FALL_RATE = 0.7  # per second: a struck fake wall sears and crumbles over about 1.4 s
OPEN_RATE = 0.8  # per second: how fast doors, lids and levers swing
HOUSE_DOOR_RATE = 1.7  # per second: a house door swings open or shut in about 0.6 s
REACH_BELOW = 1.2  # metres below a foe's feet its blows still reach (down off the brink of a landing)
REACH_ABOVE = 1.6  # metres above them; a tall foe reaches higher (World.level_with)
FIRE_ABOVE = 2.5  # metres above the floor a column of fire bursting up from it still catches you
FOE_DAMAGE = 1.5  # every blow, shot and spell a foe lands on you hits this much harder
LAVA_MIN = 20
MOTE_SIGHT = 14.0  # metres an arcane mote looks for a foe to steer toward
BREATH_STEP = 1.2  # metres between the fire circles of a gargoyle's breath
BREATH_PAST = 2.5  # metres the breath rakes on past where you stand
GRASP_STEP = 1.1  # metres between the hands of the Sexton's grasping ash
GRASP_PAST = 2.0  # metres the line runs on past where you stand
GRASP_HOLD = 1.6  # seconds a hand that catches you holds you (slowed, as by silk)
KNELL_SHOTS = 10  # embers in each ring of the Sexton's knell
KNELL_SPEED = 5.0
# What wounds you when an eruption of each style catches you (fire otherwise).
ERUPTION_SOURCES = {
    "hands": "The grasping ash",
    "moon": "The moonlight",
    "filth": "The filth",
    "core": "The mortar-light",
    "boulder": "The hurled boulder",
    "sun": "The sunlight",
    "grafts": "The grafted hands",
    "elixir": "Herran's elixir",
}
SQUEAL_STAGGER = 1.2  # seconds Mother Gnawl's squeal leaves you stumbling
BURROW_ROT = (("rot", 25),)  # rot the filth Mother Gnawl bursts up through builds in you
BURST_RING = 1.4  # metres from where she bursts up to each spout of filth round her
BURST_SPOUTS = 6
ELIXIR_RADIUS = 1.5  # metres Herran's flask splashes out where it bursts
ELIXIR_WARN = 1.1  # seconds its flight lasts, the ring glowing where it will land
ELIXIR_TOXIC = 45  # toxic its splash builds in you
ELIXIR_HIGH = 4.4  # metres over his feet he lobs it from, a hand held high
RAKE_BLEED = (("bleed", 40),)  # what the beast's claws build in you: deeper than his other blows
CAGE_HANDS = 8  # hands in the ring his cage bursts up in round you, but for the gap on your far side
CAGE_RADIUS = 2.4  # metres out from where you stood
CAGE_WARN = 0.75  # seconds its ring glows before the hands burst up
CAGE_CLOSE = 0.5  # seconds later the hands inside it burst up where you stood
CAGE_HEART = 1.5  # metres round where you stood that those catch you
VOLLEY_SPREAD = 2.6  # metres either side of you (and beyond you) the flasks of his volley land
VOLLEY_STAGGER = 0.28  # seconds between one flask's landing and the next
CRADLE_LINE = 3  # grafted hands that run on toward you from where his clasped arms strike
SHIELD_SHOVE = 2.4  # metres the Bulwark's charge throws you back along its way
RAMPART_FAN = 0.38  # radians between the three faults of fire its rampart splits toward you
RAMPART_LENGTH = 10.0  # metres they run out to, at most
EMBRACE_HOLD = 1.4  # seconds his embrace leaves you held (slowed, as by silk)
ENGULF_GLOOM = 2.5  # seconds the dark of the Pall's insides stays on your eyes after it lets you go
ENGULF_DARK = 0.85  # how dark it gets, as on a `dark=` tile
LANCE_SPEED = 10.0  # m/s a lance of moon-frost flies
# The Keystone's mortar-light (World.slab_smash, core_beam, shard_rain, core_nova), all bursts of
# `Eruption` style "core".
SHARD_HIGH = 9.5  # metres over the floor the shards are torn loose, its fists raised overhead
SMASH_RADIUS = 2.2  # the burst where its slab comes down, and how little warning it gives
SMASH_WARN = 0.15
SMASH_SHARDS = 6  # shards scattered from it, bursting in a ring this far round where it landed
SMASH_SCATTER = 3.0
SHARD_RINGS = ((2.6, 4), (5.2, 6))  # (radius, shards) of each ring of the rain round where you stand
SHARD_STAGGER = 0.1  # seconds between one shard and the next, the last no later than SHARD_SPAN
SHARD_SPAN = 1.0
NOVA_RINGS = ((3.5, 8), (6.5, 12), (9.5, 16))  # (radius, bursts) of the rings of light round it
PILLAR_WARN = 0.2  # its fists raised high are the warning: where they land glows only a moment
FAULT_STEP = 1.3  # metres between the bursts of a fault of light split along the floor
FAULT_PAST = 3.0  # metres the fault runs on past where you stand
FAULT_RADIUS = 1.1
FAULT_WARN = 0.45  # seconds the whole fault glows before its first burst, at its feet
FAULT_RUN = 0.07  # seconds between one burst and the next, running out along it toward you
# Its boulder (World.hurl): heaved up overhead in both arms, then lobbed at where you stand. Its shadow
# glows on the floor while it flies; where it lands it crushes whoever is under it and bursts into
# shards of the light flung out round it.
BOULDER_HIGH = 9.6  # metres over the floor it is let go from, flung up and forward from over its head
BOULDER_AHEAD = 3.0  # and metres before it
BOULDER_FLIGHT = 1.3  # seconds in the air
BOULDER_ARC = 1.2  # metres its flight bows up: a low, heavy lob that stays in sight as it comes
BOULDER_RADIUS = 1.8
BOULDER_SHARDS = 8
BOULDER_SCATTER = 3.2  # metres round where it lands that its shards come down
BOULDER_SHARD_FLIGHT = 0.6  # seconds a shard flies before it bursts
# A boss fed by the energy core (`EnemyType.surge`) once the core is quenched: it starts the fight
# with only this share of its HP.
QUENCHED_HP = 0.85
NOVA_GAP = 0.45  # seconds between one ring and the next
LANCE_FAN = 0.22  # radians between the lances of a fan of three
LANCE_CHILL = 1.2  # seconds moon-frost numbs your legs (`Player.chill_t`: slowed, as by silk)
MOON_FROST = 30  # frost a shaft of moonlight builds in you (see player/ailments.py)
BLINK_BEHIND = 1.8  # metres behind you a blinker steps out of the moonlight
BLINK_MIST = 1.2  # metres the mist of a blink billows out
MOONBEAM_ASIDE = 2.4  # metres to either side of you the Duchess's second and third shafts fall
MOONFALL_RINGS = ((2.6, 6, 0.3), (4.8, 8, 0.6))  # (radius, shafts, delay) of each ring of the moonfall
SHED_COUNT = 2  # clots the Pall sloughs off at a time
SHED_MAX = 4  # it sheds no more while this many of them still crawl
ASH_CLOD = (150, 144, 138)  # the grey of a spadeful of grave ash
MAIDEN_CYCLE = 3.0  # seconds the iron maiden's door stays in motion after use
FROG_CROAK = 1.2  # seconds the stone frog's throat swells after a pat
FROG_GOLD = 33  # coins the frog coughs up the first time it is patted
# Turns that put a drawbridge model's hinge (its local -X edge) on the named side of its tile.
BRIDGE_RISING = "Deep in the gorge, stone grinds against stone."
BRIDGE_YAW = {"w": 0.0, "e": math.pi, "n": -math.pi / 2, "s": math.pi / 2}
BRIDGE_HINGE_DIR = {"w": (-1, 0), "e": (1, 0), "n": (0, -1), "s": (0, 1)}  # toward the bank it hangs from


def bridge_runs(entities):
    """(i, n) for every drawbridge tile: a run of drawbridge tiles in a line away from their hinge,
    sharing a lever and a hinge side, swings as one span `n` tiles long, and this tile is the `i`th
    from the hinge (0 beside the bank)."""
    tiles = {
        (s.tx, s.tz): (s.props.get("lever"), s.props.get("hinge")) for s in entities if s.kind == "bridge"
    }
    out = {}
    for (tx, tz), key in tiles.items():
        dx, dz = BRIDGE_HINGE_DIR.get(key[1], (-1, 0))
        i = 0
        while tiles.get((tx + dx * (i + 1), tz + dz * (i + 1))) == key:
            i += 1
        n = i + 1
        while tiles.get((tx - dx * (n - i), tz - dz * (n - i))) == key:
            n += 1
        out[tx, tz] = (i, n)
    return out


def gate_runs(entities):
    """(i, n) for every great gate tile (`gate model=great`): a row of them side by side, sharing a
    lever, is one portcullis `n` tiles wide under one gatehouse, and this tile is the `i`th from its
    west (or north) end. The row runs along x if a neighbour in x shares the lever, else along z."""
    tiles = {
        (s.tx, s.tz): s.props.get("lever")
        for s in entities
        if s.kind == "gate" and s.props.get("model") == "great"
    }
    out = {}
    for (tx, tz), lever in tiles.items():
        along_x = lever in (tiles.get((tx - 1, tz)), tiles.get((tx + 1, tz)))
        dx, dz = (1, 0) if along_x else (0, 1)
        i = 0
        while tiles.get((tx - dx * (i + 1), tz - dz * (i + 1))) == lever:
            i += 1
        n = i + 1
        while tiles.get((tx + dx * (n - i), tz + dz * (n - i))) == lever:
            n += 1
        out[tx, tz] = (i, n)
    return out


FOG_WALK_SPEED = 1.6  # m/s: you push through a boss's fog at a slow, steady walk (World.cross_fog)
# The Sallow Fen's beacons: smother every one sharing a `gate=` and the gates of that lever open.
BEACON_OUT = "The beacon's violet fire gutters and dies. ({n} of {of})"
BEACONS_ALL_OUT = "The last beacon dies. Far off, a gate grinds open."
HEARTH_LIT = "The hearth catches. Far off, thick silk draws tight. ({n} of {of})"
HEARTHS_ALL_LIT = "The last hearth catches. Somewhere the thick silk is burning."
SILK_TOO_THICK = "The silk is too thick to burn from here. Threads run off it into the dark."
DOOR_LOOSED = "The weight falls, and the bolt on the great door grinds back."
SACK_LOOSED = "The thread parts, and something soft drops and splits open."
CANDLE_LIT = "The candle takes the flame."
CANDLES_SNUFFED = "A cold draught. Every candle goes out."
CANDLES_ALL_LIT = "The last candle burns. Behind the wall, a latch lets go."
SACK_BROOD = 2  # Loom Brood in each sack a wrong strand drops
KINDLING = ("brazier", "bonfire")  # the fires a flame can set alight (`unlit` ones stand cold)
BOLT_LIGHTS = (*KINDLING, "silk_strand", "royal_portrait")  # what a flame bolt lights as it passes
FIRE_STOPS = ("door", "house_door", "secret_wall")  # shut, they keep fire in as a wall does
KINDLE_REACH = 1.2  # a flame bolt passing this close to a cold brazier sets it alight
SLAG_GOUTS = 8  # tongues of molten flame Slag Burst throws out around you
# The energy core (the mortar-light): while it burns it mends the golems it sustains; quenched, they
# crack easier.
CORE_SUSTAINS = frozenset({"stone_golem"})  # the foes a lit core mends and tethers
CORE_RADIUS = "16"  # metres it sustains them within, unless the map's `radius=` says otherwise
CORE_REGEN = 2.0  # HP a second it gives back to each golem it sustains
CORE_QUENCHED_MULT = 1.25  # what a blow on one of its golems deals once it is quenched
CORE_HUM = (0.22, 12.0, 2.6)  # its hum: base volume, metres at which it falls silent, seconds apart
CORE_BODY = 1.1  # metres its body reaches out from its centre at `scale=1`: the shards orbiting its heart


# Fire and lava sounds fade with distance: (base volume, metres at which they fall silent).
JET_SOUND = (0.3, 10.0)
LOB_SOUND = (0.25, 26.0)  # a soft warning from across the lava
BOMB_SOUND = (0.25, 14.0)  # a vent's bomb bursting where it lands
ERUPTION_SOUND = (0.6, 24.0)  # a boss's fire column
QUIET = 0.03  # a sound fainter than this is not played at all
HOME_MAP = "harrowmere"  # where Hearth Ash carries you
SHRINE_REACH = 3.0  # metres: a save made closer than this to a shrine is taken to have been made there


def beside_shrine(map_, x, z, yaw):
    """Where a saved player wakes: where they knelt, unless that is no longer beside a shrine (the map
    was rebuilt since), then on the first open tile beside the nearest shrine, facing it."""
    shrines = [TileMap.center(s.tx, s.tz) for s in map_.entities if s.kind == "save_statue"]
    if not shrines or (
        map_.tile_at(x, z).walkable and any(math.hypot(x - cx, z - cz) <= SHRINE_REACH for cx, cz in shrines)
    ):
        return x, z, yaw
    cx, cz = min(shrines, key=lambda c: math.hypot(c[0] - x, c[1] - z))
    return _next_to(map_, cx, cz) or (x, z, yaw)


def home_spot(map_):
    """Where Hearth Ash sets you down: on the first open tile beside the map's first shrine (Bell
    Square's, in Harrowmere), facing it. None on a map without a shrine or room beside it."""
    shrine = next((s for s in map_.entities if s.kind == "save_statue"), None)
    return shrine and _next_to(map_, *TileMap.center(shrine.tx, shrine.tz))


def _next_to(map_, cx, cz):
    """(x, z, yaw) on the first open tile beside the one centred at (cx, cz), facing it, or None."""
    tx, tz = TileMap.tile_coord(cx), TileMap.tile_coord(cz)
    taken = {(s.tx, s.tz) for s in map_.entities}
    for dx, dz in ((0, 1), (1, 0), (-1, 0), (0, -1)):
        if map_[tx + dx, tz + dz].walkable and (tx + dx, tz + dz) not in taken:
            nx, nz = TileMap.center(tx + dx, tz + dz)
            return nx, nz, math.atan2(cz - nz, cx - nx)
    return None


def foe_harm(dmg):
    """What a foe's blow, shot or fire does to you before your armour takes its share."""
    return dmg * FOE_DAMAGE


class World:
    def __init__(self, game, name):
        self.game = game
        self.name = name
        self.map = MapLoader.load_file(map_path(name))
        relics.open_gate(game.flags)  # an older save that holds the first three sigils catches up
        # The GPU side (`render/world_view.py`): the game hands it over, so this module stays pure.
        self.view = game.world_view(self)
        self._core_mend = {}  # a golem the core is mending -> the fraction of an HP it has given so far
        self._core_hum = 0.0  # seconds since the core last hummed
        self.view.bake()
        self.props = []
        self.enemies = []
        self.projectiles = []
        self.gouts = []  # Pyre's fire, for show
        self.hazards = []
        self.eruptions = []  # fire columns the Executioner calls up
        self.shockwaves = []  # rings sent out by his slam (only for show)
        self.gloom_t = 0.0  # seconds left of the dark the Sodden Pall's insides leave on you
        self.devils = []  # the Sexton's whirlwinds of ash
        self.crows = []  # perched over the cemetery until you scare them off (`world/crows.py`)
        self._safe = None  # centre of the last solid tile the player stood on
        self.ash = AshCloud()
        self._time = 0.0
        self.blocker = self.blocked_tile
        self.terrain = terrain.Terrain(self.map)
        self.vault = vault.Vault.of(self.map)  # the cavern's roof, or None
        self.terrain.set_wards(self.ward_set, at_once=True)
        for p in self.terrain.platforms:
            if p.lever and f"lever:{p.lever}" in game.flags:
                p.locked = False
                p.lowered = 1.0  # a drawbridge let down on an earlier visit is still down
            if p.kind == "lift" and self._lift_freed(p, game.flags):
                p.locked = False
        # Which way each drawbridge hangs from: its `hinge=` side, as a turn of the model.
        self._bridge_hinge = {
            (s.tx, s.tz): BRIDGE_YAW.get(s.props.get("hinge"), 0.0)
            for s in self.map.entities
            if s.kind == "bridge"
        }
        self._bridge_runs = bridge_runs(self.map.entities)  # each drawbridge tile's place along its span
        self._gate_runs = gate_runs(self.map.entities)  # each great gate tile's place along its portcullis
        self._bridge_spans = terrain.bridge_spans(
            self.terrain.platforms
        )  # how each stone bridge tile is built
        self._piles = {(TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)) for c in self.terrain.chutes}
        self._fences = {(e.tx, e.tz) for e in self.map.entities if e.kind == "fence"}
        # Thorn floors grow spiked plants; each one's spikes rise (0..1) when stepped in.
        self._thorns = {(tx, tz): 0.0 for tx, tz, tile in self.map.each_tile() if tile.hurt}
        self.arenas = []
        self.fog_walk = None  # (x, z) you walk to while pushing through a fog, input locked
        self.hook_drag = None  # a HookDrag hauling you in on a chain, input locked till it ends
        self.hints = hints.build(self.map)
        self.regions = regions.build(self.map)
        self.region = None  # the named part of the map you are in (`regions`), settled on the first update
        self._spawn_entities()
        self.winches = winches.rig(self.map, self.props, self.terrain.platforms)  # each winch's lift, chain
        # The floor the winches stand on, which you can't walk through: (x0, z0, x1, z1) boxes.
        self.prop_boxes = [winches.footprint(p.x, p.z, p.yaw) for p in self.props if p.kind == "winch"]
        self.view.bake_props()
        self.arenas = self._build_arenas()
        self.player_blocker = self.player_blocked

    def unload(self):
        """Lets go of the GPU side: the meshes and baked props uploaded for this map."""
        self.view.unload()

    def _lit_key(self, tx, tz):
        return f"lit:{self.name}:{tx},{tz}"

    def _light_on(self, spec):
        """Whether a light that can change (a cold fire, the energy core) shines in the baked light."""
        if spec.kind == "energy_core":
            return not self.core_quenched()
        if spec.kind == "fen_beacon":
            return not self.is_doused(spec)
        return self._lit_key(spec.tx, spec.tz) in self.flags

    def is_lit(self, p):
        """A brazier or bonfire burns unless it stands cold (`unlit`) and nothing has kindled it."""
        return "unlit" not in p.props or self._lit_key(p.tx, p.tz) in self.flags

    def _doused_key(self, tx, tz):
        return f"doused:{self.name}:{tx},{tz}"

    def is_doused(self, p):
        """Whether a fen beacon (a prop or its entity) has been smothered."""
        return self._doused_key(p.tx, p.tz) in self.flags

    def douse(self, p):
        """Smothers a fen beacon for good. Once every beacon sharing its `gate=` is out, that lever's
        gates open (`lever:<gate>`, as a pulled lever's would). Returns False if it was already out."""
        if p.kind != "fen_beacon" or self.is_doused(p):
            return False
        self.flags.add(self._doused_key(p.tx, p.tz))
        self.game.sfx("hiss", 1.0)
        self.game.sfx("douse", 0.9)
        gate = p.props.get("gate")
        kin = [q for q in self.props if q.kind == "fen_beacon" and q.props.get("gate") == gate]
        out = sum(self.is_doused(q) for q in kin)
        if gate and out == len(kin):
            self._raise_gates(gate)
            self.game.message(BEACONS_ALL_OUT)
        else:
            self.game.message(BEACON_OUT.format(n=out, of=len(kin)))
        self.view.bake()
        self.view.bake_props()
        return True

    def kindle(self, p):
        """Sets a cold brazier or bonfire alight for good. Returns False if it already burns."""
        if p.kind not in KINDLING or self.is_lit(p):
            return False
        self.flags.add(self._lit_key(p.tx, p.tz))
        spec = next(e for e in self.map.entities if (e.tx, e.tz) == (p.tx, p.tz) and e.kind == p.kind)
        self.view.add_light(spec)
        self.game.sfx("kindle", 0.8)
        if not self._feed_seal(p.props.get("seal")):
            self.game.message("The fire catches, and the dark draws back.")
        return True

    # --- Luciana's Castle's puzzles (`castle_puzzles`) ---------------------------

    def _seal_lit(self, seal):
        return all(self.is_lit(h) for h in castle_puzzles.hearths(self.props, seal))

    def _feed_seal(self, seal):
        """A hearth of `seal` has caught: says how many burn, and once all do its thick silk burns away.
        Returns False for a fire bound to no seal."""
        if seal is None:
            return False
        kin = castle_puzzles.hearths(self.props, seal)
        if not self._seal_lit(seal):
            self.game.message(HEARTH_LIT.format(n=sum(self.is_lit(h) for h in kin), of=len(kin)))
            return True
        for web in castle_puzzles.silk(self.props, seal):
            if web.open_t == 0:
                self.flags.add(web.key)
                web.open_t = 0.01
        self.game.sfx("eruption", 0.5)
        self.game.message(HEARTHS_ALL_LIT)
        return True

    def burn_strand(self, p):
        """Parts a silk strand for good, and lets fall what it held: the counterweight, which draws the
        bolt of its door, or a sack of Loom Brood."""
        if p.kind != "silk_strand" or p.open_t > 0:
            return False
        held = castle_puzzles.load(self.props, p)
        for q in (p, held):
            self.flags.add(q.key)
            q.open_t = 0.01
        self.game.sfx("kindle", 0.6)
        if held.kind == "counterweight":
            self._raise_gates(held.props.get("lever"))
            self.game.sfx("chain", 0.8)
            self.game.message(DOOR_LOOSED)
        else:
            self._spawn_ring(EnemyTypes.get("loom_brood"), held.x, held.z, SACK_BROOD, 0.8)
            self.game.sfx("enemy_die", 0.5)
            self.game.message(SACK_LOOSED)
        return True

    def light_candle(self, p):
        """Lights the candle under a portrait. In order of reign the line stays lit, and the last of them
        opens the wall it guards; out of turn, every candle of the line goes out."""
        key = self._lit_key(p.tx, p.tz)
        if p.kind != "royal_portrait" or key in self.flags:
            return False
        self.flags.add(key)
        line = castle_puzzles.portraits(self.props, p.props.get("line"))
        lit = [q for q in line if self.candle_lit(q)]
        if not castle_puzzles.in_turn(line, lit):
            self.flags.difference_update(self._lit_key(q.tx, q.tz) for q in line)
            self.game.sfx("hiss", 0.8)
            self.game.message(CANDLES_SNUFFED)
            return True
        self.game.sfx("kindle", 0.5)
        if len(lit) < len(line):
            self.game.message(CANDLE_LIT)
            return True
        for wall in self.props:
            if wall.kind == "secret_wall" and wall.props.get("line") == p.props.get("line"):
                self.break_prop(wall)
        self.game.sfx("stone_rise", 0.6)
        self.game.message(CANDLES_ALL_LIT)
        return True

    def candle_lit(self, p):
        return self._lit_key(p.tx, p.tz) in self.flags

    def _fire_can_reach(self, x, z, p):
        """Whether fire loose at (x, z) has a way to `p`: no wall, shut door or standing false wall
        between them."""
        shut = {(q.tx, q.tz) for q in self.props if q.kind in FIRE_STOPS and q.open_t == 0}
        shut -= {(p.tx, p.tz), (TileMap.tile_coord(x), TileMap.tile_coord(z))}
        return collision.line_of_sight(self.map, x, z, p.x, p.z, blocked=lambda tx, tz: (tx, tz) in shut)

    def _touch_with_fire(self, p):
        """Fire has reached `p`: whatever in it can catch does. Returns whether anything did."""
        if p.kind in KINDLING:
            return self.kindle(p)
        if p.kind == "silk_strand":
            return self.burn_strand(p)
        if p.kind == "royal_portrait":
            return self.light_candle(p)
        return self._web(p) and p.open_t == 0 and self._burn_web(p)

    @property
    def meta(self):
        return self.map.meta

    @property
    def player(self):
        return self.game.player

    @property
    def flags(self):
        return self.game.flags

    def start_position(self):
        tx, tz, yaw = self.meta["start"][:3]
        x, z = TileMap.center(int(tx), int(tz))
        return x, z, yaw * math.pi / 180

    # --- setup ---------------------------------------------------------------

    def _spawn_entities(self):
        self.enemies = spawn_enemies(self.map, self.flags)
        self.starve_bosses()
        for spec in self.map.entities:
            if spec.kind in ("hint", "region"):  # words, not things: `hints` and `regions` show them
                continue
            if spec.kind in DRESSING_MARKERS:  # laid out with the walls they stand on (`_dress_crenels`)
                continue
            x, z = TileMap.center(spec.tx, spec.tz)
            y = self.map[spec.tx, spec.tz].floor
            yaw = float(spec.props.get("yaw", "0")) * math.pi / 180
            wall_yaw = self.map.wall_yaw(spec.tx, spec.tz) if spec.kind in WALL_PROPS else None
            if "yaw" not in spec.props:
                if wall_yaw is not None:
                    yaw = wall_yaw
                elif spec.kind in FACING_PROPS:
                    yaw = self.map.open_facing(spec.tx, spec.tz)
            if spec.kind == "chest":
                depth = FLUSH_SEAT if self.map.flush_chests else SEAT_DEPTH
                x, z = self.map.seated(spec.tx, spec.tz, yaw, depth)
            elif wall_yaw is not None or spec.kind in FACING_PROPS:
                x, z = self.map.backed(spec.tx, spec.tz, yaw)  # against a thin wall's slab
            # set off its tile's middle: an exit between tiles (a grate across a lane), a cage over a
            # headsman's block, a chandelier over a table
            if spec.kind in ("exit", "cage", "chandelier") and "shift" in spec.props:
                dx, dz = (float(v) for v in spec.props["shift"].split(","))
                x, z = x + dx, z + dz
            if spec.kind in HAZARD_KINDS:
                self.hazards.append(self._make_hazard(spec))
            elif not EnemyTypes.has(spec.kind) and spec.kind not in terrain.TERRAIN_KINDS:
                key = f"{spec.kind}:{self.name}:{spec.tx},{spec.tz}"
                prop = Prop(
                    kind=spec.kind,
                    x=x,
                    z=z,
                    y=y,
                    tx=spec.tx,
                    tz=spec.tz,
                    props=spec.props,
                    key=key,
                    yaw=yaw,
                    open_t=0.0,
                    wall=wall_yaw is not None,
                )
                if self._opened(prop):
                    prop.open_t = 1.0
                if spec.kind in ("door", "gate"):
                    prop.axis = self._door_axis(spec.tx, spec.tz)
                if spec.kind == "cage":
                    prop.beam = gibbets.beam(self.map, spec.tx, spec.tz)
                    if prop.beam is not None:
                        prop.yaw = prop.beam.yaw
                if spec.kind == "door" and prop.open_t > 0:
                    prop.opened_from = doors.remembered_side(key, spec.props, self.flags)
                if spec.kind == "door_arch" and hinged(spec.props):
                    self.props.append(
                        Prop(
                            kind="house_door",
                            x=x,
                            z=z,
                            y=y,
                            tx=spec.tx,
                            tz=spec.tz,
                            props=spec.props,
                            key=f"house_door:{self.name}:{spec.tx},{spec.tz}",
                            yaw=yaw,
                        )
                    )  # shut whenever you come: it is never saved
                if spec.kind == "pickup" and key in self.flags:
                    continue
                self.props.append(prop)
                if spec.kind in SPILLING_PROPS and prop.open_t > 0:
                    self._spill(prop)  # a potion left lying in an earlier visit is still there
        self._dress_ramparts()
        self._dress_crenels()
        self._dress_cracks()
        self._dress_ceilings()
        self._plant_far_forest()
        self._dress_gorge()
        self._dress_earth()
        self._raise_chimneys()
        self._respill_slain_loot()
        if (
            "boss_dead" in self.flags
            and self.name == "abandoned_prison"
            and not self.player.inventory.has("ember_sigil")
            and "sigil_taken" not in self.flags
        ):
            self.drop_sigil(*TileMap.center(*PRISON_SIGIL))
        # Other bosses' relics (the Ember Sigil has its own place, above) lie where the boss fell.
        for item_id, tx, tz in relics.pending_drops(self.map, self.flags, self.player.inventory.has):
            if item_id != "ember_sigil":
                self.drop_relic(item_id, *TileMap.center(tx, tz))
        self.lay_remnant()

    def _respill_slain_loot(self):
        """Loot from an enemy that stays dead (a mimic) waits where it fell until it is picked up."""
        for spec in self.map.entities:
            if not EnemyTypes.has(spec.kind) or not spec.props.get("item"):
                continue
            key = f"slain:{self.name}:{spec.tx},{spec.tz}"
            if EnemyTypes.get(spec.kind).once and key in self.flags:
                self.drop_pickup(*TileMap.center(spec.tx, spec.tz), spec.props["item"], f"loot:{key}")

    def _make_hazard(self, spec):
        phase = float(spec.props.get("phase", "0"))
        if spec.kind == "crumble":
            floor = CrumbleFloor(
                spec.tx, spec.tz, float(spec.props.get("floor", "0")), self.map[spec.tx, spec.tz]
            )
            self.map.set_override((spec.tx, spec.tz), floor.solid_tile())
            return floor
        if spec.kind == "spikes":
            return SpikeTrap(spec.tx, spec.tz, phase=phase)
        tile = self.map[spec.tx, spec.tz]
        if spec.kind == "flame_jet":
            return FlameJet(
                spec.tx,
                spec.tz,
                direction=spec.props.get("dir", "e"),
                length=int(spec.props.get("len", "3")),
                every=float(spec.props.get("every", "3.6")),
                phase=phase,
                floor=tile.floor,
            )
        if spec.kind == "magma_vent":
            radius = float(spec.props.get("radius", "8"))
            return MagmaVent(
                spec.tx,
                spec.tz,
                self._vent_targets(spec.tx, spec.tz, radius),
                every=float(spec.props.get("every", "3")),
                phase=phase,
                count=int(spec.props.get("count", "2")),
                floor=tile.floor,
                radius=radius,
            )
        pivot = tile.ceil if tile.ceil is not None else tile.floor + 4.0
        return Pendulum(
            spec.tx,
            spec.tz,
            axis=self._door_axis(spec.tx, spec.tz),
            pivot_y=pivot,
            length=pivot - tile.floor - 1.1,
            floor=tile.floor,
            phase=phase,
        )

    def _vent_targets(self, tx, tz, radius):
        """Open-sky solid ground a magma vent's bombs can land on: (x, z, floor) of each tile centre."""
        out = []
        cx, cz = TileMap.center(tx, tz)
        for x_, z_, tile in self.map.each_tile():
            x, z = TileMap.center(x_, z_)
            if math.hypot(x - cx, z - cz) > radius:
                continue
            if tile.walkable and not tile.hazardous and not tile.needs_footing and tile.open_sky:
                out.append((x, z, tile.floor))
        return out

    def respawn_enemies(self):
        """Shrine rest: every normal enemy comes back fresh. A living boss is left as it is, unless it
        is a twin whose other half has fallen: then the pair comes back fresh together."""
        alive = {e.type.id for e in self.enemies if e.type.boss and e.alive}
        bosses = [
            e for e in self.enemies if e.type.boss and e.alive and (not e.type.twin or e.type.twin in alive)
        ]
        kept = {e.type.id for e in bosses}
        twins = [
            e
            for e in spawn_enemies(self.map, self.flags)
            if e.type.boss and e.type.twin and e.type.id not in kept
        ]
        self.enemies = bosses + twins + spawn_enemies(self.map, self.flags, bosses=False)
        self.starve_bosses()
        self._let_go()
        self.projectiles = []
        self.gouts = []
        self.eruptions = []
        self.shockwaves = []
        self.devils = []

    def _lift_key(self, lift):
        return f"lift:{self.name}:{TileMap.tile_coord(lift.x)},{TileMap.tile_coord(lift.z)}"

    def _lift_freed(self, lift, flags):
        """Ridden once on an earlier visit (or, in an older save, its winch was pulled)."""
        legacy = LEGACY_LIFT_LEVERS.get((self.name, TileMap.tile_coord(lift.x), TileMap.tile_coord(lift.z)))
        return self._lift_key(lift) in flags or (legacy is not None and f"lever:{legacy}" in flags)

    def _opened(self, prop):
        if prop.kind in ("door", "chest", "lever", "altar", *BREAKABLE_PROPS, *LOOM_PUZZLES):
            return prop.key in self.flags or f"chest:{self.name}:{prop.tx},{prop.tz}" in self.flags
        if prop.kind == "gate":
            return f"lever:{prop.props.get('lever')}" in self.flags
        return False

    # --- boss arenas ------------------------------------------------------------

    def _build_arenas(self):
        """One Arena per `door boss=<dead_flag>`: the tiles its bosses' lair spans behind the door."""
        arenas = []
        doors = [p for p in self.props if p.kind == "door" and p.props.get("boss")]
        gates = {(p.tx, p.tz) for p in doors}
        for p in doors:
            flag = p.props["boss"]
            homes = {
                (TileMap.tile_coord(e.home_x), TileMap.tile_coord(e.home_z))
                for e in self.enemies
                if e.type.dead_flag == flag
            }
            tiles = flood(lambda tx, tz: self.map[tx, tz], homes, gates) if homes else set()
            a = Arena(flag, (p.tx, p.tz), frozenset(tiles or ()), f"fog:{self.name}:{p.tx},{p.tz}", door=p)
            if a.fogged(self.flags):
                p.open_t = 1.0  # the door is gone; only the fog stands there
            arenas.append(a)
        return arenas

    def homeward_refusal(self):
        """Why Hearth Ash won't carry you home right now (the message to show), or None when it will:
        not in Harrowmere itself, not in a sealed boss fight, not while falling or crossing a fog."""
        if self.name == HOME_MAP:
            return "You are already in Harrowmere."
        if any(a.sealed for a in self.arenas):
            return "The fight holds you here."
        if self.terrain.plunging or self.fog_walk is not None:
            return "Not now."
        return None

    def boss_target(self):
        """(x, z) of the nearest great door whose boss still lives, or of a way on to one (an `exit`
        with `boss=<dead_flag>`, like the Cinderhold's door to its keep). None when this map has no
        boss left (or never had one). The compass points there. A lair's `rear` door (the Duchess's back
        door, only ever reached from inside her choir) is no way in, so it is never pointed at."""
        p = self.player
        gates = [
            TileMap.center(*a.gate)
            for a in self.arenas
            if a.tiles and not a.cleared(self.flags) and "rear" not in a.door.props
        ]
        gates += [
            (q.x, q.z)
            for q in self.props
            if q.kind == "exit" and q.props.get("boss") and q.props["boss"] not in self.flags
        ]
        if not gates:
            return None
        return min(gates, key=lambda g: math.hypot(g[0] - p.x, g[1] - p.z))

    def boss_bearing(self):
        """The compass heading (degrees, like `Player.heading`) toward `boss_target`, or None."""
        target = self.boss_target()
        return None if target is None else self._bearing(target)

    def _bearing(self, target):
        p = self.player
        return (math.degrees(math.atan2(target[1] - p.z, target[0] - p.x)) + 90) % 360

    def remnant_target(self):
        """Where the compass's Remnant marker points, and at what: ((x, z), "heap") when your heap of
        ashes lies on this map; ((x, z), "exit") at the way out that starts the route to its map with
        the fewest map changes (`routes.next_maps`), counting only ways you can take now. Among several
        such exits: the one that comes out nearest the heap when it leads onto the heap's map, else the
        one nearest you. None with no heap, or no route to it."""
        heap = remnant.lies_on(self.player, self.name)
        if heap:
            return heap, "heap"
        r = self.player.remnant
        if not r:
            return None
        hops = routes.next_maps(self.name, r["map"], self.flags)
        ways = [q for q in self.props if q.kind == "exit" and q.props["map"] in hops and self.exit_open(q)]
        if not ways:
            return None
        p = self.player

        def from_arrival_to_heap(q):
            ax, az = TileMap.center(*(int(v) for v in q.props["at"].split(",")[:2]))
            return math.hypot(ax - r["x"], az - r["z"])

        def from_you(q):
            return math.hypot(q.x - p.x, q.z - p.z)

        best = min(ways, key=from_arrival_to_heap if r["map"] in hops else from_you)
        return (best.x, best.z), "exit"

    def remnant_bearing(self):
        """(heading, "heap" or "exit") toward `remnant_target`, for the compass, or None."""
        target = self.remnant_target()
        return None if target is None else (self._bearing(target[0]), target[1])

    def arena_at_door(self, prop):
        return next((a for a in self.arenas if a.door is prop), None)

    def fog_gate(self, prop):
        """The arena whose fog stands at `prop`, if it is a fog you can cross now."""
        a = self.arena_at_door(prop) if prop.kind == "door" else None
        return a if a and a.fogged(self.flags) and not a.sealed else None

    def player_blocked(self, tx, tz):
        """What stops the player: everything that stops a body, and every fog (crossed only on purpose)."""
        if self.blocked_tile(tx, tz):
            return True
        return any(a.gate == (tx, tz) and a.fogged(self.flags) for a in self.arenas)

    def cross_fog(self, arena):
        """Starts the player walking through the fog: from where they stand, straight through the gate,
        to just clear of it on the far side (`_update_fog_walk`). No jump: you see yourself go in."""
        player = self.player
        gx, gz = TileMap.center(*arena.gate)
        reach = TileMap.TILE / 2 + Player.RADIUS + 0.05
        if arena.door.axis == "x":
            self.fog_walk = (gx + (reach if player.x <= gx else -reach), gz)
        else:
            self.fog_walk = (gx, gz + (reach if player.z <= gz else -reach))
        self.game.sfx("spell", 0.5)
        self.game.message("You pass through the fog.")

    def _update_fog_walk(self, dt):
        """Carries the player a step further through the fog, drifting onto the gate's centre line."""
        player = self.player
        tx, tz = self.fog_walk
        dx, dz = tx - player.x, tz - player.z
        dist = math.hypot(dx, dz)
        step = FOG_WALK_SPEED * dt
        if dist <= step:
            player.x, player.z = tx, tz
            self.fog_walk = None
        else:
            player.x += dx / dist * step
            player.z += dz / dist * step

    def mist_arenas(self):
        """You fell: every arena you were fighting in (or stood in, its boss alive) fills with fog."""
        here = (TileMap.tile_coord(self.player.x), TileMap.tile_coord(self.player.z))
        for a in self.arenas:
            if not a.cleared(self.flags) and (a.sealed or here in a.tiles):
                self.flags.add(a.fog_key)

    def _player_inside(self, arena):
        """Whether you stand wholly inside `arena`: on one of its tiles and clear of its doorway."""
        p = self.player
        here = (TileMap.tile_coord(p.x), TileMap.tile_coord(p.z))
        return here in arena.tiles and arena.clear_of_gate(p.x, p.z, Player.RADIUS)

    def _update_arenas(self):
        """Seals and opens the arenas. A lair with two mouths has a door (an Arena) at each, all under
        one flag: they seal, fog and open together, and say so once."""
        here = (TileMap.tile_coord(self.player.x), TileMap.tile_coord(self.player.z))
        told = set()  # (flag, event) already announced this update

        def tell(a, event, message, sound=True):
            if (a.flag, event) in told:
                return
            told.add((a.flag, event))
            if sound:
                self.game.sfx("door")
            self.game.message(message)

        for a in self.arenas:
            if a.sealed and a.cleared(self.flags):
                a.sealed = False
                if a.door.open_t < 1.0:
                    a.door.open_t = max(a.door.open_t, 0.01)
                tell(a, "open", "The way out grinds open.")
                continue
            bosses = [
                (
                    (TileMap.tile_coord(e.x), TileMap.tile_coord(e.z)),
                    e.state not in ("idle", "perched", "dormant", "ashes"),
                )
                for e in self.enemies
                if e.alive and e.type.dead_flag == a.flag
            ]
            inside = here if self._player_inside(a) else None
            if not self.player.alive or not a.should_seal(self.flags, inside, bosses):
                continue
            a.sealed = True
            if a.fogged(self.flags):
                tell(a, "fog", "The fog closes behind you.", sound=False)
            else:
                a.door.open_t = 0.0
                tell(a, "slam", "The great door slams shut behind you!")

    def _door_axis(self, tx, tz):
        """A door blocks the axis it is not aligned with: corridor walls tell us which."""
        return "x" if self.map[tx, tz - 1].solid and self.map[tx, tz + 1].solid else "z"

    # --- queries used by collision and AI ------------------------------------

    def blocked_tile(self, tx, tz):
        for p in self.props:
            if p.tx == tx and p.tz == tz and self._blocks(p):
                return True
            if p.kind == "outside_stair" and (tx, tz) in stair_footprint(p):
                return True
            if (
                p.kind == "exit"
                and p.props.get("model") == "iron_stair"
                and (tx, tz) in iron_stair_footprint(p)
            ):
                return True
            if p.kind == "energy_core" and (tx, tz) in core_footprint(p):
                return True
        return (tx, tz) in self._piles

    def _blocks(self, p):
        """Whether prop `p` fills its tile right now."""
        if p.kind == "door" and p.props.get("boss"):
            a = self.arena_at_door(p)
            if a is not None:
                return a.blocks(self.flags, p.open_t < 0.9)
        if p.kind in ("door", "gate", "house_door"):
            return p.open_t < 0.9
        if p.kind in BREAKABLE_PROPS:
            return p.open_t == 0
        return p.kind in BLOCKING_PROPS or (p.kind == "exit" and p.props.get("model") in BLOCKING_EXITS)

    def shot_blocked(self, x, y, z):
        """Whether a shot at (x, y, z) runs into a prop on its tile: low props only stop it below their
        top, so a bolt flies on over tables, caskets and barrels."""
        tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
        if (tx, tz) in self._piles:
            return True
        for p in self.props:
            if p.tx != tx or p.tz != tz or not self._blocks(p):
                continue
            if not shots.clears(y, p.y, PROP_TOP.get(p.kind)):
                return True
        return False

    @property
    def player_x(self):
        return self.player.x

    @property
    def player_z(self):
        return self.player.z

    @property
    def player_hidden(self):
        """Wrapped in a Veil of Mist: ordinary foes overlook you unless you come very close."""
        return self.player.veil_t > 0

    @property
    def player_alive(self):
        return self.player.alive

    def can_see(self, ax, az, bx, bz):
        return collision.line_of_sight(self.map, ax, az, bx, bz, blocked=self.blocker)

    def move_enemy(self, enemy, dx, dz):
        if enemy.type.fly is not None and not self._afoot(enemy):
            return self._fly_enemy(enemy, dx, dz)
        mx, mz = collision.move(self.map, enemy.x, enemy.z, dx, dz, radius=enemy.radius, blocked=self.blocker)
        nx, nz = mx, mz
        if not enemy.burrowed:  # under the muck she tunnels right under your feet
            nx, nz = collision.separate(nx, nz, enemy.radius, self.player.x, self.player.z, Player.RADIUS)
        for other in self.enemies:
            if other is enemy or not other.alive or other.state == "ashes" or other.burrowed:
                continue
            nx, nz = collision.separate(nx, nz, enemy.radius, other.x, other.z, other.radius)
        # Shoved out of a body, it gives way only as far as the walls let it: never into the rock.
        nx, nz = self._nudge(
            mx, mz, nx, nz, enemy.radius, self.map.floor_at(enemy.x, enemy.z), (enemy.x, enemy.z)
        )
        tile = self.map.tile_at(nx, nz)
        if tile.needs_footing or not tile.walkable:
            return
        if self.blocked_tile(TileMap.tile_coord(nx), TileMap.tile_coord(nz)):
            return
        if (
            abs(tile.floor - self.map.floor_at(enemy.x, enemy.z))
            > collision.STEP_HEIGHT + collision.STEP_SLACK
        ):
            return
        enemy.x = nx
        enemy.z = nz

    def _fly_enemy(self, enemy, dx, dz):
        """A flyer wings over the chasm and down past steps, but not through walls, and never into a
        floor that rises past the height it flies at (the cliff up to a higher tier)."""
        y = self.enemy_y(enemy)
        nx, nz = collision.move(
            self.map,
            enemy.x,
            enemy.z,
            dx,
            dz,
            radius=enemy.radius,
            blocked=self.blocker,
            floating=lambda _tx, _tz: True,  # nothing under it need bear its weight
            ground=lambda _x, _z: y,
        )
        mx, mz = nx, nz
        for other in self.enemies:
            if other is enemy or not other.alive or other.state == "ashes" or other.burrowed:
                continue
            nx, nz = collision.separate(nx, nz, enemy.radius, other.x, other.z, other.radius)
        nx, nz = self._nudge(
            mx, mz, nx, nz, enemy.radius, y, (enemy.x, enemy.z), floating=lambda _tx, _tz: True
        )
        tile = self.map.tile_at(nx, nz)
        if not tile.walkable or self.blocked_tile(TileMap.tile_coord(nx), TileMap.tile_coord(nz)):
            return
        if tile.floor > y + collision.STEP_HEIGHT:
            return
        enemy.x, enemy.z = nx, nz
        self._ground(enemy)

    def _afoot(self, enemy):
        """A landed flyer walks like any other foe once it stands on solid ground, and so stops at the
        brink; until it reaches some (landing over the chasm or the water) it glides in low."""
        tile = self.map.tile_at(enemy.x, enemy.z)
        return enemy.landed and tile.walkable and not tile.needs_footing

    def _nudge(self, x, z, nx, nz, radius, from_floor, home, floating=None):
        """Where a body at (x, z) shoved toward (nx, nz) ends up: all the way if its circle stays clear
        of the walls round it, else as far as one axis of the shove allows, else not at all. `home` is
        the point whose tile it stands on (that tile never blocks it)."""
        tile = (TileMap.tile_coord(home[0]), TileMap.tile_coord(home[1]))
        for px, pz in ((nx, nz), (nx, z), (x, nz)):
            if collision.circle_clear(self.map, px, pz, radius, from_floor, self.blocker, tile, floating):
                return px, pz
        return x, z

    def _ground(self, enemy):
        """Keeps a flyer's `ground` (the floor its height is reckoned from) on the last solid tile it
        crossed, its height level as it passes over a step, and stops a falling one on the floor."""
        tile = self.map.tile_at(enemy.x, enemy.z)
        y = self.enemy_y(enemy)
        if tile.walkable and not tile.needs_footing:
            enemy.ground = tile.floor
            enemy.alt = y - tile.floor if enemy.alive else max(y - tile.floor, 0.0)
        elif enemy.ground is None:
            enemy.ground = tile.floor
        enemy.alt = max(enemy.alt, tile.floor - enemy.ground)

    def level_with(self, enemy):
        """Can a foe's blow reach you up or down from where it stands? Not while you ride a lift past
        it, metres over its head or down below the brink of its landing."""
        rise = self.player.y - self.enemy_y(enemy)
        return -REACH_BELOW <= rise <= max(REACH_ABOVE, enemy.type.height * 0.6)

    def enemy_strike(self, enemy, mult=1.0, inflicts=None):
        """Returns how much of the blow got through a raised shield. `inflicts` builds other ailments
        than the type's own. A foe you are not level with (`level_with`) cannot land one."""
        if not self.level_with(enemy):
            return 0
        base = foe_harm(enemy.type.damage * mult * (0.85 + random.random() * 0.3))
        dmg = max(rround(base - self.player.inventory.defense * 0.5), 1)
        ails = enemy.type.inflicts if inflicts is None else inflicts
        return self.strike_player(dmg, enemy.name, enemy.x, enemy.z, ails)

    def strike_player(self, dmg, source, ax, az, inflicts=()):
        """A blow from (ax, az): a raised shield takes what it can before the rest lands, and only a
        blow that gets through builds the ailments it `inflicts`. Returns the damage that got through."""
        taken, block = self.player.take_blow(dmg, ax, az)
        if block is not None and block.blocked:
            self.game.blocked(block)
        if taken > 0:
            self.player.wear_armor()  # a foe's blow wears what you wear; traps and falls don't
            self.game.hurt_player(taken, source)
            for kind, amount in inflicts:
                self.afflict_player(kind, amount)
        return taken

    def afflict_player(self, kind, amount):
        """Builds ailment `kind` in the player by `amount`; when it takes hold, it strikes
        (see player/ailments.py). Returns True if it took hold."""
        player = self.player
        if not player.alive or not player.afflict(kind, amount):
            return False
        if kind == "poison":
            self.game.sfx("hiss", 0.9)
            self.game.message("You are {poisoned}!")
        elif kind == "toxic":
            self.game.sfx("toxic")
            self.game.message("A {toxin} floods your blood!")
        elif kind == "bleed":
            self.game.sfx("bleed")
            self.game.message("Your wounds {burst open}!")
            self.game.hurt_player(ailments.bleed_burst(player.stats.max_hp), "Bleeding")
        elif kind == "rot":
            self.game.sfx("afflict")
            self.game.message("{Rot} sets in. Your flesh greys.")
        elif kind == "corrosion":
            self.game.sfx("afflict", 1.3)
            self.game.message("{Corrosion} eats at your gear!")
            player.corrode()
        elif kind == "frost":
            self.game.sfx("afflict", 1.6)
            self.game.message("{Frostbite} seizes your legs!")
            self.game.hurt_player(ailments.frostbite_burst(player.stats.max_hp), "Frostbite")
        return True

    def boss_rage(self, enemy):
        """A boss enters its second phase. One fed by the energy core (`surge`) draws a share of its HP
        back from it, unless the core has been quenched."""
        self.game.sfx("eruption", 0.9)
        self.game.message(enemy.type.rage)
        if not enemy.type.surge:
            return
        if self.core_quenched():
            self.game.message("Its heart gutters: the quenched core has no light left to give it.")
            return
        enemy.hp = min(enemy.hp + rround(enemy.type.hp * enemy.type.surge), enemy.type.hp)
        self.game.message("The core's light floods back into it!")

    def starve_bosses(self):
        """With the core quenched, every boss it fed (`surge`) stands at no more than QUENCHED_HP of
        its HP. Safe to call again: call it when the core is quenched, too."""
        if not self.core_quenched():
            return
        for e in self.enemies:
            cap = rround(e.type.hp * QUENCHED_HP)
            if e.type.surge and e.alive and e.hp > cap:
                e.hp = cap
                e.trail_hp = min(e.trail_hp, float(cap))

    def slam(self, enemy):
        """The shockwave of a slam: a ring that runs out along the floor."""
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), SLAM_RADIUS))
        self.game.sfx("quake")

    def eruption(self, enemy):
        """Fire wells up under the player, then on either side of them a moment later."""
        player = self.player
        damage = rround(enemy.type.damage * MOVES["eruption"][2])
        ax = math.atan2(player.z - enemy.z, player.x - enemy.x) + math.pi / 2
        spots = [(player.x, player.z, 0.0)]
        for side in (-1.6, 1.6):
            spots.append((player.x + math.cos(ax) * side, player.z + math.sin(ax) * side, 0.35))
        for x, z, delay in spots:
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable:
                continue
            self.eruptions.append(Eruption(x, z, tile.floor, delay=delay, damage=damage))
        self.game.sfx("spell", 0.6)

    def breath(self, enemy):
        """A gargoyle's breath: a line of fire circles from its jaws toward you and on past, each
        bursting a moment after the one before. Step sideways out of the line."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["breath"][2])
        s, n = enemy.radius + 0.6, 0
        while s <= d + BREATH_PAST:
            x, z = enemy.x + ux * s, enemy.z + uz * s
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable:
                break
            self.eruptions.append(Eruption(x, z, tile.floor, delay=n * 0.12, damage=damage))
            s += BREATH_STEP
            n += 1
        self.game.sfx("breath", 0.9)

    # --- twin bosses -------------------------------------------------------------

    def _twins_of(self, enemy):
        return [e for e in self.enemies if enemy.type.twin and e.type.id == enemy.type.twin]

    def rouse_twin(self, enemy):
        """One perched twin wakes (a gargoyle, a stone sentinel): its twin tears free of its perch as well,
        and the pair calls out its `wakes` words; stone grinds, iron screeches."""
        woke = False
        for e in self._twins_of(enemy):
            if e.perched:
                e.rouse()
                woke = True
        if not enemy.type.twin:
            self.game.sfx("quake", 0.4)  # a lone statue grinds free of its plinth
        elif woke:
            self.game.sfx("quake" if enemy.type.brittle else "screech", 0.6 if enemy.type.brittle else 1.0)
            if enemy.type.wakes:
                self.game.message(enemy.type.wakes)

    def twin_fallen(self, enemy):
        return enemy.type.twin is not None and not any(e.alive for e in self._twins_of(enemy))

    def twin_busy(self, enemy):
        """Its twin is winding up or carrying out a special move: the pair takes turns."""
        return any(
            e.alive and e.state in ("windup", "attack") and e.attack_kind in MOVES
            for e in self._twins_of(enemy)
        )

    def grasp(self, enemy):
        """The Sexton drives its spade into the ground: hands of ash burst up in a line from it toward
        you and on past, each a moment after the one before. One that catches you hurts and holds you
        (`Eruption` style "hands"). Step sideways out of the line."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["grasp"][2])
        s, n = enemy.radius + 0.8, 0
        while s <= d + GRASP_PAST:
            x, z = enemy.x + ux * s, enemy.z + uz * s
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable:
                break
            self.eruptions.append(Eruption(x, z, tile.floor, delay=n * 0.15, damage=damage, style="hands"))
            s += GRASP_STEP
            n += 1
        self.game.sfx("quake", 0.7)

    def _choke(self, enemy, move, message):
        """One of the Sexton's ash moves catches you: the blow, and the ash that clogs your stride."""
        if self.enemy_strike(enemy, MOVES[move][2]) > 0:
            self.player.webbed_t = max(self.player.webbed_t, GRASP_HOLD)
            self.game.message(message)

    def exhale(self, enemy):
        """The Sexton breathes out a cone of grave dust from under its hood, EXHALE_REACH long:
        caught in it, you choke and are slowed. Step aside out of it, or back out of its reach."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz)
        y = self.enemy_y(enemy) + 2.0
        ux, uz = math.cos(enemy.yaw), math.sin(enemy.yaw)
        g = Gout(
            enemy.x + ux * enemy.radius,
            y,
            enemy.z + uz * enemy.radius,
            ux,
            -0.25,
            uz,
            EXHALE_REACH,
            style="ash",
        )
        g.LIFE, g.RUSH = 0.9, 0.3
        self.gouts.append(g)
        self.game.sfx("breath", 0.6)
        off = abs((math.atan2(dz, dx) - enemy.yaw + math.pi) % math.tau - math.pi)
        if player.alive and d <= EXHALE_REACH + shots.PLAYER_RADIUS and off <= EXHALE_CONE:
            self._choke(enemy, "exhale", "You choke on grave dust!")

    def ashfall(self, enemy):
        """The Sexton tears an urn of others' ashes from its back and dashes it down: the ash billows
        out all round it, ASHFALL_RADIUS far, from any side. Be out of its reach when the urn breaks."""
        floor = self.enemy_y(enemy)
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, floor, ASHFALL_RADIUS, style="ash"))
        self.game.sfx("quake", 0.8)
        self.game.sfx("crack", 0.7)
        player = self.player
        if player.alive and math.hypot(player.x - enemy.x, player.z - enemy.z) <= ASHFALL_RADIUS:
            self._choke(enemy, "ashfall", "The ash of the dead engulfs you!")

    def dust_devils(self, enemy):
        """The Sexton whirls its spade and raises two whirlwinds of ash, one on either side of it,
        that drift after you (`hazards.DustDevil`)."""
        damage = rround(enemy.type.damage * MOVES["dust_devil"][2])
        for side in (-1, 1):
            a = enemy.yaw + side * math.pi / 2
            x, z = enemy.x + math.cos(a) * (enemy.radius + 1.2), enemy.z + math.sin(a) * (enemy.radius + 1.2)
            if not self._devil_open(x, z):
                x, z = enemy.x + math.cos(enemy.yaw) * 1.5, enemy.z + math.sin(enemy.yaw) * 1.5
            self.devils.append(DustDevil(x, z, self.map.tile_at(x, z).floor, damage, enemy.name))
        self.game.sfx("breath", 0.8)
        self.game.message("The ash rises and whirls about the Sexton!")

    def _devil_open(self, x, z):
        tile = self.map.tile_at(x, z)
        return (
            not tile.solid
            and tile.walkable
            and not self.blocker(TileMap.tile_coord(x), TileMap.tile_coord(z))
        )

    def _update_devils(self, dt):
        player = self.player
        # The whirlwinds die with the Sexton that raised them.
        raisers = {e.name for e in self.enemies if e.alive}
        self.devils = [d for d in self.devils if not d.done and d.source in raisers]
        for d in self.devils:
            dmg = d.update(dt, player.x, player.z, self._devil_open)
            if dmg and player.alive:
                hurt = max(rround(foe_harm(dmg) - player.inventory.defense * 0.3), 1)
                self.game.hurt_player(hurt, "The whirling ash")
                player.webbed_t = max(player.webbed_t, GRASP_HOLD)
                self.game.message("The whirling ash flays you and drags at your legs!")

    def knell(self, enemy, wave):
        """One ring of the Sexton's knell: KNELL_SHOTS embers flung out all round at chest height,
        the second `wave` turned half a gap from the first."""
        y = self.enemy_y(enemy) + 1.2
        damage = rround(enemy.type.damage * MOVES["knell"][2])
        lead = enemy.radius / KNELL_SPEED
        for i in range(KNELL_SHOTS):
            a = enemy.yaw + (i + 0.5 * wave) * math.tau / KNELL_SHOTS
            dx, dz = math.cos(a) * KNELL_SPEED, math.sin(a) * KNELL_SPEED
            self.projectiles.append(
                Projectile(
                    x=enemy.x + dx * lead,
                    y=y,
                    z=enemy.z + dz * lead,
                    dx=dx,
                    dz=dz,
                    life=3.0,
                    damage=damage,
                    hostile=True,
                    rgb=enemy.type.shot_rgb,
                    source=enemy.name,
                    inflicts=enemy.type.inflicts,
                )
            )
        self.game.sfx("bell", 0.9 if wave == 0 else 0.7)

    def hook(self, enemy, mult, pull):
        """A hooked chain: a light blow that drags you toward the thrower, unless a shield stops it."""
        if self.enemy_strike(enemy, mult) <= 0:
            return
        player = self.player
        if abs(player.y - self.enemy_y(enemy)) > collision.STEP_HEIGHT + collision.STEP_SLACK:
            return  # out of his reach above or below (riding a lift): the chain only bites
        dx, dz = enemy.x - player.x, enemy.z - player.z
        d = math.hypot(dx, dz)
        room = d - enemy.radius - Player.RADIUS - 0.3  # never drags you into its body
        step = min(pull, room)
        if d > 0 and step > 0:
            player.cancel_lunge()
            self.hook_drag = HookDrag(enemy, dx / d, dz / d, step)
            enemy.reel = d
            self.game.message(f"The {enemy.name}'s hook drags you in!")

    @property
    def hooked(self):
        """Whether a chain is hauling you in this moment (walking is locked till it lets go)."""
        return self.hook_drag is not None

    def _update_hook_drag(self, dt):
        """Hauls you on along the chain by this frame's share of the drag, in small steps so a wall stops
        you, never past the thrower's reach; it lets go at the end, when he falls, or when you die."""
        drag = self.hook_drag
        if drag is None:
            return
        player, enemy = self.player, drag.enemy
        if not player.alive or not enemy.alive or self.fog_walk is not None or self.terrain.plunging:
            return self._let_go()
        drag.age += dt
        want = drag.pull * drag.share(drag.age) - drag.done
        room = math.hypot(enemy.x - player.x, enemy.z - player.z) - enemy.radius - Player.RADIUS - 0.3
        want = min(want, room)
        if want > 0:
            ox, oz = player.x, player.z
            for _ in range(4):
                player.x, player.z = collision.move(
                    self.map,
                    player.x,
                    player.z,
                    drag.dx * want / 4,
                    drag.dz * want / 4,
                    radius=Player.RADIUS,
                    blocked=self.blocker,
                )
            got = math.hypot(player.x - ox, player.z - oz)
            drag.done += want
            if got < want * 0.5:  # caught on a wall: the chain can haul you no further
                return self._let_go()
        enemy.reel = math.hypot(enemy.x - player.x, enemy.z - player.z)
        if drag.age >= drag.DRAG_TIME or room <= 0:
            self._let_go()

    def _let_go(self):
        if self.hook_drag is not None:
            self.hook_drag.enemy.reel = 0.0
        self.hook_drag = None

    def enemy_fire(self, enemy, kind="shot"):
        if kind == "cinders":
            # A fan of three embers: step sideways out of the spread, or between two of them.
            for spread in (-0.28, 0.0, 0.28):
                self._fire_one(enemy, kind, spread)
            self.game.sfx("spell")
            return
        if kind == "bile":
            # A fan of bile spewed from the gullet: four gobbets, the gaps between them wide enough
            # to slip through.
            for spread in (-0.36, -0.12, 0.12, 0.36):
                self._fire_one(enemy, kind, spread)
            self.game.sfx("hiss", 0.9)
            return
        if kind == "spew":
            # A Bilegut's spew: three gobbets of violet bile in a narrow fan. Step wide of it.
            for spread in (-0.2, 0.0, 0.2):
                self._fire_one(enemy, kind, spread)
            self.game.sfx("hiss", 0.8)
            return
        if kind == "frost_lance":
            # A fan of three lances of moon-frost: each that strikes numbs your legs. Step out of the
            # fan, or between two of its lances.
            for spread in (-LANCE_FAN, 0.0, LANCE_FAN):
                self._fire_one(enemy, kind, spread)
            self.game.sfx("motes", 0.8)
            return
        if kind == "spadeful":
            # A spadeful of grave ash flung in a fan of five clods: each that hits clogs your stride.
            for spread in (-0.44, -0.22, 0.0, 0.22, 0.44):
                self._fire_one(enemy, kind, spread)
            self.game.sfx("quake", 0.5)
            return
        self._fire_one(enemy, kind)
        self.game.sfx("spell")

    def _fire_one(self, enemy, kind, spread=0.0):
        web = kind == "web"
        ash = kind == "spadeful"
        y = self.enemy_y(enemy) + (enemy.type.hover or enemy.type.mouth or 1.2)
        player = self.player
        speed = (
            7.5
            if web
            else 11
            if enemy.type.shot == "arrow"
            else LANCE_SPEED
            if enemy.type.shot == "lance"
            else 6
        )
        dx, dy, dz = shots.toward(
            enemy.x, y, enemy.z, player.x, player.y + shots.AIM_HEIGHT, player.z, speed, spread
        )
        lead = enemy.radius / speed  # leaves from the edge of its body
        damage = enemy.type.damage
        if kind in ("web", "cinders", "spadeful", "fireball", "bile", "frost_lance", "spew"):
            damage = rround(damage * MOVES[kind][2])
        self.projectiles.append(
            Projectile(
                x=enemy.x + dx * lead,
                y=y + dy * lead,
                z=enemy.z + dz * lead,
                dx=dx,
                dy=dy,
                dz=dz,
                life=4.0,
                damage=damage,
                hostile=True,
                rgb=(230, 230, 220) if web else ASH_CLOD if ash else enemy.type.shot_rgb,
                source=enemy.name,
                effect="web" if web else "ash" if ash else enemy.type.shot,
                inflicts=enemy.type.inflicts,
            )
        )

    def tail_lash(self, enemy):
        """Mother Gnawl whips her tail round through the arc behind her: it lands only on someone still
        standing there, in its reach."""
        player = self.player
        self.game.sfx("swing", 0.8)
        d = math.hypot(player.x - enemy.x, player.z - enemy.z)
        reached = player.alive and enemy.behind_me(player.x, player.z) and d <= enemy.tail_reach() + 0.3
        if reached and self.enemy_strike(enemy, MOVES["tail_lash"][2]) > 0:
            self.game.message(f"{enemy.type.called}'s tail lashes you!")

    def squeal(self, enemy):
        """Mother Gnawl rears and squeals: within SQUEAL_RADIUS, from any side, it pierces you (no
        shield stops a sound) and leaves you stumbling. Be out of earshot when she rears."""
        floor = self.enemy_y(enemy)
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, floor, SQUEAL_RADIUS, style="squeal"))
        self.game.sfx("enemy_die", 1.0)
        player = self.player
        if player.alive and math.hypot(player.x - enemy.x, player.z - enemy.z) <= SQUEAL_RADIUS:
            dmg = foe_harm(enemy.type.damage * MOVES["squeal"][2])
            self.game.hurt_player(max(rround(dmg - player.inventory.defense * 0.3), 1), enemy.name)
            player.webbed_t = max(player.webbed_t, SQUEAL_STAGGER)
            self.game.message(f"{enemy.type.called}'s squeal pierces your skull!")

    def burrow_burst(self, enemy):
        """Mother Gnawl bursts up out of the muck where her burrow has brought her, in a ring of filth
        (`Eruption` style "filth", only for show): within BURROW_RADIUS of her it is a heavy blow, as
        any shield allows, and the filth builds rot in you. Be elsewhere when the ripple stops."""
        spots = [(enemy.x, enemy.z)]
        for i in range(BURST_SPOUTS):
            a = enemy.yaw + i * math.tau / BURST_SPOUTS
            spots.append((enemy.x + math.cos(a) * BURST_RING, enemy.z + math.sin(a) * BURST_RING))
        for n, (x, z) in enumerate(spots):
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable:
                continue
            # Already bursting (no warning circle: the ripple was the warning), the ring a beat behind.
            delay = -Eruption.WARN if n == 0 else 0.06 - Eruption.WARN
            self.eruptions.append(Eruption(x, z, tile.floor, delay=delay, damage=0, style="filth"))
        self.game.sfx("splash", 0.7)
        self.game.sfx("quake", 0.9)
        player = self.player
        if not player.alive or math.hypot(player.x - enemy.x, player.z - enemy.z) > BURROW_RADIUS:
            return
        if self.enemy_strike(enemy, MOVES["burrow"][2], inflicts=BURROW_ROT) > 0:
            self.game.message(f"{enemy.type.called} bursts up under you in a spray of filth!")

    def engulf(self, enemy):
        """The Sodden Pall's lurch has passed over you: it flows over you (a heavy blow, as any shield
        allows), and for ENGULF_GLOOM seconds after it lets you go the dark of its insides stays on
        your eyes."""
        if self.enemy_strike(enemy, MOVES["engulf"][2]) > 0:
            self.gloom_t = ENGULF_GLOOM
            self.game.sfx("hiss", 1.0)
            self.game.message(f"{enemy.type.called} flows over you, and lets you go!")

    def blink(self, enemy):
        """A blinker steps through the moonlight: mist where it stood, and it steps out BLINK_BEHIND
        behind you, or beside you if a wall, a drop or a body is in the way there (on its own floor,
        never across a chasm onto another level). Where there is nowhere to stand it stays put."""
        player = self.player
        fx, fz = player.forward()
        floor = self.enemy_y(enemy)
        for ax, az in ((-fx, -fz), (fz, -fx), (-fz, fx), (fx, fz)):
            x, z = player.x + ax * BLINK_BEHIND, player.z + az * BLINK_BEHIND
            tile = self.map.tile_at(x, z)
            tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
            if tile.hazardous or not collision.passable(self.map, tx, tz, floor, blocked=self.blocker):
                continue
            if abs(tile.floor - floor) > collision.STEP_HEIGHT + collision.STEP_SLACK or not self.can_see(
                player.x, player.z, x, z
            ):
                continue
            if any(e is not enemy and e.alive and math.hypot(e.x - x, e.z - z) < e.radius + enemy.radius
                   for e in self.enemies):  # fmt: skip
                continue
            self.shockwaves.append(Shockwave(enemy.x, enemy.z, floor, BLINK_MIST, style="blink"))
            enemy.x, enemy.z = x, z
            self.shockwaves.append(Shockwave(x, z, tile.floor, BLINK_MIST, style="blink"))
            self.game.sfx("swoosh", 0.9)
            if enemy.type.boss:
                self.game.message(f"{enemy.type.called} steps out of the moonlight behind you!")
            return True
        return False

    def moonbeam(self, enemy):
        """The Duchess calls the moon down: a shaft of moonlight where you stand, and one to either side
        of you, across your facing (`Eruption` style "moon"). Step forward or back out of the line."""
        player = self.player
        damage = rround(enemy.type.damage * MOVES["moonbeam"][2])
        fx, fz = player.forward()
        spots = [(player.x, player.z, 0.0)]
        for side in (-1, 1):
            spots.append((player.x - fz * side * MOONBEAM_ASIDE, player.z + fx * side * MOONBEAM_ASIDE, 0.15))
        self._moonlight(spots, damage)
        self.game.message("The moonlight gathers over you!")

    def _sleepers(self, enemy):
        """The foes a bell rung by `enemy` would wake: statues on their perches and anything standing
        idle, within TOLL_RADIUS of it (never a boss)."""
        return [
            e
            for e in self.enemies
            if e is not enemy
            and not e.type.boss
            and (e.perched or e.state == "idle")
            and math.hypot(e.x - enemy.x, e.z - enemy.z) <= TOLL_RADIUS
        ]

    def can_toll(self, enemy):
        """A sexton rings its bell only when there is something near it to wake."""
        return bool(self._sleepers(enemy))

    def toll(self, enemy):
        """A sexton raises its staff and tolls through it: a ring of teal mortar-light runs out from it,
        and every sleeper within TOLL_RADIUS of it wakes and comes for you. Kill a sexton before it gets
        the chance."""
        self._mote_ring(enemy.x, self.enemy_y(enemy) + 1.0, enemy.z, TOLL_RADIUS, TOLL_RING_TIME, MORTAR_TEAL)
        woke = self._sleepers(enemy)
        for e in woke:
            if e.perched:
                e.rouse()
            else:
                e.alert()
        self.game.sfx("bell", 0.8)
        if woke:
            self.game.message(f"{enemy.type.called} raises its staff, and the stone stirs!")

    def quake(self, enemy):
        """The Keystone stamps: a ring of shock runs out along the floor to QUAKE_RADIUS. It rises only
        beyond QUAKE_SAFE of its body, so it passes under whoever stands in close; out past its reach
        you are safe as well. No shield stops the ground."""
        floor = self.enemy_y(enemy)
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, floor, QUAKE_RADIUS))
        self.game.sfx("quake", 1.2)
        player = self.player
        d = math.hypot(player.x - enemy.x, player.z - enemy.z)
        if player.alive and enemy.radius + QUAKE_SAFE < d <= QUAKE_RADIUS and self.level_with(enemy):
            dmg = foe_harm(enemy.type.damage * MOVES["quake"][2])
            self.game.hurt_player(max(rround(dmg - player.inventory.defense * 0.3), 1), enemy.name)
            self.game.message("The ground heaves under you!")

    # --- the Keystone's mortar-light --------------------------------------------------------

    def _core_burst(self, x, z, delay, damage, radius=None, warn=None, origin=None):
        """A burst of the Keystone's mortar-light at (x, z), unless a wall or the chasm is there."""
        tile = self.map.tile_at(x, z)
        if tile.solid or not tile.walkable or tile.needs_footing:
            return None
        f = Eruption(
            x,
            z,
            tile.floor,
            delay=delay,
            damage=damage,
            radius=radius,
            warn=warn,
            origin=origin,
            style="core",
        )
        self.eruptions.append(f)
        return f

    def shard_head(self, enemy):
        """Where the Keystone tears loose the shards it rains down: over its head, its fists raised."""
        return enemy.x, self.enemy_y(enemy) + SHARD_HIGH, enemy.z

    def slab_smash(self, enemy):
        """The Keystone brings a slab of a forearm down before it: a great burst of light where it
        lands, SLAB_REACH ahead along the way it faces (it stopped turning partway through the windup),
        with little warning; then the shards it scatters burst in a ring round it. Step aside from the
        line it swings along while it heaves the slab back overhead."""
        c, sn = math.cos(enemy.yaw), math.sin(enemy.yaw)
        x, z = enemy.x + c * SLAB_REACH, enemy.z + sn * SLAB_REACH
        damage = rround(enemy.type.damage * MOVES["slab_smash"][2])
        self._core_burst(x, z, 0.0, damage, radius=SMASH_RADIUS, warn=SMASH_WARN)
        for i in range(SMASH_SHARDS):
            a = enemy.yaw + (i + 0.5) * math.tau / SMASH_SHARDS
            self._core_burst(x + math.cos(a) * SMASH_SCATTER, z + math.sin(a) * SMASH_SCATTER,
                             0.15 + 0.05 * i, rround(damage * 0.5))  # fmt: skip
        self.shockwaves.append(Shockwave(x, z, self.enemy_y(enemy), SMASH_RADIUS + 1.0, style="core"))
        self.game.sfx("quake", 1.1)
        self.game.sfx("eruption", 0.8)

    def core_beam(self, enemy):
        """Second phase: the Keystone rakes a beam of the mortar-light from its heart along the floor,
        a line of bursts from its feet toward you and on past you, each a moment after the one before
        (the gargoyles' breath, in light). Step sideways out of the line."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["core_beam"][2])
        s, n = enemy.radius + 0.6, 0
        while s <= d + BREATH_PAST:
            if not self._core_burst(enemy.x + ux * s, enemy.z + uz * s, n * 0.12, damage):
                break
            s += BREATH_STEP
            n += 1
        self.game.sfx("breath", 0.9)

    def shard_rain(self, enemy):
        """Second phase: the Keystone shakes its fists over its head and shards of its shell rain down
        round you, still lit, each flung out on an arc: one where you stand, then rings of them farther
        out (SHARD_RINGS), one after another. Keep moving, and read where they glow."""
        player = self.player
        damage = rround(enemy.type.damage * MOVES["shard_rain"][2])
        origin = self.shard_head(enemy)
        self._core_burst(player.x, player.z, 0.0, damage, origin=origin)
        turn = random.random() * math.tau
        n = 1
        for radius, count in SHARD_RINGS:
            for i in range(count):
                a = turn + (i + 0.5 * (radius > SHARD_RINGS[0][0])) * math.tau / count
                x, z = player.x + math.cos(a) * radius, player.z + math.sin(a) * radius
                self._core_burst(x, z, min(SHARD_STAGGER * n, SHARD_SPAN), damage, origin=origin)
                n += 1
        self.game.sfx("eruption", 0.7)
        self.game.message("Shards of the Keystone's shell rain down, burning with its light!")

    def core_nova(self, enemy):
        """Second phase: the Keystone drives its fists down at its feet, and rings of light burst out
        round it one after another (NOVA_RINGS), each turned half a gap from the last. Stand in a gap
        of each ring as it comes, or keep beyond the last."""
        damage = rround(enemy.type.damage * MOVES["core_nova"][2])
        for k, (radius, count) in enumerate(NOVA_RINGS):
            for i in range(count):
                a = enemy.yaw + (i + 0.5 * (k % 2)) * math.tau / count
                self._core_burst(
                    enemy.x + math.cos(a) * radius, enemy.z + math.sin(a) * radius, NOVA_GAP * k, damage
                )
        self.shockwaves.append(
            Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), NOVA_RINGS[-1][0], style="core")
        )
        self.game.sfx("quake", 1.2)
        self.game.message("The Keystone drives its fists into the ground, and its light runs out from it!")

    def pillar_crush(self, enemy):
        """The Keystone hammers both fists down before it like falling pillars: a wide burst of light
        PILLAR_REACH ahead along the way it faces, its fists raised high the only warning. Up close,
        step round its flank (it turns slowly) or back out of reach while they are raised."""
        c, sn = math.cos(enemy.yaw), math.sin(enemy.yaw)
        x, z = enemy.x + c * PILLAR_REACH, enemy.z + sn * PILLAR_REACH
        damage = rround(enemy.type.damage * MOVES["pillar_crush"][2])
        self._core_burst(x, z, 0.0, damage, radius=PILLAR_RADIUS, warn=PILLAR_WARN)
        self.shockwaves.append(Shockwave(x, z, self.enemy_y(enemy), PILLAR_RADIUS + 1.5))
        self.shockwaves.append(Shockwave(x, z, self.enemy_y(enemy), PILLAR_RADIUS, style="core"))
        self.game.sfx("quake", 1.3)
        self.game.sfx("crack", 0.7)

    def fault_line(self, enemy):
        """The Keystone stamps, and the floor splits toward you: a fault of the mortar-light glows all
        along a line from its feet to FAULT_PAST beyond you at once, then bursts up along it, running
        out from its feet. Step sideways off the line while it glows."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["fault_line"][2])
        s, n = enemy.radius + 0.6, 0
        while s <= d + FAULT_PAST:
            x, z = enemy.x + ux * s, enemy.z + uz * s
            if not self._core_burst(x, z, 0.0, damage, radius=FAULT_RADIUS, warn=FAULT_WARN + n * FAULT_RUN):
                break
            s += FAULT_STEP
            n += 1
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), enemy.radius + 1.5))
        self.game.sfx("quake", 1.0)
        self.game.sfx("crack", 0.9)

    def hurl(self, enemy):
        """The Keystone lets fly the boulder it heaved up overhead: lobbed on an arc to where you stand
        now, its shadow glowing on the floor there while it flies (BOULDER_FLIGHT). Get out from under
        it; where it lands it bursts into shards (`_boulder_lands`)."""
        player = self.player
        tile = self.map.tile_at(player.x, player.z)
        if tile.solid or not tile.walkable:
            return None
        c, sn = math.cos(enemy.yaw), math.sin(enemy.yaw)
        hands = (
            enemy.x + c * BOULDER_AHEAD,
            self.enemy_y(enemy) + BOULDER_HIGH,
            enemy.z + sn * BOULDER_AHEAD,
        )
        f = Eruption(
            player.x,
            player.z,
            tile.floor,
            damage=rround(enemy.type.damage * MOVES["hurl"][2]),
            origin=hands,
            style="boulder",
            radius=BOULDER_RADIUS,
            warn=BOULDER_FLIGHT,
            arc=BOULDER_ARC,
        )
        self.eruptions.append(f)
        self.game.sfx("lob", 1.0)
        self.game.sfx("swoosh", 0.8)
        return f

    def _boulder_lands(self, f):
        """A hurled boulder comes down: it crushes whoever stands under it (a raised shield toward its
        thrower takes what it can), and bursts into BOULDER_SHARDS shards of the light flung out round
        it, each bursting up where it lands BOULDER_SCATTER off."""
        f.spent = True  # its blow is dealt here, not as a burst of fire
        player = self.player
        self.shockwaves.append(Shockwave(f.x, f.z, f.floor, f.radius + 1.2))
        self.sfx_near("boulder", f.x, f.z, *ERUPTION_SOUND)
        level = -REACH_BELOW <= player.y - f.floor <= FIRE_ABOVE
        if player.alive and level and math.hypot(player.x - f.x, player.z - f.z) <= f.radius:
            ox, _, oz = f.origin
            dmg = max(rround(foe_harm(f.damage) - player.inventory.defense * 0.3), 1)
            if self.strike_player(dmg, ERUPTION_SOURCES["boulder"], ox, oz) > 0:
                self.game.message("The boulder crushes you!")
        turn = random.random() * math.tau
        for i in range(BOULDER_SHARDS):
            a = turn + i * math.tau / BOULDER_SHARDS
            x, z = f.x + math.cos(a) * BOULDER_SCATTER, f.z + math.sin(a) * BOULDER_SCATTER
            self._core_burst(x, z, 0.0, rround(f.damage * 0.5), warn=BOULDER_SHARD_FLIGHT,
                             origin=(f.x, f.floor + 1.0, f.z))  # fmt: skip

    def moonfall(self, enemy):
        """Second phase: the moon rains down round you, a shaft where you stand and then rings of them
        farther out (MOONFALL_RINGS). Stand in a gap between the shafts of a ring."""
        player = self.player
        damage = rround(enemy.type.damage * MOVES["moonfall"][2])
        spots = [(player.x, player.z, 0.0)]
        for n, (radius, count, delay) in enumerate(MOONFALL_RINGS):
            for i in range(count):
                a = (i + 0.5 * n) * 2 * math.pi / count + enemy.yaw
                spots.append((player.x + math.cos(a) * radius, player.z + math.sin(a) * radius, delay))
        self._moonlight(spots, damage)
        self.game.message(f"{enemy.type.called} raises her glaive, and the moon falls!")

    def _moonlight(self, spots, damage):
        for x, z, delay in spots:
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable:
                continue
            self.eruptions.append(Eruption(x, z, tile.floor, delay=delay, damage=damage, style="moon"))
        self.game.sfx("ward", 0.8)

    def dark_here(self):
        """How dark it is where you stand (0..1): the tile's own darkness, or deeper while the dark of
        the Pall's insides is still on your eyes."""
        dark = self.map.tile_at(self.player.x, self.player.z).dark
        return max(dark, ENGULF_DARK) if self.gloom_t > 0 else dark

    def summon(self, enemy, type_id, count):
        """A boss calls `count` of its brood, spread out around itself."""
        self._spawn_round(enemy, EnemyTypes.get(type_id), count)
        self.game.sfx("enemy_die", 0.5)
        self.game.message(
            f"{enemy.type.called} shrieks, and {'her' if enemy.type.proper else 'its'} brood answers."
        )

    def _spawn_round(self, enemy, type_, count):
        """`count` foes of `type_` spread round `enemy`, already after you (where a wall is in the way,
        on its own spot)."""
        self._spawn_ring(type_, enemy.x, enemy.z, count, enemy.radius + 0.8, enemy.yaw + math.pi / 2)

    def _spawn_ring(self, type_, cx, cz, count, radius, yaw=0.0):
        """`count` foes of `type_` in a ring round (cx, cz), already after you (where a wall is in the
        way, at its centre)."""
        for i in range(count):
            a = yaw + i * 2 * math.pi / count
            x = cx + math.cos(a) * radius
            z = cz + math.sin(a) * radius
            tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
            if not collision.passable(self.map, tx, tz, self.map.floor_at(cx, cz), blocked=self.blocker):
                x, z = cx, cz
            child = Enemy(type_, x, z, yaw=a)
            child.state = "chase"
            self.enemies.append(child)

    def grasp_sweep(self, enemy):
        """Herran rakes his eight arms round him, low: whoever is within GRASP_SWEEP_REACH of him, on any
        side, is struck. Back off out of their reach, or jump in close behind his raised guard."""
        player = self.player
        if math.hypot(player.x - enemy.x, player.z - enemy.z) <= GRASP_SWEEP_REACH:
            self.enemy_strike(enemy, MOVES["grasp_sweep"][2])
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), GRASP_SWEEP_REACH))
        self.game.sfx("swoosh", 1.0)

    def hand_rain(self, enemy):
        """Herran plunges his arms into the floor, and grafted hands burst up out of it in a line from
        his feet toward you and past you, one after another (`Eruption` style "grafts"): each that
        catches you holds you a moment. Step sideways off the line while its seam glows."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["hand_rain"][2])
        s, n = enemy.radius + 0.6, 0
        while s <= d + FAULT_PAST:
            x, z = enemy.x + ux * s, enemy.z + uz * s
            if not self._graft(x, z, damage, FAULT_WARN + n * FAULT_RUN):
                break
            s += FAULT_STEP
            n += 1
        self.game.sfx("quake", 0.9)

    def _graft(self, x, z, damage, warn, radius=FAULT_RADIUS, style="grafts"):
        """A burst of grafted hands (or another `style` of eruption) up out of the floor at (x, z),
        unless a wall, the chasm or deep water is there. Returns it, or None."""
        tile = self.map.tile_at(x, z)
        if tile.solid or not tile.walkable or tile.needs_footing:
            return None
        f = Eruption(x, z, tile.floor, damage=damage, radius=radius, warn=warn, style=style)
        self.eruptions.append(f)
        return f

    def elixir_hurl(self, enemy):
        """Herran lobs a flask of his elixir from a hand held high, on an arc to where you stand now:
        its ring glows there while it flies (ELIXIR_WARN), and it bursts in a toxic splash. Get out
        from under it."""
        player = self.player
        damage = rround(enemy.type.damage * MOVES["elixir_hurl"][2])
        if self._lob_elixir(enemy, player.x, player.z, damage, ELIXIR_WARN, ELIXIR_HIGH):
            self.game.sfx("lob", 0.9)

    def _lob_elixir(self, enemy, x, z, damage, warn, high):
        """A flask of Herran's elixir lobbed from `high` over his feet to burst at (x, z) after `warn`
        seconds, its ring glowing there meanwhile; none where a wall or the chasm is. Returns it."""
        tile = self.map.tile_at(x, z)
        if tile.solid or not tile.walkable or tile.needs_footing:
            return None
        origin = (enemy.x, self.enemy_y(enemy) + high, enemy.z)
        f = Eruption(x, z, tile.floor, damage=damage, radius=ELIXIR_RADIUS, warn=warn, origin=origin,
                     style="elixir")  # fmt: skip
        self.eruptions.append(f)
        return f

    def embrace(self, enemy):
        """Second phase: Herran clamps all eight arms round you at once, as his mother would hold you: a
        great blow if you are within EMBRACE_REACH, and you are held a moment after it."""
        player = self.player
        if math.hypot(player.x - enemy.x, player.z - enemy.z) > EMBRACE_REACH:
            self.game.sfx("swoosh", 0.8)
            return
        if self.enemy_strike(enemy, MOVES["embrace"][2]) > 0:
            player.webbed_t = max(player.webbed_t, EMBRACE_HOLD)
            self.game.message("Eight hands close round you!")
        self.game.sfx("crack", 0.8)

    def solar_gaze(self, enemy):
        """Second phase: Herran turns the sun's light out of his crown of eyes on you, a line of bursts
        of sunlight from his feet toward you and on past you, each a moment after the one before
        (`Eruption` style "sun"). Step sideways out of the line."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["solar_gaze"][2])
        s, n = enemy.radius + 0.6, 0
        while s <= d + BREATH_PAST:
            x, z = enemy.x + ux * s, enemy.z + uz * s
            tile = self.map.tile_at(x, z)
            if tile.solid or not tile.walkable or tile.needs_footing:
                break
            self.eruptions.append(Eruption(x, z, tile.floor, delay=n * 0.12, damage=damage, style="sun"))
            s += BREATH_STEP
            n += 1
        self.game.sfx("breath", 0.9)

    def beast_rake(self, enemy):
        """The beast's arms, his lowest pair, thick and hooked, rake a wide arc before him: whoever is
        within BEAST_RAKE_REACH and inside BEAST_RAKE_ARC of the way he faces is torn open, and bleeds
        deep (RAKE_BLEED). Behind him, or round his flank, it passes you by."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        off = abs((math.atan2(dz, dx) - enemy.yaw + math.pi) % math.tau - math.pi)
        in_reach = math.hypot(dx, dz) <= BEAST_RAKE_REACH and off <= BEAST_RAKE_ARC
        if in_reach and self.enemy_strike(enemy, MOVES["beast_rake"][2], inflicts=RAKE_BLEED) > 0:
            self.game.message("The beast's claws tear through you!")
        self.game.sfx("swoosh", 0.7)

    def hand_cage(self, enemy):
        """All eight arms plunged into the floor: grafted hands burst up in a ring CAGE_RADIUS round
        where you stand (CAGE_HANDS of them, but for the one on your far side from him), and a moment
        later more burst up inside it, where you stood. Walk out through the gap, away from him, while
        the seams glow; stand still and they close on you. Each that catches you holds you."""
        player = self.player
        away = math.atan2(player.z - enemy.z, player.x - enemy.x)
        damage = rround(enemy.type.damage * MOVES["hand_cage"][2])
        for i in range(1, CAGE_HANDS):  # the 0th, straight on away from him, is the gap
            a = away + i * math.tau / CAGE_HANDS
            self._graft(player.x + math.cos(a) * CAGE_RADIUS, player.z + math.sin(a) * CAGE_RADIUS, damage,
                        CAGE_WARN)  # fmt: skip
        self._graft(player.x, player.z, damage, CAGE_WARN + CAGE_CLOSE, radius=CAGE_HEART)
        self.game.sfx("quake", 0.8)
        self.game.message("Hands claw up out of the floor all round you!")

    def flask_volley(self, enemy):
        """Second phase: his four men's arms each lob a flask in turn, VOLLEY_STAGGER apart: at where
        you stand, then either side of you and on beyond you, so strafing or backing away from him runs
        you under the next. Step in toward him, out of the spread."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        damage = rround(enemy.type.damage * MOVES["flask_volley"][2])
        spots = (
            (0.0, 0.0),
            (-VOLLEY_SPREAD, 0.0),
            (VOLLEY_SPREAD, 0.0),
            (0.0, VOLLEY_SPREAD),
        )  # (across, beyond) you
        for k, (across, beyond) in enumerate(spots):
            x = player.x - uz * across + ux * beyond
            z = player.z + ux * across + uz * beyond
            self._lob_elixir(enemy, x, z, damage, ELIXIR_WARN + k * VOLLEY_STAGGER, ELIXIR_HIGH - 0.3 * k)
        self.game.sfx("lob", 0.8)

    def cradle_slam(self, enemy):
        """Second phase: every arm raised high and clasped together, brought down at once before him
        like a cradle dropped: a great blow on whoever is within CRADLE_RADIUS of him, on any side, and
        the floor splits on toward you, CRADLE_LINE bursts of grafted hands. Get well back while his
        arms are raised, and step off the line."""
        player = self.player
        dx, dz = player.x - enemy.x, player.z - enemy.z
        d = math.hypot(dx, dz)
        if d <= CRADLE_RADIUS:
            self.enemy_strike(enemy, MOVES["cradle_slam"][2])
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), CRADLE_RADIUS))
        ux, uz = (dx / d, dz / d) if d > 1e-6 else (math.cos(enemy.yaw), math.sin(enemy.yaw))
        damage = rround(enemy.type.damage * MOVES["hand_rain"][2])
        for n in range(CRADLE_LINE):
            s = CRADLE_RADIUS + 0.4 + n * FAULT_STEP
            if not self._graft(enemy.x + ux * s, enemy.z + uz * s, damage, FAULT_WARN + n * FAULT_RUN):
                break
        self.game.sfx("quake", 1.3)
        self.game.sfx("crack", 0.8)

    # --- the twin sentinels ----------------------------------------------------------------------

    def shield_bash(self, enemy):
        """The Bulwark's charge runs into you: its tower shield strikes, and throws you SHIELD_SHOVE
        back along its way (a shield of your own takes the blow, never the shove). Step aside while it
        lowers its shield to come."""
        if not self.level_with(enemy):
            return
        self.enemy_strike(enemy, MOVES["shield_charge"][2])
        c, sn = math.cos(enemy.yaw), math.sin(enemy.yaw)
        self._knock_player(c * SHIELD_SHOVE, sn * SHIELD_SHOVE)
        self.game.sfx("quake", 1.5)
        self.game.message("The Bulwark's shield throws you back!")

    def rampart_slam(self, enemy):
        """Second phase: the Bulwark drives its shield's edge down into the floor, and it splits toward
        you in a fan of three faults of fire (RAMPART_FAN apart), each glowing all along before it
        bursts up, running out from its feet. Stand between them farther out, or step off the fan."""
        player = self.player
        ahead = math.atan2(player.z - enemy.z, player.x - enemy.x)
        damage = rround(enemy.type.damage * MOVES["rampart_slam"][2])
        for spread in (-RAMPART_FAN, 0.0, RAMPART_FAN):
            ux, uz = math.cos(ahead + spread), math.sin(ahead + spread)
            s, n = enemy.radius + 0.6, 0
            while s <= RAMPART_LENGTH:
                x, z = enemy.x + ux * s, enemy.z + uz * s
                if not self._graft(x, z, damage, FAULT_WARN + n * FAULT_RUN, radius=0.9, style="fire"):
                    break
                s += FAULT_STEP
                n += 1
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), enemy.radius + 1.5))
        self.game.sfx("quake", 1.1)
        self.game.sfx("crack", 1.0)

    def whirlwind(self, enemy):
        """The Blade Sentinel spins once round, its long blade held out: whoever is within its reach
        and WHIRLWIND_REACH more, on any side, is struck. Back well off; behind it is no safer."""
        player = self.player
        reach = enemy.type.reach + WHIRLWIND_REACH
        if math.hypot(player.x - enemy.x, player.z - enemy.z) <= reach:
            self.enemy_strike(enemy, MOVES["whirlwind"][2])
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), reach))
        self.game.sfx("swoosh", 1.2)

    def sky_rend(self, enemy):
        """Second phase: the Blade Sentinel leaps at where you stand (Enemy._pounce), and the floor
        there glows while it is in the air (a ring SKY_REND_RADIUS round): it comes down blade-first in
        a burst of fire. Get out of the ring."""
        player = self.player
        speed, longest = LEAPS["sky_rend"]
        flight = min(math.hypot(player.x - enemy.x, player.z - enemy.z) / speed, longest)
        damage = rround(enemy.type.damage * MOVES["sky_rend"][2])
        self._graft(player.x, player.z, damage, max(flight, 0.3), radius=SKY_REND_RADIUS, style="fire")
        self.game.sfx("swoosh", 0.6)

    def sky_rend_land(self, enemy):
        """It comes down: the ground shakes round it (the burst marked where it was going does the
        harm)."""
        self.shockwaves.append(Shockwave(enemy.x, enemy.z, self.enemy_y(enemy), SKY_REND_RADIUS + 1.0))
        self.game.sfx("quake", 1.4)

    def can_shed(self, enemy):
        """Whether the Pall may slough off more clots: not while SHED_MAX of them still crawl."""
        alive = sum(e.alive and e.type.id == enemy.type.sheds for e in self.enemies)
        return enemy.type.sheds is not None and alive < SHED_MAX

    def shed(self, enemy):
        """The Pall sloughs SHED_COUNT clots of itself off its hem, and they crawl at you."""
        if not self.can_shed(enemy):
            return
        self._spawn_round(enemy, EnemyTypes.get(enemy.type.sheds), SHED_COUNT)
        self.game.sfx("hiss", 1.0)
        self.game.message(f"{enemy.type.called} sloughs off clots of itself, and they crawl at you!")

    def split(self, enemy):
        """A slain splitter bursts into `split_count` of its `splits` type, spread round where it fell
        and already after you. Returns them (none for a foe that does not split)."""
        t = enemy.type
        if not t.splits:
            return []
        type_ = EnemyTypes.get(t.splits)
        y = self.enemy_y(enemy)
        out = []
        for i in range(t.split_count):
            a = enemy.yaw + math.pi / 2 + i * 2 * math.pi / t.split_count
            x = enemy.x + math.cos(a) * enemy.radius * 0.8
            z = enemy.z + math.sin(a) * enemy.radius * 0.8
            tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
            if not collision.passable(self.map, tx, tz, y, blocked=self.blocker):
                x, z = enemy.x, enemy.z
            child = Enemy(type_, x, z, yaw=a)
            child.state = "chase"
            out.append(child)
        self.enemies.extend(out)
        self.game.sfx("hiss", 0.6)
        return out

    def player_floor(self):
        return self.terrain.floor(self.player.x, self.player.z)

    def update_terrain(self, dt):
        """River, ravine, platforms, currents, thorns, logs and spores acting on the player."""
        event = self.terrain.update(dt, self.player, self.game.hurt_player, blocked=self.blocker)
        for kind, amount in self.terrain.afflicts:
            self.afflict_player(kind, amount)
        for name, volume in self.terrain.sounds:
            self.game.sfx(name, volume)
        for lift in self.terrain.unlocked:
            self.flags.add(self._lift_key(lift))
        if self.terrain.refused:
            self.game.message(LIFT_LOCKED)
        if event == "fell":
            self.game.sfx("hurt")
            self.game.message(FALL_MESSAGES[self.terrain.fell_into])
        elif event == "fell_dead" and self.terrain.plunging and self.terrain.fell_into == "sea":
            self.game.sfx("hurt")
            self.game.message(DROWN_DEATHS[self.terrain.drowned_in])
        elif event == "fell_dead":
            self.game.sfx("hurt")
            self.game.sfx("crack", 0.8)
            self.game.message(FALL_DEATH)
        elif event == "drown":
            self.game.message(DROWN_MESSAGES[self.terrain.drowned_in])
        elif event == "plunge" and self.terrain.fell_into == "drop":
            self.game.sfx("swoosh", 0.6)
            self.game.message(DROP_MESSAGE)
        elif event == "plunge" and self.terrain.fell_through:
            self.game.message(PLUNGE_MESSAGES[self.terrain.fell_through])
        else:
            if event == "lift_unlocked" and self.terrain.unlocked[0].model in LIFT_FREED:
                self.game.message(LIFT_FREED[self.terrain.unlocked[0].model])
            elif event in HAZARD_MESSAGES:
                self.game.message(HAZARD_MESSAGES[event])
            if event and event.startswith("logs_"):
                self.game.sfx("heavy", 0.8)

    def enemy_y(self, enemy):
        floor = self.map.floor_at(enemy.x, enemy.z)
        if enemy.type.fly is None:
            return floor + enemy.alt  # on its thread, or dropping from it (`EnemyType.hang`)
        ground = floor if enemy.ground is None else enemy.ground
        return max(ground + enemy.alt, floor)

    # --- update --------------------------------------------------------------

    def update(self, dt):
        self._time += dt
        if self.fog_walk:
            self._update_fog_walk(dt)
        for e in self.enemies:
            was, rose = e.state, e.rise_progress
            e.update(dt, self)
            if e.type.fly is not None:
                self._ground(e)
            if e.state == "rising":
                self._rising(e, was != "rising", rose, dt)
            harm = e.status_tick(dt)
            if harm:
                self.game.damage_enemy(e, harm, stagger=False)
            if not e.alive:
                self._shed_ash(e, dt)
        self.enemies = [e for e in self.enemies if not e.gone]
        self._update_hook_drag(dt)
        self._update_core(dt)
        self.ash.update(dt)
        for p in self.props:
            if p.break_t < 1.0:
                p.break_t = min(p.break_t + dt / BREAK_TIME, 1.0)
            if p.kind == "npc":
                self._update_smith(p, dt)
            elif p.kind == "iron_maiden":
                self._update_maiden(p, dt)
            elif p.kind == "frog_idol" and p.open_t > 0:
                p.open_t = p.open_t + dt if p.open_t + dt < FROG_CROAK else 0.0
            elif p.kind == "house_door":
                step = dt * HOUSE_DOOR_RATE
                p.open_t = min(p.open_t + step, p.goal) if p.goal > p.open_t else max(p.open_t - step, p.goal)
            elif 0 < p.open_t < 1.0:
                p.open_t = min(p.open_t + dt * self._open_rate(p), 1.0)
        self._update_remnant()
        self._update_projectiles(dt)
        for g in self.gouts:
            g.age += dt
        self.gouts = [g for g in self.gouts if g.alive]
        self._update_hazards(dt)
        self._update_fire(dt)
        self._check_fall()
        self._update_crows(dt)
        self._push_player_out_of_bodies()
        self._push_player_out_of_boxes()
        self._update_thorns(dt)
        self._update_arenas()
        self._update_seals()
        self._update_hints()
        self._update_regions()

    def region_at(self, x, z):
        """The name of the region at the world point (x, z): its nearest marker's, or the map's own."""
        return regions.nearest(self.regions, x, z) or self.meta.get("name", self.name)

    def _update_regions(self):
        """Crossing into another named region (`world/regions.py`) raises its name over the screen. The
        region you start in is settled silently, from wherever you stand."""
        if not self.regions:
            return
        player = self.player
        if self.region is None:
            self.region = self.region_at(player.x, player.z)
            return
        name = self.regions.get((TileMap.tile_coord(player.x), TileMap.tile_coord(player.z)))
        if name and name != self.region:
            self.region = name
            self.game.announce_region(name)

    def _update_hints(self):
        """A tutorial hint shows the first time you step onto its tile, and never again (setting its
        `sets=` flag too, if it has one)."""
        if not self.player.alive:
            return
        here = (TileMap.tile_coord(self.player.x), TileMap.tile_coord(self.player.z))
        hint = hints.due(self.hints, here, self.flags, self.name)
        if hint is None:
            return
        self.flags.add(hint.flag(self.name))
        if hint.sets:
            self.flags.add(hint.sets)
        for line in hint.lines:
            self.game.message(line)

    def _update_thorns(self, dt):
        """Spikes stab up fully under your feet and bristle half-way as you come near."""
        player = self.player
        here = (TileMap.tile_coord(player.x), TileMap.tile_coord(player.z))
        for key, rise in self._thorns.items():
            x, z = TileMap.center(*key)
            if key == here:
                want = 1.0
            elif math.hypot(x - player.x, z - player.z) < THORN_SENSE:
                want = 0.55
            else:
                want = 0.0
            step = dt * (9 if want > rise else 1.2)
            self._thorns[key] = min(rise + step, want) if want > rise else max(rise - step, want)

    def _update_hazards(self, dt):
        player = self.player
        ptx, ptz = TileMap.tile_coord(player.x), TileMap.tile_coord(player.z)
        for h in self.hazards:
            near = math.hypot(h.x - player.x, h.z - player.z) < 7
            if isinstance(h, CrumbleFloor):
                self._update_crumble(h, dt, player.alive and (h.tx, h.tz) == (ptx, ptz))
                continue
            if isinstance(h, MagmaVent):
                self._update_vent(h, dt)
                continue
            if isinstance(h, FlameJet):
                if h.update(dt):
                    self.sfx_near("jet", h.x, h.z, *JET_SOUND)
                if player.alive and abs(player.y - h.floor) < 1.6:
                    dmg = h.hit(player.x, player.z)
                    if dmg:
                        self.game.hurt_player(
                            max(rround(dmg - player.inventory.defense * 0.3), 1), "The flames"
                        )
                continue
            if h.update(dt) and near:
                self.game.sfx("trap" if isinstance(h, SpikeTrap) else "swoosh", 0.5)
            if not player.alive:
                continue
            if isinstance(h, SpikeTrap):
                dmg = h.hit(player.x, player.z)
                if dmg:
                    self.game.hurt_player(dmg, "The spikes")
                continue
            hit = h.hit(player.x, player.z)
            if hit:
                dmg, px, pz = hit
                self.game.hurt_player(dmg, "The pendulum")
                self._knock_player(px, pz)

    def _update_smith(self, p, dt):
        """A smith at work rings his anvil each time his hammer lands (his model keeps the same time)."""
        if villagers.look(p.props.get("id")).idle != "smith":
            return
        t = self._time + p.tx  # the villager's own clock, as `world_view` gives `models.npc`
        if villagers.smith_blows(t - dt, t):
            self.sfx_near("anvil", p.x, p.z, *ANVIL_SOUND)

    def _update_crows(self, dt):
        """The crows take flight as you come near, with a clatter of wings, and are gone for good."""
        if not self.crows:
            return
        for c in crows.update(self.crows, dt, self.player.x, self.player.z):
            self.sfx_near("wings", c.x, c.z, WINGS_SOUND[0], WINGS_SOUND[1])
        self.crows = [c for c in self.crows if not c.gone]

    def sfx_near(self, name, x, z, volume, reach):
        """Plays a sound from (x, z), fading with your distance from it to silence at `reach`."""
        d = math.hypot(x - self.player.x, z - self.player.z)
        loud = volume * max(1 - d / reach, 0.0)
        if loud >= QUIET:
            self.game.sfx(name, loud)

    def _update_vent(self, h, dt):
        """A magma vent lobs its bombs: the first at you when you stand on open ground in its reach."""
        player = self.player
        spot = None
        if player.alive and h.reaches(player.x, player.z):
            tile = self.map.tile_at(player.x, player.z)
            if tile.walkable and not tile.hazardous and tile.open_sky:
                spot = (player.x, player.z, tile.floor)
        bombs = h.update(dt, spot)
        if bombs:
            self.eruptions.extend(bombs)
            self.sfx_near("lob", h.x, h.z, *LOB_SOUND)

    def _update_fire(self, dt):
        """The Executioner's fire columns and slam rings, the hands that burst up, and the Pall's gloom."""
        player = self.player
        self.gloom_t = max(self.gloom_t - dt, 0.0)
        for f in self.eruptions:
            burst = f.update(dt)
            if burst and f.style == "boulder":
                self._boulder_lands(f)
            elif burst:
                sound = {
                    "hands": "quake",
                    "moon": "motes",
                    "filth": "splash",
                    "core": "motes",
                    "sun": "motes",
                    "grafts": "quake",
                    "elixir": "splash",
                }.get(f.style, "eruption")
                self.sfx_near(sound, f.x, f.z, *(BOMB_SOUND if f.origin else ERUPTION_SOUND))
            if player.alive and -REACH_BELOW <= player.y - f.floor <= FIRE_ABOVE:  # not from a lift above it
                dmg = f.hit(player.x, player.z)
                if dmg:
                    hands = f.style == "hands"
                    if f.style == "moon":
                        player.chill_t = max(player.chill_t, LANCE_CHILL)
                    if f.origin is None:  # a foe's fire, not a magma vent's bomb
                        dmg = foe_harm(dmg)
                    hurt = max(rround(dmg - player.inventory.defense * 0.3), 1)
                    self.game.hurt_player(hurt, ERUPTION_SOURCES.get(f.style, "The fire"))
                    if hands:
                        player.webbed_t = max(player.webbed_t, GRASP_HOLD)
                    if f.style == "hands":
                        self.game.message("Hands of ash clutch at your legs!")
                    elif f.style == "moon":
                        self.game.message("The moonlight burns you with cold!")
                        self.afflict_player("frost", MOON_FROST)
                    elif f.style == "grafts":
                        player.webbed_t = max(player.webbed_t, GRASP_HOLD)
                        self.game.message("Grafted hands clutch at your legs!")
                    elif f.style == "elixir":
                        self.game.message("The elixir splashes over you, burning!")
                        self.afflict_player("toxic", ELIXIR_TOXIC)
        self.eruptions = [f for f in self.eruptions if not f.done]
        for w in self.shockwaves:
            w.update(dt)
        self.shockwaves = [w for w in self.shockwaves if not w.done]
        self._update_devils(dt)

    def _update_crumble(self, h, dt, player_on):
        change = h.update(dt, player_on)
        if change == "shaking":
            self.game.sfx("crack", 0.8)
        elif change == "fallen":
            self.map.set_override((h.tx, h.tz), None)
            self.game.sfx("door", 0.5)
        elif change == "solid":
            self.map.set_override((h.tx, h.tz), h.solid_tile())

    def _check_fall(self):
        """Remembers solid ground; a player who drops into a pit is hurt and hauled back to it."""
        player = self.player
        tx, tz = TileMap.tile_coord(player.x), TileMap.tile_coord(player.z)
        tile = self.map[tx, tz]
        if tile.lava:
            if player.alive and self._safe is not None and player.y <= tile.floor + 0.3:
                self._burn_in_lava()
            return
        crumbling = any(isinstance(h, CrumbleFloor) and (h.tx, h.tz) == (tx, tz) for h in self.hazards)
        if not tile.pit and not crumbling:
            if abs(player.y - tile.floor) < 0.05:
                self._safe = TileMap.center(tx, tz)
            return
        if not tile.pit or self._safe is None or not player.alive:
            return
        rim = self.map.floor_at(*self._safe)
        if player.y > rim - FALL_DEPTH:
            return
        self.game.hurt_player(FALL_DAMAGE, "The fall")
        self.game.message("You fall into the dark and claw your way back up.")
        if player.alive:
            player.place(*self._safe, player.yaw, self.map)

    def _burn_in_lava(self):
        """Lava sears a big share of your HP and you scramble back to the last solid ground."""
        player = self.player
        dmg = max(LAVA_MIN, rround(player.stats.max_hp * LAVA_SHARE))
        self.game.hurt_player(dmg, "The lava")
        self.game.sfx("hiss")
        self.game.message("The lava sears you! You scramble back onto the stone.")
        if player.alive:
            player.place(*self._safe, player.yaw, self.map)

    def _knock_player(self, dx, dz):
        """Shoves the player in small steps so walls stop the push (and ends a lunge under way)."""
        player = self.player
        player.cancel_lunge()
        for _ in range(8):
            player.x, player.z = collision.move(
                self.map, player.x, player.z, dx / 8, dz / 8, radius=Player.RADIUS, blocked=self.blocker
            )

    def body_span(self, enemy):
        """(base y, height) of an enemy's body in world space, for the ash dissolve."""
        t = enemy.type
        base = self.enemy_y(enemy)
        if t.hover:
            base += t.hover - t.height / 2
        return base, t.height

    def rise_time(self, enemy):
        """How long a boss of ash takes to rise once you step into its lair (shorter when you come back
        through the fog you left dying), or None while you stand outside it. A boss with no lair
        rises when it notices you."""
        arena = next((a for a in self.arenas if a.flag == enemy.type.dead_flag and a.tiles), None)
        if arena is None:
            near = math.hypot(self.player.x - enemy.x, self.player.z - enemy.z) <= enemy.type.sight
            seen = near and self.can_see(enemy.x, enemy.z, self.player.x, self.player.z)
            return ash_rise(enemy.type) if seen else None
        if not self.player.alive or not self._player_inside(arena):
            return None
        return ash_rise(enemy.type, again=arena.fogged(self.flags))

    def _rising(self, e, began, before, dt):
        """A boss's entrance as it plays: embers flare and ash streams in while one of ash forms; a
        statue bursts its stone skin part way through tearing free. A giant of ash (`ash_spread`) bursts
        into a far wider, denser cloud and draws it all in from across the spread it lay in."""
        base, height = self.body_span(e)
        k = e.rise_progress
        if e.type.rise == "ash":
            if began:
                self.game.sfx("rise")
                self.game.message(e.type.rising or f"{e.type.called} rises from the ashes!")
                if e.type.ash_spread:
                    spread = e.radius * e.type.ash_spread
                    self.ash.emit(e.x, base, e.z, spread, ASH_SPREAD_BURST, band=0.3, ember_chance=0.7)
                else:
                    self.ash.emit(e.x, base, e.z, e.radius * 1.6, 50, band=0.2, ember_chance=0.7)
            if e.type.ash_spread:
                ring = (0.6, e.type.ash_spread - 0.6)  # from all across the spread, not past it
                self.ash.gather(e.x, base, e.z, e.radius, height, k, ASH_SPREAD_GATHER, dt, ring=ring)
            else:
                self.ash.gather(e.x, base, e.z, e.radius, height, k, 90, dt)
        elif before < STATUE_BURST <= k:
            self.game.sfx("crack")
            self.ash.emit(e.x, base + height * 0.5, e.z, e.radius, 60, band=height * 0.4, ember_chance=0.15)

    def _shed_ash(self, e, dt):
        base, height = self.body_span(e)
        rate = 70 if e.type.boss else 30
        self.ash.shed(e.x, base, e.z, e.radius, height, e.death_progress, rate, dt)

    def _push_player_out_of_bodies(self):
        player = self.player
        for e in self.enemies:
            if not e.alive or e.state == "ashes" or e.burrowed or e.hanging:
                continue
            nx, nz = collision.separate(player.x, player.z, Player.RADIUS, e.x, e.z, e.radius)
            if (nx, nz) == (player.x, player.z):
                continue
            # Pushed out of a body, you give way only as far as the walls let you: never into the rock.
            player.x, player.z = self._nudge(
                player.x, player.z, nx, nz, Player.RADIUS, player.y, (player.x, player.z)
            )

    def _push_player_out_of_boxes(self):
        """Keeps you off the floor a wall prop stands on (`prop_boxes`): pushed out the nearest way the
        walls leave open (never back into the wall the prop hangs on)."""
        player = self.player
        home = (TileMap.tile_coord(player.x), TileMap.tile_coord(player.z))
        for box in self.prop_boxes:
            for nx, nz in collision.out_of_box(player.x, player.z, Player.RADIUS, box):
                if collision.circle_clear(self.map, nx, nz, Player.RADIUS, player.y, self.blocker, home):
                    player.x, player.z = nx, nz
                    break

    def _update_projectiles(self, dt):
        player = self.player
        for pr_ in self.projectiles:
            if pr_.homing:
                self._steer(pr_, dt)
            pr_.x += pr_.dx * dt
            pr_.y += pr_.dy * dt
            pr_.z += pr_.dz * dt
            pr_.life -= dt
            if pr_.effect == "flame":
                for p in self.props:
                    near = p.kind in BOLT_LIGHTS and math.hypot(p.x - pr_.x, p.z - pr_.z) < KINDLE_REACH
                    near = near and self._fire_can_reach(pr_.x, pr_.z, p)
                    if near and self._touch_with_fire(p) and p.kind in LOOM_PUZZLES:
                        pr_.life = 0  # spent on the silk or the wick: one bolt, one thing lit
                        break
            tile = self.map.tile_at(pr_.x, pr_.z)
            if (
                tile.solid
                or tile.floor > pr_.y
                or (tile.ceil is not None and tile.ceil < pr_.y)
                or self.shot_blocked(pr_.x, pr_.y, pr_.z)
            ):
                pr_.life = 0
                if pr_.effect == "flame" and not pr_.hostile:  # a flame bolt sets a web it strikes alight
                    tx, tz = TileMap.tile_coord(pr_.x), TileMap.tile_coord(pr_.z)
                    for p in self.props:
                        if self._web(p) and p.open_t == 0 and (p.tx, p.tz) == (tx, tz):
                            self._burn_web(p)
            elif pr_.effect == "flare":
                continue
            elif pr_.hostile:
                if shots.strikes(
                    pr_.x, pr_.y, pr_.z, player.x, player.z, shots.PLAYER_RADIUS, shots.player_span(player.y)
                ):
                    self.strike_player(
                        max(rround(foe_harm(pr_.damage) - player.inventory.defense * 0.3), 1),
                        pr_.source or "Something",
                        pr_.x - pr_.dx,
                        pr_.z - pr_.dz,
                        pr_.inflicts,
                    )
                    if pr_.effect == "web":
                        player.webbed_t = WEB_TIME
                        self.game.message("Sticky silk binds your legs!")
                    elif pr_.effect == "ash":
                        player.webbed_t = max(player.webbed_t, GRASP_HOLD)
                        self.game.message("Grave ash clogs your stride!")
                    elif pr_.effect == "lance":
                        player.chill_t = max(player.chill_t, LANCE_CHILL)
                        self.game.message("Moon-frost numbs your legs!")
                    pr_.life = 0
            elif pr_.pierce:
                self._cut_through(pr_)
            else:
                target = next(
                    (
                        e
                        for e in self.enemies
                        if e.alive
                        and not e.unseen
                        and shots.strikes(
                            pr_.x, pr_.y, pr_.z, e.x, e.z, e.radius, shots.body_span(e.type, self.enemy_y(e))
                        )
                    ),
                    None,
                )
                if target:
                    self._shot_lands(pr_, target)
                    pr_.life = 0
        self.projectiles = [p for p in self.projectiles if p.life > 0]

    def _shot_lands(self, pr_, target):
        """One of your shots strikes `target`: its damage, its element's touch and its poison."""
        element = elements.EFFECT_ELEMENT.get(pr_.effect)
        mult = elements.mult(target.type, element) * elements.shot_mult(target.type, pr_.effect)
        dmg = max(rround(pr_.damage * mult), 1)
        jolt = elements.staggers(target.type, element)
        self.game.damage_enemy(target, dmg, 99.0 if jolt else 1.0)
        if pr_.effect in ("venom", "thorn") and target.alive:
            target.afflict("poison", *Spells.venom_poison(self.player.stats.magic))
            self.game.sfx("hiss", 0.6)

    def _cut_through(self, pr_):
        """A piercing wave cuts every foe across its breadth that it has not cut yet, and flies on."""
        for e in self.enemies:
            if not e.alive or e.unseen or id(e) in pr_.hit_ids:
                continue
            span = shots.body_span(e.type, self.enemy_y(e))
            if shots.sweeps(pr_.x, pr_.y, pr_.z, pr_.dx, pr_.dz, pr_.width, e.x, e.z, e.radius, span):
                pr_.hit_ids.add(id(e))
                self._shot_lands(pr_, e)

    # --- player actions --------------------------------------------------------

    def melee_targets(self, reach, cone=0.6, limit=None):
        """Living enemies a swing can hit, nearest first. `cone` is the minimum cosine between
        facing and target (below 0 hits all around); `limit` caps how many."""
        player = self.player
        fx, fz = player.forward()
        out = []
        for e in self.enemies:
            if not e.alive or e.unseen:
                continue
            dx = e.x - player.x
            dz = e.z - player.z
            d = math.hypot(dx, dz)
            if d > reach + e.radius:
                continue
            if e.alt > 0 and not self._within_swing(e):
                continue  # on the wing or up on its thread, over your head
            if d < e.radius + 0.2 or (
                (cone < 0 or (dx * fx + dz * fz) / d > cone) and self.can_see(player.x, player.z, e.x, e.z)
            ):
                out.append(e)
        out.sort(key=lambda e: math.hypot(e.x - player.x, e.z - player.z))
        return out[:limit] if limit else out

    def _within_swing(self, enemy):
        """Whether a flyer's or a hanging spider's body comes down within a swing's height (you on your
        feet, your blade up to SWING_HEIGHT over them)."""
        lo, _hi = shots.body_span(enemy.type, self.enemy_y(enemy))
        return lo <= self.player.y + SWING_HEIGHT

    def _steer(self, pr_, dt):
        """An arcane mote turns toward the nearest living foe it can see ahead of it."""
        best, best_d = None, MOTE_SIGHT
        for e in self.enemies:
            if not e.alive or e.perched or e.unseen:
                continue
            d = math.hypot(e.x - pr_.x, e.z - pr_.z)
            if d < best_d and self.can_see(pr_.x, pr_.z, e.x, e.z):
                best, best_d = e, d
        if best is None:
            return
        lo, hi = shots.body_span(best.type, self.enemy_y(best))
        pr_.dx, pr_.dy, pr_.dz = shots.home(
            pr_.dx, pr_.dy, pr_.dz, pr_.x, pr_.y, pr_.z, best.x, (lo + hi) / 2, best.z, Spells.MOTE_TURN, dt
        )

    def motes(self, damage):
        """Arcane Motes: three slow sparks fanned out along the view, each seeking a foe of its own
        accord. Returns them."""
        player = self.player
        out = []
        for i in range(Spells.MOTES):
            spread = (i - (Spells.MOTES - 1) / 2) * Spells.MOTE_SPREAD
            dx, dy, dz = shots.aim(player.yaw + spread, player.pitch, Spells.MOTE_SPEED)
            pr_ = Projectile(
                x=player.x + dx * 0.08,
                y=player.eye_y - shots.BOLT_DROP + dy * 0.08,
                z=player.z + dz * 0.08,
                dx=dx,
                dy=dy,
                dz=dz,
                life=4.0,
                damage=damage,
                hostile=False,
                rgb=(190, 120, 255),
                effect="mote",
                homing=True,
            )
            self.projectiles.append(pr_)
            out.append(pr_)
        return out

    def fire_bolt(self, damage, effect="flame", rgb=(255, 160, 60), speed=shots.BOLT_SPEED, yaw_offset=0.0):
        player = self.player
        dx, dy, dz = shots.aim(player.yaw + yaw_offset, player.pitch, speed)
        lead = 0.5 / speed  # starts half a metre out along the aim
        self.projectiles.append(
            Projectile(
                x=player.x + dx * lead,
                y=player.eye_y - shots.BOLT_DROP + dy * lead,
                z=player.z + dz * lead,
                dx=dx,
                dy=dy,
                dz=dz,
                life=3.0,
                damage=damage,
                hostile=False,
                rgb=rgb,
                effect=effect,
            )
        )

    def rift_lance(self, damage):
        """Rift Lance: a narrow shard of daylight loosed along your view that runs through every foe in
        its path (a piercing shot, like the Pale Crescent), each only once, until a wall ends it."""
        player = self.player
        speed = Spells.RIFT_SPEED
        dx, dy, dz = shots.aim(player.yaw, player.pitch, speed)
        lead = 0.5 / speed
        self.projectiles.append(
            Projectile(
                x=player.x + dx * lead,
                y=player.eye_y - shots.BOLT_DROP + dy * lead,
                z=player.z + dz * lead,
                dx=dx,
                dy=dy,
                dz=dz,
                life=Spells.RIFT_LIFE,
                damage=damage,
                hostile=False,
                rgb=RIFT_GOLD,
                effect="rift",
                pierce=True,
                width=Spells.RIFT_WIDTH,
            )
        )

    def bell_toll(self, damage, radius):
        """Bellward: a phantom bell tolls about you. Every foe within `radius` metres takes `damage` and
        reels from its swing (a full stagger); a ring of pale motes rushes out to show the toll's
        reach. Returns the foes struck."""
        player = self.player
        targets = self.melee_targets(radius, cone=-1)
        for e in targets:
            self.game.damage_enemy(e, max(damage, 1), 99.0)
        self._mote_ring(player.x, player.y + 1.0, player.z, radius, BELL_RING_TIME, BELL_PALE)
        return targets

    def _mote_ring(self, x, y, z, radius, seconds, rgb):
        """A ring of harmless motes rushing out from (x, y, z) to `radius` over `seconds`: the reach of a
        toll, shown."""
        speed = radius / seconds
        for i in range(BELL_MOTES):
            a = i * math.tau / BELL_MOTES
            self.projectiles.append(
                Projectile(
                    x=x,
                    y=y,
                    z=z,
                    dx=math.cos(a) * speed,
                    dz=math.sin(a) * speed,
                    life=seconds,
                    damage=0,
                    hostile=False,
                    rgb=rgb,
                    effect="flare",
                )
            )

    def pyre(self, magic, gauge):
        """A short gout of fire in front of you: it burns the foes it reaches (plants catch and keep
        burning), kindles cold braziers and burns away webs. Returns how many foes it struck."""

        def burn(e):
            flammable = e.type.flammable
            dmg = Spells.pyre_damage(magic, gauge, flammable)
            self.game.damage_enemy(e, max(rround(dmg * elements.mult(e.type, "fire")), 1))
            if flammable and e.alive:
                e.afflict("burn", *Spells.BURN)

        return self.flame_cone(Spells.PYRE_REACH, burn)

    def flame_cone(self, reach, burn, cone=0.5):
        """A gout of fire `reach` metres ahead: `burn(enemy)` for each foe it reaches, then cold
        braziers kindle and webs shrivel in it. Pyre's, and the Ashblade's Ember Spill. Returns how
        many foes it struck."""
        player = self.player
        targets = self.melee_targets(reach, cone=cone)
        for e in targets:
            burn(e)
        self._fire_touches(lambda d, cos: d <= reach + TileMap.TILE / 2 and cos >= 0.4)
        dx, dy, dz = shots.aim(player.yaw, player.pitch, speed=1.0)  # the unit direction you aim
        y0 = player.eye_y - shots.BOLT_DROP
        self.gouts.append(Gout(player.x, y0, player.z, dx, dy, dz, reach))
        rng = random.Random(int(self._time * 1000))
        for i in range(18):  # sparks and embers thrown out of the gout, rising as they cool
            spread = (i / 17 - 0.5) * 0.9 + rng.uniform(-0.1, 0.1)
            ca, sa = math.cos(spread), math.sin(spread)
            sx, sz = dx * ca - dz * sa, dx * sa + dz * ca
            speed = rng.uniform(4.5, 10.0)
            self.projectiles.append(
                Projectile(
                    x=player.x + sx * Gout.START,
                    y=y0 + rng.uniform(-0.15, 0.2),
                    z=player.z + sz * Gout.START,
                    dx=sx * speed,
                    dy=dy * speed + rng.uniform(0.3, 2.0),
                    dz=sz * speed,
                    life=rng.uniform(0.2, 0.5),
                    damage=0,
                    hostile=False,
                    rgb=(255, rng.randint(70, 210), rng.randint(20, 60)),
                    effect="flare",
                )
            )
        return len(targets)

    def _fire_touches(self, reaches):
        """Kindles the cold fires and burns the webs a burst of flame reaches: `reaches(distance,
        cos_from_facing)` says which props it touches."""
        player = self.player
        fx, fz = player.forward()
        touched = []
        for p in self.props:
            dx, dz = p.x - player.x, p.z - player.z
            d = math.hypot(dx, dz) or 1e-6
            if reaches(d, (dx * fx + dz * fz) / d) and self._fire_can_reach(player.x, player.z, p):
                touched.append((d, p))
        # One burst lights one candle and parts one strand, the nearest, so no order is spoiled by a
        # flame that spread too wide; and thick silk says only once that it will not burn.
        single = set()
        for _, p in sorted(touched, key=lambda t: t[0]):
            once = (
                p.kind if p.kind in LOOM_PUZZLES else "seal" if self._web(p) and "seal" in p.props else None
            )
            if once in single:
                continue
            if once:
                single.add(once)
            self._touch_with_fire(p)

    def _burn_web(self, p):
        """Sets a web alight, unless it is thick silk whose hearths are not all lit. Returns whether it
        burns."""
        if "seal" in p.props and not self._seal_lit(p.props["seal"]):
            self.game.message(SILK_TOO_THICK)
            self.game.sfx("hiss", 0.5)
            return False
        self.flags.add(p.key)
        p.open_t = 0.01
        self.game.message("The web shrivels in the flame.")
        self.game.sfx("eruption", 0.5)
        return True

    def volley(self, damage, count, spread, effect, rgb, speed=shots.BOLT_SPEED):
        """`count` shots fanned `spread` radians apart about your aim (Thornlash's Thorn Volley)."""
        for i in range(count):
            self.fire_bolt(damage, effect, rgb, speed, yaw_offset=(i - (count - 1) / 2) * spread)

    def crescent_wave(self, damage, width, speed, life, rgb, effect="crescent"):
        """The Moonless Tachi's Pale Crescent: one wide crescent of pale light loosed along your view.
        It cuts every foe across its `width` that it meets, each once, and flies on through them until
        a wall or its `life` ends it. Returns it."""
        player = self.player
        dx, dy, dz = shots.aim(player.yaw, player.pitch, speed)
        lead = 0.9 / speed  # sets out where the blade's cut ended, a step ahead
        pr_ = Projectile(
            x=player.x + dx * lead,
            y=player.eye_y - shots.BOLT_DROP + dy * lead,
            z=player.z + dz * lead,
            dx=dx,
            dy=dy,
            dz=dz,
            life=life,
            damage=damage,
            hostile=False,
            rgb=rgb,
            effect=effect,
            pierce=True,
            width=width,
        )
        self.projectiles.append(pr_)
        return pr_

    def bodies(self):
        """The foes' bodies a lunge stops short of, as (x, z, radius): the same ones that push you out."""
        return [(e.x, e.z, e.radius) for e in self.enemies if e.alive and e.state != "ashes"]

    def slag_ring(self, damage_for, radius):
        """Slagbreaker's Slag Burst: molten flame bursts out all around you along the floor.
        `damage_for(enemy)` is dealt to every foe within `radius` metres, fire burns them, and the
        cold fires and webs it reaches kindle and shrivel. Returns the foes struck."""
        player = self.player
        targets = self.melee_targets(radius, cone=-1)
        for e in targets:
            self.game.damage_enemy(e, max(rround(damage_for(e)), 1))
            if elements.burns(e.type, "fire") and e.alive:
                e.afflict("burn", *elements.WEAPON_BURN)
        self._fire_touches(lambda d, _cos: d <= radius + TileMap.TILE / 2)
        y0 = player.y + 0.3
        for i in range(SLAG_GOUTS):
            a = player.yaw + i * math.tau / SLAG_GOUTS
            self.gouts.append(Gout(player.x, y0, player.z, math.cos(a), 0.05, math.sin(a), radius))
        return targets

    @staticmethod
    def _web(p):
        return p.kind == "secret_wall" and p.props.get("model") == "web"

    def focus(self):
        """Closest interactable prop in front of the player. A dormant mimic counts: it looks like a chest."""
        player = self.player
        fx, fz = player.forward()
        best = None
        best_d = None
        candidates = [p for p in self.props if self._interactable(p)]
        candidates += [e for e in self.enemies if e.dormant]
        for p in candidates:
            dx = p.x - player.x
            dz = p.z - player.z
            d = math.hypot(dx, dz)
            if abs(getattr(p, "y", player.y) - player.y) > INTERACT_RISE:
                continue  # on a floor far above or below you
            reach = INTERACT_REACH.get(getattr(p, "kind", None), INTERACT_RANGE)
            if getattr(p, "props", None) and "reach" in p.props:  # one spoken to through a cell's bars
                reach = float(p.props["reach"])
            in_reach = d < reach and (d < 0.8 or (dx * fx + dz * fz) / d > 0.55)
            if in_reach and (best is None or d < best_d):
                best, best_d = p, d
        return best

    def exit_open(self, p):
        """Whether an exit lets you through: one with `requires=<flag>` stays shut until that flag is
        set (the cemetery's gate, until the Sexton falls), and one to a map the current edition shuts
        never opens."""
        return self.shut_line(p) is None

    def shut_line(self, p):
        """What a shut exit says when you try it, or None when it lets you through: the edition's line
        for a map it shuts, else its own `shut=` words until its `requires=` flag is set."""
        line = edition.current().shut_line(p.props["map"])
        if line:
            return line
        if not routes.unlocked(p.props, self.flags):
            return p.props.get("shut", "It will not open.").replace("_", " ")
        return None

    def exit_revealed(self, p):
        """Whether an exit is there to be seen: always, unless it is `hidden` and its `requires=` flag
        is not yet set (Lyra's portal, until the Argent Sigil is taken). The edition never hides one:
        a revealed way to a map it shuts stands there and says its shut line."""
        return "hidden" not in p.props or routes.unlocked(p.props, self.flags)

    def _interactable(self, p):
        if p.kind == "exit" and not self.exit_revealed(p):
            return False  # a way that is not there yet (`exit hidden requires=`)
        if p.kind in (
            "npc",
            "save_statue",
            "exit",
            "pickup",
            "remnant",
            "iron_maiden",
            "frog_idol",
            "silent_bell",
            "moss_shelf",
        ):
            return True
        if p.kind == "door" and p.props.get("boss"):
            a = self.arena_at_door(p)
            if a and a.sealed:
                return False  # no way out until one of you falls
            if self.fog_gate(p):
                return True
        if p.kind in ("chest", "lever", "door", "altar"):
            return p.open_t == 0
        if "read" in p.props:  # words to read, as often as you like
            return True
        if p.kind == "fen_beacon":
            return not self.is_doused(p)
        if p.kind == "house_door":
            return p.open_t == p.goal  # not while it swings
        return p.kind in KINDLING and not self.is_lit(p)  # a cold fire: you can look at its ashes

    def swing_door(self, p):
        """Opens a shut house door, or shuts an open one. It will not shut on someone standing in its
        doorway; you, on its step or just inside with only a shoulder over the threshold, step back
        clear of it as it shuts (the leaf hangs at the arch and a shut door fills its tile, so a body
        left overlapping the tile would be wedged). Returns whether it moved."""
        if p.goal >= 1.0 and (self._doorway_occupied(p) or not self._clear_doorway(p)):
            return False
        p.goal = 0.0 if p.goal >= 1.0 else 1.0
        self.game.sfx("door", 0.5)
        return True

    def _doorway_rect(self, p):
        x0, z0 = p.tx * TileMap.TILE, p.tz * TileMap.TILE
        return x0, z0, x0 + TileMap.TILE, z0 + TileMap.TILE

    def _doorway_occupied(self, p):
        """Whether anyone stands in the doorway: you with your feet on its floor (its tile, or the
        margin of a thin jamb it lends, where the open leaf rests), or a villager or a foe anywhere
        over it (they don't step aside)."""
        x0, z0, x1, z1 = self._doorway_rect(p)
        player = self.player
        if x0 <= player.x <= x1 and z0 <= player.z <= z1:
            return True
        tx, tz = TileMap.tile_coord(player.x), TileMap.tile_coord(player.z)
        lay = self.map.layout(tx, tz)
        if lay is not None and lay.owner_at(player.x - tx * TileMap.TILE, player.z - tz * TileMap.TILE) == (
            p.tx,
            p.tz,
        ):
            return True
        pad = 0.4  # a body's girth: a shoulder in the doorway counts
        bodies = [(q.x, q.z) for q in self.props if q.kind == "npc"]
        bodies += [(e.x, e.z) for e in self.enemies if e.alive]
        return any(x0 - pad < x < x1 + pad and z0 - pad < z < z1 + pad for x, z in bodies)

    def _clear_doorway(self, p):
        """Steps you back out of the doorway if your body would still overlap the shut door (your feet
        already outside it). Returns False if a wall behind you won't let you clear it."""
        player = self.player
        r = player.RADIUS

        def shut(tx, tz):
            return (tx, tz) == (p.tx, p.tz) or self.blocked_tile(tx, tz)

        def wedged(x, z):
            home = (TileMap.tile_coord(x), TileMap.tile_coord(z))
            return not collision.circle_clear(self.map, x, z, r, self.map.floor_at(x, z), shut, home)

        if not wedged(player.x, player.z):
            return True
        x0, z0, x1, z1 = self._doorway_rect(p)
        pushes = []
        if player.x < x0:
            pushes.append((x0 - r - player.x, 0.0))
        elif player.x > x1:
            pushes.append((x1 + r - player.x, 0.0))
        if player.z < z0:
            pushes.append((0.0, z0 - r - player.z))
        elif player.z > z1:
            pushes.append((0.0, z1 + r - player.z))
        for dx, dz in sorted(pushes, key=lambda d: abs(d[0]) + abs(d[1])):
            nx, nz = collision.move(self.map, player.x, player.z, dx * 1.01, dz * 1.01, r, self.blocked_tile)
            if not wedged(nx, nz):
                player.x, player.z = nx, nz
                return True
        return False

    def open_prop(self, p):
        p.open_t = 0.01
        self.flags.add(p.key)

    def open_door(self, p):
        """Opens a door from where you stand, remembering that side: a plain wooden door swings away
        from it (`doors.swings_toward`)."""
        p.opened_from = doors.side_of(p.axis, p.x, p.z, self.player.x, self.player.z)
        self.open_prop(p)
        self.flags.add(doors.opened_flag(p.key, p.opened_from))  # so a reload swings it the same way

    def bolted(self, p):
        """Whether a door on a lever (`door lever=`) is still bolted: nothing has worked the lever yet."""
        lever = p.props.get("lever")
        return lever is not None and f"lever:{lever}" not in self.flags

    def seal_eyes(self, p):
        """How many eyes still burn on a sealed door (`door seal=`): one for each guardian still standing."""
        name = p.props.get("seal")
        return seals.living(self.map, self.flags, name) if name else 0

    def seal_broken(self, p):
        """Whether a door's seal is broken (or it has none): every guardian bound to it has fallen."""
        name = p.props.get("seal")
        return not name or seals.broken(self.map, self.flags, name)

    def _update_seals(self):
        """A sealed door whose last guardian has fallen opens of itself, for good (`world/seals.py`)."""
        for p in self.props:
            if p.kind == "door" and p.props.get("seal") and p.open_t == 0 and self.seal_broken(p):
                self.open_prop(p)
                self.game.sfx("door")
                self.game.message("The last eye on the gate gutters out, and it grinds open.")

    def drop_sigil(self, x, z):
        self.drop_pickup(x, z, "ember_sigil", "sigil")

    def drop_relic(self, item_id, x, z):
        """Leaves a boss relic on the floor as a pickup."""
        self.drop_pickup(x, z, item_id, relics.get(item_id).key)

    def lay_remnant(self):
        """Lays the heap of ashes holding the gold you dropped when you died, if it lies on this map."""
        self.props = [p for p in self.props if p.kind != "remnant"]
        spot = remnant.lies_on(self.player, self.name)
        if spot is None:
            return
        x, z = spot
        tx, tz = TileMap.tile_coord(x), TileMap.tile_coord(z)
        self.props.append(
            Prop(kind="remnant", x=x, z=z, y=self.map.floor_at(x, z), tx=tx, tz=tz, props={}, key=None, yaw=0)
        )

    def death_spot(self):
        """Where the gold you drop on dying comes to rest: where you fell, unless that was down a
        chasm, in the water, in lava or a pit; then the last solid ground you stood on."""
        player = self.player
        tile = self.map.tile_at(player.x, player.z)
        if not (self.terrain.plunging or tile.hazardous or tile.lava or not tile.walkable):
            return player.x, player.z
        return self.terrain.safe or self._safe or (player.x, player.z)

    def _open_rate(self, p):
        if self._web(p):
            return WEB_BURN_RATE
        return SECRET_FALL_RATE if p.kind == "secret_wall" else OPEN_RATE

    def _update_remnant(self):
        """Walking over your heap of ashes gathers it up."""
        player = self.player
        for p in self.props:
            if p.kind == "remnant" and player.alive:
                if remnant.within_reach(player.x, player.y, player.z, p.x, p.y, p.z):
                    self.game.gather_remnant()
                return

    def drop_pickup(self, x, z, item, key):
        """Leaves `item` on the floor at (x, z); `key` is flagged once it is taken."""
        if key in self.flags:
            return
        tx = TileMap.tile_coord(x)
        tz = TileMap.tile_coord(z)
        self.props.append(
            Prop(
                kind="pickup",
                x=x,
                z=z,
                y=self.map[tx, tz].floor,
                tx=tx,
                tz=tz,
                props={"item": item},
                key=key,
                yaw=0,
                open_t=0,
            )
        )

    # --- breakables -------------------------------------------------------------

    def strike_props(self, reach, cone=0.6):
        """Intact barrels and illusory walls a swing reaches, using the same facing test as
        `melee_targets`. Props fill a tile, so half a tile is added to the reach."""
        player = self.player
        fx, fz = player.forward()
        out = []
        for p in self.props:
            if p.kind not in BREAKABLE_PROPS or p.open_t > 0 or self._web(p) or "line" in p.props:
                continue  # a web wall shrugs off blades (only fire clears it), and so does a latched one
            dx = p.x - player.x
            dz = p.z - player.z
            d = math.hypot(dx, dz) or 1e-6
            if d > reach + TileMap.TILE / 2:
                continue
            if cone < 0 or (dx * fx + dz * fz) / d > min(cone, 0.5):
                out.append(p)
        return out

    def break_prop(self, p):
        """Smashes a container or dispels an illusory wall; both stay that way in the save.
        Returns (gold, item) spilled: gold goes straight to the purse, an item lands on the floor."""
        self.flags.add(p.key)
        if p.kind not in SPILLING_PROPS:
            p.open_t = 0.01  # the wall fades out over the next second
            return 0, None
        p.open_t = 1.0
        p.break_t = 0.0  # its pieces fly out and settle (only for show)
        gold, item = loot.roll(p.key, p.props)
        self.player.inventory.gold += gold
        self._spill(p)
        return gold, item

    def _spill(self, p):
        _, item = loot.roll(p.key, p.props)
        if item:
            self.drop_pickup(p.x, p.z, item, f"loot:{p.key}")

    def take_from_altar(self, p):
        """Lifts the altar's offering; returns the item id."""
        self.open_prop(p)
        p.open_t = 1.0
        return p.props.get("item")

    def drop_enemy_loot(self, enemy):
        if enemy.loot:
            key = f"loot:{enemy.key}" if enemy.key else f"loot:{enemy.marker}:{enemy.home_x},{enemy.home_z}"
            self.drop_pickup(enemy.x, enemy.z, enemy.loot, key)

    def remove_prop(self, p):
        if p in self.props:
            self.props.remove(p)

    @staticmethod
    def _update_maiden(p, dt):
        """The maiden's door swings open, holds a moment, then clanks shut again."""
        if p.open_t <= 0:
            return
        p.open_t += dt
        if p.open_t >= MAIDEN_CYCLE:
            p.open_t = 0.0

    def enter_maiden(self, p):
        p.open_t = 0.01

    def pick_shelf(self, p):
        """Takes one of what a `moss_shelf` grows (`item=`), as often as you have none left: it never runs
        out, so nobody with a spell of fire is ever stuck for the magic to cast it. Returns the item's id,
        or None while you still carry one."""
        item = p.props.get("item", "blue_moss")
        if self.player.inventory.has(item):
            return None
        self.player.inventory.add(item)
        return item

    def pat_frog(self, p):
        """The stone frog croaks. The first pat ever, it coughs up a few coins (once per save).
        Returns the gold it gave."""
        p.open_t = 0.01
        if p.key in self.flags:
            return 0
        self.flags.add(p.key)
        self.player.inventory.gold += FROG_GOLD
        return FROG_GOLD

    @property
    def ward_key(self):
        """The save flag that holds this map's ward decks on their pale set (`:c` added, the teal one)."""
        return f"ward:{self.name}"

    @property
    def ward_fed_key(self):
        """The save flag set once the core's shield ward has rung: the teal road joins the crystals' turn."""
        return f"ward_fed:{self.name}"

    @property
    def ward_fed(self):
        return self.ward_fed_key in self.flags

    @property
    def ward_set(self):
        """Which set of ward decks stands: "a" (gold), "b" (pale) or "c" (teal)."""
        if f"{self.ward_key}:{terrain.FED_SET}" in self.flags:
            return terrain.FED_SET
        return terrain.WARD_SETS[1] if self.ward_key in self.flags else terrain.WARD_SETS[0]

    def strike_wards(self, reach, cone=0.6):
        """A swing that reaches a ward crystal turns the ward decks to the next set: the set that stood
        fades, the next wakes, and the save remembers which. Struck twice in one swing, it still turns
        once. Returns whether it rang."""
        player = self.player
        fx, fz = player.forward()
        for p in self.props:
            if p.kind != "ward_crystal":
                continue
            dx, dz = p.x - player.x, p.z - player.z
            d = math.hypot(dx, dz) or 1e-6
            if d <= reach + TileMap.TILE / 2 and (cone < 0 or (dx * fx + dz * fz) / d > min(cone, 0.5)):
                self.toggle_wards(shield="shield" in p.props)
                return True
        return False

    def set_ward(self, ward):
        """Stands ward set `ward` and records it in the save."""
        self.flags.discard(self.ward_key)
        self.flags.discard(f"{self.ward_key}:{terrain.FED_SET}")
        if ward == terrain.WARD_SETS[1]:
            self.flags.add(self.ward_key)
        elif ward == terrain.FED_SET:
            self.flags.add(f"{self.ward_key}:{terrain.FED_SET}")
        self.terrain.set_wards(ward)

    def toggle_wards(self, shield=False):
        """Turns the roads to the next set. The core's shield ward (`shield`), struck the first time,
        feeds the teal road and wakes it at once; after that it turns like any other crystal."""
        was = self.ward_set
        if shield and not self.ward_fed:
            self.flags.add(self.ward_fed_key)
            now = terrain.FED_SET
        else:
            now = terrain.next_ward(was, self.ward_fed)
        self.set_ward(now)
        self.game.sfx("bell", 0.9)
        self.game.sfx("spell", 0.5)
        names = terrain.WARD_NAMES
        if shield and now == terrain.FED_SET and was != now:
            self.game.message("The shield ward tolls deep in the stone. A teal road wakes toward the plaza.")
        else:
            self.game.message(
                f"The ward-stone rings. The {names[was]} road fades; the {names[now]} road wakes."
            )
        if now == terrain.FED_SET:
            self.game.message("The shield over the mortar-light gutters and falls.")
        elif was == terrain.FED_SET:
            self.game.message("The shield over the mortar-light rises again.")

    # --- the energy core (the mortar-light) ---------------------------------------

    @property
    def core_key(self):
        """The save flag set once this map's energy core has been quenched."""
        return f"core_quenched:{self.name}"

    def core_quenched(self):
        return self.core_key in self.flags

    def core_shielded(self, p=None):
        """Whether the ward's dome stands over the core: it does while the core has a `seal=` ward set
        and that set is not the one standing."""
        p = p or next((q for q in self.props if q.kind == "energy_core"), None)
        seal = p.props.get("seal") if p is not None else None
        return seal is not None and self.ward_set != seal

    @staticmethod
    def core_radius(p):
        return float(p.props.get("radius", CORE_RADIUS))

    def core_sustained(self, p):
        """The living golems a lit core is mending: those standing within its radius."""
        if self.core_quenched():
            return []
        radius = self.core_radius(p)
        return [
            e
            for e in self.enemies
            if e.alive and e.type.id in CORE_SUSTAINS and math.hypot(e.x - p.x, e.z - p.z) <= radius
        ]

    def core_mult(self, enemy):
        """What a blow on `enemy` is multiplied by: more once the core that sustained it is quenched
        (a golem it stood within reach of, where it woke or where it stands now)."""
        if enemy.type.id not in CORE_SUSTAINS or not self.core_quenched():
            return 1.0
        for p in self.props:
            if p.kind != "energy_core":
                continue
            radius = self.core_radius(p)
            if (
                min(
                    math.hypot(enemy.x - p.x, enemy.z - p.z),
                    math.hypot(enemy.home_x - p.x, enemy.home_z - p.z),
                )
                <= radius
            ):
                return CORE_QUENCHED_MULT
        return 1.0

    def _update_core(self, dt):
        """A lit core mends the golems it sustains, CORE_REGEN HP a second (never past their full HP),
        and hums."""
        for p in self.props:
            if p.kind != "energy_core" or self.core_quenched():
                continue
            for e in self.core_sustained(p):
                if e.perched or e.hp >= e.type.hp:
                    self._core_mend.pop(e, None)
                    continue
                mend = self._core_mend.get(e, 0.0) + CORE_REGEN * dt
                whole = int(mend)
                self._core_mend[e] = mend - whole
                e.hp = min(e.hp + whole, e.type.hp)
            self._core_hum += dt
            if self._core_hum >= CORE_HUM[2]:
                self._core_hum -= CORE_HUM[2]
                self.sfx_near("core_hum", p.x, p.z, CORE_HUM[0], CORE_HUM[1])

    def strike_core(self, reach, weapon, cone=0.6):
        """A swing that reaches the energy core: with its ward shield down, a blunt blow cracks the
        crystal and quenches it for good (the save remembers); the shield or an edge only rings off it.
        Returns "quenched", "shielded", "edge", or None when no core was in reach (or it is out)."""
        player = self.player
        fx, fz = player.forward()
        for p in self.props:
            if p.kind != "energy_core" or self.core_quenched():
                continue
            dx, dz = p.x - player.x, p.z - player.z
            d = math.hypot(dx, dz) or 1e-6
            edge = TileMap.TILE * (core_ring(p) + 0.5)  # the edge of the tiles its body fills
            if d > reach + edge or (cone >= 0 and (dx * fx + dz * fz) / d <= min(cone, 0.5)):
                continue
            if self.core_shielded(p):
                self.game.sfx("spell", 0.5)
                self.game.sfx("hit", 0.6)
                self.game.message("Your blow rebounds from the ward's dome of light.")
                return "shielded"
            if not elements.blunt(weapon):
                self.game.sfx("hit_stone", 0.8)
                self.game.message("Your edge skates off the crystal. Only a blunt blow would crack it.")
                return "edge"
            self.quench_core()
            return "quenched"
        return None

    def quench_core(self):
        """The core cracks and goes dark: its golems are no longer mended, and its light leaves the
        baked lighting."""
        self.flags.add(self.core_key)
        self.starve_bosses()
        self._core_mend.clear()
        self.game.sfx("core_quench", 1.0)
        self.game.sfx("crack", 0.8)
        self.game.message("The crystal splits with a sound like a bell breaking. The mortar-light goes out.")
        self.view.bake()
        self.view.bake_props()

    def _raise_gates(self, lever):
        """Opens every gate on `lever`, and draws the bolt of every door on it, for good."""
        self.flags.add(f"lever:{lever}")
        for g in self.props:
            if g.kind == "gate" and g.props.get("lever") == lever:
                g.open_t = 0.01

    def pull_lever(self, p):
        self.open_prop(p)
        self._raise_gates(p.props.get("id"))
        rising = False
        for bridge in self.terrain.platforms:
            if bridge.lever and bridge.lever == p.props.get("id"):
                bridge.locked = False
                if bridge.rise:
                    rising = True
                else:
                    self.game.sfx("chain", 0.8)
        if rising:  # a stone bridge grinds up out of its chasm: one long rumble for all its spans
            self.game.sfx("stone_rise", 1.0)
            self.game.message(BRIDGE_RISING)

    # --- rampart dressing ------------------------------------------------------

    def _dress_ramparts(self):
        """Carved bays along the great walls (`world/ramparts.py`), kept clear of gates and of anything
        already hung on the wall."""
        clear = set()
        for e in self.map.entities:
            if e.kind in WALL_PROPS:
                clear.add((e.tx, e.tz))
            elif e.kind in RAMPART_GATES or e.kind in WALL_FACE_PROPS:
                clear.update((e.tx + i, e.tz + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
        chests = [p for p in self.props if p.kind == "chest"]
        for dress, kind in ramparts.BAYS.items():
            for bay in ramparts.bays(self.map, frozenset(clear), dress):
                for c in chests:  # one backed onto this very face stands out against its stonework
                    if (c.tx - bay.dx, c.tz - bay.dz) == (bay.tx, bay.tz) and _faces_along(c.yaw, bay.yaw):
                        c.x += bay.dx * ramparts.DEPTH[bay.kind]
                        c.z += bay.dz * ramparts.DEPTH[bay.kind]
                self.props.append(
                    Prop(
                        kind=kind,
                        x=bay.x,
                        z=bay.z,
                        y=bay.y,
                        tx=bay.tx,
                        tz=bay.tz,
                        props={
                            "kind": bay.kind,
                            "height": f"{bay.height:g}",
                            "wall": self.map[bay.tx, bay.tz].wall_tex,
                        },
                        key=None,
                        yaw=bay.yaw,
                    )
                )

    def _door_walled_to_flanks(self, e):
        """Whether door `e` stands under the sky between two walls with its masonry rising to their top
        (`world_view._draw_door`: a boss door's infill over its lintel, a grille's capped frame, a withy
        gate's wall), so the
        crenels can run up to it from either side and close there."""
        if e.kind != "door" or self.map[e.tx, e.tz].ceil is not None:
            return False
        if e.props.get("model") not in ("grille", "withy") and not (
            e.props.get("boss") and "great" not in e.props
        ):
            return False
        pairs = (((e.tx - 1, e.tz), (e.tx + 1, e.tz)), ((e.tx, e.tz - 1), (e.tx, e.tz + 1)))
        return any(all(self.map[x, z].solid for x, z in pair) for pair in pairs)

    def _dress_crenels(self):
        """Crenellated parapets along the tops of the cemetery's walls (`world/crenels.py`), kept off
        the masonry round its gates and doors, which has its own top; the turrets crowning its
        corners; and the crows perched on its merlons and in its dead trees (`world/crows.py`)."""
        clear = set()
        for e in self.map.entities:
            if e.kind not in RAMPART_GATES:
                continue
            if self.map[e.tx, e.tz].roof is not None:
                continue  # it hangs inside a building, whose battlements run on high over it
            if self._door_walled_to_flanks(e):
                clear.add((e.tx, e.tz))  # its masonry fills the gap up to the walls: they stop either side
            elif e.props.get("model") != "cemetery_gate":  # that gate stands low before its wall
                clear.update((e.tx + i, e.tz + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
        towers = crenels.turrets(self.map)
        runs, corners = crenels.layout(self.map, frozenset(clear), towers)
        self.crows = crows.on_walls(self.map, runs) + crows.in_trees(self.map)
        for t in towers:
            self.props.append(
                Prop(
                    kind=crenels.TURRET,
                    x=t.x,
                    z=t.z,
                    y=t.y,
                    tx=t.tx,
                    tz=t.tz,
                    props={
                        "drop": f"{t.y - t.floor:g}",
                        "seed": str(t.tx * 7 + t.tz * 3),
                        "wall": self.map[t.tx, t.tz].wall_tex or "ash_stone",
                    },
                    key=None,
                    yaw=math.atan2(t.sz, t.sx),
                )
            )
        for c in runs:
            self.props.append(
                Prop(
                    kind="crenels",
                    x=c.x,
                    z=c.z,
                    y=c.y,
                    tx=c.tx,
                    tz=c.tz,
                    props={
                        "lo": f"{c.lo:g}",
                        "hi": f"{c.hi:g}",
                        "seed": str(c.seed),
                        "wall": self.map[c.tx, c.tz].wall_tex or "ash_brick",
                        "caps": ",".join(side for side, cap in zip(("lo", "hi"), c.caps, strict=True) if cap),
                    },
                    key=None,
                    yaw=c.yaw,
                )
            )
        for c in corners:
            tx, tz = TileMap.tile_coord(c.x), TileMap.tile_coord(c.z)
            self.props.append(
                Prop(
                    kind="crenel_corner",
                    x=c.x,
                    z=c.z,
                    y=c.y,
                    tx=tx,
                    tz=tz,
                    props={"seed": str(c.seed), "wall": self.map[tx, tz].wall_tex or "ash_brick"},
                    key=None,
                    yaw=0.0,
                )
            )

    def _plant_far_forest(self):
        """The trees along the gorge's banks past the grid's edges (`world/gorge.py`): only seen,
        baked and drawn out to the fog."""
        for reach in gorge.reaches(self.map):
            for t in gorge.trees(reach):
                tx, tz = TileMap.tile_coord(t.x), TileMap.tile_coord(t.z)
                self.props.append(
                    Prop(
                        kind=FAR_TREE,
                        x=t.x,
                        z=t.z,
                        y=t.y,
                        tx=tx,
                        tz=tz,
                        props={"seed": str(t.seed)},
                        key=f"{FAR_TREE}:{self.name}:{t.x:.1f},{t.z:.1f}",
                        yaw=t.seed % 360 * math.pi / 180,
                    )
                )

    def _dress_earth(self):
        """Cracks, stones, roots and clods in the walls of bare earth (`world/earth_dressing.py`)."""
        for f in earth_dressing.faces(self.map):
            self.props.append(
                Prop(
                    kind="earth_face",
                    x=f.x,
                    z=f.z,
                    y=f.y,
                    tx=f.tx,
                    tz=f.tz,
                    props={"look": f.look, "height": f"{f.height:g}", "seed": str(f.seed)},
                    key=None,
                    yaw=f.yaw,
                )
            )

    def _raise_chimneys(self):
        """The chimney over every hearth with a `chimney=<style>`: out through the
        roof, clear of it and of the wall it backs onto."""
        for p in [p for p in self.props if p.kind == "hearth" and "chimney" in p.props]:
            tile = self.map[p.tx, p.tz]
            wall = self.map.wall_behind(p.tx, p.tz, p.yaw)
            roof = max(tile.roof or tile.ceil, wall.top if wall else tile.ceil)
            self.props.append(
                Prop(
                    kind=CHIMNEY,
                    x=p.x,
                    z=p.z,
                    y=p.y,
                    tx=p.tx,
                    tz=p.tz,
                    props={
                        "style": p.props["chimney"],
                        "roof": f"{roof - tile.floor:g}",
                    },
                    key=None,
                    yaw=p.yaw,
                )
            )

    def _dress_gorge(self):
        """Cracks, vines, ledges, moss and boulders along the gorge's cliffs (`world/gorge_dressing.py`)."""
        for g in gorge_dressing.growths(self.map):
            props = {"height": f"{g.height:g}", "seed": str(g.seed)}
            if g.kind == "crack":
                props.update(stone=gorge_dressing.CRACK_STONE, reach="1.8")
            else:
                props["style"] = g.kind
            self.props.append(
                Prop(
                    kind="wall_crack" if g.kind == "crack" else "cliff_growth",
                    x=g.x,
                    z=g.z,
                    y=g.y,
                    tx=TileMap.tile_coord(g.x),
                    tz=TileMap.tile_coord(g.z),
                    props=props,
                    key=None,
                    yaw=g.yaw,
                )
            )

    def _dress_cracks(self):
        """Great cracks down the cavern's tall walls (`world/wall_cracks.py`), kept clear of doors,
        gates, lifts, falls and of anything hung on the wall."""
        clear = set()
        for e in self.map.entities:
            if e.kind in RAMPART_GATES or e.kind in CRACK_CLEAR:
                reach = 2
            elif e.kind in CRACK_SNUG:
                reach = 0
            elif e.kind in WALL_PROPS or e.kind in WALL_FACE_PROPS:
                reach = 1
            else:
                continue
            clear.update(
                (e.tx + i, e.tz + j) for i in range(-reach, reach + 1) for j in range(-reach, reach + 1)
            )
        for c in wall_cracks.cracks(self.map, frozenset(clear)):
            self.props.append(
                Prop(
                    kind="wall_crack",
                    x=c.x,
                    z=c.z,
                    y=c.y,
                    tx=c.tx,
                    tz=c.tz,
                    props={
                        "height": f"{c.height:g}",
                        "reach": f"{c.reach:g}",
                        "seed": str(c.seed),
                        "seep": "true" if c.seep else "false",
                        "stone": self.map[c.tx, c.tz].wall_tex or "",  # its cracks take the stone's tones
                    },
                    key=None,
                    yaw=c.yaw,
                )
            )

    def _dress_ceilings(self):
        """Roots and twigs grown through the ceilings of `dress=roots` floors (`world/ceiling_roots.py`)."""
        for tuft in ceiling_roots.tufts(self.map):
            x, z = TileMap.center(tuft.tx, tuft.tz)
            self.props.append(
                Prop(
                    kind="ceiling_roots",
                    x=x,
                    z=z,
                    y=self.map[tuft.tx, tuft.tz].floor,
                    tx=tuft.tx,
                    tz=tuft.tz,
                    props={"tuft": tuft},
                    key=None,
                    yaw=0.0,
                )
            )


def flag(props, key):
    """Whether entity flag `key` is set: written bare (`hip`) or as anything but `=false` / `=0`."""
    return key in props and props[key] not in ("false", "0")


def core_ring(p):
    """How many rings of tiles round its own an `energy_core` fills: none at its own size, more once its
    `scale=` would carry its body (CORE_BODY) past where you could stand beside its tile."""
    body = CORE_BODY * float(p.props.get("scale", "1"))
    return max(0, math.ceil((body - TileMap.TILE / 2 - Player.RADIUS) / TileMap.TILE))


def core_footprint(p):
    """The tiles an `energy_core` fills: its own and `core_ring` rings round it."""
    n = core_ring(p)
    return {(p.tx + dx, p.tz + dz) for dx in range(-n, n + 1) for dz in range(-n, n + 1)}


def stair_footprint(p):
    """The tiles an `outside_stair` climbs over, which its solid flight fills: its own tile and the
    next `run - 1` along its local +Z (-Z when `flip`), as `town_models.outside_stair` draws it."""
    sz = -1 if flag(p.props, "flip") else 1
    dx, dz = rround(-math.sin(p.yaw)) * sz, rround(math.cos(p.yaw)) * sz
    return {(p.tx + dx * k, p.tz + dz * k) for k in range(int(p.props.get("run", "2")))}


def iron_stair_footprint(p):
    """The tiles the prison's iron stair (`exit model=iron_stair`) fills: its own, where its flight
    starts, and the one behind it (its local -X, away from its facing), which it climbs over to the
    landing at the wall, as `prison_models.iron_stair` draws it."""
    return {(p.tx, p.tz), (p.tx - rround(math.cos(p.yaw)), p.tz - rround(math.sin(p.yaw)))}


def hinged(props):
    """Whether a `door_arch` hangs a door that opens and shuts (a house's): every one but the
    cathedral's (`rose`) and one left standing `open`."""
    return "rose" not in props and "open" not in props


def maiden_door(t):
    """0..1 door opening for the iron maiden `t` seconds into its cycle: open, hold, shut."""
    if t <= 0:
        return 0.0
    if t < 0.6:
        return t / 0.6
    if t < MAIDEN_CYCLE - 0.6:
        return 1.0
    return max((MAIDEN_CYCLE - t) / 0.6, 0.0)
