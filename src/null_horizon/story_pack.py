"""What the installed story folder is allowed to replace.

The SDK builds a mod that sits in the game. It does not edit terrain.
Settlements, creature rules, and the notification timer stay the game's.
The pulse list and the ship attack table are rebuilt from the current
game, and then the story's own rows are added.
"""

from __future__ import annotations

# Paths relative to GAMEDATA/MODS/NullHorizon. These files replaced the
# whole galaxy: broken ground, exotic buildings, settlement crowds,
# two-million-health predators, and the corner-hint timer.
WORLD_OVERRIDES = (
    "gcsettlementglobals.mbin",
    "gccreatureglobals.mbin",
    "gcuiglobals.global.mbin",
    "METADATA/SIMULATION/ENVIRONMENT/PLANETBUILDINGTABLE.MBIN",
    "METADATA/SIMULATION/SOLARSYSTEM",
)
