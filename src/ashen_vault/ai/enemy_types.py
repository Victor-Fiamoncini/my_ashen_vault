from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class EnemyType:
    id: str
    name: str
    hp: int
    speed: float
    damage: int
    reach: float
    sight: float
    windup: float
    recover: float
    exp: int
    gold: range
    radius: float
    height: float  # top of the body as it dies, in metres: the span the ash dissolve crumbles
    tall: float  # top of the body standing, in metres: a spell flying over it misses
    poise: int = 0
    ranged: bool = False
    hover: float | None = None
    # A flyer's cruising height (metres over the last solid ground it crossed): it wings out over the
    # chasm and swoops down to strike (`dive`), then lands to fight on foot (`Enemy.landed`); see
    # `Enemy.fly` and `World.enemy_y`.
    fly: float | None = None
    # Waits this high overhead on a thread (lower under a low ceiling), still, until you come within
    # `enemy.DROP_RANGE` under it or strike it; then it drops on you and fights on foot.
    hang: float | None = None
    mouth: float | None = None  # height its shots leave from, if not the usual chest height
    boss: bool = False
    drop: str | None = None
    ambush: bool = False  # spawns dormant, disguised, until woken
    once: bool = False  # stays dead: shrine rests don't bring it back
    # Global flag set when this boss dies; while it is set the boss does not respawn.
    dead_flag: str | None = None
    # Message shown as a boss of ash rises, when not "<name> rises from the ashes!".
    rising: str | None = None
    # Message shown when this boss falls.
    epitaph: str | None = None
    # Ranged enemies with a bite: inside this distance they bite instead of shooting.
    bite_reach: float | None = None
    # Ranged enemies that shy from you: nearer than this they back away, and shoot only once clear or
    # when there is no room behind them.
    keeps: float | None = None
    # Color of the projectiles a ranged enemy fires.
    shot_rgb: tuple = (255, 120, 40)
    # What its shots look like when they are not plain bolts of light: "arrow", "thorn", "lance" (a
    # lance of moon-frost, which numbs the legs of whoever it strikes).
    shot: str | None = None
    # Turning speed in rad/s; None turns instantly. Slow turners can be outflanked.
    turn_rate: float | None = None
    # Damage multiplier for blows landed from behind (a weak spot on the back).
    back_mult: float = 1.0
    # Lurkers sit still until you come within `sight`, then give chase for `GIVE_UP` metres.
    lurk: bool = False
    # Special attacks mixed in (see enemy.MOVES): "sweep", "web", "pounce", "cinders", "combo",
    # "slam", "eruption", "hook", "breath", "dive", "exhale", "ashfall", "spadeful", "grasp",
    # "dust_devil", "knell", "fireball", "bile", "engulf", "shed", "tail_lash", "squeal",
    # "frost_lance", "blink", "moonbeam", "moonfall", "toll", "quake", "hurl", "slab_smash",
    # "pillar_crush", "fault_line", "core_beam", "shard_rain", "core_nova", "spew", "spring".
    moves: tuple = ()
    # Enemy type a boss calls to its side once, when it drops to half HP.
    brood: str | None = None
    # A boss without a brood that flies into a rage at half HP instead: the message shown.
    rage: str | None = None
    # What a perched pair calls out as they tear free together (`World.rouse_twin`).
    wakes: str | None = None
    # Enemy type a boss sloughs off with its "shed" move (killed with it when it falls).
    sheds: str | None = None
    # Moves a boss only adds to its mix once it reaches its second phase.
    phase_moves: tuple = ()
    # Plant foes: fire (Pyre) hurts them more and leaves them burning.
    flammable: bool = False
    # Iron foes: lightning hurts them more and jolts them (see world/elements.py).
    conductive: bool = False
    # Stone foes: blunt weapons crack them, edges skate off (see world/elements.py `brittle_mult`).
    brittle: bool = False
    # Forged in fire: fire hurts them half as much and never sets them alight.
    fireproof: bool = False
    # Perched like a statue until you come within `sight`; waking one wakes its twin too.
    perch: bool = False
    # Bosses fought as a pair: the other one's type id. The pair shares a `dead_flag`, which is only
    # set (and the relic only dropped) once both have fallen; when one falls the other flies into its
    # `rage`. They take turns with their special moves.
    twin: str | None = None
    # A boss's entrance: "ash" waits as a smouldering heap in its lair and rises out of the burning
    # ash when you step in (see enemy.ASH_RISE). A `perch` statue cracks and tears free instead.
    rise: str | None = None
    # Seconds a boss of ash takes to form (`enemy.ash_rise`), when not the usual `enemy.ASH_RISE`.
    rise_secs: float | None = None
    # A giant of ash: its ash lies spread this many body radii round its heap, and it forms out of all
    # of it, the spread shrinking in under it (`enemy.ASH_SPREAD_BURST`, `ASH_SPREAD_GATHER`).
    ash_spread: float | None = None
    # False for a boss that never throws a plain blow, only its special moves (the Keystone).
    blow: bool = True
    # What a blow on it sounds like: the `hit_<material>` sound (audio/synth.py, MATERIALS).
    material: str = "flesh"
    # Ailments its blows and shots build in you when they get through: (kind, buildup) pairs, the
    # buildup out of `ailments.FULL` (see player/ailments.py).
    inflicts: tuple = ()
    # Splitters: the type it bursts into when slain, and how many (a sludge slime's gobbets). The
    # pieces are no splitters themselves, and as no map places them, no shrine rest brings them back.
    splits: str | None = None
    split_count: int = 2
    # A name of its own ("Mother Gnawl"), never written with "The" before it.
    proper: bool = False
    # How quick it fights: its windups, recovers, move cooldowns and combo gaps are scaled by this
    # (below 1 is faster). Windups never drop below `enemy.MIN_WINDUP`.
    tempo: float = 1.0
    # A boss's second phase: the tempo it fights at once enraged (None keeps `tempo`), and how its
    # rage quickens it on top of that: windups (`rage_windup`), move cooldowns (`rage_cooldown`) and
    # its stride (`rage_speed`). Above 1 would slow it.
    phase_tempo: float | None = None
    rage_windup: float = 0.8
    rage_cooldown: float = 0.7
    rage_speed: float = 1.25
    # Seconds of guard after a heavy or great weapon staggers it: every such blow staggers it,
    # whatever its poise, unless one already did within this long (0: only its poise decides).
    heavy_stagger: float = 0.0
    # Seconds into an attack before its blow lands (and its move goes off): a giant's heavy swing
    # follows through before it strikes, rather than snapping down at once. The attack pose holds
    # this much longer as well.
    impact: float = 0.0
    # A boss fed by an energy core (`World.core_quenched`): the share of its HP the core's light
    # floods back into it as it enters its second phase. Quench the core first and it gets none, and
    # it starts the fight short of its full HP (`world.QUENCHED_HP`).
    surge: float = 0.0

    @property
    def rooted(self):
        return self.speed <= 0

    @property
    def called(self):
        """How a message names it: "The Butcher", but plain "Mother Gnawl"."""
        return self.name if self.proper or self.name.startswith("The ") else f"The {self.name}"


# What blows can land on. "spirit" is Vesperholm's moonlit dead: a glassy chime, like struck frost.
MATERIALS = ("flesh", "bone", "iron", "stone", "wood", "ash", "spirit")


class EnemyTypes:
    ALL: ClassVar[dict[str, EnemyType]] = {
        t.id: t
        for t in [
            EnemyType(
                id="bone_walker",
                material="bone",
                name="Bone Walker",
                hp=24,
                speed=1.7,
                damage=8,
                reach=1.9,
                sight=12,
                windup=0.55,
                recover=0.9,
                exp=14,
                gold=range(4, 11),
                radius=0.45,
                height=0.8,
                tall=1.8,
                poise=0,
            ),
            EnemyType(
                id="mire_slime",
                name="Mire Slime",
                hp=16,
                speed=1.1,
                damage=6,
                reach=1.5,
                sight=8,
                windup=0.45,
                recover=0.7,
                exp=7,
                gold=range(1, 6),
                radius=0.5,
                height=0.4,
                tall=0.7,
                poise=0,
                inflicts=(("poison", 30), ("corrosion", 35)),
            ),
            EnemyType(
                id="cinder_wisp",
                material="ash",
                name="Cinder Wisp",
                hp=12,
                speed=1.4,
                damage=7,
                reach=9.0,
                sight=12,
                windup=0.8,
                recover=1.8,
                exp=12,
                gold=range(5, 13),
                radius=0.35,
                height=0.6,
                tall=2.1,
                ranged=True,
                hover=1.3,
                poise=0,
            ),
            EnemyType(
                id="royal_executioner",
                material="iron",
                name="Jonathan, Royal Executioner",
                proper=True,  # his own name: no "The" before it
                hp=150,
                speed=2.0,
                damage=16,
                reach=2.6,
                sight=16,
                windup=0.75,
                recover=1.1,
                exp=90,
                gold=range(60, 61),
                radius=0.7,
                height=2.6,
                tall=2.6,
                boss=True,
                drop="ember_sigil",
                dead_flag="boss_dead",
                rise="ash",
                epitaph="Jonathan crumbles into ash. Something glows where he fell.",
                poise=14,
                # The king's headsman, with a great two-handed axe: a cleave all around, a leaping
                # slam, a fan of embers flung from his hand, a chain of three hacks and a shockwave
                # slam; at half HP his axe catches fire and he starts calling fire up from the floor.
                moves=("sweep", "pounce", "cinders", "combo", "slam"),
                phase_moves=("eruption",),
                rage="The Executioner's axe catches fire!",
                shot_rgb=(255, 140, 50),
            ),
            EnemyType(
                id="butcher",
                name="The Butcher",
                hp=120,
                speed=1.5,
                damage=18,
                reach=2.5,
                sight=12,
                windup=0.95,
                recover=1.3,
                exp=70,
                gold=range(45, 61),
                radius=0.7,
                height=2.6,
                tall=2.7,
                boss=True,
                dead_flag="butcher_dead",
                rise="ash",
                epitaph="The Butcher topples among his hooks, and does not rise.",
                poise=12,
                # The prison's slaughterman, above the Warden's hall: a slow, heavy cleaver that sweeps
                # all round, a lunge across the floor and a chain of hacks. At half HP he tears into a
                # frenzy and adds a two-handed chop that shakes the floor.
                moves=("sweep", "pounce", "combo"),
                phase_moves=("slam",),
                rage="The Butcher roars and hacks wildly!",
                inflicts=(("bleed", 45),),
            ),
            EnemyType(
                id="mimic",
                material="wood",
                name="Mimic",
                hp=60,
                speed=2.0,
                damage=22,
                reach=2.0,
                sight=10,
                windup=0.45,
                recover=1.0,
                exp=60,
                gold=range(40, 61),
                radius=0.55,
                height=0.8,
                tall=0.9,
                poise=10,
                ambush=True,
                once=True,
            ),
            EnemyType(
                id="snare_bloom",
                material="wood",
                flammable=True,
                name="Snare Bloom",
                hp=22,
                speed=0.0,
                damage=9,
                reach=8.0,
                sight=9,
                windup=0.7,
                recover=1.6,
                exp=16,
                gold=range(3, 10),
                radius=0.45,
                height=1.7,
                tall=2.3,
                mouth=1.7,
                ranged=True,
                bite_reach=2.2,
                shot_rgb=(150, 210, 70),
                shot="thorn",
                poise=0,
                inflicts=(("poison", 35),),
            ),
            EnemyType(
                id="bark_husk",
                material="wood",
                flammable=True,
                name="Bark Husk",
                hp=70,
                speed=1.1,
                damage=16,
                reach=2.6,
                sight=10,
                windup=0.95,
                recover=1.3,
                exp=34,
                gold=range(8, 19),
                radius=0.75,
                height=3.0,
                tall=3.0,
                poise=10,
                # A lumbering old tree: circle it and strike the glowing heart-fungus in its back.
                turn_rate=1.3,
                back_mult=2.0,
            ),
            EnemyType(
                id="stump_mimic",
                material="wood",
                flammable=True,
                name="Stump Mimic",
                hp=34,
                speed=1.9,
                damage=12,
                reach=1.8,
                sight=2.8,
                windup=0.4,
                recover=1.0,
                exp=22,
                gold=range(10, 26),
                radius=0.55,
                height=0.9,
                tall=1.0,
                poise=5,
                lurk=True,
            ),
            EnemyType(
                id="loom_mother",
                name="Luciana, the Loom Mother",
                proper=True,
                hp=240,
                speed=2.4,
                damage=19,
                reach=3.1,
                sight=16,
                windup=0.7,
                recover=1.0,
                exp=140,
                gold=range(100, 101),
                radius=1.3,
                height=2.5,
                tall=2.7,
                boss=True,
                drop="verdant_sigil",
                dead_flag="spider_dead",
                rise="ash",
                rising="The ash draws itself up into a crown, a gown, and eight long arms.",
                epitaph="Luciana folds her arms, all eight, and is still. Something green glows in the silk.",
                poise=16,
                moves=("sweep", "web", "pounce"),
                brood="loom_brood",
                inflicts=(("poison", 25),),
            ),
            EnemyType(
                id="loom_brood",
                name="Loom Brood",
                hp=10,
                speed=2.7,
                damage=5,
                reach=1.3,
                sight=16,
                windup=0.35,
                recover=0.6,
                exp=4,
                gold=range(0, 3),
                radius=0.35,
                height=0.75,
                tall=0.6,
                inflicts=(("poison", 30),),
            ),
            EnemyType(
                id="rafter_spider",
                name="Rafter Spider",
                hp=22,
                speed=2.6,
                damage=9,
                reach=1.6,
                sight=11,
                windup=0.45,
                recover=0.8,
                exp=16,
                gold=range(3, 9),
                radius=0.5,
                height=0.9,
                tall=0.8,
                hang=4.4,
                moves=("spring",),
                inflicts=(("poison", 35),),
                flammable=True,
            ),
            EnemyType(
                id="silk_spinner",
                name="Silk Spinner",
                hp=35,
                speed=1.0,
                damage=8,
                reach=9.0,
                sight=12,
                windup=0.9,
                recover=1.9,
                exp=22,
                gold=range(6, 14),
                radius=0.65,
                height=1.2,
                tall=1.1,
                poise=4,
                ranged=True,
                bite_reach=1.8,
                keeps=4.5,
                mouth=0.7,
                shot="web",
                shot_rgb=(230, 230, 220),
                flammable=True,
            ),
            EnemyType(
                id="gaoler",
                material="iron",
                name="Gaoler",
                hp=55,
                speed=1.3,
                damage=13,
                reach=2.2,
                sight=11,
                windup=0.8,
                recover=1.2,
                exp=38,
                gold=range(12, 25),
                radius=0.6,
                height=2.1,
                tall=2.2,
                poise=8,
                # A hulking jailer who hauls you in on a hooked chain, then clubs you.
                moves=("hook",),
                inflicts=(("bleed", 30),),
            ),
            EnemyType(
                id="hollow_inmate",
                name="Hollow Inmate",
                hp=20,
                speed=1.5,
                damage=7,
                reach=1.7,
                sight=7,
                windup=0.75,
                recover=1.0,
                exp=10,
                gold=range(1, 6),
                radius=0.4,
                height=0.8,
                tall=1.7,
                poise=0,
                # A prisoner the prison was shut on, gone hollow: it kneels where it was left until you
                # come near, then shambles after you and brings the chain between its wrists down.
                lurk=True,
            ),
            EnemyType(
                id="bone_crawler",
                material="bone",
                name="Bone Crawler",
                hp=18,
                speed=2.8,
                damage=7,
                reach=1.4,
                sight=3.2,
                windup=0.35,
                recover=0.7,
                exp=11,
                gold=range(2, 8),
                radius=0.45,
                height=0.55,
                tall=0.6,
                # Lies as a heap of bones until you walk up to it, then skitters after you.
                lurk=True,
                inflicts=(("bleed", 30),),
            ),
            EnemyType(
                id="forge_golem",
                material="stone",
                name="Forge Golem",
                hp=90,
                speed=0.9,
                damage=18,
                reach=2.4,
                sight=10,
                windup=1.0,
                recover=1.4,
                exp=48,
                gold=range(14, 30),
                radius=0.8,
                height=2.4,
                tall=2.6,
                poise=14,
                # A walking furnace: slow to turn, with its firebox open on its back.
                turn_rate=1.0,
                back_mult=2.0,
                moves=("slam", "sweep"),
                conductive=True,
                fireproof=True,
                inflicts=(("corrosion", 35),),
            ),
            EnemyType(
                id="iron_bowman",
                material="iron",
                name="Iron Bowman",
                hp=26,
                speed=1.3,
                damage=10,
                reach=13.0,
                sight=15,
                windup=1.0,
                recover=1.6,
                exp=20,
                gold=range(6, 15),
                radius=0.45,
                height=1.8,
                tall=1.9,
                poise=4,
                ranged=True,
                bite_reach=1.8,  # too close and he bashes you with his bow-stave
                mouth=1.44,  # his arrows leave from the bow, held out at his shoulder
                shot_rgb=(150, 150, 160),
                shot="arrow",
                conductive=True,
                inflicts=(("bleed", 25),),
            ),
            EnemyType(
                id="slag_hound",
                name="Slag Hound",
                hp=30,
                speed=3.0,
                damage=9,
                reach=1.6,
                sight=11,
                windup=0.4,
                recover=0.8,
                exp=18,
                gold=range(3, 10),
                radius=0.5,
                height=0.9,
                tall=1.0,
                moves=("pounce",),
                fireproof=True,
                inflicts=(("bleed", 30),),
            ),
            EnemyType(
                id="brand",
                material="iron",
                name="Brand",
                hp=260,
                speed=2.1,
                damage=19,
                reach=2.6,
                sight=14,
                windup=0.75,
                recover=1.1,
                exp=170,
                gold=range(70, 71),
                radius=0.9,
                height=2.2,
                tall=2.4,
                boss=True,
                drop="iron_sigil",
                dead_flag="gargoyles_dead",
                epitaph="The iron gargoyles lie still. Something cold and grey gleams on the roof.",
                poise=16,
                # The ground-bound twin: tail sweeps, claw chains, leaps and a crushing landing.
                moves=("sweep", "combo", "pounce", "slam"),
                phase_moves=("eruption",),
                rage="Brand roars over its fallen twin, and the roof begins to smoke!",
                conductive=True,
                fireproof=True,
                perch=True,
                twin="bellows",
                wakes="The iron gargoyles tear free of their perches!",
                shot_rgb=(255, 150, 60),
            ),
            EnemyType(
                id="bellows",
                material="stone",
                name="Bellows",
                hp=220,
                speed=1.9,
                damage=16,
                reach=2.4,
                sight=14,
                windup=0.8,
                recover=1.2,
                exp=170,
                gold=range(70, 71),
                radius=0.85,
                height=2.0,
                tall=3.0,  # it hovers by its talons: its chest, head and horns ride high above
                hover=1.0,
                boss=True,
                drop="iron_sigil",
                dead_flag="gargoyles_dead",
                epitaph="The iron gargoyles lie still. Something cold and grey gleams on the roof.",
                poise=14,
                # The winged twin: rakes the roof with fire, swoops through you and spits embers.
                moves=("breath", "dive", "cinders"),
                phase_moves=("eruption",),
                rage="Bellows shrieks over its fallen twin, its throat white-hot!",
                conductive=True,
                fireproof=True,
                perch=True,
                twin="brand",
                wakes="The iron gargoyles tear free of their perches!",
                shot_rgb=(255, 170, 70),
            ),
            # --- the Cemetery of Ashes -----------------------------------------------------------
            EnemyType(
                id="ashen_husk",
                material="ash",
                name="Ashen Husk",
                # One of the Ashen who woke before you and failed: grey, stooped and empty, it
                # shambles at you and claws.
                hp=16,
                speed=1.2,
                damage=6,
                reach=1.6,
                sight=9,
                windup=0.7,
                recover=1.0,
                exp=8,
                gold=range(2, 7),
                radius=0.4,
                height=0.85,
                tall=1.7,
                inflicts=(("rot", 20),),
            ),
            EnemyType(
                id="mourner",
                material="bone",
                name="Shrouded Mourner",
                # Found only in the Cemetery of Ashes: a hooded thing in long dark robes that stands
                # bowed over a grave, still as a stone, until you come close; then it glides at you
                # and stabs with a crooked knife, and from further off kindles a ball of grave-fire in
                # its bony palm and throws it. Left far behind, it gives up and stands still again.
                hp=22,
                speed=2.6,
                damage=9,
                reach=1.5,
                sight=3.5,
                windup=0.45,
                recover=1.1,
                exp=14,
                gold=range(4, 11),
                radius=0.4,
                height=1.0,
                tall=2.2,
                lurk=True,
                moves=("fireball",),
                shot_rgb=(255, 110, 40),
                inflicts=(("rot", 30),),
            ),
            EnemyType(
                id="sexton",
                material="ash",
                name="Ashen Sexton",
                hp=95,
                speed=1.5,
                damage=12,
                reach=2.8,
                sight=14,
                windup=0.95,
                recover=1.3,
                exp=60,
                gold=range(40, 41),
                radius=0.75,
                height=2.0,
                tall=2.6,
                boss=True,
                dead_flag="sexton_dead",
                rise="ash",
                epitaph="The Sexton sinks back into the ash it kept. The gate beyond stands open.",
                poise=10,
                # The first boss, and a gentle one: slow spade chops, and the ash it keeps. Up close it
                # breathes a cone of grave dust at you, or dashes an urn of ashes down so the ash
                # billows out all round; further off it flings a spadeful of grave ash in a fan, calls
                # hands of ash grasping up from the ground in a line, or whirls its spade and raises
                # two whirlwinds of ash that hunt you. Each of them slows you. At half HP the ash in its
                # chest catches the bell's note and kindles, and it tolls the knell: two rings of
                # embers, one after the other.
                moves=("exhale", "ashfall", "spadeful", "grasp", "dust_devil"),
                phase_moves=("knell",),
                rage="The bell's note rings through the Sexton. Its ash catches fire!",
                shot_rgb=(255, 150, 60),
                inflicts=(("rot", 35),),
            ),
            # --- the Harrow Sewers ---------------------------------------------------------------
            EnemyType(
                id="sewer_rat",
                name="Gutter Rat",
                # A rat the size of a cat, grey and scabbed: they come in packs, quick and weak, and
                # their bites carry the sewers' rot.
                hp=7,
                speed=3.3,
                damage=4,
                reach=1.1,
                sight=9,
                windup=0.3,
                recover=0.6,
                exp=3,
                gold=range(0, 3),
                radius=0.28,
                height=0.3,
                tall=0.4,
                inflicts=(("rot", 12),),
            ),
            EnemyType(
                id="giant_rat",
                name="Cistern Rat",
                # As big as a hound and as mangy: it springs from further off than you would think.
                hp=30,
                speed=2.7,
                damage=10,
                reach=1.5,
                sight=11,
                windup=0.5,
                recover=0.9,
                exp=20,
                gold=range(3, 10),
                radius=0.5,
                height=0.75,
                tall=0.9,
                poise=4,
                moves=("pounce",),
                inflicts=(("bleed", 28), ("rot", 15)),
            ),
            EnemyType(
                id="sludge_slime",
                name="Sludge Slime",
                # A heap of the sewers' own filth that crawls: struck down, it bursts into gobbets that
                # crawl on. Its touch poisons and eats at iron.
                hp=24,
                speed=1.0,
                damage=7,
                reach=1.5,
                sight=8,
                windup=0.5,
                recover=0.8,
                exp=10,
                gold=range(1, 6),
                radius=0.55,
                height=0.45,
                tall=0.8,
                inflicts=(("poison", 30), ("corrosion", 30)),
                splits="slimelet",
            ),
            EnemyType(
                id="slimelet",
                name="Sludge Gobbet",
                hp=7,
                speed=1.6,
                damage=4,
                reach=1.1,
                sight=10,
                windup=0.4,
                recover=0.6,
                exp=3,
                gold=range(0, 2),
                radius=0.3,
                height=0.25,
                tall=0.4,
                inflicts=(("poison", 20), ("corrosion", 15)),
            ),
            EnemyType(
                id="drowned",
                name="Drowned Wretch",
                # One of the town's own, years in the sludge: it lies sunk to the shoulders until you
                # wade close, then heaves itself up, bloated and dripping, and claws.
                hp=34,
                speed=1.3,
                damage=11,
                reach=1.7,
                sight=3.4,
                windup=0.75,
                recover=1.1,
                exp=22,
                gold=range(4, 12),
                radius=0.45,
                height=1.0,
                tall=2.0,
                poise=6,
                lurk=True,
                inflicts=(("rot", 30),),
            ),
            EnemyType(
                id="bilge_leech",
                name="Bilge Leech",
                # A leech as long as a man, lying flat in the sludge by the channels: it rears up and
                # lunges from further off than its reach, and its bite bleeds.
                hp=20,
                speed=1.8,
                damage=8,
                reach=1.3,
                bite_reach=2.6,
                sight=3.0,
                windup=0.55,
                recover=1.0,
                exp=14,
                gold=range(1, 7),
                radius=0.4,
                height=0.4,
                tall=0.9,
                lurk=True,
                inflicts=(("bleed", 35),),
            ),
            EnemyType(
                id="rat_matron",
                name="Mother Gnawl",
                proper=True,
                hp=150,
                speed=2.2,
                damage=14,
                reach=2.2,
                sight=12,
                windup=0.7,
                recover=1.0,
                exp=80,
                gold=range(50, 61),
                radius=0.9,
                height=1.3,
                tall=1.6,
                boss=True,
                dead_flag="matron_dead",
                rise="ash",
                epitaph="Mother Gnawl sprawls across her nest. The squeaking in the walls falls still.",
                poise=10,
                # The brood-mother of the sewers' rats, swollen to the size of a cart-horse in a nest
                # of rags and bones: she rakes all round with her claws, springs at you, lashes her
                # tail at whoever slips behind her, squeals fit to split your skull and burrows into
                # the muck to burst up under you; at half HP her old wounds tear open and she fights
                # on in a frenzy.
                moves=("sweep", "pounce", "tail_lash", "squeal", "burrow"),
                rage="Mother Gnawl shrieks, and her old wounds tear open!",
                inflicts=(("rot", 30),),
            ),
            EnemyType(
                id="sodden_pall",
                name="The Sodden Pall",
                hp=280,
                speed=1.0,
                damage=18,
                reach=2.6,
                sight=15,
                windup=0.9,
                recover=1.2,
                exp=180,
                gold=range(90, 101),
                radius=1.3,
                height=2.6,
                tall=3.3,
                boss=True,
                dead_flag="pall_dead",
                rise="ash",
                epitaph="The Sodden Pall sinks into a green, still pool, and the face in it fades away.",
                poise=16,
                # Everything the town ever washed down its drains settled in the deepest cistern and
                # grew a skin: a bell of green ooze twice a man's height that drags itself along on its
                # hem like a pall dragged off a coffin, and the drowned it took show as a face in its
                # folds. It rears up and crashes down so the floor heaves, flings its skirt out all
                # round and spits bile from the mouth in its folds; at half HP the face rises pale in
                # it, and it lurches along the floor to flow over you and sloughs off clots of itself
                # that crawl at you.
                moves=("slam", "sweep", "bile"),
                phase_moves=("engulf", "shed"),
                sheds="pall_clot",
                rage="The Sodden Pall shudders, and a pale face rises in its folds!",
                shot_rgb=(140, 220, 90),
                inflicts=(("poison", 30), ("corrosion", 35)),
            ),
            EnemyType(
                id="pall_clot",
                name="Pall Clot",
                # A clot of the Pall sloughed off its hem, crawling at you on its own.
                hp=7,
                speed=1.6,
                damage=4,
                reach=1.1,
                sight=10,
                windup=0.4,
                recover=0.6,
                exp=3,
                gold=range(0, 2),
                radius=0.3,
                height=0.25,
                tall=0.4,
                inflicts=(("poison", 20), ("corrosion", 15)),
            ),
            # --- Old Harrowmere, the sunken city ----------------------------------------------------
            EnemyType(
                id="stone_golem",
                material="stone",
                name="Stone Golem",
                # Rock the first city's builders woke with the mortar-light to carry its stone, then
                # left standing where the water found them: hunched, its slabs of forearms hanging to
                # the ground, it waits like a statue until you come close (or a sexton's bell calls
                # it), slow to turn and cracked open down its back on the light inside.
                hp=70,
                speed=0.85,
                damage=16,
                reach=2.2,
                sight=5,
                windup=1.0,
                recover=1.3,
                exp=40,
                gold=range(10, 22),
                radius=0.75,
                height=2.2,
                tall=2.4,
                poise=12,
                perch=True,
                turn_rate=1.2,
                back_mult=2.0,
                brittle=True,
                moves=("slam", "sweep"),
            ),
            EnemyType(
                id="sunken_sexton",
                name="Sunken Sexton",
                # The old city's bell-keepers, stooped and sodden, still walking their rounds with a
                # lantern and a staff crowned with a shard of the golems' mortar-light. Give one room and
                # it raises the staff and tolls through it: the shard flares teal, and whatever sleeps
                # in stone round it wakes and comes.
                hp=38,
                speed=1.5,
                damage=9,
                reach=1.6,
                sight=11,
                windup=0.6,
                recover=0.8,
                exp=22,
                gold=range(6, 16),
                radius=0.4,
                height=1.5,
                tall=1.7,
                poise=6,
                moves=("toll",),
            ),
            # The Bell-Harpies of Old Harrowmere: gaunt winged hunters masked in shards of the city's
            # broken bells. They wheel high over the plaza and the chasm, out of a blade's reach, and
            # stoop on you in a swoop of talons; that swoop spent, they land and stalk you on foot,
            # raking with their talons, within a blade's reach for the rest of the fight.
            EnemyType(
                id="harpy",
                material="flesh",
                name="Bell-Harpy",
                hp=30,
                speed=3.0,
                damage=11,
                reach=1.6,
                sight=18,
                windup=0.8,
                recover=1.1,
                exp=42,
                gold=range(8, 20),
                radius=0.45,
                height=1.0,
                tall=1.7,
                fly=4.0,
                moves=("dive",),
                tempo=0.5,
                flammable=True,
                inflicts=(("bleed", 18),),
            ),
            EnemyType(
                id="keystone",
                material="stone",
                name="The Keystone",
                # The giant the first city was raised on, the greatest of the golems: the mortar-light
                # that animates them all is bared in its chest, and it bore the city up on its back
                # until the city sank and it lay down under the rubble. It rises out of the ruin when
                # you step into its court, forming out of ash spread wide over its floor. It is slow,
                # every swing heaved through before it lands (`tempo`, `impact`), and it throws no
                # plain blow: it brings a slab of a forearm down before it in a great burst of light,
                # hammers both fists down before it like falling pillars (step round or back), stamps
                # a fault of light running along the floor at you (step aside), and heaves a boulder
                # up overhead to lob it at where you stand (move off its shadow; it bursts into shards).
                # At half HP its shell sloughs off and its heart blazes (the plaza's core floods it
                # with light again, unless you have quenched it: `surge`): it stamps the ground so a
                # ring of shock runs out (step in under it, or stand well off), rakes a beam of light
                # along the floor from its heart (step aside), rains shards of its shell down round
                # you, and drives its fists into the ground so rings of light run out from it.
                hp=380,
                speed=0.9,
                damage=22,
                reach=3.0,
                sight=16,
                windup=1.1,
                recover=1.4,
                exp=260,
                gold=range(120, 137),
                radius=1.7,
                height=6.5,
                tall=6.8,
                boss=True,
                dead_flag="keystone_dead",
                rise="ash",
                rise_secs=4.5,
                ash_spread=2.5,
                blow=False,
                epitaph="The Keystone sinks to its knees, and the old city settles one last time upon it.",
                poise=24,
                turn_rate=1.4,
                back_mult=1.5,
                brittle=True,
                moves=("slab_smash", "pillar_crush", "fault_line", "hurl"),
                phase_moves=("quake", "core_beam", "shard_rain", "core_nova"),
                tempo=1.4,
                impact=0.45,
                rage="The Keystone's shell sloughs away, and the heart that kept the city standing blazes open!",
                surge=0.15,
            ),
            # --- Vesperholm, the Moonbound City ----------------------------------------------------
            EnemyType(
                id="pale_sentinel",
                material="iron",
                name="Pale Sentinel",
                # An empty suit of silvered plate filled with moonlight, still keeping the watch its
                # wearer died on: slow to turn, it sweeps a long crescent glaive all round.
                hp=92,
                speed=1.4,
                damage=19,
                reach=2.5,
                sight=12,
                windup=0.9,
                recover=1.2,
                exp=60,
                gold=range(14, 34),
                radius=0.5,
                height=2.1,
                tall=2.3,
                poise=16,
                turn_rate=1.8,
                moves=("sweep",),
                conductive=True,
                inflicts=(("frost", 20),),
            ),
            EnemyType(
                id="lantern_wraith",
                material="spirit",
                name="Lantern Wraith",
                # A lamplighter of the endless night, a hooded shade with no legs under its robe,
                # drifting with a lantern of trapped moonlight: it throws lances of moon-frost from
                # afar, three at once now and then, and its touch keeps you as the moon keeps all.
                hp=38,
                speed=1.2,
                damage=12,
                reach=10.0,
                sight=14,
                windup=0.75,
                recover=1.6,
                exp=45,
                gold=range(9, 23),
                radius=0.4,
                height=1.9,
                tall=2.0,
                ranged=True,
                bite_reach=1.6,
                mouth=1.3,
                shot="lance",
                shot_rgb=(196, 222, 255),
                moves=("frost_lance",),
                inflicts=(("rot", 20), ("frost", 30)),
            ),
            EnemyType(
                id="moonhound",
                name="Moonhound",
                # A gaunt, pale hound of the Duchess's kennels, its coat gone white as frost and its
                # eyes two moons: it hunts in pairs and springs from far off.
                hp=42,
                speed=3.1,
                damage=13,
                reach=1.6,
                sight=12,
                windup=0.4,
                recover=0.8,
                exp=36,
                gold=range(6, 17),
                radius=0.5,
                height=0.9,
                tall=1.1,
                moves=("pounce",),
                inflicts=(("bleed", 30),),
            ),
            EnemyType(
                id="veiled_knight",
                material="spirit",
                name="Veiled Knight",
                # One of the Duchess's honour guard, half of him no longer quite here: under a veil of
                # moon-silk his armour shows through like frost on glass. Keep your distance and he
                # steps through the moonlight to strike from behind you.
                hp=100,
                speed=1.8,
                damage=20,
                reach=2.0,
                sight=12,
                windup=0.7,
                recover=0.8,
                exp=75,
                gold=range(17, 40),
                radius=0.5,
                height=2.0,
                tall=2.1,
                poise=14,
                moves=("blink",),
                inflicts=(("rot", 25), ("frost", 25)),
            ),
            EnemyType(
                id="glassmite",
                material="stone",
                name="Glassmite",
                # A crawler of the caves under the Vesper Gate, its back grown over with the moon-crystal
                # it feeds on. Folded down it is one more cluster among the crystals; walk too close and
                # it unfolds on six legs and springs. Blunt weapons shatter its shell; edges skate off.
                hp=55,
                speed=2.6,
                damage=14,
                reach=1.5,
                sight=3.6,
                windup=0.5,
                recover=0.9,
                exp=40,
                gold=range(8, 20),
                radius=0.55,
                height=0.9,
                tall=1.2,
                poise=8,
                lurk=True,
                brittle=True,
                moves=("pounce",),
                inflicts=(("frost", 25),),
            ),
            # --- the Sallow Fen, below the Cinderhold -------------------------------------------------
            EnemyType(
                id="fen_lurk",
                material="flesh",
                name="Fen Lurk",
                # The marsh-folk the fortress's runoff poisoned: bent double under cloaks of rotten reed,
                # skin gone the colour of the mire. They squat sunk to the shoulders in the violet water,
                # one more hummock among the reeds, until you wade close; then they rise and spring with
                # hooked spears of bone, the hooks dripping with the fen.
                hp=48,
                speed=3.0,
                damage=15,
                reach=1.9,
                sight=4.2,
                windup=0.55,
                recover=0.8,
                exp=38,
                gold=range(6, 18),
                radius=0.45,
                height=1.0,
                tall=1.5,
                poise=6,
                lurk=True,
                moves=("pounce",),
                inflicts=(("toxic", 22),),
            ),
            EnemyType(
                id="bilegut",
                material="flesh",
                name="Bilegut",
                # A slug as long as a cart, swollen with the mire it drinks, crawling the fen's banks. It
                # rears and spits violet bile in a fan, or lobs a single gobbet from afar; up close it
                # only flails its head about. Fire bursts its skin.
                hp=85,
                speed=0.9,
                damage=11,
                reach=1.6,
                sight=11,
                windup=0.8,
                recover=1.1,
                exp=45,
                gold=range(5, 16),
                radius=0.7,
                height=0.6,
                tall=1.3,
                poise=10,
                ranged=True,
                flammable=True,
                moves=("spew",),
                shot_rgb=(190, 90, 240),
                inflicts=(("toxic", 30),),
            ),
            EnemyType(
                id="mire_tyrant",
                material="bone",
                name="Mire Tyrant",
                # A crab-shelled brute the size of a hut that has wallowed in the fen since before the
                # fortress was raised, its shell grown over with reeds and the bones of what it ate. It
                # keeps to the island of the northern beacon and has no fear of anything; one claw is a
                # hammer, the other a shear, and it crashes them down or scythes them round. It falls
                # only once.
                hp=480,
                speed=1.2,
                damage=19,
                reach=2.6,
                sight=9,
                windup=0.95,
                recover=1.2,
                exp=420,
                gold=range(140, 180),
                radius=1.25,
                height=1.6,
                tall=2.6,
                poise=40,
                once=True,
                brittle=True,
                moves=("slam", "sweep"),
                inflicts=(("toxic", 35),),
            ),
            EnemyType(
                id="moon_duchess",
                material="spirit",
                name="Duchess Ilvane",
                proper=True,
                hp=540,
                speed=2.3,
                damage=24,
                reach=2.8,
                sight=16,
                windup=0.8,
                recover=0.7,
                exp=420,
                gold=range(180, 196),
                radius=0.8,
                height=2.9,
                tall=3.3,
                boss=True,
                # No drop: the Argent Sigil lies on Lyra's altar, up past her choir's back door.
                dead_flag="duchess_dead",
                rise="ash",
                epitaph=(
                    "Duchess Ilvane kneels in her own light, and it goes out. "
                    "Somewhere above her choir, silver answers the moon."
                ),
                poise=22,
                # The Moonwed, the king's sister and Vesperholm's lady: she wed the moon on the fourth
                # sigil so the night would never end and nothing in her city would die. Tall as two men
                # in a gown of moon-silk and a veil, a crescent glaive in her hands: she sweeps it all
                # round, cuts three times in a row, throws a fan of frost lances and calls shafts of
                # moonlight down where you stand. At half HP she casts off her veil, steps through the
                # moonlight behind you, and the moon rains down round you in rings.
                moves=("sweep", "combo", "frost_lance", "moonbeam"),
                phase_moves=("blink", "moonfall"),
                rage="Duchess Ilvane casts off her veil, and the moon pours its light into her!",
                shot="lance",
                shot_rgb=(210, 230, 255),
                inflicts=(("rot", 30), ("frost", 35)),
                # Quicker than any foe before her: her windups, recovers and combo come a good quarter
                # faster. Her rage lends her new moves and a longer stride, but she takes her time
                # with them: past half HP she swings at a gentler tempo than her first phase.
                tempo=0.72,
                phase_tempo=0.9,
                rage_windup=1.0,
                rage_cooldown=0.95,
                rage_speed=1.1,
                # For all her poise, a heavy or great weapon rocks her every time, once per two seconds.
                heavy_stagger=2.0,
            ),
            # Herran's Castle, on the Hollow Peak behind Vesperholm: his household, grafted to his
            # design, the wardens bound to his gate and the stone sentinels of his keep; and under it,
            # in the rock, what he made in his laboratory.
            EnemyType(
                id="grafted_footman",
                material="flesh",
                name="Grafted Footman",
                # One of Herran's household guard, too tall in his gothic tabard: a second pair of arms
                # sewn on below the first, one holding up a lantern while the halberd swings.
                hp=95,
                speed=1.7,
                damage=21,
                reach=2.6,
                sight=14,
                windup=0.8,
                recover=1.1,
                exp=110,
                gold=range(20, 41),
                radius=0.5,
                height=2.3,
                tall=2.5,
                poise=14,
                moves=("combo",),
                inflicts=(("bleed", 22),),
            ),
            EnemyType(
                id="castellan_warden",
                material="iron",
                name="Castellan Warden",
                # Bound to the barbican's great gate, one atop each tower beside it: a giant in black
                # plate with a great maul, an eye of the gate's fire burning in its helm. Slay both and
                # the gate opens. It never rises again.
                hp=260,
                speed=1.2,
                damage=26,
                reach=2.8,
                sight=12,
                windup=1.1,
                recover=1.4,
                exp=400,
                gold=range(80, 121),
                radius=0.75,
                height=2.6,
                tall=2.8,
                poise=24,
                once=True,
                turn_rate=2.0,
                back_mult=1.3,
                moves=("slam", "sweep"),
            ),
            EnemyType(
                id="bulwark_sentinel",
                material="stone",
                name="Bulwark Sentinel",
                # One of the two stone giants that keep the way to Herran's keep, cut from the peak
                # itself: a tower shield as tall as a door and a short heavy blade. It bears down
                # behind the shield and brings it crashing down; alone, it stamps the hall to shake you.
                hp=420,
                speed=1.3,
                damage=25,
                reach=3.4,
                sight=16,
                windup=1.0,
                recover=1.3,
                exp=700,
                gold=range(150, 151),
                radius=1.3,
                height=4.6,
                tall=5.0,
                boss=True,
                dead_flag="sentinels_dead",
                epitaph="The stone sentinels crumble where they stand. The way to the keep lies open.",
                poise=30,
                turn_rate=1.4,
                tempo=1.15,
                moves=("sweep", "slam", "shield_charge"),
                phase_moves=("quake", "rampart_slam"),
                rage="The Bulwark Sentinel grinds round to face you, cracks of fire running through it!",
                brittle=True,
                perch=True,
                twin="blade_sentinel",
                wakes="The stone sentinels grind free of their plinths!",
            ),
            EnemyType(
                id="blade_sentinel",
                material="stone",
                name="Blade Sentinel",
                # The other stone giant: a long blade held in both hands, quicker than the Bulwark,
                # in long sweeping cuts and lunges across the hall.
                hp=360,
                speed=1.6,
                damage=24,
                reach=4.0,
                sight=16,
                windup=0.9,
                recover=1.2,
                exp=700,
                gold=range(150, 151),
                radius=1.2,
                height=4.6,
                tall=5.0,
                boss=True,
                dead_flag="sentinels_dead",
                epitaph="The stone sentinels crumble where they stand. The way to the keep lies open.",
                poise=26,
                turn_rate=1.6,
                tempo=1.1,
                moves=("sweep", "combo", "whirlwind"),
                phase_moves=("slam", "sky_rend"),
                rage="The Blade Sentinel raises its blade over its fallen twin, cracks of fire running through it!",
                brittle=True,
                perch=True,
                twin="bulwark_sentinel",
                wakes="The stone sentinels grind free of their plinths!",
            ),
            EnemyType(
                id="amalgam",
                material="flesh",
                name="Amalgam",
                # Herran's work in the laboratory under the peak: a hound, an ape and a man sewn into
                # one heaving body crowded with arms. Slow, but its fists come down hard, and the
                # fluid it weeps is toxic.
                hp=150,
                speed=1.0,
                damage=24,
                reach=2.2,
                sight=10,
                windup=1.0,
                recover=1.4,
                exp=140,
                gold=range(20, 41),
                radius=0.8,
                height=1.6,
                tall=2.0,
                poise=18,
                moves=("slam", "sweep"),
                inflicts=(("toxic", 30),),
            ),
            EnemyType(
                id="handcrawler",
                material="flesh",
                name="Handcrawler",
                # What was left over: a knot of human arms walking on its hands like a spider, a face
                # sewn into its middle. They lie still among the tables until you come close.
                hp=48,
                speed=2.9,
                damage=21,
                reach=1.4,
                sight=8,
                windup=0.45,
                recover=0.8,
                exp=60,
                gold=range(8, 19),
                radius=0.45,
                height=0.7,
                tall=0.9,
                lurk=True,
                moves=("pounce",),
                inflicts=(("bleed", 26),),
            ),
            EnemyType(
                id="herran",
                material="flesh",
                name="Herran, the Many-Handed",
                # Lyra's son, in the anatomy theatre at the top of his keep: he grafted the arms of
                # beasts and men onto his own back until there were eight, and went mad. He rakes and plunges
                # them, lobs his elixirs; at half HP his braces burst, and he clamps you in all of his
                # arms at once and turns the sun's light out of his crown of eyes on you.
                hp=640,
                speed=1.5,
                damage=27,
                reach=3.0,
                sight=18,
                windup=1.0,
                recover=1.2,
                exp=1500,
                gold=range(240, 281),
                radius=1.1,
                height=2.6,
                tall=4.3,
                boss=True,
                proper=True,
                drop="auric_sigil",
                dead_flag="herran_dead",
                rise="ash",
                rise_secs=4.5,
                ash_spread=2.0,
                epitaph="Herran sinks to his knees, and his eight hands open on the floor, palms up, as his mother's.",
                poise=26,
                turn_rate=1.6,
                back_mult=1.4,
                moves=(
                    "grasp_sweep",
                    "hand_rain",
                    "elixir_hurl",
                    "beast_rake",
                    "scalpel_flurry",
                    "hand_cage",
                ),
                phase_moves=("embrace", "solar_gaze", "flask_volley", "cradle_slam"),
                tempo=1.1,
                rage="Herran's braces burst, and every seam on him burns with the sun's gold!",
                inflicts=(("bleed", 18),),
            ),
        ]
    }

    @classmethod
    def get(cls, id_):
        return cls.ALL[id_]

    @classmethod
    def has(cls, id_):
        return id_ in cls.ALL
