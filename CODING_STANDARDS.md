# Coding standards

Read during review. These are judgement calls; anything mechanical is enforced by ruff, the tests
or `tools/check_commits.sh`, and `AGENTS.md` (Rules) holds the rest.

## State

- **Survives a reload.** Anything the player can see that changes in play (a door's swing, a lever's
  side, a ward's set) must look the same after a reload or a trip out of the area and back: it goes in
  the save's flags (`docs/dev/gameplay.md`, saves and flags), not only on a `Prop` or `World` field.
  Check by asking what `World.__init__` rebuilds from `self.flags`.
- **Decided in the world.** The rule that turns world state into a choice (which way a door swings,
  which side a bar lies on, which wall's texture a door takes) lives in the pure packages (`world/`,
  `player/`, `ai/`, `save/`) with a headless test, even when only `render/` reads it. `render/` turns
  that answer into parts and nothing more.

## Tests

- **Every map, not one.** Content that maps place (a door style, a prop kind, a hazard) gets a test
  that walks every shipped map's instances through the code path, as
  `test_every_door_on_every_map_draws_shut_part_way_and_open_from_either_side` does, rather than one
  hand-picked example, so a new map or style is covered the day it lands.
- **Both ways.** Anything with a direction (a swing, a one-way bar, a facing) is tested from each side.

## Docs

- **Same change.** A change to behaviour that `docs/dev/` describes updates that guide in the same
  change, naming the function or module that now owns it.
