"""Builds the enemies a map places, without touching the GPU."""

import math

from ashen_vault.ai.enemy import Enemy
from ashen_vault.ai.enemy_types import EnemyTypes
from ashen_vault.world.tile_map import TileMap

HANG_ROOM = 0.9  # metres a hanging spider's body takes up under the ceiling its thread is tied to


def spawn_enemies(map_, flags, bosses=True):
    """Fresh enemies for every enemy entity in `map_`. A defeated boss (its `dead_flag` is set) stays dead;
    `bosses=False` leaves bosses out entirely (shrine respawns keep the living boss as it is)."""
    enemies = []
    for spec in map_.entities:
        if not EnemyTypes.has(spec.kind):
            continue
        type_ = EnemyTypes.get(spec.kind)
        if type_.boss and (not bosses or boss_defeated(type_, flags)):
            continue
        key = f"slain:{map_.name}:{spec.tx},{spec.tz}" if type_.once else None
        if key in flags:
            continue
        x, z = TileMap.center(spec.tx, spec.tz)
        if "yaw" in spec.props:
            yaw = float(spec.props["yaw"]) * math.pi / 180
        elif type_.ambush:
            yaw = map_.open_facing(spec.tx, spec.tz)
        else:
            yaw = 0.0
        if type_.ambush:  # the chest mimic sits back against the wall like the chests it apes
            x, z = map_.seated(spec.tx, spec.tz, yaw)
        loot, look = spec.props.get("item"), spec.props.get("model")
        enemy = Enemy(type_, x, z, yaw=yaw, marker=spec.marker, loot=loot, key=key, look=look)
        tile = map_[spec.tx, spec.tz]
        if type_.hang and tile.ceil is not None:  # up under a low ceiling, its thread is shorter
            enemy.alt = max(min(type_.hang, tile.ceil - tile.floor - HANG_ROOM), 0.0)
        enemies.append(enemy)
    return enemies


def boss_defeated(type_, flags):
    return bool(type_.dead_flag) and type_.dead_flag in flags
