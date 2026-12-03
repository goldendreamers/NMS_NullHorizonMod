"""Make planetary settlements look lived in.

Vanilla keeps animals off-screen and pushes them away from bases, so a
settlement square reads as empty. These replacements only change that
spacing and the number of settlers the settlement is allowed to show.
"""

from __future__ import annotations


def patch_creature_globals(text: str) -> str:
    replacements = {
        'name="AllowSpawningOnscreen" value="false"': 'name="AllowSpawningOnscreen" value="true"',
        'name="SpawnsAvoidBaseMultiplier" value="3.000000"': 'name="SpawnsAvoidBaseMultiplier" value="0.400000"',
        'name="PauseBetweenCreatureSpawnRequests" value="5000"': 'name="PauseBetweenCreatureSpawnRequests" value="700"',
        'name="SpawnDistAtMinSize" value="40.000000"': 'name="SpawnDistAtMinSize" value="18.000000"',
        'name="SpawnDistAtMaxSize" value="350.000000"': 'name="SpawnDistAtMaxSize" value="140.000000"',
    }
    return _replace_each_once(text, replacements)


def patch_settlement_globals(text: str) -> str:
    replacements = {
        'name="MaxNPCPopulation" value="30"': 'name="MaxNPCPopulation" value="48"',
        'name="StartingPopulationScalar" value="0.500000"': 'name="StartingPopulationScalar" value="1.000000"',
    }
    return _replace_each_once(text, replacements)


def _replace_each_once(text: str, replacements: dict[str, str]) -> str:
    for old, new in replacements.items():
        if old not in text:
            raise SystemExit(f"life patch could not find {old}")
        text = text.replace(old, new, 1)
    return text
