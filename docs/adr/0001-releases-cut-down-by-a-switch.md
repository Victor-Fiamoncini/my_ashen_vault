# Cut-down releases are made by a switch, not by deleting content

Ashen Vault v2 lets the player into only part of the realm: the Cemetery of Ashes, Harrowmere, the
Abandoned Prison, and the Harrow Sewers down through Old Harrowmere to the Vigil Chapel (and, since
2.1.0, Vesperholm with Lyra's Chapel). We ship it as
the whole game with a release switch, set by the release build, rather than as a branch with the other
areas deleted. One codebase and one test suite stay green, development still plays and tests every
area, and opening more of the realm in a later release means changing the switch, not restoring
deleted maps.

## Consequences

- The v2 download carries maps, models and code that no player can reach.
- In v2 the Green Trail's cave mouth and the north road stand in the world but stay shut, each with its
  own line, and so does Lyra's portal to Herran's Castle once the Argent Sigil shows it. No map grid
  changes.
- With the switch on, the game ends differently: Odrin unseals the Silent Bell once you hold the Ember
  and Argent sigils, ringing it plays v2's own ending, and a save left on a blocked map wakes at
  Harrowmere's shrine.
- Opening more of the realm widens the switch in place, as 2.1.0 did for Vesperholm: there is no new
  edition per release. An older tag still builds its own cut from its own source.
