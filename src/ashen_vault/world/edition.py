"""The edition: the release switch that says how much of the realm a build lets the player into
(docs/adr/0001). Pure logic, no raylib.

The full edition, the default, opens every map and ends when the Silent Bell is rung with all five
sigils. A cut-down edition names the maps it opens, the line each shut way out says (keyed by the map
it leads to), the sigils that unseal and ring the bell (and are taken when the ending plays), and its
own ending. Exactly one edition is current for a run: the game picks it at start-up (`select`), a test
for the length of a `with chosen(...)` block."""

from contextlib import contextmanager
from dataclasses import dataclass, field

from ashen_vault.world.relics import ENDING_RELICS

HOME = "harrowmere"  # where a save left on a shut map wakes, beside its shrine


@dataclass(frozen=True)
class Edition:
    name: str
    bell_relics: tuple  # the sigils Odrin must see to unseal the bell, rung with it, taken at the end
    ending: tuple  # the lines over the black once the bell has rung
    maps: frozenset | None = None  # the maps it opens; None opens every one
    shut: dict = field(default_factory=dict)  # destination map -> what its shut way out says

    def opens(self, map_name):
        return self.maps is None or map_name in self.maps

    def shut_line(self, map_name):
        """What a way out to `map_name` says when this edition keeps it shut, or None if it opens."""
        if self.opens(map_name):
            return None
        return self.shut.get(map_name, "The way is shut.")

    def held(self, has_item):
        """The bell's sigils the player carries, in order."""
        return [i for i in self.bell_relics if has_item(i)]

    def wakes_on(self, map_name):
        """The map a save left on `map_name` wakes on: its own, or Harrowmere if this edition shuts it."""
        return map_name if self.opens(map_name) else HOME


FULL = Edition(
    name="full",
    bell_relics=ENDING_RELICS,  # the five sigils of the prophecy
    ending=(
        "The bell of Harrowmere rings again.",
        "Its note rolls down the grates into the drowned halls,",
        "through the roots of the green hollow and the forges,",
        "and over Vesperholm, where at last the moon goes down.",
        "On the hill, the stone king stirs upon his throne.",
        "",
        "Thank you for playing the Ashen Vault demo.",
    ),
)

V2 = Edition(
    name="v2",
    bell_relics=("ember_sigil", "argent_sigil"),
    ending=(
        "The bell of Harrowmere rings once.",
        "Its note rolls down the grates into the drowned halls,",
        "through the cells of the old gaol,",
        "and over Vesperholm, where the moon sinks a little lower.",
        "On the hill, the stone king stirs upon his throne,",
        "but the stone holds him still.",
        "The other seals lie beyond the shut gates.",
        "",
        "The rest of the realm is still being forged:",
        "Ashen Vault is a work in progress.",
        "Thank you for playing Ashen Vault.",
    ),
    maps=frozenset(
        {
            "ashen_cemetery",
            "harrowmere",  # with the Green Trail, which lies on its map
            "abandoned_prison",
            "harrow_sewers",
            "old_harrowmere",
            "vigil_chapel",
            "vesperholm",  # with Lyra's Chapel, which lies on its map
        }
    ),
    shut={
        "verdant_hollow": "The cave has fallen in. Its stones will not shift.",
        "cinderhold": "Rockfall chokes the north road.",
        "herrans_castle": "The moonlight gutters at the threshold and will not carry you.",
    },
)

EDITIONS = {e.name: e for e in (FULL, V2)}

_current = FULL


def current():
    return _current


def select(name):
    """Makes the edition called `name` current for the rest of the run."""
    global _current
    _current = EDITIONS[name]


@contextmanager
def chosen(name):
    """Makes `name` current inside the block, then puts back the one that was."""
    global _current
    before = _current
    select(name)
    try:
        yield _current
    finally:
        _current = before
