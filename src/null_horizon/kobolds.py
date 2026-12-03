"""Kobolds as their own people, in the same system draw as the three.

The inhabited-system draw stores 0, 1, or 2. The text hook widens that draw
to four and stores the fourth result as itself. That result is 3. The game
has no tenth race value, so 3 is the existing slot after the three peoples.
The model, the words, and the station guests for that slot are the kobold.
Player text says Kobold. Diplomats is left on its own model, so anomaly
staff are not this people. Uncharted systems still store 7 and stay empty.

Station posts with no race of their own wear whichever people owns the
system, so a kobold system wears this body and a Gek system keeps the Gek.
The shared station posts also get one kobold copy that can stand in any
people's station. Gek-only posts are not copied. The extra bodies are not
added to every world's object list.

The words are the published Koboxora examples from Yeva Agetuya, plus the
welcome on the language's own front page. The site is
http://koboxora.free.fr/. This is not the whole lexicon, and it is not a
claim that the lexicon is public domain. The craftable stone grants one
word from that list.
"""

from __future__ import annotations

import re
from pathlib import Path

from null_horizon.dragons import (
    _append_after_last,
    _find,
    _reindex,
    _set_attr,
    _set_inside,
    _set_text,
    _simple_reward,
    _spans_of_type,
    _write_if_changed,
)
from null_horizon.geometry import DRAGON_HEAD_SCENE, mesh_from_gltf, tint_mesh, write_prop_model

# Index 3 is the fourth result of the system draw. The enum name of that
# index is Robots. The people who use it are kobolds.
RACE = "Robots"
GEK = "Traders"
LIFEFORM_SLOT = 3
DIPLOMAT_SLOT = 5
VANILLA_DIPLOMAT_SCENE = "MODELS/COMMON/PLAYER/PLAYERCHARACTER/NPCFOURTH.SCENE.MBIN"
# Shared posts inside a normal space station. Half of these rolls wear the
# kobold. Polo, the builder, and the other peoples' own posts are not here.
STATION_RULES = frozenset({
    "GENERIC",
    "FILLER",
    "FILLER_STATIC",
    "NPC_TECHSHOP",
    "NPC_BLACKMARKET",
    "TECHSHOP_SUIT",
    "TECHSHOP_SHIP",
    "TECHSHOP_WEAP",
    "TECHSHOP_VEH",
    "NPC_BUILDSHOP",
    "NPC_MISSIONSHOP",
    "NPC_GUILDSHOP",
    "NPC_SCRAPSHOP",
    "NPC_BONESHOP",
    "NPC_MAPSHOP",
    "NPC_SPECIALSHOP",
    "NPC_SPOOKSHOP",
})
STATION_CHANCE = "0.500000"
TRADER_SLOT = 0
_RACE_NAMES = (
    "Traders", "Warriors", "Explorers", "Robots", "Atlas",
    "Diplomats", "Exotics", "None", "Builders",
)
STONE = "NH_KB_STONE"
REWARD = "R_NH_KBWORD"
STONE_SCENE = "MODELS/PLANETS/CREATURES/NULLHORIZON/KOBOLD/STONE.SCENE.MBIN"
STONE_ENTITY = "MODELS/PLANETS/CREATURES/NULLHORIZON/KOBOLD/STONE.ENTITY.MBIN"
STONE_VISUAL = "MODELS/PLANETS/BIOMES/WEIRD/HEXAGON/GEOMETRIC.SCENE.MBIN"
STONE_FERRITE = "40"
FERRITE = "LAND1"

HEAD_MOUNT = "NH_HEAD_MOUNT"
SKIN_ROOT = "MODELS/PLANETS/CREATURES/NULLHORIZON/KOBOLDS"
SPEAK_ENTITY = f"{SKIN_ROOT}/SPEAK.ENTITY.MBIN"
KOBOLD_SCENE = f"{SKIN_ROOT}/KOBOLD.SCENE.MBIN"

# stem, file, vertex colour, scene scale
SKINS: tuple[tuple[str, str, tuple[int, int, int, int], str], ...] = (
    ("KOBOLD", "kobold.glb", (126, 148, 96, 255), "1.000000"),
    ("DRAGONBLOOD", "demon.glb", (150, 42, 36, 255), "0.700000"),
    ("HALFDRAGON", "wyvern.glb", (176, 122, 64, 255), "0.450000"),
    ("DRAGONKIN", "dragon.glb", (92, 138, 86, 255), "0.350000"),
)

MASTERY: tuple[str, ...] = ("HELP", "MISC", "LORE", "DIRECTIONS", "TECH", "THREAT")

# Id, Koboxora spelling, word category, interact effect.
# Glosses live in the loc table under the same id.
WORDS: tuple[tuple[str, str, str, str], ...] = (
    ("NH_KB_WELCOME", "Guteviniyesu", "HELP", "Heal"),
    ("NH_KB_FINGER", "digi", "MISC", "Heal"),
    ("NH_KB_HOUSE", "domu", "MISC", "Heal"),
    ("NH_KB_GLORY", "fama", "LORE", "Heal"),
    ("NH_KB_MOVE", "kine", "DIRECTIONS", "Heal"),
    ("NH_KB_PART", "meri", "TECH", "Heal"),
    ("NH_KB_DAY", "daga", "MISC", "Heal"),
    ("NH_KB_ROOM", "rume", "MISC", "Heal"),
    ("NH_KB_BEAR", "balu", "MISC", "Heal"),
    ("NH_KB_VIOLENCE", "hatha", "THREAT", "Pain"),
    ("NH_KB_SHOW", "dike", "MISC", "Heal"),
    ("NH_KB_FLOW", "rehu", "DIRECTIONS", "Heal"),
    ("NH_KB_LIBRARY", "geridomu", "LORE", "Heal"),
    ("NH_KB_ARMY", "koyomaxi", "THREAT", "Pain"),
    ("NH_KB_COLD", "kuleteka", "TECH", "Heal"),
)

LOC_ENTRIES: list[tuple[str, str]] = [
    ("NH_KB_STONE_NAME", "Kobold knowledge stone"),
    ("NH_KB_STONE_NAME_L", "kobold knowledge stone"),
    ("NH_KB_STONE_SUB", "Learn one word"),
    (
        "NH_KB_STONE_DESC",
        "A stone of Koboxora, the kobold language published by Yeva Agetuya. Use it, or a standing stone, to learn one word. Forty ferrite dust cuts another.",
    ),
    ("NH_KB_STONE_BTN", "Read"),
    ("NH_KB_WELCOME", "welcome"),
    ("NH_KB_FINGER", "finger"),
    ("NH_KB_HOUSE", "house"),
    ("NH_KB_GLORY", "glory"),
    ("NH_KB_MOVE", "move"),
    ("NH_KB_PART", "part"),
    ("NH_KB_DAY", "day"),
    ("NH_KB_ROOM", "room"),
    ("NH_KB_BEAR", "bear"),
    ("NH_KB_VIOLENCE", "violence"),
    ("NH_KB_SHOW", "show"),
    ("NH_KB_FLOW", "flow"),
    ("NH_KB_LIBRARY", "library"),
    ("NH_KB_ARMY", "army"),
    ("NH_KB_COLD", "cold box"),
]

_SPEECH = (
    Path("metadata/reality/tables/nms_dialog_gcalienspeechtable.MXML"),
    Path("metadata/reality/tables/alienspeechtable.MXML"),
)
_NPC = (
    Path("metadata/simulation/npcs/npcspawntable.MXML"),
    Path("metadata/simulation/ecosystem/npcspawntable.MXML"),
)
_BOBBLE = (
    Path("metadata/reality/tables/customisationshipbobbleheads.MXML"),
    Path("metadata/gameplay/customisationshipbobbleheads.MXML"),
    Path("metadata/gamestate/playerdata/bobbleheadcustomisationdata.MXML"),
)


def assert_ids_fit() -> None:
    for item_id in (STONE, REWARD, *_SKIN_IDS.values(), *(word[0] for word in WORDS)):
        if len(item_id) > 15:
            raise SystemExit(f"{item_id} is longer than 15 characters")


def product_specs() -> tuple[dict[str, str], ...]:
    return (
        {
            "id": STONE,
            "name": "NH_KB_STONE_NAME",
            "lower": "NH_KB_STONE_NAME_L",
            "sub": "NH_KB_STONE_SUB",
            "desc": "NH_KB_STONE_DESC",
            "value": "1000",
            "category": "Consumable",
            "consumable": "true",
            "craftable": "true",
            "r": "0.450000",
            "g": "0.420000",
            "b": "0.320000",
            "costs": ((FERRITE, STONE_FERRITE, "Substance"),),
        },
    )


def consumable_specs() -> tuple[tuple[str, str, str], ...]:
    return ((STONE, REWARD, "NH_KB_STONE_BTN"),)


def _locate(root: Path, relatives: tuple[Path, ...], marker: str) -> Path:
    for relative in relatives:
        found = _find(root, relative)
        if found is not None and found.is_file():
            return found
    hits: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".mxml", ".exml"}:
            continue
        if marker in path.read_text(encoding="utf-8", errors="ignore"):
            hits.append(path)
    if len(hits) == 1:
        return hits[0]
    names = ", ".join(str(item) for item in relatives)
    raise SystemExit(f"missing {names}")


def _slot_span(text: str, name: str, index: int) -> tuple[int, int, str]:
    needle = f'name="{name}"'
    start = 0
    while True:
        at = text.find(needle, start)
        if at < 0:
            raise SystemExit(f"kobold patch could not find {name} slot {index}")
        prop = text.rfind("<Property", 0, at + 1)
        open_end = text.find(">", prop)
        opening = text[prop:open_end]
        if needle in opening and f'_index="{index}"' in opening:
            block = text[prop:prop + len(_consume_local(text, prop))]
            return prop, prop + len(block), block
        start = at + len(needle)


def _consume_local(text: str, start: int) -> str:
    from null_horizon.dragons import _consume
    return _consume(text, start)


def _slot_filename(block: str) -> str:
    opening = block[: block.find(">")]
    match = re.search(r'value="([^"]*)"', opening)
    if match is not None and not match.group(1).startswith(("Gc", "Tk")):
        return match.group(1)
    inner = re.search(r'<Property name="Value" value="([^"]*)"', block)
    if inner is not None:
        return inner.group(1)
    return ""


def _set_slot_filename(text: str, name: str, index: int, value: str) -> str:
    start, end, block = _slot_span(text, name, index)
    opening = block[: block.find(">")]
    match = re.search(r'value="([^"]*)"', opening)
    if match is not None and not match.group(1).startswith(("Gc", "Tk")):
        updated = _set_attr(block, name, value)
    elif 'name="Value"' in block:
        updated = _set_attr(block, "Value", value)
    else:
        raise SystemExit(f"kobold patch could not write {name} slot {index}")
    return text[:start] + updated + text[end:]


def _copy_empty_slot(text: str, name: str, source: int, target: int, zero_means_empty: bool) -> str:
    _s0, _e0, source_block = _slot_span(text, name, source)
    _s1, _e1, target_block = _slot_span(text, name, target)
    current = _slot_filename(target_block)
    origin = _slot_filename(source_block)
    empty = current.strip() in {"", "None"}
    if zero_means_empty:
        try:
            empty = float(current) == 0.0
        except ValueError:
            empty = empty
    if not empty:
        return text
    if origin.strip() in {"", "None"} or (zero_means_empty and origin.strip() in {"0", "0.0", "0.000000"}):
        raise SystemExit(f"kobold patch has no {name} on the trader slot to copy")
    return _set_slot_filename(text, name, target, origin)


def patch_speech_table(text: str) -> str:
    """Add the Koboxora examples on the fourth lifeform."""
    spans = _spans_of_type(text, "GcAlienSpeechEntry")
    moved = []
    for start, end, block in spans:
        match = re.search(r'<Property name="Id" value="([^"]*)"', block)
        word_id = match.group(1) if match else ""
        if word_id in {word[0] for word in WORDS} and 'AlienRace" value="Diplomats"' in block:
            moved.append((start, end, block.replace(
                'AlienRace" value="Diplomats"',
                f'AlienRace" value="{RACE}"',
                1,
            )))
    for start, end, block in reversed(moved):
        text = text[:start] + block + text[end:]
    missing = [word for word in WORDS if f'name="Id" value="{word[0]}"' not in text]
    if not missing:
        return text
    spans = _spans_of_type(text, "GcAlienSpeechEntry")
    if not spans:
        raise SystemExit("alien speech table has no row to copy")
    clones = []
    for offset, (word_id, spelling, category, effect) in enumerate(missing):
        block = _reindex(spans[0][2], len(spans) + offset)
        block = _set_attr(block, "Id", word_id)
        block = _set_text(block, "Text", spelling)
        block = _set_text(block, "Group", word_id)
        block = _set_inside(block, "Category", "wordcategorytableEnum", category)
        block = _set_attr(block, "Frequency", "1")
        block = _set_attr(block, "WordInteractEffect", effect)
        block = _set_attr(block, "Level", "0")
        block = _set_inside(block, "Race", "AlienRace", RACE)
        clones.append(block)
    _start, end, _block = spans[-1]
    return text[:end] + "\n" + "\n".join(clones) + text[end:]


def _named_list_span(text: str, name: str) -> tuple[int, int, str]:
    token = f'name="{name}"'
    at = text.find(token)
    if at < 0:
        raise SystemExit(f"kobold patch could not find {name}")
    prop = text.rfind("<Property", 0, at + 1)
    block = _consume_local(text, prop)
    return prop, prop + len(block), block


def _set_race_filename(text: str, name: str, index: int, value: str) -> str:
    """Indexed slots are the older tables. This build names each race instead."""
    try:
        return _set_slot_filename(text, name, index, value)
    except SystemExit:
        start, end, block = _named_list_span(text, name)
        race = _RACE_NAMES[index]
        if f'name="{race}"' not in block:
            raise SystemExit(f"kobold patch could not find {name} {race}")
        return text[:start] + _set_attr(block, race, value) + text[end:]


def _race_filename(text: str, name: str, index: int) -> str:
    try:
        _start, _end, block = _slot_span(text, name, index)
        return _slot_filename(block)
    except SystemExit:
        _start, _end, block = _named_list_span(text, name)
        race = _RACE_NAMES[index]
        match = re.search(rf'<Property name="{race}" value="([^"]*)"', block)
        return match.group(1) if match else ""


def _rule_id(block: str) -> str:
    match = re.search(r'<Property name="PlacementRuleId" value="([^"]*)"', block)
    return match.group(1) if match else ""


def _block_index(block: str) -> int:
    match = re.search(r'_index="(\d+)"', block)
    if match is None:
        raise SystemExit("kobold patch could not find a placement index")
    return int(match.group(1))


def _reindex_placements(text: str) -> str:
    spans = _spans_of_type(text, "GcNPCPlacementInfo")
    fixes = [
        (start, end, _reindex(block, index))
        for index, (start, end, block) in enumerate(spans)
        if _block_index(block) != index
    ]
    for start, end, block in reversed(fixes):
        text = text[:start] + block + text[end:]
    return text


def _is_station_guest(block: str) -> bool:
    return (
        f'AlienRace" value="{RACE}"' in block
        and 'SpawnAnyMajorRace" value="true"' in block
        and _rule_id(block) in STATION_RULES
    )


def _station_guest(block: str, index: int) -> str:
    """A kobold who can stand this post in any people's station."""
    guest = _reindex(block, index)
    guest = _set_inside(guest, "Race", "AlienRace", RACE)
    guest = _set_attr(guest, "SpawnAnyMajorRace", "true")
    guest = _set_attr(guest, "SpawnChance", STATION_CHANCE)
    guest = _set_attr(guest, "MustPlace", "false")
    if 'name="PlaceAtLeastOne"' in guest:
        guest = _set_attr(guest, "PlaceAtLeastOne", "false")
    return guest


def patch_npc_spawn(text: str) -> str:
    """Give the fourth lifeform the kobold body, and a place on other stations.

    Shared posts have no race of their own, so they wear the body of the
    people who own the system. The fourth draw result is index 3, so that
    model slot wears the kobold. Diplomats goes back to its own body.
    Posts that belong to the Gek stay Gek. A diplomat post that was copied
    from a Gek rule, or added as a station guest, is removed. The shared
    station posts get one extra kobold roll.
    """
    text = _set_race_filename(text, "NPCModelNames", LIFEFORM_SLOT, KOBOLD_SCENE)
    if _race_filename(text, "NPCModelNames", DIPLOMAT_SLOT) == KOBOLD_SCENE:
        text = _set_race_filename(text, "NPCModelNames", DIPLOMAT_SLOT, VANILLA_DIPLOMAT_SCENE)
    if 'name="NPCRaceScale"' in text:
        text = _set_race_filename(text, "NPCRaceScale", LIFEFORM_SLOT, "1.000000")
    spans = _spans_of_type(text, "GcNPCPlacementInfo")
    gek_rules = {
        _rule_id(block)
        for _start, _end, block in spans
        if f'AlienRace" value="{GEK}"' in block
    }
    if not gek_rules:
        raise SystemExit("kobold patch could not find a Gek placement")
    removals = [
        (start, end)
        for start, end, block in spans
        if 'AlienRace" value="Diplomats"' in block and (
            'SpawnAnyMajorRace" value="true"' in block or _rule_id(block) in gek_rules
        )
    ]
    for start, end in reversed(removals):
        text = text[:start] + text[end:]
    if removals:
        text = _reindex_placements(text)
    spans = _spans_of_type(text, "GcNPCPlacementInfo")
    already = {_rule_id(block) for _start, _end, block in spans if _is_station_guest(block)}
    guests = []
    seen = set(already)
    for _start, _end, block in spans:
        rule = _rule_id(block)
        if rule not in STATION_RULES or rule in seen:
            continue
        if 'AlienRace" value="None"' not in block:
            continue
        guests.append(block)
        seen.add(rule)
    for offset, block in enumerate(guests):
        text = _append_after_last(text, "GcNPCPlacementInfo", _station_guest(block, len(spans) + offset))
    if guests:
        text = _reindex_placements(text)
    return text


def patch_bobbleheads(text: str) -> str:
    """Unlock the small dragon head when the head-mount module is installed."""
    if f'value="{HEAD_MOUNT}"' in text:
        return text
    spans = _spans_of_type(text, "GcCustomisationBobbleHead")
    if not spans:
        raise SystemExit("bobble head table has no row to copy")
    block = _reindex(spans[0][2], len(spans))
    block = _set_text(block, "LinkedTechId", HEAD_MOUNT)
    block = _set_text(block, "Filename", DRAGON_HEAD_SCENE)
    return _append_after_last(text, "GcCustomisationBobbleHead", block)


def reward_items() -> list[str]:
    teach = _simple_reward(0, "GcRewardTeachWord", [
        '<Property name="Race" value="GcAlienRace">',
        f'\t<Property name="AlienRace" value="{RACE}" />',
        "</Property>",
        '<Property name="UseCategory" value="false" />',
        '<Property name="Category" value="GcWordCategoryTableEnum">',
        '\t<Property name="wordcategorytableEnum" value="MISC" />',
        "</Property>",
        '<Property name="AmountMin" value="1" />',
        '<Property name="AmountMax" value="1" />',
    ])
    recipe = _simple_reward(1, "GcRewardSpecificProductRecipe", [
        f'<Property name="ID" value="{STONE}" />',
        '<Property name="Silent" value="true" />',
        '<Property name="HideInSeasonRewards" value="true" />',
        '<Property name="SeasonRewardFormat" value="" />',
    ])
    return [teach, recipe]


def ensure_reward_table(text: str) -> str:
    token = f'_id="{REWARD}"'
    at = text.find(token)
    if at >= 0:
        end = text.find('value="GcGenericRewardTableEntry', at + len(token))
        if end < 0:
            end = len(text)
        block = text[at:end].replace(
            'AlienRace" value="Diplomats"',
            f'AlienRace" value="{RACE}"',
        )
        return text[:at] + block + text[end:]
    from null_horizon.dragons import _insert_into_list, _reward_entry
    indexes = [
        int(match.group(1))
        for match in re.finditer(r'value="GcGenericRewardTableEntry(?:\.xml)?" _index="(\d+)"', text)
    ]
    payload = _reward_entry(max(indexes, default=-1) + 1, REWARD, reward_items())
    return _insert_into_list(text, "GenericTable", "GcGenericRewardTableEntry", payload)


def stone_scene_mxml() -> str:
    child = "\n".join([
        '\t<Property name="Children" value="TkSceneNodeData" _index="0">',
        '\t\t<Property name="Name" value="KbStone" />',
        '\t\t<Property name="NameHash" value="0" />',
        '\t\t<Property name="Type" value="REFERENCE" />',
        '\t\t<Property name="Transform" value="TkTransformData">',
        '\t\t\t<Property name="TransX" value="0.000000" />',
        '\t\t\t<Property name="TransY" value="0.000000" />',
        '\t\t\t<Property name="TransZ" value="0.000000" />',
        '\t\t\t<Property name="RotX" value="0.000000" />',
        '\t\t\t<Property name="RotY" value="0.000000" />',
        '\t\t\t<Property name="RotZ" value="0.000000" />',
        '\t\t\t<Property name="ScaleX" value="0.350000" />',
        '\t\t\t<Property name="ScaleY" value="0.350000" />',
        '\t\t\t<Property name="ScaleZ" value="0.350000" />',
        "\t\t</Property>",
        '\t\t<Property name="PlatformExclusion" value="0" />',
        '\t\t<Property name="Attributes">',
        '\t\t\t<Property name="Attributes" value="TkSceneNodeAttributeData" _index="0">',
        '\t\t\t\t<Property name="Name" value="SCENEGRAPH" />',
        f'\t\t\t\t<Property name="Value" value="{STONE_VISUAL}" />',
        "\t\t\t</Property>",
        "\t\t</Property>",
        '\t\t<Property name="InstanceTransforms" />',
        '\t\t<Property name="Children" />',
        "\t</Property>",
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        '\t<Property name="Name" value="KbStone" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        '\t<Property name="Transform" value="TkTransformData">',
        '\t\t<Property name="TransX" value="0.000000" />',
        '\t\t<Property name="TransY" value="0.000000" />',
        '\t\t<Property name="TransZ" value="0.000000" />',
        '\t\t<Property name="RotX" value="0.000000" />',
        '\t\t<Property name="RotY" value="0.000000" />',
        '\t\t<Property name="RotZ" value="0.000000" />',
        '\t\t<Property name="ScaleX" value="1.000000" />',
        '\t\t<Property name="ScaleY" value="1.000000" />',
        '\t\t<Property name="ScaleZ" value="1.000000" />',
        "\t</Property>",
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes">',
        '\t\t<Property name="Attributes" value="TkSceneNodeAttributeData" _index="0">',
        '\t\t\t<Property name="Name" value="ATTACHMENT" />',
        f'\t\t\t<Property name="Value" value="{STONE_ENTITY}" />',
        "\t\t</Property>",
        "\t</Property>",
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        child,
        "\t</Property>",
        "</Data>",
        "",
    ])


def stone_entity_mxml() -> str:
    distances = "\n".join(
        f'\t\t<Property name="LodDistances" value="{value}" _index="{index}" />'
        for index, value in enumerate(("0.000000", "50.000000", "80.000000", "150.000000", "500.000000"))
    )
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkAttachmentData">',
        '\t<Property name="AdditionalData" />',
        '\t<Property name="Components">',
        '\t\t<Property name="Components" value="GcSimpleInteractionComponentData" _index="0">',
        f'\t\t\t<Property name="Id" value="{REWARD}" />',
        '\t\t\t<Property name="SimpleInteractionType" value="GenericReward" />',
        '\t\t\t<Property name="Name" value="NH_KB_STONE_NAME" />',
        '\t\t\t<Property name="InteractDistance" value="8.000000" />',
        '\t\t\t<Property name="InteractAngle" value="360.000000" />',
        '\t\t\t<Property name="ReseedOnRewardSuccess" value="true" />',
        '\t\t\t<Property name="UsePersonalPersistentBuffer" value="false" />',
        "\t\t</Property>",
        "\t</Property>",
        "\t<Property name=\"LodDistances\">",
        distances,
        "\t</Property>",
        "</Data>",
        "",
    ])


_SKIN_IDS = {
    "KOBOLD": "NH_KB_KOBOLD",
    "DRAGONBLOOD": "NH_KB_BLOOD",
    "HALFDRAGON": "NH_KB_HALF",
    "DRAGONKIN": "NH_KB_KIN",
}


def skin_descriptor_mxml() -> str:
    rows = []
    for index, (stem, _file, _colour, _scale) in enumerate(SKINS):
        scene = f"{SKIN_ROOT}/{stem}.SCENE.MBIN"
        rows.append("\n".join([
            f'\t\t\t\t<Property name="Descriptors" value="TkResourceDescriptorData" _index="{index}">',
            f'\t\t\t\t\t<Property name="Id" value="{_SKIN_IDS[stem]}" />',
            f'\t\t\t\t\t<Property name="Name" value="{stem}" />',
            '\t\t\t\t\t<Property name="ReferencePaths">',
            f'\t\t\t\t\t\t<Property name="ReferencePaths" value="{scene}" _index="0" />',
            "\t\t\t\t\t</Property>",
            '\t\t\t\t\t<Property name="Chance" value="1.000000" />',
            '\t\t\t\t\t<Property name="Children" />',
            "\t\t\t\t</Property>",
        ]))
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkModelDescriptorList">',
        '\t<Property name="List">',
        '\t\t<Property name="List" value="TkResourceDescriptorList" _index="0">',
        '\t\t\t<Property name="TypeId" value="_BODY_" />',
        '\t\t\t<Property name="Descriptors">',
        "\n".join(rows),
        "\t\t\t</Property>",
        "\t\t</Property>",
        "\t</Property>",
        "</Data>",
        "",
    ])


def write_skins(out_dir: Path) -> list[Path]:
    """Pack the CC0 kobold, dragonblood, half-dragon, and dragonkin bodies."""
    folder = out_dir / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON" / "KOBOLDS"
    folder.mkdir(parents=True, exist_ok=True)
    assets = Path(__file__).resolve().parent / "assets" / "kobolds"
    written: list[Path] = []
    for stem, filename, colour, scale in SKINS:
        source = assets / filename
        if not source.is_file():
            raise SystemExit(f"missing kobold skin {source}")
        mesh = tint_mesh(mesh_from_gltf(source.read_bytes()), colour)
        material = f"{SKIN_ROOT}/{stem}.MATERIAL.MBIN"
        written.extend(write_prop_model(folder, stem, mesh, material, scale, SPEAK_ENTITY))
    entity = folder / "SPEAK.ENTITY.MXML"
    entity.write_text(stone_entity_mxml(), encoding="utf-8")
    written.append(entity)
    descriptor = folder / "KOBOLDS.DESCRIPTOR.MXML"
    descriptor.write_text(skin_descriptor_mxml(), encoding="utf-8")
    written.append(descriptor)
    return written


def write_knowledge_stones(out_dir: Path) -> list[Path]:
    folder = out_dir / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON" / "KOBOLD"
    folder.mkdir(parents=True, exist_ok=True)
    scene = folder / "STONE.SCENE.MXML"
    entity = folder / "STONE.ENTITY.MXML"
    scene.write_text(stone_scene_mxml(), encoding="utf-8")
    entity.write_text(stone_entity_mxml(), encoding="utf-8")
    return [scene, entity]


def patch_tables(root: Path) -> list[Path]:
    """Patch speech, NPC placement, and the dashboard head."""
    written: list[Path] = []
    jobs = (
        (_locate(root, _SPEECH, "GcAlienSpeechEntry"), patch_speech_table),
        (_locate(root, _NPC, "GcNPCPlacementInfo"), patch_npc_spawn),
        (_locate(root, _BOBBLE, "GcCustomisationBobbleHead"), patch_bobbleheads),
    )
    for path, patch in jobs:
        updated = patch(path.read_text(encoding="utf-8"))
        if _write_if_changed(path, updated):
            written.append(path)
    return written
