"""Deterministic frontier structures the contact can mention, and the game can mark."""

from __future__ import annotations

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class FrontierStructure:
    kind: str
    building_class: str
    name: str
    bearing: str
    rumor: str


_KINDS: tuple[tuple[str, str, str], ...] = (
    ("listening spire", "Observatory", "on the ground"),
    ("subjugator wreck", "CrashedFreighter", "on the ground"),
    ("analog cache", "Ruin", "on the ground"),
    ("cave haven", "Shelter", "on the ground"),
    ("sanctuary gate", "Portal", "on the ground"),
    ("radio mast", "RadioTower", "on the ground"),
    ("trade spur", "LargeBuilding", "on the ground"),
    ("boundary stone", "Plaque", "on the ground"),
    ("drone hive", "DroneHive", "on the ground"),
    ("orbital dock", "SpaceStation", "in orbit"),
    ("derelict hull", "CrashedFreighter", "in orbit"),
)
_SYLLABLES = ("ka", "vor", "eth", "nul", "sar", "ith", "qua", "bryn", "sol", "mek")
_BEARINGS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")


def structures_for_seed(seed: int) -> tuple[FrontierStructure, ...]:
    rng = random.Random(seed & 0xFFFFFFFF)
    sites: list[FrontierStructure] = []
    for kind, building, realm in _KINDS:
        name = "".join(rng.choice(_SYLLABLES) for _ in range(3)).title()
        bearing = rng.choice(_BEARINGS)
        rumor = (
            f"A {kind} called {name} lies {realm}, generally {bearing}. "
            "That is a bearing, not a route."
        )
        sites.append(FrontierStructure(kind, building, name, bearing, rumor))
    return tuple(sites)


def quiet_star_for_seed(seed: int) -> str:
    """The crew's name for the next system. A bearing, not a charted building."""
    rng = random.Random((seed & 0xFFFFFFFF) ^ 0x51554945)
    name = "".join(rng.choice(_SYLLABLES) for _ in range(2)).title()
    return (
        f"The crew's quiet star is called {name}. "
        "It is the next system, not a marked building."
    )


def margin_file_for_seed(seed: int) -> str:
    """Sable's paper code for this traveler. The lattice does not get a copy."""
    rng = random.Random((seed & 0xFFFFFFFF) ^ 0x4D415247)
    syllable = "".join(rng.choice(_SYLLABLES) for _ in range(2))
    number = rng.randint(10, 99)
    return (
        f"Sable's margin file for you is UL-{syllable}-{number}. "
        "She will not say what the letters weigh."
    )


def one_rumor(seed: int, turn: int) -> str:
    sites = structures_for_seed(seed)
    if not sites:
        return ""
    if turn % 5 == 3:
        return margin_file_for_seed(seed)
    if turn % 5 == 4:
        return quiet_star_for_seed(seed)
    return sites[turn % len(sites)].rumor
