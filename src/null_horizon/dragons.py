"""One huge winged hunter on a world's sky, and the hoard from killing that kind.

The body is a mesh this project packs into the game's geometry format
(MBINCompiler 7.15: a position stream of half-floats, and a second stream of
UVs, packed normals, tangents, and vertex colour). The role still uses the
flying-lizard behaviour, and ForceID points that behaviour at the new mesh.
The mesh is rigid. The creature root carries it, so it flies and can be
ridden. There is no wing-bone animation. Planet palette tint is the
colourisable material flag plus the vertex colour. A glTF or GLB file can
replace the built-in body; the packer is the upgraded tool.

The spawn is one predator on every air table: group size 1, sparse, huge,
out at any hour. Predators hunt other animals until a player is close, then
they fight. That is the closest the ecosystem gets to one hunter per planet.
A long walk can still raise another. There is no breath projectile on a
creature in this version, so frozen and toxic worlds do not get a separate
breath.

Kill loot is stored by creature kind. The carcass is the flying-lizard kill
item, so a smaller one can drop it too. Opening it pays scales, blood, horns,
a heart, and the egg, teaches the two recipes, and adds one to the dragon
hunter tally. The egg's base price is one billion units. Using it hatches the
companion. You can ride that flier in the air, and creature riding already
stops at the atmosphere. Ride speed is one global number, so this patch does
not turn every mount on every world into a rocket.

The draught refills health, shield, hazard, and life support. This version
has no consumable timer that holds those full for ten minutes. The plate is
a suit bonus, not a damage-immunity flag. Huge-predator health is one global
number, so other huge predators share it.

The void wyrm is the same mesh, instanced at capital-ship scale, in a very
rare pulse encounter. It shoots purple plasma and the hull soaks a ridiculous
amount of fire. It is not half a planet. A body that size would stall the
renderer. Convincing it installs a ship module and hands over corvette parts.
It does not turn the wyrm into a finished hull.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from null_horizon.geometry import DRAGON_DESCRIPTOR, DRAGON_ID, DRAGON_VOID_SCENE

HUGE_PREDATOR_HEALTH = "2000000"
EGG_VALUE = "1000000000"
SPAWN_DISTANCE = "120.000000"
PLATE_SCALES = "8"
PLATE_HORNS = "2"
DOSE_BLOOD = "1"
DOSE_HEART = "1"
COMPANION_SCALE = "4.000000"
COMPANION_NAME = "SSS Dragon"

BODY = "NH_DRAGON_BODY"
EGG = "NH_DRAGON_EGG"
DOSE = "NH_DRAGON_DOSE"
PLATE = "NH_DRAGON_PLATE"
SCALE = "NH_DRAGON_SCALE"
BLOOD = "NH_DRAGON_BLOOD"
HORN = "NH_DRAGON_HORN"
HEART = "NH_DRAGON_HEART"

REWARD_BODY = "R_NH_WYRM"
REWARD_EGG = "R_NH_WYRM_EGG"
REWARD_DOSE = "R_NH_WYRM_DOSE"
JOIN_REWARD = "R_NH_WYRM_JOIN"

HUNT_STAT = "NH_DRAGON_HUNT"
HUNT_MISSION = "NH_HUNT"
WYRM_MISSION = "NH_WYRM"
WYRM_ENCOUNTER = "NH_WYRM_VOID"
WYRM_SHIP = "NH_WYRM_SHIP"
WYRM_SHOT = "NH_WYRM_SHOT"
WYRM_SHIELD = "NH_WYRM_SHLD"
WYRM_ATTACK = "NH_WYRM_ATK"
WYRM_HEART = "NH_WYRM_HEART"
WYRM_HEALTH = "2000000000"
WYRM_CHANCE = "0.002000"

SHIP_PLATE = "NH_SHIP_PLATE"
CORV_HULL = "NH_CORV_HULL"
CORV_WING = "NH_CORV_WING"
CORV_GUN = "NH_CORV_GUN"
CORV_ENG = "NH_CORV_ENG"
HEAD_MOUNT = "NH_HEAD_MOUNT"
GUN_COAT = "NH_GUN_COAT"
SCALE_CLOAK = "NH_SCALE_CLOAK"
HORN_CROWN = "NH_HORN_CROWN"
CORV_PARTS = "NH_CORV_PARTS"
REWARD_CORV = "R_NH_CORV"

_PRODUCT_IDS = (SCALE, BLOOD, HORN, HEART, EGG, DOSE, BODY, PLATE, CORV_PARTS)
_REWARD_IDS = (REWARD_BODY, REWARD_EGG, REWARD_DOSE, JOIN_REWARD, REWARD_CORV)
_SHORT_IDS = (
    HUNT_STAT, HUNT_MISSION, WYRM_MISSION, WYRM_ENCOUNTER, WYRM_SHIP,
    WYRM_SHOT, WYRM_SHIELD, WYRM_ATTACK, WYRM_HEART, DRAGON_ID,
    SHIP_PLATE, CORV_HULL, CORV_WING, CORV_GUN, CORV_ENG, HEAD_MOUNT,
    GUN_COAT, SCALE_CLOAK, HORN_CROWN,
)

LOC_ENTRIES: list[tuple[str, str]] = [
    ("NH_DRAGON_SCALE_NAME", "Dragon scale"),
    ("NH_DRAGON_SCALE_NAME_L", "dragon scale"),
    ("NH_DRAGON_SCALE_SUB", "From the great flier"),
    (
        "NH_DRAGON_SCALE_DESC",
        "A scale from the winged hunter. The hide takes the colour of the hazard: blue on ice, red on fire, green on poison, yellow on radiation. Eight scales and two horns make the dragon plate.",
    ),
    ("NH_DRAGON_BLOOD_NAME", "Dragon blood"),
    ("NH_DRAGON_BLOOD_NAME_L", "dragon blood"),
    ("NH_DRAGON_BLOOD_SUB", "For the draught"),
    (
        "NH_DRAGON_BLOOD_DESC",
        "One blood and one heart make the dragon draught. Drinking it fills your health, your shield, your hazard bars, and your life support.",
    ),
    ("NH_DRAGON_HORN_NAME", "Dragon horn"),
    ("NH_DRAGON_HORN_NAME_L", "dragon horn"),
    ("NH_DRAGON_HORN_SUB", "For the plate"),
    ("NH_DRAGON_HORN_DESC", "Two horns and eight scales make the dragon plate."),
    ("NH_DRAGON_HEART_NAME", "Dragon heart"),
    ("NH_DRAGON_HEART_NAME_L", "dragon heart"),
    ("NH_DRAGON_HEART_SUB", "For the draught"),
    ("NH_DRAGON_HEART_DESC", "Used with dragon blood for the draught."),
    ("NH_DRAGON_EGG_NAME", "Dragon egg"),
    ("NH_DRAGON_EGG_NAME_L", "dragon egg"),
    ("NH_DRAGON_EGG_SUB", "Sell it, or hatch it"),
    (
        "NH_DRAGON_EGG_DESC",
        "Sell it for a billion units, or use it to hatch SSS Dragon. Companions have no class letter. This one is large and loyal. You can ride it in the air, and only inside a planet's atmosphere. Summon it from the companion register.",
    ),
    ("NH_DRAGON_DOSE_NAME", "Dragon draught"),
    ("NH_DRAGON_DOSE_NAME_L", "dragon draught"),
    ("NH_DRAGON_DOSE_SUB", "A full restore"),
    (
        "NH_DRAGON_DOSE_DESC",
        "Fills your health, your shield, your hazard bars, and your life support. One blood and one heart.",
    ),
    ("NH_DRAGON_BODY_NAME", "Dragon carcass"),
    ("NH_DRAGON_BODY_NAME_L", "dragon carcass"),
    ("NH_DRAGON_BODY_SUB", "Open it"),
    (
        "NH_DRAGON_BODY_DESC",
        "Open it. You get scales, blood, horns, a heart, and the egg, you learn the suit plate, the draught, the ship plate, the corvette kit, the gun coat, the cloak, the crown, and the head mount, and Dragon hunter goes up by one.",
    ),
    ("NH_DRAGON_PLATE_NAME", "Dragon plate"),
    ("NH_DRAGON_PLATE_NAME_L", "dragon plate"),
    ("NH_DRAGON_PLATE_SUB", "Suit module"),
    (
        "NH_DRAGON_PLATE_DESC",
        "A very heavy shield and hazard plate. It does not turn damage off. Eight scales and two horns.",
    ),
    ("NH_DRAGON_BODY_BTN", "Open"),
    ("NH_DRAGON_EGG_BTN", "Hatch"),
    ("NH_DRAGON_DOSE_BTN", "Drink"),
    ("NH_HUNT_TITLE_1", "Null Horizon: Hunt a dragon"),
    ("NH_HUNT_SUB_1", "Merchant Guild"),
    ("NH_HUNT_DESC_1", "The merchants want a dragon carcass. Kill the winged hunter and keep the carcass. Opening it still pays the hoard."),
    ("NH_HUNT_OBJ", "Bring back a dragon carcass"),
    ("NH_HUNT_MSG", "Kill a dragon and keep the carcass"),
    ("NH_WYRM_TITLE_1", "Null Horizon: The void wyrm"),
    ("NH_WYRM_SUB_1", "It answered"),
    ("NH_WYRM_DESC_1", "Pulse in space and answer the wyrm. It speaks Koboxora. Master every kobold word and it will consider you. If it accepts, you get a ship module and a set of corvette parts. The module spends no launch fuel and no pulse fuel. The wyrm does not become a finished hull."),
    ("NH_WYRM_OBJ", "Answer the void wyrm"),
    ("NH_WYRM_HAIL_TITLE", "Void wyrm"),
    ("NH_WYRM_OPT_STAY", "Not now"),
    ("NH_WYRM_HEART_NAME", "Wyrm heart"),
    ("NH_WYRM_HEART_NAME_L", "wyrm heart"),
    ("NH_WYRM_HEART_SUB", "Ship module"),
    ("NH_WYRM_HEART_DESC", "Launch and pulse spend no fuel. Shields, weapons, boost, and the hyperdrive are pushed hard. The corvette hull is built from the parts the wyrm gave you."),
    ("NH_HUNT_MEDAL", "Dragon hunter"),
    ("NH_HUNT_MEDAL_PROG", "Dragons hunted"),
    ("NH_HUNT_MEDAL_PIN", "Open a dragon carcass. One hundred is five stars."),
    ("NH_HUNT_RANK_0", "Dragon hunter"),
    ("NH_HUNT_RANK_1", "One star"),
    ("NH_HUNT_RANK_2", "Two stars"),
    ("NH_HUNT_RANK_3", "Three stars"),
    ("NH_HUNT_RANK_4", "Four stars"),
    ("NH_HUNT_RANK_5", "Five stars"),
    ("NH_WYRM_OSD", "A vast shape is in the pulse lane"),
    ("NH_WYRM_HAIL_TEXT", "Guteviniyesu. Fama daga. Kine domu."),
    ("NH_WYRM_OPT_HEAR", "I am listening"),
    ("NH_WYRM_LEARN", "Master every kobold word"),
    (
        "NH_WYRM_CONSIDER",
        "Fama meri. Guteviniyesu kine. You are part of the glory. Welcome. Move with me. I will consider you.",
    ),
    ("NH_WYRM_OPT_JOIN", "Ask it to consider you"),
    ("NH_SHIP_PLATE_NAME", "Dragon ship plate"),
    ("NH_SHIP_PLATE_NAME_L", "dragon ship plate"),
    ("NH_SHIP_PLATE_SUB", "Ship plating"),
    ("NH_SHIP_PLATE_DESC", "Ship shield and hull plating. Eight scales and two horns. Heavy armour for the ship."),
    ("NH_CORV_HULL_NAME", "Dragon corvette plate"),
    ("NH_CORV_HULL_NAME_L", "dragon corvette plate"),
    ("NH_CORV_HULL_SUB", "Corvette plating"),
    ("NH_CORV_HULL_DESC", "Corvette shield and hull plating. Ten scales and one heart. Install it on a corvette. You still build the hull."),
    ("NH_CORV_WING_NAME", "Dragon corvette wing"),
    ("NH_CORV_WING_NAME_L", "dragon corvette wing"),
    ("NH_CORV_WING_SUB", "Corvette wing"),
    ("NH_CORV_WING_DESC", "A corvette wing module. Six scales. It raises boost and handling. The kit holds the physical wing."),
    ("NH_CORV_GUN_NAME", "Dragon corvette gun"),
    ("NH_CORV_GUN_NAME_L", "dragon corvette gun"),
    ("NH_CORV_GUN_SUB", "Corvette gun"),
    ("NH_CORV_GUN_DESC", "A corvette gun module. Three horns and two blood. The kit holds the physical gun."),
    ("NH_CORV_ENG_NAME", "Dragon corvette engine"),
    ("NH_CORV_ENG_NAME_L", "dragon corvette engine"),
    ("NH_CORV_ENG_SUB", "Corvette engine"),
    ("NH_CORV_ENG_DESC", "A corvette engine module. One heart and two blood. It raises pulse speed and boost. The kit holds the physical engine."),
    ("NH_HEAD_MOUNT_NAME", "Dragon head mount"),
    ("NH_HEAD_MOUNT_NAME_L", "dragon head mount"),
    ("NH_HEAD_MOUNT_SUB", "Ship figurehead"),
    ("NH_HEAD_MOUNT_DESC", "A dragon head for the ship dashboard. Two horns and two scales. Install it, then pick the head mount in the ship customiser."),
    ("NH_GUN_COAT_NAME", "Dragon gun coat"),
    ("NH_GUN_COAT_NAME_L", "dragon gun coat"),
    ("NH_GUN_COAT_SUB", "Weapon module"),
    ("NH_GUN_COAT_DESC", "A coating for the multitool. Two horns and four scales. It raises projectile and laser damage."),
    ("NH_SCALE_CLOAK_NAME", "Scale cloak"),
    ("NH_SCALE_CLOAK_NAME_L", "scale cloak"),
    ("NH_SCALE_CLOAK_SUB", "Suit module"),
    ("NH_SCALE_CLOAK_DESC", "A cloak of scales. Six scales. It deepens the jetpack tank and the stamina pool."),
    ("NH_HORN_CROWN_NAME", "Horn crown"),
    ("NH_HORN_CROWN_NAME_L", "horn crown"),
    ("NH_HORN_CROWN_SUB", "Suit module"),
    ("NH_HORN_CROWN_DESC", "A crown cut from horns. Two horns. It adds a heavy shield bonus."),
    ("NH_CORV_PARTS_NAME", "Dragon corvette kit"),
    ("NH_CORV_PARTS_NAME_L", "dragon corvette kit"),
    ("NH_CORV_PARTS_SUB", "Corvette parts"),
    ("NH_CORV_PARTS_DESC", "Six scales, two horns, and one heart. Using it gives one corvette part of every kind. You still build the ship."),
    ("NH_CORV_PARTS_BTN", "Unpack"),
]

_PARTS: tuple[dict[str, str], ...] = (
    {
        "id": SCALE,
        "name": "NH_DRAGON_SCALE_NAME",
        "lower": "NH_DRAGON_SCALE_NAME_L",
        "sub": "NH_DRAGON_SCALE_SUB",
        "desc": "NH_DRAGON_SCALE_DESC",
        "value": "750000",
        "category": "Component",
        "consumable": "false",
        "craftable": "false",
        "r": "0.720000",
        "g": "0.620000",
        "b": "0.280000",
    },
    {
        "id": BLOOD,
        "name": "NH_DRAGON_BLOOD_NAME",
        "lower": "NH_DRAGON_BLOOD_NAME_L",
        "sub": "NH_DRAGON_BLOOD_SUB",
        "desc": "NH_DRAGON_BLOOD_DESC",
        "value": "750000",
        "category": "Component",
        "consumable": "false",
        "craftable": "false",
        "r": "0.550000",
        "g": "0.020000",
        "b": "0.040000",
    },
    {
        "id": HORN,
        "name": "NH_DRAGON_HORN_NAME",
        "lower": "NH_DRAGON_HORN_NAME_L",
        "sub": "NH_DRAGON_HORN_SUB",
        "desc": "NH_DRAGON_HORN_DESC",
        "value": "1500000",
        "category": "Component",
        "consumable": "false",
        "craftable": "false",
        "r": "0.850000",
        "g": "0.820000",
        "b": "0.700000",
    },
    {
        "id": HEART,
        "name": "NH_DRAGON_HEART_NAME",
        "lower": "NH_DRAGON_HEART_NAME_L",
        "sub": "NH_DRAGON_HEART_SUB",
        "desc": "NH_DRAGON_HEART_DESC",
        "value": "4000000",
        "category": "Component",
        "consumable": "false",
        "craftable": "false",
        "r": "0.700000",
        "g": "0.050000",
        "b": "0.100000",
    },
    {
        "id": EGG,
        "name": "NH_DRAGON_EGG_NAME",
        "lower": "NH_DRAGON_EGG_NAME_L",
        "sub": "NH_DRAGON_EGG_SUB",
        "desc": "NH_DRAGON_EGG_DESC",
        "value": EGG_VALUE,
        "category": "CreatureEgg",
        "consumable": "true",
        "craftable": "false",
        "r": "0.950000",
        "g": "0.800000",
        "b": "0.300000",
    },
    {
        "id": DOSE,
        "name": "NH_DRAGON_DOSE_NAME",
        "lower": "NH_DRAGON_DOSE_NAME_L",
        "sub": "NH_DRAGON_DOSE_SUB",
        "desc": "NH_DRAGON_DOSE_DESC",
        "value": "50000",
        "category": "Consumable",
        "consumable": "true",
        "craftable": "true",
        "r": "0.800000",
        "g": "0.100000",
        "b": "0.120000",
    },
    {
        "id": BODY,
        "name": "NH_DRAGON_BODY_NAME",
        "lower": "NH_DRAGON_BODY_NAME_L",
        "sub": "NH_DRAGON_BODY_SUB",
        "desc": "NH_DRAGON_BODY_DESC",
        "value": "1",
        "category": "Consumable",
        "consumable": "true",
        "craftable": "false",
        "r": "0.350000",
        "g": "0.220000",
        "b": "0.120000",
    },
    {
        "id": CORV_PARTS,
        "name": "NH_CORV_PARTS_NAME",
        "lower": "NH_CORV_PARTS_NAME_L",
        "sub": "NH_CORV_PARTS_SUB",
        "desc": "NH_CORV_PARTS_DESC",
        "value": "200000",
        "category": "Consumable",
        "consumable": "true",
        "craftable": "true",
        "r": "0.280000",
        "g": "0.260000",
        "b": "0.320000",
        "costs": ((SCALE, "6", "Product"), (HORN, "2", "Product"), (HEART, "1", "Product")),
    },
)

_PLATE_STATS = (
    ("Suit_Armour_Shield_Strength", "50.000000"),
    ("Suit_Armour_Health", "50.000000"),
    ("Suit_Protection_Cold", "20.000000"),
    ("Suit_Protection_Heat", "20.000000"),
    ("Suit_Protection_Toxic", "20.000000"),
    ("Suit_Protection_Radiation", "20.000000"),
    ("Suit_DamageReduce_Cold", "0.950000"),
    ("Suit_DamageReduce_Heat", "0.950000"),
    ("Suit_DamageReduce_Toxic", "0.950000"),
    ("Suit_DamageReduce_Radiation", "0.950000"),
)

_HOARD = (
    (SCALE, "12"),
    (BLOOD, "4"),
    (HORN, "4"),
    (HEART, "2"),
    (EGG, "1"),
)

_HAZARDS = ("ExtremeHeat", "ExtremeCold", "ToxicGas", "Radiation", "Spook")

_AIR_DIRS = (
    Path("metadata/simulation/ecosystem/roledescriptiontables/air"),
    Path("metadata/simulation/ecosystem/air"),
)
_GLOBALS = Path("globals/gccreatureglobals.MXML")
_PRODUCTS = Path("metadata/reality/tables/nms_reality_gcproducttable.MXML")
_TECH = Path("metadata/reality/tables/nms_reality_gctechnologytable.MXML")
_CONSUMABLES = Path("metadata/reality/tables/consumableitemtable.MXML")
_REWARDS = Path("metadata/reality/tables/rewardtable.MXML")


def assert_ids_fit() -> None:
    """NMSString0x10 stores 15 characters plus a terminator."""
    from null_horizon.kobolds import assert_ids_fit as kobold_ids
    for item_id in (*_PRODUCT_IDS, *_REWARD_IDS, *_SHORT_IDS):
        if len(item_id) > 15:
            raise SystemExit(f"{item_id} is longer than 15 characters")
    kobold_ids()


def _consume(text: str, start: int) -> str:
    if not text.startswith("<Property", start):
        raise SystemExit("dragon patch lost a property start")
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
            if text[i:end].rstrip().endswith("/"):
                depth -= 1
            i = end + 1
            if depth == 0:
                return text[start:i]
            continue
        i += 1
    raise SystemExit("dragon patch found an unclosed property")


def _spans_of_type(text: str, type_name: str) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    start = 0
    needles = (f'value="{type_name}"', f'value="{type_name}.xml"')
    while start < len(text):
        positions = [text.find(needle, start) for needle in needles]
        positions = [pos for pos in positions if pos >= 0]
        if not positions:
            break
        at = min(positions)
        prop = text.rfind("<Property", 0, at)
        if prop < 0:
            break
        block = _consume(text, prop)
        opening = block[: block.find(">")]
        if type_name in opening:
            found.append((prop, prop + len(block), block))
        start = prop + max(len(block), 1)
    return found


def _list_span(text: str, list_name: str, item_type: str) -> tuple[int, int, str]:
    token = f'name="{list_name}"'
    start = 0
    while True:
        at = text.find(token, start)
        if at < 0:
            raise SystemExit(f"dragon patch could not find {list_name}")
        prop = text.rfind("<Property", 0, at + 1)
        open_end = text.find(">", prop)
        opening = text[prop:open_end]
        if token in opening and item_type not in opening:
            block = _consume(text, prop)
            return prop, prop + len(block), block
        start = at + len(token)


def _first_named(block: str, name: str) -> str:
    token = f'name="{name}"'
    start = 0
    while True:
        at = block.find(token, start)
        if at < 0:
            raise SystemExit(f"dragon patch could not find {name}")
        prop = block.rfind("<Property", 0, at + 1)
        open_end = block.find(">", prop)
        if token in block[prop:open_end]:
            return _consume(block, prop)
        start = at + len(token)


def _set_attr(block: str, name: str, value: str) -> str:
    pattern = rf'(<Property name="{re.escape(name)}" value=")[^"]*(")'
    updated, count = re.subn(pattern, rf"\g<1>{value}\2", block, count=1)
    if count != 1:
        raise SystemExit(f"dragon patch could not find {name}")
    return updated


def _set_text(block: str, name: str, value: str) -> str:
    """Plain string attributes stay attributes. Wrapped strings keep their Value child."""
    outer = _first_named(block, name)
    opening = outer[: outer.find(">")]
    match = re.search(r'value="([^"]*)"', opening)
    wrapped = match is not None and any(token in match.group(1) for token in ("String", "Variable", "Gc", "Tk"))
    if wrapped and not outer.rstrip().endswith("/>"):
        return _set_inside(block, name, "Value", value)
    return _set_attr(block, name, value)


def _set_inside(block: str, parent: str, child: str, value: str) -> str:
    outer = _first_named(block, parent)
    if outer.rstrip().endswith("/>"):
        raise SystemExit(f"{parent} has no {child}")
    open_end = outer.find(">") + 1
    inner = _set_attr(outer[open_end:], child, value)
    return block.replace(outer, outer[:open_end] + inner, 1)


def _replace_children(block: str, name: str, inner: str) -> str:
    outer = _first_named(block, name)
    if outer.rstrip().endswith("/>"):
        open_tag = outer.rstrip()[:-2].rstrip() + ">"
        rebuilt = open_tag + "\n" + inner + "\n</Property>"
    else:
        close = outer.rfind("</Property>")
        rebuilt = outer[: outer.find(">") + 1] + "\n" + inner + "\n" + outer[close:]
    return block.replace(outer, rebuilt, 1)


def _reindex(block: str, index: int) -> str:
    return re.sub(r'(_index=")\d+(")', rf"\g<1>{index}\2", block, count=1)


def _insert_into_list(text: str, list_name: str, item_type: str, payload: str) -> str:
    start, end, block = _list_span(text, list_name, item_type)
    if block.rstrip().endswith("/>"):
        open_tag = block.rstrip()[:-2].rstrip() + ">"
        rebuilt = open_tag + "\n" + payload + "\n</Property>"
    else:
        close = block.rfind("</Property>")
        rebuilt = block[:close] + payload + "\n" + block[close:]
    return text[:start] + rebuilt + text[end:]


def _has_dragon_role(text: str) -> bool:
    for _start, _end, block in _spans_of_type(text, "GcCreatureRoleDescription"):
        if (
            'CreatureRole" value="Predator"' in block
            and 'CreatureType" value="FlyingLizard"' in block
            and f'value="{SPAWN_DISTANCE}"' in block
        ):
            return True
    return False


def _dragon_role(source: str, index: int) -> str:
    role = _reindex(source, index)
    role = _set_inside(role, "Role", "CreatureRole", "Predator")
    role = _set_inside(role, "ForceType", "CreatureType", "FlyingLizard")
    role = _set_attr(role, "ForceID", DRAGON_ID)
    role = _set_attr(role, "RequireTag", "")
    role = _set_inside(role, "MinSize", "CreatureSizeClass", "Huge")
    role = _set_inside(role, "MaxSize", "CreatureSizeClass", "Huge")
    role = _set_attr(role, "MinGroupSize", "1")
    role = _set_attr(role, "MaxGroupSize", "1")
    role = _set_inside(role, "Density", "Density", "Sparse")
    role = _set_inside(role, "ActiveTime", "CreatureActiveTime", "AnyTime")
    role = _set_attr(role, "ProbabilityOfBeingEnabled", "1.000000")
    role = _set_attr(role, "IncreasedSpawnDistance", SPAWN_DISTANCE)
    return _set_attr(role, "Filter", "")


def patch_role_table(text: str, template: str | None = None) -> str:
    """Add the lone hunter. A second run leaves the table alone."""
    if _has_dragon_role(text):
        return text
    roles = _spans_of_type(text, "GcCreatureRoleDescription")
    if roles:
        _start, end, _block = roles[-1]
        found = []
        for _start_i, _end_i, block in roles:
            match = re.search(r'_index="(\d+)"', block)
            if match:
                found.append(int(match.group(1)))
        dragon = _dragon_role(roles[0][2], max(found, default=-1) + 1)
        return text[:end] + "\n" + dragon + text[end:]
    if template is None:
        raise SystemExit("air table has no creature role to copy")
    return _insert_into_list(text, "RoleDescription", "GcCreatureRoleDescription", _dragon_role(template, 0))


def _set_unique(text: str, name: str, value: str) -> str:
    pattern = rf'(<Property name="{re.escape(name)}" value=")[^"]*(")'
    found = list(re.finditer(pattern, text))
    if len(found) != 1:
        raise SystemExit(f"dragon patch expected one {name}, found {len(found)}")
    return re.sub(pattern, rf"\g<1>{value}\2", text, count=1)


def patch_creature_globals(text: str) -> str:
    """Raise huge-predator health and make a flying-lizard kill drop the carcass."""
    text = _set_unique(text, "PredatorHugeHealth", HUGE_PREDATOR_HEALTH)
    blocks = _spans_of_type(text, "GcCreatureSubstanceList")
    for start, end, block in blocks:
        if 'name="CreatureType" value="FlyingLizard"' not in block:
            continue
        if 'name="Item" value="NH_DRAGON_BODY"' in block:
            return text
        return text[:start] + _set_attr(block, "Item", BODY) + text[end:]
    if not blocks:
        payload = "\n".join([
            '<Property name="KillingProducts" value="GcCreatureSubstanceList" _index="0">',
            '\t<Property name="CreatureType" value="FlyingLizard" />',
            f'\t<Property name="Item" value="{BODY}" />',
            "</Property>",
        ])
        return _insert_into_list(text, "KillingProducts", "GcCreatureSubstanceList", payload)
    _start, end, source = blocks[-1]
    index = len(blocks)
    clone = _reindex(source, index)
    clone = _set_attr(clone, "CreatureType", "FlyingLizard")
    clone = _set_attr(clone, "Item", BODY)
    return text[:end] + "\n" + clone + text[end:]


def _own_id(block: str) -> str:
    match = re.search(r'<Property name="ID" value="([^"]*)"', block)
    if match is None:
        raise SystemExit("dragon patch found a record with no ID")
    return match.group(1)


def _block_with_id(text: str, type_name: str, item_id: str) -> str:
    for _start, _end, block in _spans_of_type(text, type_name):
        if _own_id(block) == item_id:
            return block
    raise SystemExit(f"dragon patch could not find {item_id}")


def _requirement(index: int, item_id: str, amount: str, kind: str = "Product") -> str:
    return "\n".join([
        f'<Property name="Requirements" value="GcTechnologyRequirement" _index="{index}">',
        f'\t<Property name="ID" value="{item_id}" />',
        '\t<Property name="Type" value="GcInventoryType">',
        f'\t\t<Property name="InventoryType" value="{kind}" />',
        "\t</Property>",
        f'\t<Property name="Amount" value="{amount}" />',
        "</Property>",
    ])


def _paint(block: str, red: str, green: str, blue: str) -> str:
    colour = _first_named(block, "Colour")
    painted = colour
    painted = _set_attr(painted, "R", red)
    painted = _set_attr(painted, "G", green)
    painted = _set_attr(painted, "B", blue)
    return block.replace(colour, painted, 1)


def _fill_product(source: str, spec: dict[str, str], index: int) -> str:
    block = _reindex(source, index)
    block = _set_attr(block, "ID", spec["id"])
    block = _set_text(block, "Name", spec["name"])
    block = _set_text(block, "NameLower", spec["lower"])
    block = _set_text(block, "Subtitle", spec["sub"])
    block = _set_text(block, "Description", spec["desc"])
    block = _set_attr(block, "BaseValue", spec["value"])
    block = _set_attr(block, "Consumable", spec["consumable"])
    block = _set_attr(block, "IsCraftable", spec["craftable"])
    block = _set_attr(block, "GoodForSelling", "true")
    block = _set_inside(block, "Rarity", "Rarity", "Rare")
    block = _set_inside(block, "Type", "ProductCategory", spec["category"])
    block = _paint(block, spec["r"], spec["g"], spec["b"])
    costs = spec.get("costs")
    if spec["id"] == DOSE:
        costs = ((BLOOD, DOSE_BLOOD, "Product"), (HEART, DOSE_HEART, "Product"))
    if costs:
        inner = "\n".join(
            _requirement(index, item_id, amount, kind)
            for index, (item_id, amount, kind) in enumerate(costs)
        )
        block = _replace_children(block, "Requirements", inner)
    else:
        block = _replace_children(block, "Requirements", "")
    if 'name="AltRequirements"' in block:
        block = _replace_children(block, "AltRequirements", "")
    if spec["id"] == EGG:
        block = _set_attr(block, "StackMultiplier", "1")
        block = _set_attr(block, "EconomyInfluenceMultiplier", "0.000000")
        block = _set_attr(block, "CanSendToOtherPlayers", "false")
        block = _set_inside(block, "TradeCategory", "TradeCategory", "None")
        for name in ("SpaceStationMarkup", "LowPriceMod", "HighPriceMod", "BuyBaseMarkup", "BuyMarkupMod"):
            block = _set_attr(block, name, "0.000000")
    if spec["id"] == DOSE and 'name="FoodBonusStat"' in block:
        block = _set_inside(block, "FoodBonusStat", "StatsType", "Suit_Protection")
        block = _set_attr(block, "FoodBonusStatAmount", "10.000000")
    return block


def patch_product_table(text: str) -> str:
    """Clone one real product so the new records match this game version."""
    from null_horizon.kobolds import product_specs
    specs = [
        spec for spec in (*_PARTS, *product_specs())
        if f'name="ID" value="{spec["id"]}"' not in text
    ]
    if not specs:
        return text
    source = _block_with_id(text, "GcProductData", "CASING")
    indexes = [
        int(match.group(1))
        for match in re.finditer(r'value="GcProductData(?:\.xml)?" _index="(\d+)"', text)
    ]
    nxt = max(indexes, default=-1) + 1
    clones = []
    for offset, spec in enumerate(specs):
        clones.append(_fill_product(source, spec, nxt + offset))
    at = text.find(source)
    if at < 0:
        raise SystemExit("dragon patch lost the casing record")
    end = at + len(source)
    return text[:end] + "\n" + "\n".join(clones) + text[end:]


def _stat(index: int, stat: str, bonus: str) -> str:
    return "\n".join([
        f'<Property name="StatBonuses" value="GcStatsBonus" _index="{index}">',
        '\t<Property name="Stat" value="GcStatsTypes">',
        f'\t\t<Property name="StatsType" value="{stat}" />',
        "\t</Property>",
        f'\t<Property name="Bonus" value="{bonus}" />',
        '\t<Property name="Level" value="0" />',
        "</Property>",
    ])


_HEART_STATS = (
    ("Ship_Launcher_TakeOffCost", "-100.000000"),
    ("Ship_PulseDrive_MiniJumpFuelSpending", "-100.000000"),
    ("Ship_PulseDrive_MiniJumpSpeed", "8.000000"),
    ("Ship_Boost", "5.000000"),
    ("Ship_Maneuverability", "1.500000"),
    ("Ship_Armour_Shield_Strength", "0.800000"),
    ("Ship_Armour_Health", "1.000000"),
    ("Ship_Weapons_Guns_Damage", "0.500000"),
    ("Ship_Weapons_Lasers_Damage", "0.500000"),
    ("Ship_Hyperdrive_JumpDistance", "800.000000"),
    ("Ship_Hyperdrive_JumpsPerCell", "20.000000"),
)


_MODULES = (
    (SHIP_PLATE, "NH_SHIP_PLATE", "Ship", (
        ("Ship_Armour_Shield_Strength", "0.750000"),
        ("Ship_Armour_Health", "0.750000"),
    ), "Ship_Armour_Shield_Strength", ((SCALE, "8"), (HORN, "2"))),
    (CORV_HULL, "NH_CORV_HULL", "Corvette", (
        ("Ship_Armour_Shield_Strength", "0.800000"),
        ("Ship_Armour_Health", "1.000000"),
    ), "Ship_Armour_Shield_Strength", ((SCALE, "10"), (HEART, "1"))),
    (CORV_WING, "NH_CORV_WING", "Corvette", (
        ("Ship_Boost", "3.000000"),
        ("Ship_Maneuverability", "1.200000"),
    ), "Ship_Boost", ((SCALE, "6"),)),
    (CORV_GUN, "NH_CORV_GUN", "Corvette", (
        ("Ship_Weapons_Guns_Damage", "0.600000"),
        ("Ship_Weapons_Lasers_Damage", "0.400000"),
    ), "Ship_Weapons_Guns_Damage", ((HORN, "3"), (BLOOD, "2"))),
    (CORV_ENG, "NH_CORV_ENG", "Corvette", (
        ("Ship_PulseDrive_MiniJumpSpeed", "4.000000"),
        ("Ship_Boost", "2.000000"),
    ), "Ship_PulseDrive_MiniJumpSpeed", ((HEART, "1"), (BLOOD, "2"))),
    (HEAD_MOUNT, "NH_HEAD_MOUNT", "Ship", (
        ("Ship_Maneuverability", "0.150000"),
    ), "Ship_Maneuverability", ((HORN, "2"), (SCALE, "2"))),
    (GUN_COAT, "NH_GUN_COAT", "Weapon", (
        ("Weapon_Projectile_Damage", "0.400000"),
        ("Weapon_Laser_Damage", "0.250000"),
    ), "Weapon_Projectile_Damage", ((HORN, "2"), (SCALE, "4"))),
    (SCALE_CLOAK, "NH_SCALE_CLOAK", "Suit", (
        ("Suit_Jetpack_Tank", "1.500000"),
        ("Suit_Stamina_Strength", "1.500000"),
    ), "Suit_Jetpack_Tank", ((SCALE, "6"),)),
    (HORN_CROWN, "NH_HORN_CROWN", "Suit", (
        ("Suit_Armour_Shield_Strength", "10.000000"),
    ), "Suit_Armour_Shield_Strength", ((HORN, "2"),)),
)

_TAUGHT_TECH = (
    PLATE, SHIP_PLATE, CORV_HULL, CORV_WING, CORV_GUN, CORV_ENG,
    HEAD_MOUNT, GUN_COAT, SCALE_CLOAK, HORN_CROWN,
)

_CORVETTE_KINDS = (
    "Cockpit", "Hab", "Gear", "Gun", "Shield", "Hull", "Access",
    "Wing", "Engine", "Reactor", "Connector", "Decor", "Interior", "TractorBeam",
)


def patch_technology_table(text: str) -> str:
    """Suit plate, ship plate, corvette modules, and the wyrm heart."""
    if f'name="ID" value="{PLATE}"' not in text:
        text = _add_plate(text)
    if f'name="ID" value="{WYRM_HEART}"' not in text:
        text = _add_ship_module(text, WYRM_HEART, "NH_WYRM_HEART", _HEART_STATS, "Ship_Launcher_TakeOffCost")
    for tech_id, prefix, category, stats, base_stat, costs in _MODULES:
        if f'name="ID" value="{tech_id}"' not in text:
            text = _add_ship_module(text, tech_id, prefix, stats, base_stat, category, costs)
    return text


def _add_plate(text: str) -> str:
    source = None
    for tech_id in ("ENERGY", "PROTECT", "JET1"):
        try:
            source = _block_with_id(text, "GcTechnology", tech_id)
            break
        except SystemExit:
            continue
    if source is None:
        raise SystemExit("dragon patch could not find a suit technology to copy")
    indexes = [
        int(match.group(1))
        for match in re.finditer(r'value="GcTechnology(?:\.xml)?" _index="(\d+)"', text)
    ]
    block = _reindex(source, max(indexes, default=-1) + 1)
    block = _set_attr(block, "ID", PLATE)
    block = _set_text(block, "Name", "NH_DRAGON_PLATE_NAME")
    block = _set_text(block, "NameLower", "NH_DRAGON_PLATE_NAME_L")
    block = _set_text(block, "Subtitle", "NH_DRAGON_PLATE_SUB")
    block = _set_text(block, "Description", "NH_DRAGON_PLATE_DESC")
    block = _set_inside(block, "Category", "TechnologyCategory", "Suit")
    block = _set_attr(block, "Core", "false")
    block = _set_attr(block, "Teach", "true")
    block = _set_attr(block, "Chargeable", "false")
    block = _set_attr(block, "Upgrade", "false")
    block = _set_attr(block, "Procedural", "false")
    block = _set_attr(block, "PrimaryItem", "false")
    block = _set_inside(block, "BaseStat", "StatsType", "Suit_Armour_Shield_Strength")
    block = _set_attr(block, "BaseValue", "1")
    block = _set_attr(block, "FragmentCost", "0")
    block = _set_attr(block, "RequiredRank", "0")
    block = _set_attr(block, "RequiredLevel", "0")
    block = _set_inside(block, "DispensingRace", "AlienRace", "None")
    block = _set_attr(block, "WikiEnabled", "false")
    stats = "\n".join(_stat(index, stat, bonus) for index, (stat, bonus) in enumerate(_PLATE_STATS))
    block = _replace_children(block, "StatBonuses", stats)
    costs = "\n".join([
        _requirement(0, SCALE, PLATE_SCALES),
        _requirement(1, HORN, PLATE_HORNS),
    ])
    block = _replace_children(block, "Requirements", costs)
    at = text.find(source)
    end = at + len(source)
    return text[:end] + "\n" + block + text[end:]


def _add_ship_module(
    text: str,
    tech_id: str,
    loc_prefix: str,
    stats: tuple[tuple[str, str], ...],
    base_stat: str,
    category: str = "Ship",
    costs: tuple[tuple[str, str], ...] = (),
) -> str:
    source = None
    for candidate in ("ENERGY", "PROTECT", "JET1", "HYPERDRIVE", "LAUNCHER"):
        try:
            source = _block_with_id(text, "GcTechnology", candidate)
            break
        except SystemExit:
            continue
    if source is None:
        raise SystemExit("dragon patch could not find a technology to copy")
    indexes = [
        int(match.group(1))
        for match in re.finditer(r'value="GcTechnology(?:\.xml)?" _index="(\d+)"', text)
    ]
    block = _reindex(source, max(indexes, default=-1) + 1)
    block = _set_attr(block, "ID", tech_id)
    block = _set_text(block, "Name", f"{loc_prefix}_NAME")
    block = _set_text(block, "NameLower", f"{loc_prefix}_NAME_L")
    block = _set_text(block, "Subtitle", f"{loc_prefix}_SUB")
    block = _set_text(block, "Description", f"{loc_prefix}_DESC")
    block = _set_inside(block, "Category", "TechnologyCategory", category)
    block = _set_attr(block, "Core", "false")
    block = _set_attr(block, "Teach", "true")
    block = _set_attr(block, "Chargeable", "false")
    block = _set_attr(block, "Upgrade", "false")
    block = _set_attr(block, "Procedural", "false")
    block = _set_attr(block, "PrimaryItem", "false")
    block = _set_inside(block, "BaseStat", "StatsType", base_stat)
    block = _set_attr(block, "BaseValue", "1")
    block = _set_attr(block, "FragmentCost", "0")
    block = _set_attr(block, "RequiredRank", "0")
    block = _set_attr(block, "RequiredLevel", "0")
    block = _set_inside(block, "DispensingRace", "AlienRace", "None")
    block = _set_attr(block, "WikiEnabled", "false")
    block = _replace_children(
        block,
        "StatBonuses",
        "\n".join(_stat(index, stat, bonus) for index, (stat, bonus) in enumerate(stats)),
    )
    if costs:
        requirement_xml = "\n".join(
            _requirement(index, item_id, amount) for index, (item_id, amount) in enumerate(costs)
        )
    else:
        requirement_xml = ""
    block = _replace_children(block, "Requirements", requirement_xml)
    at = text.find(source)
    end = at + len(source)
    return text[:end] + "\n" + block + text[end:]


def _fill_consumable(source: str, item_id: str, reward_id: str, button: str, index: int) -> str:
    block = _reindex(source, index)
    block = _set_attr(block, "ID", item_id)
    block = _set_attr(block, "RewardID", reward_id)
    block = _set_text(block, "ButtonLocID", button)
    block = _set_text(block, "ButtonSubLocID", "")
    block = _set_attr(block, "CloseInventoryWhenUsed", "true")
    block = _set_attr(block, "DestroyItemWhenConsumed", "true")
    if 'name="RequiresMissionActive"' in block:
        block = _set_attr(block, "RequiresMissionActive", "")
    if 'name="TutorialRewardID"' in block:
        block = _set_attr(block, "TutorialRewardID", "")
    return block


def patch_consumable_table(text: str) -> str:
    """Using the carcass, the egg, the draught, or a crafted kit fires its reward."""
    from null_horizon.kobolds import consumable_specs
    specs = (
        (BODY, REWARD_BODY, "NH_DRAGON_BODY_BTN"),
        (EGG, REWARD_EGG, "NH_DRAGON_EGG_BTN"),
        (DOSE, REWARD_DOSE, "NH_DRAGON_DOSE_BTN"),
        (CORV_PARTS, REWARD_CORV, "NH_CORV_PARTS_BTN"),
        *consumable_specs(),
    )
    missing = [item for item in specs if f'name="ID" value="{item[0]}"' not in text]
    if not missing:
        return text
    spans = _spans_of_type(text, "GcConsumableItem")
    if not spans:
        raise SystemExit("dragon patch could not find a consumable to copy")
    source = spans[0][2]
    indexes = [
        int(match.group(1))
        for match in re.finditer(r'value="GcConsumableItem(?:\.xml)?" _index="(\d+)"', text)
    ]
    nxt = max(indexes, default=-1) + 1
    clones = [
        _fill_consumable(source, item_id, reward_id, button, nxt + offset)
        for offset, (item_id, reward_id, button) in enumerate(missing)
    ]
    end = spans[0][1]
    return text[:end] + "\n" + "\n".join(clones) + text[end:]


def _reward_item(index: int, reward_xml: str) -> str:
    return "\n".join([
        f'<Property name="List" value="GcRewardTableItem" _index="{index}">',
        '\t<Property name="PercentageChance" value="100.000000" />',
        '\t<Property name="LabelID" value="" />',
        reward_xml,
        "</Property>",
    ])


def _wrap_reward(type_name: str, inner: str) -> str:
    return "\n".join([
        f'\t<Property name="Reward" value="{type_name}">',
        f'\t\t<Property name="{type_name}">',
        inner,
        "\t\t</Property>",
        "\t</Property>",
    ])


def _product_reward(index: int, product_id: str, amount: str) -> str:
    inner = "\n".join([
        '\t\t\t<Property name="Default" value="GcDefaultMissionProductEnum">',
        '\t\t\t\t<Property name="DefaultProductType" value="None" />',
        "\t\t\t</Property>",
        f'\t\t\t<Property name="ID" value="{product_id}" />',
        f'\t\t\t<Property name="AmountMin" value="{amount}" />',
        f'\t\t\t<Property name="AmountMax" value="{amount}" />',
        '\t\t\t<Property name="HideAmountInMessage" value="false" />',
        '\t\t\t<Property name="ForceSpecialMessage" value="false" />',
        '\t\t\t<Property name="HideInSeasonRewards" value="true" />',
        '\t\t\t<Property name="Silent" value="false" />',
        '\t\t\t<Property name="SeasonRewardListFormat" value="" />',
        '\t\t\t<Property name="RequiresTech" value="" />',
    ])
    return _reward_item(index, _wrap_reward("GcRewardSpecificProduct", inner))


def _simple_reward(index: int, type_name: str, inner_lines: list[str]) -> str:
    inner = "\n".join(f"\t\t\t{line}" for line in inner_lines)
    return _reward_item(index, _wrap_reward(type_name, inner))


def _pet_reward(index: int) -> str:
    inner = "\n".join([
        '\t\t\t<Property name="ImmediatelyHatchable" value="true" />',
        '\t\t\t<Property name="EggData">',
        f'\t\t\t\t<Property name="Scale" value="{COMPANION_SCALE}" />',
        f'\t\t\t\t<Property name="CreatureID" value="{DRAGON_ID}" />',
        '\t\t\t\t<Property name="SpeciesSeed" value="88001" />',
        '\t\t\t\t<Property name="GenusSeed" value="88002" />',
        '\t\t\t\t<Property name="CreatureSeed" value="88003" />',
        '\t\t\t\t<Property name="CreatureSecondarySeed" value="88004" />',
        '\t\t\t\t<Property name="ColourBaseSeed" value="88005" />',
        '\t\t\t\t<Property name="BoneScaleSeed" value="88006" />',
        f'\t\t\t\t<Property name="CustomSpeciesName" value="{COMPANION_NAME}" />',
        '\t\t\t\t<Property name="AllowUnmodifiedReroll" value="false" />',
        '\t\t\t\t<Property name="Predator" value="false" />',
        '\t\t\t\t<Property name="HasFur" value="false" />',
        '\t\t\t\t<Property name="Biome">',
        '\t\t\t\t\t<Property name="Biome" value="Lush" />',
        "\t\t\t\t</Property>",
        '\t\t\t\t<Property name="CreatureType">',
        '\t\t\t\t\t<Property name="CreatureType" value="FlyingLizard" />',
        "\t\t\t\t</Property>",
        f'\t\t\t\t<Property name="CustomName" value="{COMPANION_NAME}" />',
        '\t\t\t\t<Property name="Trust" value="1.000000" />',
        '\t\t\t\t<Property name="EggModified" value="true" />',
        '\t\t\t\t<Property name="HasBeenSummoned" value="false" />',
        "\t\t\t</Property>",
        '\t\t\t<Property name="ForceSpecialMessage" value="false" />',
        '\t\t\t<Property name="SpecialMessageProdID" value="" />',
    ])
    return _reward_item(index, _wrap_reward("GcRewardSpecificPetEgg", inner))


def _reward_entry(index: int, reward_id: str, items: list[str]) -> str:
    body = "\n".join(items)
    return "\n".join([
        f'<Property name="GenericTable" value="GcGenericRewardTableEntry" _index="{index}" _id="{reward_id}">',
        f'\t<Property name="Id" value="{reward_id}" />',
        '\t<Property name="List" value="GcRewardTableItemList">',
        '\t\t<Property name="RewardChoice" value="GiveAll" />',
        '\t\t<Property name="OverrideZeroSeed" value="false" />',
        '\t\t<Property name="UseInventoryChoiceOverride" value="false" />',
        '\t\t<Property name="IncrementStat" value="" />',
        "\t\t<Property name=\"List\">",
        body,
        "\t\t</Property>",
        "\t</Property>",
        "</Property>",
    ])


def reward_entries(start_index: int = 0) -> str:
    hoard = [_product_reward(index, product_id, amount) for index, (product_id, amount) in enumerate(_HOARD)]
    recipe = _simple_reward(
        len(hoard),
        "GcRewardSpecificProductRecipe",
        [
            f'<Property name="ID" value="{DOSE}" />',
            '<Property name="Silent" value="true" />',
            '<Property name="HideInSeasonRewards" value="true" />',
            '<Property name="SeasonRewardFormat" value="" />',
        ],
    )
    teach_ids = "\n".join(
        f'\t<Property name="TechIds" value="{tech_id}" _index="{index}" />'
        for index, tech_id in enumerate(_TAUGHT_TECH)
    )
    teach = _simple_reward(
        len(hoard) + 1,
        "GcRewardMultiSpecificTechRecipes",
        [
            "<Property name=\"TechIds\">",
            teach_ids,
            "</Property>",
            f'<Property name="DisplayTechId" value="{PLATE}" />',
            '<Property name="SetName" value="Dragon craft" />',
            '<Property name="Silent" value="true" />',
        ],
    )
    kit = _simple_reward(
        len(hoard) + 2,
        "GcRewardSpecificProductRecipe",
        [
            f'<Property name="ID" value="{CORV_PARTS}" />',
            '<Property name="Silent" value="true" />',
            '<Property name="HideInSeasonRewards" value="true" />',
            '<Property name="SeasonRewardFormat" value="" />',
        ],
    )
    tally = _simple_reward(
        len(hoard) + 3,
        "GcRewardIncrementStat",
        [
            f'<Property name="Stat" value="{HUNT_STAT}" />',
            '<Property name="Amount" value="1" />',
        ],
    )
    body = _reward_entry(start_index, REWARD_BODY, [*hoard, recipe, teach, kit, tally])
    egg = _reward_entry(start_index + 1, REWARD_EGG, [_pet_reward(0)])
    dose_items = [
        _simple_reward(0, "GcRewardHealth", [
            '<Property name="AmountMin" value="10000" />',
            '<Property name="AmountMax" value="10000" />',
            '<Property name="SilentUnlessShieldAtMax" value="false" />',
        ]),
        _simple_reward(1, "GcRewardShield", [
            '<Property name="AmountMin" value="10000" />',
            '<Property name="AmountMax" value="10000" />',
            '<Property name="ShowOSDOnSuccess" value="true" />',
            '<Property name="ShowOSDOnFail" value="false" />',
        ]),
        _simple_reward(2, "GcRewardHazard", [
            '<Property name="AmountMin" value="10000" />',
            '<Property name="AmountMax" value="10000" />',
            '<Property name="Silent" value="false" />',
        ]),
        _simple_reward(3, "GcRewardEnergy", [
            '<Property name="Amount" value="10000" />',
        ]),
    ]
    for offset, hazard in enumerate(_HAZARDS):
        dose_items.append(_simple_reward(4 + offset, "GcRewardRefreshHazProt", [
            '<Property name="Amount" value="100.000000" />',
            '<Property name="SetNotAdd" value="true" />',
            '<Property name="Silent" value="true" />',
            '<Property name="SpecificHazard" value="GcPlayerHazardType">',
            f'\t<Property name="Hazard" value="{hazard}" />',
            "</Property>",
            '<Property name="RechargeDelay" value="0.000000" />',
        ]))
    dose = _reward_entry(start_index + 2, REWARD_DOSE, dose_items)
    corv = _reward_entry(start_index + 3, REWARD_CORV, _corvette_grant_items())
    return "\n".join([body, egg, dose, corv])


def _corvette_grant_items() -> list[str]:
    items = []
    for index, category in enumerate(_CORVETTE_KINDS):
        items.append(_simple_reward(index, "GcRewardCorvetteProduct", [
            '<Property name="EligibleCategories" value="GcCorvettePartCategory">',
            f'\t<Property name="CorvettePartCategory" value="{category}" />',
            "</Property>",
            '<Property name="AmountMin" value="1" />',
            '<Property name="AmountMax" value="1" />',
            '<Property name="ForceSpecialMessage" value="false" />',
        ]))
    return items


def patch_reward_table(text: str) -> str:
    """The consumables look these ids up in the global reward table."""
    from null_horizon.kobolds import ensure_reward_table
    if f'_id="{REWARD_BODY}"' not in text:
        indexes = [
            int(match.group(1))
            for match in re.finditer(r'value="GcGenericRewardTableEntry(?:\.xml)?" _index="(\d+)"', text)
        ]
        payload = reward_entries(max(indexes, default=-1) + 1)
        text = _insert_into_list(text, "GenericTable", "GcGenericRewardTableEntry", payload)
    elif f'_id="{REWARD_CORV}"' not in text:
        indexes = [
            int(match.group(1))
            for match in re.finditer(r'value="GcGenericRewardTableEntry(?:\.xml)?" _index="(\d+)"', text)
        ]
        payload = _reward_entry(max(indexes, default=-1) + 1, REWARD_CORV, _corvette_grant_items())
        text = _insert_into_list(text, "GenericTable", "GcGenericRewardTableEntry", payload)
    return ensure_reward_table(text)


def _find(root: Path, rel: Path) -> Path | None:
    current = root
    for part in rel.parts:
        if not current.is_dir():
            return None
        matches = [item for item in current.iterdir() if item.name.lower() == part.lower()]
        if not matches:
            return None
        current = matches[0]
    return current


def _write_if_changed(path: Path, updated: str) -> bool:
    current = path.read_text(encoding="utf-8")
    if current == updated:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def _append_after_last(text: str, type_name: str, clone: str) -> str:
    spans = _spans_of_type(text, type_name)
    if not spans:
        raise SystemExit(f"dragon patch could not find {type_name}")
    _start, end, _block = spans[-1]
    return text[:end] + "\n" + clone + text[end:]


def _set_record_id(block: str, new_id: str) -> str:
    if 'name="Id"' in block:
        block = _set_attr(block, "Id", new_id)
    elif 'name="ID"' in block:
        block = _set_attr(block, "ID", new_id)
    else:
        raise SystemExit("dragon patch found a record with no id")
    opening = block[: block.find(">")]
    if "_id=" in opening:
        block = re.sub(r'(_id=")[^"]*(")', rf"\g<1>{new_id}\2", block, count=1)
    return block


def _first_attr(block: str, name: str) -> str:
    match = re.search(rf'<Property name="{re.escape(name)}" value="([^"]*)"', block)
    if match is None:
        raise SystemExit(f"dragon patch could not read {name}")
    return match.group(1)


def patch_projectile_table(text: str) -> str:
    """One purple ship-plasma shot. Creatures still cannot fire it."""
    if f'value="{WYRM_SHOT}"' in text:
        return text
    spans = _spans_of_type(text, "GcProjectileData")
    if not spans:
        raise SystemExit("dragon patch could not find a projectile to copy")
    source = next((block for _start, _end, block in spans if 'value="Ship"' in block), spans[0][2])
    block = _set_record_id(_reindex(source, len(spans)), WYRM_SHOT)
    if 'name="DamageType"' in block:
        block = _set_inside(block, "DamageType", "DamageType", "ShipPlasma")
    if 'name="DefaultDamage"' in block:
        block = _set_attr(block, "DefaultDamage", "900")
    if 'name="Colour"' in block:
        block = _paint(block, "0.550000", "0.080000", "0.950000")
    return _append_after_last(text, "GcProjectileData", block)


def patch_ship_attack_table(text: str) -> str:
    """One capital-scale fighter that soaks fire and shoots the purple shot."""
    if f'value="{WYRM_SHIP}"' in text:
        return text
    definitions = _spans_of_type(text, "GcShipAICombatDefinition")
    behaviours = _spans_of_type(text, "GcShipAIAttackData")
    shields = _spans_of_type(text, "GcSpaceshipShieldData")
    if not definitions or not behaviours or not shields:
        raise SystemExit("ship attack table is missing a definition, a behaviour, or a shield")
    source = definitions[0][2]
    behaviour_name = _first_attr(source, "Behaviour")
    behaviour = next((block for _s, _e, block in behaviours if f'value="{behaviour_name}"' in block), behaviours[0][2])
    shield_name = _first_attr(source, "Shield")
    shield = next((block for _s, _e, block in shields if f'value="{shield_name}"' in block), shields[0][2])
    attack = _set_record_id(_reindex(behaviour, len(behaviours)), WYRM_ATTACK)
    attack = _set_attr(attack, "NumHitsBeforeBail", "80")
    if 'name="GunFireRate"' in attack:
        attack = _set_attr(attack, "GunFireRate", "0.120000")
    shell = _set_record_id(_reindex(shield, len(shields)), WYRM_SHIELD)
    shell = _set_attr(shell, "Health", "8000000")
    shell = _set_attr(shell, "RechargeTime", "40.000000")
    shell = _set_attr(shell, "RechargeDelayTime", "30.000000")
    shell = _set_attr(shell, "BlockHullDamageWhileActive", "true")
    definition = _set_record_id(_reindex(source, len(definitions)), WYRM_SHIP)
    definition = _set_attr(definition, "Behaviour", WYRM_ATTACK)
    if 'name="PlanetBehaviour"' in definition:
        definition = _set_attr(definition, "PlanetBehaviour", WYRM_ATTACK)
    definition = _set_attr(definition, "Gun", WYRM_SHOT)
    definition = _set_attr(definition, "Shield", WYRM_SHIELD)
    definition = _set_attr(definition, "Health", WYRM_HEALTH)
    definition = _set_attr(definition, "CapOneShotDamagePercent", "0.050000")
    if 'name="Reward"' in definition:
        definition = _set_attr(definition, "Reward", "")
    text = _append_after_last(text, "GcShipAICombatDefinition", definition)
    text = _append_after_last(text, "GcShipAIAttackData", attack)
    return _append_after_last(text, "GcSpaceshipShieldData", shell)


def patch_experience_table(text: str) -> str:
    """A very rare pulse encounter. Mission code can also call this same id."""
    if f'value="{WYRM_ENCOUNTER}"' in text:
        return text
    spans = [
        block for _start, _end, block in _spans_of_type(text, "GcPulseEncounterInfo")
        if "GcPulseEncounterSpawnSpaceHostiles" in block
    ]
    if not spans:
        raise SystemExit("experience table has no space-hostile encounter to copy")
    block = _set_record_id(_reindex(spans[0], len(_spans_of_type(text, "GcPulseEncounterInfo"))), WYRM_ENCOUNTER)
    block = _set_attr(block, "SpawnChance", WYRM_CHANCE)
    block = _set_attr(block, "StandardEncounter", "true")
    block = _set_attr(block, "MissionEncounter", "true")
    block = _set_attr(block, "AttackDefinition", WYRM_SHIP)
    block = _set_attr(block, "NumberOfShips", "1")
    if 'name="CustomNotifyOSD"' in block:
        block = _set_text(block, "CustomNotifyOSD", "NH_WYRM_OSD")
    ship = _first_named(block, "CustomShipResource")
    block = block.replace(ship, _set_attr(ship, "Filename", DRAGON_VOID_SCENE), 1)
    return _append_after_last(text, "GcPulseEncounterInfo", block)


def patch_stat_definitions(text: str) -> str:
    if f'value="{HUNT_STAT}"' in text:
        return text
    spans = _spans_of_type(text, "GcStatDefinition")
    if not spans:
        raise SystemExit("dragon patch could not find a stat definition to copy")
    block = _set_record_id(_reindex(spans[0][2], len(spans)), HUNT_STAT)
    block = _set_inside(block, "Type", "StatType", "Int")
    block = _set_inside(block, "TrackType", "StatTrackType", "Add")
    block = _set_attr(block, "IsProgression", "true")
    if 'name="TelemetryUpload"' in block:
        block = _set_attr(block, "TelemetryUpload", "false")
    block = _set_inside(block, "DefaultValue", "IntValue", "0")
    return _append_after_last(text, "GcStatDefinition", block)


_HUNT_LEVELS = (0, 1, 10, 25, 50, 100, 100, 100, 100, 100, 100)
_HUNT_RANKS = (
    "NH_HUNT_RANK_0",
    "NH_HUNT_RANK_1",
    "NH_HUNT_RANK_2",
    "NH_HUNT_RANK_3",
    "NH_HUNT_RANK_4",
    "NH_HUNT_RANK_5",
    "NH_HUNT_RANK_5",
    "NH_HUNT_RANK_5",
    "NH_HUNT_RANK_5",
    "NH_HUNT_RANK_5",
    "NH_HUNT_RANK_5",
)


def patch_leveled_stats(text: str) -> str:
    """Eleven fixed ranks. Five of them are the stars, and the fifth is 100."""
    if f'StatId" value="{HUNT_STAT}"' in text:
        return text
    spans = _spans_of_type(text, "GcLeveledStatData")
    if not spans:
        raise SystemExit("dragon patch could not find a leveled stat to copy")
    block = _reindex(spans[0][2], len(spans))
    block = _set_attr(block, "StatId", HUNT_STAT)
    block = _set_text(block, "StatTitle", "NH_HUNT_MEDAL")
    for name in ("ShowInTerminal", "ShowStatLevel", "UseRankNotStats"):
        if f'name="{name}"' in block:
            block = _set_attr(block, name, "true")
    levels = _spans_of_type(block, "GcStatLevelData")
    if len(levels) != 11:
        raise SystemExit(f"leveled stat has {len(levels)} ranks, expected 11")
    for index in range(10, -1, -1):
        start, end, level = levels[index]
        rank = _HUNT_RANKS[index]
        level = _set_text(level, "LevelName", rank)
        level = _set_text(level, "LevelNameUpper", rank)
        level = _set_text(level, "OSDLevelName", rank)
        if 'name="TrophyToUnlock"' in level:
            level = _set_attr(level, "TrophyToUnlock", "")
        level = _set_inside(level, "Value", "IntValue", str(_HUNT_LEVELS[index]))
        block = block[:start] + level + block[end:]
    return _append_after_last(text, "GcLeveledStatData", block)


def patch_journey(text: str) -> str:
    if f'LevelledStatID" value="{HUNT_STAT}"' in text:
        return text
    spans = _spans_of_type(text, "GcJourneyMedal")
    if not spans:
        raise SystemExit("dragon patch could not find a journey medal to copy")
    block = _reindex(spans[-1][2], len(spans))
    block = _set_attr(block, "LevelledStatID", HUNT_STAT)
    block = _set_text(block, "MedalTitle", "NH_HUNT_MEDAL")
    block = _set_text(block, "MedalProgressText", "NH_HUNT_MEDAL_PROG")
    block = _set_text(block, "PinnedDescription", "NH_HUNT_MEDAL_PIN")
    if 'name="PinnedMission"' in block:
        block = _set_attr(block, "PinnedMission", HUNT_MISSION)
    return _append_after_last(text, "GcJourneyMedal", block)


def _require(root: Path, relatives: tuple[Path, ...]) -> Path:
    for relative in relatives:
        found = _find(root, relative)
        if found is not None and found.is_file():
            return found
    names = ", ".join(str(item) for item in relatives)
    raise SystemExit(f"missing {names}")


_PROJECTILES = (Path("metadata/projectiles/projectiletable.MXML"),)
_SHIP_AI = (Path("metadata/simulation/space/aispaceshipattackdatatable.MXML"),)
_EXPERIENCE = (Path("metadata/simulation/scene/experiencespawntable.MXML"),)
_STAT_DEFS = (Path("metadata/gamestate/stats/statdefinitionstable.MXML"),)
_LEVELED = (
    Path("metadata/gamestate/stats/leveledstattable.MXML"),
    Path("metadata/gamestate/stats/leveledstatstable.MXML"),
)
_JOURNEY = (
    Path("metadata/gamestate/journey/journey.MXML"),
    Path("metadata/reality/journey.MXML"),
)
_CREATURE_FILES = (Path("metadata/simulation/ecosystem/creaturefilenametable.MXML"),)


def patch_creature_filenames(text: str) -> str:
    """Point the forced id at the dragon descriptor. An unknown id will not spawn."""
    if f'value="{DRAGON_ID}"' in text:
        return text
    spans = _spans_of_type(text, "GcCreatureFilename")
    if not spans:
        raise SystemExit("creature filename table has no row to copy")
    block = _reindex(spans[0][2], len(spans))
    block = _set_attr(block, "ID", DRAGON_ID)
    block = _set_text(block, "Filename", DRAGON_DESCRIPTOR)
    if 'name="ExtraFilename"' in block:
        block = _set_text(block, "ExtraFilename", "")
    return _append_after_last(text, "GcCreatureFilename", block)


def patch_unpacked_tree(root: Path) -> list[Path]:
    """Patch decompiled vanilla files in place. Do not copy those files into git."""
    assert_ids_fit()
    air = None
    for rel in _AIR_DIRS:
        found = _find(root, rel)
        if found is not None and found.is_dir():
            air = found
            break
    if air is None:
        raise SystemExit(f"air role tables missing under {root}")
    tables: list[tuple[Path, str]] = []
    for path in sorted(air.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".mxml", ".exml"}:
            continue
        text = path.read_text(encoding="utf-8")
        if "RoleDescription" in text:
            tables.append((path, text))
    if not tables:
        raise SystemExit(f"no air role tables under {air}")
    template = None
    for _path, text in tables:
        roles = _spans_of_type(text, "GcCreatureRoleDescription")
        if roles:
            template = roles[0][2]
            break
    if template is None:
        raise SystemExit("no air role to copy")
    written: list[Path] = []
    for path, text in tables:
        updated = patch_role_table(text, template)
        if _write_if_changed(path, updated):
            written.append(path)
    singles = (
        (_GLOBALS, patch_creature_globals),
        (_PRODUCTS, patch_product_table),
        (_TECH, patch_technology_table),
        (_CONSUMABLES, patch_consumable_table),
        (_REWARDS, patch_reward_table),
    )
    for relative, patch in singles:
        path = _find(root, relative)
        if path is None:
            raise SystemExit(f"missing {relative}")
        updated = patch(path.read_text(encoding="utf-8"))
        if _write_if_changed(path, updated):
            written.append(path)
    extra = (
        (_PROJECTILES, patch_projectile_table),
        (_SHIP_AI, patch_ship_attack_table),
        (_EXPERIENCE, patch_experience_table),
        (_STAT_DEFS, patch_stat_definitions),
        (_LEVELED, patch_leveled_stats),
        (_JOURNEY, patch_journey),
        (_CREATURE_FILES, patch_creature_filenames),
    )
    for relatives, patch in extra:
        path = _require(root, relatives)
        updated = patch(path.read_text(encoding="utf-8"))
        if _write_if_changed(path, updated):
            written.append(path)
    from null_horizon.kobolds import patch_tables
    written.extend(patch_tables(root))
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Patch unpacked No Man's Sky files with the world dragon.")
    parser.add_argument("root", help="Folder of decompiled MXML, the one that contains GLOBALS and METADATA")
    args = parser.parse_args()
    written = patch_unpacked_tree(Path(args.root))
    for path in written:
        print(path)


if __name__ == "__main__":
    main()
