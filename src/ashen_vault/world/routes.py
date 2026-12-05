"""The routes between maps, for the compass's Remnant marker: which maps each map's exits lead to, and
which of them start the route with the fewest map changes to another map. Pure logic, no raylib.

The exits are read once from the map files and kept for the run. An exit counts only if the player can
take it now (`passable`): the current edition does not shut its map, and its `requires=` flag (which
also keeps a `hidden` way out of sight) is set."""

import glob
import os
from collections import deque
from functools import cache

from ashen_vault import MAP_DIR, map_path
from ashen_vault.world import edition
from ashen_vault.world.map_loader import MapLoader


def unlocked(props, flags):
    """Whether an exit's `requires=` flag (if any) is set: the one rule for a locked way, and for a
    `hidden` one still out of sight (`World.shut_line`, `World.exit_revealed`)."""
    need = props.get("requires")
    return not need or need in flags


def passable(props, flags):
    """Whether an exit with these `props` lets the player through with `flags` in the current edition."""
    return edition.current().opens(props["map"]) and unlocked(props, flags)


@cache
def _exits(map_name):
    """The `props` of every exit on `map_name`, read once from its file."""
    entities = MapLoader.load_file(map_path(map_name)).entities
    return tuple(dict(s.props) for s in entities if s.kind == "exit")


@cache
def _locks():
    """Every flag some exit `requires`, on any map: the only flags a route can depend on."""
    names = (os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(MAP_DIR, "*.map")))
    return frozenset(p["requires"] for n in names for p in _exits(n) if "requires" in p)


def next_maps(start, goal, flags):
    """The maps one step from `start` that begin a route to `goal` with the fewest map changes, taking
    only passable exits. Empty when no route reaches it (or `goal` is `start`). Each route is worked out
    once per edition and set of exit locks, and kept: the compass asks every frame."""
    return _next_maps(start, goal, edition.current().name, _locks() & frozenset(flags))


@cache
def _next_maps(start, goal, _edition, flags):
    steps = {start: 0}
    queue = deque([start])
    while queue:  # breadth first: each map's fewest changes from `start`
        here = queue.popleft()
        for props in _exits(here):
            there = props["map"]
            if there not in steps and passable(props, flags):
                steps[there] = steps[here] + 1
                queue.append(there)
    if goal not in steps:
        return frozenset()
    back = {goal: 0}  # and each map's fewest changes on to `goal`, by the same ways
    queue = deque([goal])
    while queue:
        here = queue.popleft()
        for name in steps:
            if name not in back and any(p["map"] == here and passable(p, flags) for p in _exits(name)):
                back[name] = back[here] + 1
                queue.append(name)
    total = steps[goal]
    return frozenset(
        props["map"]
        for props in _exits(start)
        if passable(props, flags) and back.get(props["map"], total) == total - 1
    )
