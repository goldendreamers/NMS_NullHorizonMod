"""Combat profiles for the craft the lattice sends.

No Man's Sky spawns a mission hunt from the pirate slot, then looks up
AttackDefinition in the ship attack table. These five profiles are that
lookup. The hull is still the system's pirate hull. The health, gun, shield,
and the way they fly belong to the lattice. The vanilla table is patched at
build time and is not committed.
"""

from __future__ import annotations


_CRAFT = (
    {
        "id": "NH_RECON",
        "behaviour": "NH_BEH_RECON",
        "engine": "NH_ENG_RECON",
        "shield": "NH_SH_RECON",
        "combat": {
            "PlanetEngine": "PLANET_EASY",
            "Reward": "",
            "Health": "3000",
            "LevelledExtraHealth": "8000",
            "CapOneShotDamagePercent": "0.000000",
            "DamageMultiplier": "SHIP_HULL",
            "UsesShieldGenerators": "false",
            "Gun": "POLICEGUN",
            "LaserDamageLevel": "1",
            "AutofollowDistance": "280.000000",
        },
        "flight": {
            "GunDispersionAngle": "9.000000",
            "GunFireRate": "0.350000",
            "AttackWeaponRange": "1400.000000",
            "AttackAngle": "18.000000",
            "AttackShootWaitTime": "2.000000",
            "AttackShootTimeMin": "0.600000",
            "AttackShootTimeMax": "1.400000",
            "AttackApproachMinRange": "500.000000",
            "AttackApproachMaxRange": "1100.000000",
            "AttackTooCloseRange": "220.000000",
            "AttackTurnMultiplier": "0.800000",
            "NumHitsBeforeBail": "800",
            "NumHitsBeforeReposition": "400",
        },
        "move": {
            "MinSpeed": "8.000000",
            "MaxSpeed": "40.000000",
            "BoostSpeed": "500.000000",
            "TurnMin": "0.400000",
            "TurnMax": "0.800000",
        },
        "guard": {
            "Health": "900",
            "LevelledExtraHealth": "4000",
            "RechargeTime": "8.000000",
            "RechargeDelayTime": "10.000000",
            "BlockHullDamageWhileActive": "true",
        },
    },
    {
        "id": "NH_FLANK",
        "behaviour": "NH_BEH_FLANK",
        "engine": "NH_ENG_FLANK",
        "shield": "NH_SH_FLANK",
        "combat": {
            "PlanetEngine": "PLANET_HARD",
            "Reward": "",
            "Health": "4800",
            "LevelledExtraHealth": "12000",
            "CapOneShotDamagePercent": "0.000000",
            "DamageMultiplier": "SHIP_HULL",
            "UsesShieldGenerators": "false",
            "Gun": "AISHIPGUN",
            "LaserDamageLevel": "1",
            "AutofollowDistance": "80.000000",
        },
        "flight": {
            "GunDispersionAngle": "2.000000",
            "GunFireRate": "0.080000",
            "AttackWeaponRange": "420.000000",
            "AttackAngle": "40.000000",
            "AttackShootWaitTime": "0.300000",
            "AttackShootTimeMin": "0.400000",
            "AttackShootTimeMax": "1.200000",
            "AttackApproachMinRange": "80.000000",
            "AttackApproachMaxRange": "360.000000",
            "AttackTooCloseRange": "40.000000",
            "AttackTurnMultiplier": "2.200000",
            "NumHitsBeforeBail": "1500",
            "NumHitsBeforeReposition": "500",
        },
        "move": {
            "MinSpeed": "30.000000",
            "MaxSpeed": "120.000000",
            "BoostSpeed": "1400.000000",
            "TurnMin": "1.200000",
            "TurnMax": "2.200000",
        },
        "guard": {
            "Health": "1600",
            "LevelledExtraHealth": "8000",
            "RechargeTime": "2.000000",
            "RechargeDelayTime": "3.000000",
            "BlockHullDamageWhileActive": "true",
        },
    },
    {
        "id": "NH_GUN",
        "behaviour": "NH_BEH_GUN",
        "engine": "NH_ENG_GUN",
        "shield": "NH_SH_GUN",
        "combat": {
            "PlanetEngine": "PLANET_HARD",
            "Reward": "",
            "Health": "9000",
            "LevelledExtraHealth": "24000",
            "CapOneShotDamagePercent": "0.000000",
            "DamageMultiplier": "SHIP_HULL",
            "UsesShieldGenerators": "false",
            "Gun": "POLICEGUN",
            "LaserDamageLevel": "2",
            "AutofollowDistance": "140.000000",
        },
        "flight": {
            "GunDispersionAngle": "3.000000",
            "GunFireRate": "0.090000",
            "AttackWeaponRange": "900.000000",
            "AttackAngle": "24.000000",
            "AttackShootWaitTime": "0.400000",
            "AttackShootTimeMin": "3.000000",
            "AttackShootTimeMax": "7.000000",
            "AttackApproachMinRange": "250.000000",
            "AttackApproachMaxRange": "700.000000",
            "AttackTooCloseRange": "120.000000",
            "AttackTurnMultiplier": "1.100000",
            "NumHitsBeforeBail": "4000",
            "NumHitsBeforeReposition": "2000",
        },
        "move": {
            "MinSpeed": "16.000000",
            "MaxSpeed": "70.000000",
            "BoostSpeed": "800.000000",
            "TurnMin": "0.500000",
            "TurnMax": "1.000000",
        },
        "guard": {
            "Health": "14000",
            "LevelledExtraHealth": "28000",
            "RechargeTime": "6.000000",
            "RechargeDelayTime": "8.000000",
            "BlockHullDamageWhileActive": "true",
        },
    },
    {
        "id": "NH_HARV",
        "behaviour": "NH_BEH_HARV",
        "engine": "NH_ENG_HARV",
        "shield": "NH_SH_HARV",
        "combat": {
            "PlanetEngine": "PLANET_EASY",
            "Reward": "",
            "Health": "18000",
            "LevelledExtraHealth": "36000",
            "CapOneShotDamagePercent": "0.250000",
            "DamageMultiplier": "SHIP_HULL",
            "UsesShieldGenerators": "true",
            "Gun": "AISHIPGUN",
            "LaserDamageLevel": "2",
            "AutofollowDistance": "200.000000",
        },
        "flight": {
            "GunDispersionAngle": "4.000000",
            "GunFireRate": "0.220000",
            "AttackWeaponRange": "650.000000",
            "AttackAngle": "20.000000",
            "AttackShootWaitTime": "1.200000",
            "AttackShootTimeMin": "2.000000",
            "AttackShootTimeMax": "4.000000",
            "AttackApproachMinRange": "180.000000",
            "AttackApproachMaxRange": "500.000000",
            "AttackTooCloseRange": "100.000000",
            "AttackTurnMultiplier": "0.600000",
            "NumHitsBeforeBail": "9000",
            "NumHitsBeforeReposition": "4000",
        },
        "move": {
            "MinSpeed": "5.000000",
            "MaxSpeed": "28.000000",
            "BoostSpeed": "250.000000",
            "TurnMin": "0.300000",
            "TurnMax": "0.600000",
        },
        "guard": {
            "Health": "32000",
            "LevelledExtraHealth": "20000",
            "RechargeTime": "12.000000",
            "RechargeDelayTime": "14.000000",
            "BlockHullDamageWhileActive": "true",
        },
    },
    {
        "id": "NH_SWARM",
        "behaviour": "NH_BEH_SWARM",
        "engine": "NH_ENG_SWARM",
        "shield": "NH_SH_SWARM",
        "combat": {
            "PlanetEngine": "PLANET_EASY",
            "Reward": "",
            "Health": "1800",
            "LevelledExtraHealth": "5000",
            "CapOneShotDamagePercent": "0.000000",
            "DamageMultiplier": "SWARM_DRONE",
            "UsesShieldGenerators": "false",
            "Gun": "AISHIPGUN",
            "LaserDamageLevel": "1",
            "AutofollowDistance": "60.000000",
        },
        "flight": {
            "GunDispersionAngle": "7.000000",
            "GunFireRate": "0.100000",
            "AttackWeaponRange": "360.000000",
            "AttackAngle": "45.000000",
            "AttackShootWaitTime": "0.200000",
            "AttackShootTimeMin": "0.300000",
            "AttackShootTimeMax": "0.800000",
            "AttackApproachMinRange": "40.000000",
            "AttackApproachMaxRange": "280.000000",
            "AttackTooCloseRange": "20.000000",
            "AttackTurnMultiplier": "1.800000",
            "NumHitsBeforeBail": "200",
            "NumHitsBeforeReposition": "80",
        },
        "move": {
            "MinSpeed": "20.000000",
            "MaxSpeed": "90.000000",
            "BoostSpeed": "400.000000",
            "TurnMin": "1.400000",
            "TurnMax": "2.400000",
        },
        "guard": {
            "Health": "400",
            "LevelledExtraHealth": "2000",
            "RechargeTime": "4.000000",
            "RechargeDelayTime": "6.000000",
            "BlockHullDamageWhileActive": "false",
        },
    },
)


def _element(text: str, item_id: str) -> str:
    token = f'_id="{item_id}"'
    at = text.find(token)
    if at < 0:
        raise SystemExit(f"attack table is missing {item_id}")
    start = text.rfind("<Property", 0, at)
    if start < 0:
        raise SystemExit(f"attack table element {item_id} has no start")
    depth = 0
    i = start
    while i < len(text):
        if text.startswith("</Property>", i):
            depth -= 1
            i += len("</Property>")
            if depth == 0:
                return text[start:i]
            continue
        if text.startswith("<Property", i):
            end = text.find(">", i)
            if end < 0:
                break
            depth += 1
            if text[end - 1] == "/":
                depth -= 1
            i = end + 1
            if depth == 0:
                return text[start:i]
            continue
        i += 1
    raise SystemExit(f"attack table element {item_id} is unclosed")


def _set(block: str, name: str, value: str) -> str:
    needle = f'<Property name="{name}" value="'
    at = block.find(needle)
    if at < 0:
        raise SystemExit(f"attack field {name} is missing")
    value_at = at + len(needle)
    end = block.find('"', value_at)
    if end < 0:
        raise SystemExit(f"attack field {name} has no value")
    return block[:value_at] + value + block[end:]


def _retarget(block: str, old: str, new: str) -> str:
    block = block.replace(f'_id="{old}"', f'_id="{new}"', 1)
    return _set(block, "Id", new)


def _fill(block: str, values: dict[str, str]) -> str:
    for name, value in values.items():
        block = _set(block, name, value)
    return block


def _insert_after(text: str, item_id: str, block: str) -> str:
    src = _element(text, item_id)
    at = text.find(src)
    end = at + len(src)
    return text[:end] + "\n" + block + text[end:]


def patch_attack_table(text: str) -> str:
    """Add the five lattice profiles. A second run leaves the table alone."""
    if '_id="NH_RECON"' in text:
        return text
    combat_src = _element(text, "PIRATE")
    flight_src = _element(text, "SPACE")
    move_src = _element(text, "SPACE_EASY")
    guard_src = _element(text, "WEAK")
    for craft in _CRAFT:
        combat = _retarget(combat_src, "PIRATE", craft["id"])
        combat = _set(combat, "Behaviour", craft["behaviour"])
        combat = _set(combat, "Engine", craft["engine"])
        combat = _set(combat, "Shield", craft["shield"])
        combat = _fill(combat, craft["combat"])
        flight = _retarget(flight_src, "SPACE", craft["behaviour"])
        flight = _fill(flight, craft["flight"])
        move = _retarget(move_src, "SPACE_EASY", craft["engine"])
        move = _fill(move, craft["move"])
        guard = _retarget(guard_src, "WEAK", craft["shield"])
        guard = _fill(guard, craft["guard"])
        text = _insert_after(text, "PIRATE", combat)
        text = _insert_after(text, "SPACE", flight)
        text = _insert_after(text, "SPACE_EASY", move)
        text = _insert_after(text, "WEAK", guard)
    return text
