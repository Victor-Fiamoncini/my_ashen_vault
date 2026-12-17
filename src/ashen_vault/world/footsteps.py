"""What the ground underfoot sounds like: each floor texture belongs to a surface, and each surface
has its own step sound (`step_<surface>` in `audio/synth.py`)."""

SURFACES = ("stone", "wood", "soft", "mud", "water", "metal", "gravel", "glass")
DEFAULT = "stone"
VOLUME = 0.35  # a footstep's volume

_BY_TEX = {
    # Stone is the default; Harrowmere's cathedral floor, Vesperholm's moonstone paving and silvered slate and Old Harrowmere's
    # ochre paving are named all the same, and so are the mossy cobbles of the Sallow Fen's sunken ways.
    "stone": (
        "cobble_moss",
        "cast_stone",
        "cast_deck",
        "noble_paving",
        "cathedral_floor",
        "moonstone",
        "moon_paving",
        "silver_slate",
        "ochre_flag",
        "sunken_brick",
        "cavern_rock",
        "crystal_rock",
        "castle_stone",
        "loom_stone",
        "castle_slate",
        "castle_flags",
        "mountain_rock",
        "lab_stone",
        "lab_floor",
    ),
    "wood": ("wood_plank", "timber", "bark", "rotten_wood"),
    "soft": (
        "dirt",
        "ash_ground",
        "ash_grass",
        "grass",
        "ash_road",
        "jungle_floor",
        "leaf_litter",
        "canopy",
        "thorns",
        "dirt_path",
        "dirt_hill",
    ),
    "mud": ("mud", "bog", "sludge", "fen_mud"),
    "water": ("water", "rapids", "greenwater", "sallow_mire"),
    "metal": ("iron_plate", "iron_grate"),
    "gravel": ("slag", "ravine"),
    "glass": ("moon_glass",),
}
TEX_SURFACE = {tex: surface for surface, texes in _BY_TEX.items() for tex in texes}

# Platforms underfoot: rafts, planks, rotten boards, drawbridges and lift decks are timber; a
# crumbling ledge is stone; the prison's jail cage is iron, Old Harrowmere's rune lift stone.
PLATFORM_SURFACE = {"ledge": "stone"}
LIFT_SURFACE = {"cage": "metal", "rune": "stone"}
BRIDGE_SURFACE = {"cast": "stone", "slab": "stone"}  # the Verdant Hollow's bridges of cast stone


def surface(tile, platform=None):
    """The surface you tread on: the platform carrying you, else the floor of your tile."""
    if platform is not None:
        if platform.kind == "lift" and getattr(platform, "model", "") in LIFT_SURFACE:
            return LIFT_SURFACE[platform.model]
        if platform.kind == "bridge" and getattr(platform, "model", "") in BRIDGE_SURFACE:
            return BRIDGE_SURFACE[platform.model]
        return PLATFORM_SURFACE.get(platform.kind, "wood")
    return TEX_SURFACE.get(getattr(tile, "floor_tex", None), DEFAULT)


def sound(tile, platform=None):
    """The sound name of a step there."""
    return f"step_{surface(tile, platform)}"
