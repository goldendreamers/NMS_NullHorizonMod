"""Sci-fi weapons patched into decompiled No Man's Sky tables.

The weapon wheel is a fixed list. A saber adds to melee, a boomerang to the
grenade, a disc to burst, a lance or a bow to the rail, and a caster to the
bolt. Installing one does not add a new wheel button.

Each weapon is chargeable. The bar is the technology charge, refilled with
that weapon's element, the same recharge list the mining beam uses for carbon.
Firing is what spends a mining beam's bar. These modules use those same fields.
It has not been seen in game.

Dragon ultimates are written only when horn, blood, and scale are already
product records with a name and a price. That is the check that dragons are
cool is in this table and the parts are real. A later patch, once those three
products exist, adds the ultimates and the shop pages. The game keeps one
copy of each table.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from null_horizon.dragons import (
    _consume,
    _find,
    _first_named,
    _product_reward,
    _reindex,
    _replace_children,
    _requirement,
    _reward_entry,
    _set_attr,
    _set_inside,
    _set_text,
    _simple_reward,
    _stat,
    _write_if_changed,
)
from null_horizon.weapon_catalog import (
    CLASSES,
    CRATE_ID,
    DEALER_LOC,
    DRAGON_PARTS,
    ELEMENTS,
    GROUP_ID,
    PLANET_REWARD,
    PLANET_REWARD_IDS,
    Gear,
    assert_catalog,
    by_kind,
    visible,
)

ANIMATION_DIR = Path(__file__).resolve().parents[2] / "mods" / "sci_fi_weapons" / "animations"
DEALER_SPAWN_CHANCE = 0.4
DEALER_PUZZLE = "NH_WDEALER"
DEALER_BUY = "NH_WBUY"
DEALER_SELL = "NH_WSELL"
DEALER_INTERACTION = "NPC_Secondary"
PRODUCT_RARITY = {"C": "Common", "B": "Uncommon", "A": "Rare", "S": "Rare"}
TECH_RARITY = {"C": "Common", "B": "Normal", "A": "Rare", "S": "VeryRare"}

_PRODUCTS = (Path("metadata/reality/tables/nms_reality_gcproducttable.MXML"),)
_TECH = (Path("metadata/reality/tables/nms_reality_gctechnologytable.MXML"),)
_RECIPES = (Path("metadata/reality/tables/nms_reality_gcrecipetable.MXML"),)
_REWARDS = (Path("metadata/reality/tables/rewardtable.MXML"),)
_CONSUMABLES = (Path("metadata/reality/tables/consumableitemtable.MXML"),)
_PROJECTILES = (Path("metadata/projectiles/projectiletable.MXML"),)
_PUZZLES = (
    Path("metadata/reality/tables/nms_dialog_gcalienpuzzletable.MXML"),
    Path("metadata/reality/tables/gcalienpuzzletable.MXML"),
)
_NPCS = (
    Path("metadata/simulation/npcs/npcspawntable.MXML"),
    Path("metadata/simulation/npcs/npcplacementtable.MXML"),
)


def f6(value: float) -> str:
    return f"{float(value):.6f}"


def dealer_from_roll(roll: float, abandoned: bool = False) -> bool:
    """True when a 0-to-1 station roll clears the dealer's 0.4 chance."""
    if isinstance(roll, bool) or not isinstance(roll, (int, float)):
        raise ValueError("roll must be a number from 0 to 1")
    if roll < 0 or roll > 1:
        raise ValueError(f"roll {roll} is outside 0 to 1")
    if abandoned:
        return False
    return float(roll) < DEALER_SPAWN_CHANCE


def _exact_spans(text: str, type_name: str) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    pattern = re.compile(rf'value="{re.escape(type_name)}(?:\.xml)?"')
    start = 0
    while start < len(text):
        match = pattern.search(text, start)
        if match is None:
            break
        prop = text.rfind("<Property", 0, match.start())
        if prop < 0:
            break
        block = _consume(text, prop)
        opening = block[: block.find(">")]
        if pattern.search(opening):
            found.append((prop, prop + len(block), block))
        start = prop + max(len(block), 1)
    return found


def _text_of(block: str, name: str) -> str | None:
    try:
        outer = _first_named(block, name)
    except SystemExit:
        return None
    opening = outer[: outer.find(">")]
    match = re.search(r'value="([^"]*)"', opening)
    if match is None:
        return None
    raw = match.group(1)
    if any(token in raw for token in ("String", "NMSString", "VariableSize", "Gc", "Tk")) and 'name="Value"' in outer:
        value = re.search(r'<Property name="Value" value="([^"]*)"', outer)
        if value:
            return value.group(1)
    return raw


def _own_ident(block: str) -> str | None:
    """The record's own id, not a product id buried inside a reward."""
    id_pos = block.find('name="Id"')
    upper_pos = block.find('name="ID"')
    positions = [pos for pos in (id_pos, upper_pos) if pos >= 0]
    if not positions:
        return None
    at = min(positions)
    prop = block.rfind("<Property", 0, at + 1)
    if prop < 0:
        return None
    outer = _consume(block, prop)
    if 'name="Id"' in outer[: outer.find(">")]:
        return _text_of(outer, "Id")
    return _text_of(outer, "ID")


def _present(text: str, type_name: str, item_id: str) -> bool:
    for _start, _end, block in _exact_spans(text, type_name):
        if _own_ident(block) == item_id:
            return True
    return False


def _template(text: str, type_name: str, prefer: tuple[str, ...] = ()) -> str:
    for item_id in prefer:
        for _start, _end, block in _exact_spans(text, type_name):
            if _own_ident(block) == item_id:
                return block
    spans = _exact_spans(text, type_name)
    if not spans:
        raise SystemExit(f"weapon patch could not find a {type_name} to copy")
    return spans[0][2]


def _next_index(text: str, type_name: str) -> int:
    indexes = []
    for _start, _end, block in _exact_spans(text, type_name):
        match = re.search(r'_index="(\d+)"', block)
        if match:
            indexes.append(int(match.group(1)))
    return max(indexes, default=-1) + 1


def _append_blocks(text: str, type_name: str, blocks: list[str]) -> str:
    if not blocks:
        return text
    spans = _exact_spans(text, type_name)
    if not spans:
        raise SystemExit(f"weapon patch could not find {type_name}")
    end = spans[-1][1]
    return text[:end] + "\n" + "\n".join(blocks) + text[end:]


def _iter_named(block: str, name: str):
    token = f'name="{name}"'
    start = 0
    while start < len(block):
        at = block.find(token, start)
        if at < 0:
            return
        prop = block.rfind("<Property", 0, at + 1)
        if prop < 0:
            return
        open_end = block.find(">", prop)
        if token not in block[prop:open_end]:
            start = at + len(token)
            continue
        outer = _consume(block, prop)
        yield prop, outer
        start = prop + max(len(outer), 1)


def _set_enum(block: str, name: str, value: str, child: str | None = None) -> str:
    """Set an enum. A child name picks the property that actually holds that child.

    Product requirements also use a property named Type, and they sit above the
    product category in the file, so the first Type is the wrong one.
    """
    chosen = None
    flat = None
    for _at, outer in _iter_named(block, name):
        nested = outer.count("<Property") > 1
        if child and nested and f'name="{child}"' in outer:
            chosen = outer
            break
        if not nested and flat is None:
            flat = outer
        if child is None and chosen is None:
            chosen = outer
            break
    if chosen is None and child and flat is not None:
        chosen = flat
    if chosen is None:
        raise SystemExit(f"weapon patch could not find {name}")
    if chosen.count("<Property") == 1:
        updated = _set_attr(chosen, name, value)
    else:
        target = child
        if target is None:
            match = re.search(r'<Property name="([^"]+)" value="', chosen[chosen.find(">") + 1 :])
            if match is None:
                raise SystemExit(f"weapon patch could not read {name}")
            target = match.group(1)
        updated = _set_inside(chosen, name, target, value)
    return block.replace(chosen, updated, 1)


def _set_outside(block: str, container: str, name: str, value: str) -> str:
    """Set a flat property that is not inside `container`.

    Stat bonuses sit above the technology Level and each bonus has its own Level.
    """
    container_at = -1
    container_end = -1
    if f'name="{container}"' in block:
        container_at = block.find(f'name="{container}"')
        container_prop = block.rfind("<Property", 0, container_at)
        container_block = _consume(block, container_prop)
        container_at = container_prop
        container_end = container_prop + len(container_block)
    for at, outer in _iter_named(block, name):
        inside = container_at <= at < container_end
        if inside or outer.count("<Property") != 1:
            continue
        return block[:at] + _set_attr(outer, name, value) + block[at + len(outer) :]
    raise SystemExit(f"weapon patch could not find {name} outside {container}")


def _set_if(block: str, name: str, value: str) -> str:
    if f'name="{name}"' not in block:
        return block
    return _set_attr(block, name, value)


def _paint_named(block: str, name: str, red: str, green: str, blue: str) -> str:
    if f'name="{name}"' not in block:
        return block
    colour = _first_named(block, name)
    painted = _set_attr(colour, "R", red)
    painted = _set_attr(painted, "G", green)
    painted = _set_attr(painted, "B", blue)
    return block.replace(colour, painted, 1)


def _set_id(block: str, new_id: str) -> str:
    if 'name="ID"' in block:
        return _set_text(block, "ID", new_id)
    if 'name="Id"' in block:
        return _set_text(block, "Id", new_id)
    raise SystemExit("weapon patch found a record with no id")


def _set_string_list(block: str, list_name: str, values: list[str]) -> str:
    outer = _first_named(block, list_name)
    spans = _exact_spans(outer, "NMSString0x10")
    items: list[str] = []
    if spans:
        template = spans[0][2]
        for index, value in enumerate(values):
            item = _reindex(template, index)
            if 'name="Value"' in item:
                item = _set_attr(item, "Value", value)
            else:
                item = _set_attr(item, list_name, value)
            items.append(item)
    else:
        for index, value in enumerate(values):
            items.append(
                "\n".join(
                    [
                        f'<Property name="{list_name}" value="NMSString0x10" _index="{index}">',
                        f'\t<Property name="Value" value="{value}" />',
                        "</Property>",
                    ]
                )
            )
    return _replace_children(block, list_name, "\n".join(items))


def _record(text: str, type_name: str, item_id: str) -> str:
    for _start, _end, block in _exact_spans(text, type_name):
        if _own_ident(block) == item_id:
            return block
    raise SystemExit(f"weapon patch could not find {item_id}")


def _known(text: str, type_name: str) -> tuple[set[str], int]:
    found: set[str] = set()
    indexes: list[int] = []
    for _start, _end, block in _exact_spans(text, type_name):
        item_id = _own_ident(block)
        if item_id:
            found.add(item_id)
        match = re.search(r'_index="(\d+)"', block)
        if match:
            indexes.append(int(match.group(1)))
    return found, max(indexes, default=-1) + 1


def dragons_are_cool_ready(product_text: str) -> bool:
    """True when horn, blood, and scale are real priced products in this table."""
    for part in DRAGON_PARTS:
        if not _present(product_text, "GcProductData", part):
            return False
        block = _record(product_text, "GcProductData", part)
        name = (_text_of(block, "Name") or "").strip()
        match = re.search(r'<Property name="BaseValue" value="([^"]+)"', block)
        if not name or match is None:
            return False
        try:
            price = float(match.group(1))
        except ValueError:
            return False
        if price <= 0:
            return False
    return True


def _fill_product(source: str, gear: Gear, index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, gear.product_id)
    block = _set_text(block, "Name", gear.name_id)
    block = _set_text(block, "NameLower", gear.lower_id)
    block = _set_text(block, "Subtitle", gear.sub_id)
    block = _set_text(block, "Description", gear.desc_id)
    block = _set_attr(block, "BaseValue", str(gear.price))
    block = _set_attr(block, "Level", str(max(gear.level, 1)))
    block = _set_attr(block, "Consumable", "true")
    block = _set_attr(block, "IsCraftable", "true" if gear.craftable else "false")
    block = _set_attr(block, "GoodForSelling", "true")
    block = _set_attr(block, "StackMultiplier", "1")
    block = _set_attr(block, "EconomyInfluenceMultiplier", "0.050000")
    block = _set_attr(block, "CanSendToOtherPlayers", "true")
    block = _set_enum(block, "Rarity", PRODUCT_RARITY[gear.grade], "Rarity")
    block = _set_enum(block, "Type", "Consumable", "ProductCategory")
    block = _set_enum(block, "TradeCategory", "SpecialShop", "TradeCategory")
    if gear.element_key:
        red, green, blue = ELEMENTS[gear.element_key].colour
    else:
        red, green, blue = ("0.650000", "0.800000", "1.000000")
    block = _paint_named(block, "Colour", red, green, blue)
    costs = "\n".join(
        _requirement(item_index, item.item_id, str(item.amount), item.kind)
        for item_index, item in enumerate(gear.recipe)
    )
    block = _replace_children(block, "Requirements", costs)
    if 'name="AltRequirements"' in block:
        block = _replace_children(block, "AltRequirements", "")
    if 'name="WikiCategory"' in block:
        block = _set_enum(block, "WikiCategory", "Crafting" if gear.craftable else "Tech")
    for name in ("RecipeCost", "DefaultCraftAmount", "CraftAmountStepSize", "CraftAmountMultiplier"):
        block = _set_if(block, name, "1" if name != "RecipeCost" else "0")
    for name in ("SpaceStationMarkup", "LowPriceMod", "HighPriceMod", "BuyBaseMarkup", "BuyMarkupMod"):
        block = _set_if(block, name, "1.000000")
    for name in ("DeploysInto", "GiveRewardOnSpecialPurchase", "Hint"):
        if f'name="{name}"' in block:
            block = _set_text(block, name, "")
    if 'name="GroupID"' in block:
        block = _set_text(block, "GroupID", GROUP_ID)
    return block


def patch_product_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcProductData")
    missing = [gear for gear in visible(ready) if gear.product_id and gear.product_id not in known]
    if not missing:
        return text
    source = _template(text, "GcProductData", ("CASING",))
    clones = [_fill_product(source, gear, nxt + offset) for offset, gear in enumerate(missing)]
    return _append_blocks(text, "GcProductData", clones)


def _fill_tech(source: str, gear: Gear, index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, gear.tech_id)
    block = _set_text(block, "Name", gear.name_id)
    block = _set_text(block, "NameLower", gear.lower_id)
    block = _set_text(block, "Subtitle", gear.sub_id)
    block = _set_text(block, "Description", gear.desc_id)
    block = _set_enum(block, "Category", "Weapon", "TechnologyCategory")
    block = _set_attr(block, "Core", "false")
    block = _set_attr(block, "Teach", "true")
    block = _set_attr(block, "Chargeable", "true" if gear.chargeable else "false")
    block = _set_attr(block, "Upgrade", "true" if gear.kind == "upgrade" else "false")
    block = _set_attr(block, "Procedural", "false")
    block = _set_attr(block, "PrimaryItem", "false")
    block = _set_attr(block, "BaseValue", str(gear.price))
    block = _set_attr(block, "RequiredLevel", str(max(gear.level, 1)))
    block = _set_attr(block, "ChargeAmount", str(gear.charge_pool if gear.chargeable else 0))
    block = _set_attr(block, "UsesAmmo", "false")
    block = _set_enum(block, "BaseStat", gear.base_stat, "StatsType")
    block = _set_enum(block, "Rarity", TECH_RARITY[gear.grade], "TechnologyRarity")
    if 'name="TechShopRarity"' in block:
        block = _set_enum(block, "TechShopRarity", TECH_RARITY[gear.grade], "TechnologyRarity")
    if 'name="DispensingRace"' in block:
        block = _set_enum(block, "DispensingRace", "None", "AlienRace")
    block = _set_if(block, "WikiEnabled", "true")
    block = _set_if(block, "FragmentCost", "0")
    block = _set_if(block, "RequiredRank", "0")
    block = _set_if(block, "BuildFullyCharged", "true" if gear.chargeable else "false")
    block = _set_if(block, "ChargeMultiplier", "1.000000")
    block = _set_if(block, "ExclusivePrimaryStat", "false")
    block = _set_if(block, "BrokenSlotTech", "false")
    block = _set_if(block, "IsTemplate", "false")
    block = _set_if(block, "NeverPinnable", "false")
    block = _set_if(block, "RepairTech", "false")
    if gear.chargeable:
        if 'name="ChargeType"' not in block or 'name="ChargeBy"' not in block:
            raise SystemExit("weapon patch could not find ChargeType and ChargeBy")
        element = ELEMENTS[gear.element_key]
        block = _set_enum(block, "ChargeType", element.category, "SubstanceCategory")
        block = _set_string_list(block, "ChargeBy", [element.fuel_id])
    elif 'name="ChargeBy"' in block:
        block = _set_string_list(block, "ChargeBy", [])
    if 'name="AmmoId"' in block:
        block = _set_text(block, "AmmoId", "")
    for name, value in (("ParentTechId", gear.required_tech), ("RequiredTech", gear.required_tech)):
        if f'name="{name}"' not in block:
            if value:
                raise SystemExit(f"weapon patch could not find {name}")
            continue
        block = _set_text(block, name, value)
    if 'name="Group"' in block:
        block = _set_text(block, "Group", GROUP_ID)
    if gear.element_key:
        red, green, blue = ELEMENTS[gear.element_key].colour
        block = _paint_named(block, "Colour", red, green, blue)
    stats = "\n".join(_stat(item_index, stat, bonus) for item_index, (stat, bonus) in enumerate(gear.stats))
    block = _replace_children(block, "StatBonuses", stats)
    block = _replace_children(block, "Requirements", "")
    block = _set_outside(block, "StatBonuses", "Level", str(max(gear.level, 1)))
    return block


def patch_technology_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcTechnology")
    missing = [gear for gear in visible(ready) if gear.tech_id and gear.tech_id not in known]
    if not missing:
        return text
    source = _template(text, "GcTechnology", ("BOLT", "LASER", "ENERGY"))
    clones = [_fill_tech(source, gear, nxt + offset) for offset, gear in enumerate(missing)]
    return _append_blocks(text, "GcTechnology", clones)


def _refiner_ingredient(index: int, item) -> str:
    return "\n".join(
        [
            f'<Property name="Ingredients" value="GcRefinerRecipeElement" _index="{index}">',
            f'\t<Property name="Id" value="{item.item_id}" />',
            '\t<Property name="Type" value="GcInventoryType">',
            f'\t\t<Property name="InventoryType" value="{item.kind}" />',
            "\t</Property>",
            f'\t<Property name="Amount" value="{item.amount}" />',
            "</Property>",
        ]
    )


def _fill_recipe(source: str, gear: Gear, index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, gear.recipe_id)
    if 'name="RecipeType"' in block:
        block = _set_text(block, "RecipeType", "RECIPE_PRODUCT")
    if 'name="RecipeName"' in block:
        block = _set_text(block, "RecipeName", gear.name_id)
    block = _set_attr(block, "TimeToMake", f6(gear.time_to_make))
    block = _set_attr(block, "Cooking", "false")
    result = _first_named(block, "Result")
    updated = _set_text(result, "Id", gear.product_id)
    updated = _set_attr(updated, "Amount", "1")
    updated = _set_enum(updated, "Type", "Product", "InventoryType")
    block = block.replace(result, updated, 1)
    ingredients = "\n".join(_refiner_ingredient(item_index, item) for item_index, item in enumerate(gear.recipe))
    block = _replace_children(block, "Ingredients", ingredients)
    return block


def patch_recipe_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcRefinerRecipe")
    missing = [gear for gear in visible(ready) if gear.recipe_id and gear.recipe and gear.recipe_id not in known]
    if not missing:
        return text
    source = _template(text, "GcRefinerRecipe")
    clones = [_fill_recipe(source, gear, nxt + offset) for offset, gear in enumerate(missing)]
    return _append_blocks(text, "GcRefinerRecipe", clones)


def _money_reward(index: int, amount: int) -> str:
    return _simple_reward(
        index,
        "GcRewardMoney",
        [
            f'<Property name="AmountMin" value="{amount}" />',
            f'<Property name="AmountMax" value="{amount}" />',
            '<Property name="RoundNumber" value="false" />',
            '<Property name="Currency" value="GcCurrency">',
            '\t<Property name="Currency" value="Units" />',
            "</Property>",
        ],
    )


def _install_reward(index: int, tech_id: str) -> str:
    return _simple_reward(
        index,
        "GcRewardInstallTech",
        [
            f'<Property name="TechId" value="{tech_id}" />',
            '<Property name="ReplaceExistingTech" value="" />',
            '<Property name="InventoryToInstallIn" value="Weapon" />',
            '<Property name="SeedOffset" value="0" />',
            '<Property name="InstallBroken" value="false" />',
            '<Property name="Silent" value="false" />',
        ],
    )


def _choice_entry(index: int, reward_id: str, items: list[str], choice: str) -> str:
    body = "\n".join(items)
    return "\n".join(
        [
            f'<Property name="GenericTable" value="GcGenericRewardTableEntry" _index="{index}" _id="{reward_id}">',
            f'\t<Property name="Id" value="{reward_id}" />',
            '\t<Property name="List" value="GcRewardTableItemList">',
            f'\t\t<Property name="RewardChoice" value="{choice}" />',
            '\t\t<Property name="OverrideZeroSeed" value="false" />',
            '\t\t<Property name="UseInventoryChoiceOverride" value="false" />',
            '\t\t<Property name="IncrementStat" value="" />',
            '\t\t<Property name="List">',
            body,
            "\t\t</Property>",
            "\t</Property>",
            "</Property>",
        ]
    )


def _append_inner_list(block: str, payload: str) -> str:
    outer = _first_named(block, "List")
    open_end = outer.find(">") + 1
    inner = _first_named(outer[open_end:], "List")
    if inner.rstrip().endswith("/>"):
        rebuilt = inner.rstrip()[:-2].rstrip() + ">\n" + payload + "\n</Property>"
    else:
        close = inner.rfind("</Property>")
        rebuilt = inner[:close] + payload + "\n" + inner[close:]
    return block.replace(inner, rebuilt, 1)


def _hook_planet_crates(text: str) -> str:
    for reward_id in PLANET_REWARD_IDS:
        if not _present(text, "GcGenericRewardTableEntry", reward_id):
            continue
        block = _record(text, "GcGenericRewardTableEntry", reward_id)
        if CRATE_ID in block:
            continue
        existing = len(_exact_spans(block, "GcRewardTableItem"))
        hooked = _set_attr(_product_reward(existing, CRATE_ID, "1"), "PercentageChance", "10.000000")
        text = text.replace(block, _append_inner_list(block, hooked), 1)
    return text


def patch_reward_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcGenericRewardTableEntry")
    entries: list[str] = []
    cursor = nxt
    for gear in visible(ready):
        if gear.buy_reward_id and gear.buy_reward_id not in known:
            entries.append(
                _reward_entry(
                    cursor,
                    gear.buy_reward_id,
                    [_money_reward(0, -gear.price), _product_reward(1, gear.product_id, "1")],
                )
            )
            cursor += 1
        if gear.sell_reward_id and gear.sell_reward_id not in known:
            entries.append(_reward_entry(cursor, gear.sell_reward_id, [_money_reward(0, gear.buyback_units())]))
            cursor += 1
        if gear.tech_id and gear.use_reward_id and gear.use_reward_id not in known:
            entries.append(_reward_entry(cursor, gear.use_reward_id, [_install_reward(0, gear.tech_id)]))
            cursor += 1
    if PLANET_REWARD not in known:
        upgrades = [gear for gear in visible(ready) if gear.kind == "upgrade"]
        grants = [_product_reward(index, gear.product_id, "1") for index, gear in enumerate(upgrades)]
        entries.append(_choice_entry(cursor, PLANET_REWARD, grants, "SelectAlways"))
    if entries:
        if not _exact_spans(text, "GcGenericRewardTableEntry"):
            raise SystemExit("weapon patch could not find a reward entry to follow")
        text = _append_blocks(text, "GcGenericRewardTableEntry", entries)
    text = _refresh_planet_reward(text, ready)
    return _hook_planet_crates(text)


def _refresh_planet_reward(text: str, ready: bool) -> str:
    """A crate written before the dragon parts existed does not list ultimate upgrades."""
    if not ready or not _present(text, "GcGenericRewardTableEntry", PLANET_REWARD):
        return text
    block = _record(text, "GcGenericRewardTableEntry", PLANET_REWARD)
    if "NHX_Z" in block:
        return text
    upgrades = [gear for gear in visible(True) if gear.kind == "upgrade"]
    grants = [_product_reward(index, gear.product_id, "1") for index, gear in enumerate(upgrades)]
    match = re.search(r'_index="(\d+)"', block)
    index = int(match.group(1)) if match else 0
    return text.replace(block, _choice_entry(index, PLANET_REWARD, grants, "SelectAlways"), 1)


def _fill_consumable(source: str, gear: Gear, index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, gear.product_id)
    block = _set_text(block, "RewardID", gear.use_reward_id)
    block = _set_text(block, "ButtonLocID", "NH_WOPEN" if gear.kind == "crate" else "NH_WINSTALL")
    if 'name="ButtonSubLocID"' in block:
        block = _set_text(block, "ButtonSubLocID", "")
    block = _set_attr(block, "CloseInventoryWhenUsed", "true")
    block = _set_attr(block, "DestroyItemWhenConsumed", "true")
    if 'name="RequiresMissionActive"' in block:
        block = _set_text(block, "RequiresMissionActive", "")
    if 'name="TutorialRewardID"' in block:
        block = _set_text(block, "TutorialRewardID", "")
    return block


def patch_consumable_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcConsumableItem")
    missing = [
        gear
        for gear in visible(ready)
        if gear.product_id and gear.use_reward_id and gear.product_id not in known and (gear.tech_id or gear.kind == "crate")
    ]
    if not missing:
        return text
    source = _template(text, "GcConsumableItem")
    clones = [_fill_consumable(source, gear, nxt + offset) for offset, gear in enumerate(missing)]
    return _append_blocks(text, "GcConsumableItem", clones)


def _fill_projectile(source: str, gear: Gear, index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, gear.projectile_id)
    block = _set_attr(block, "DefaultDamage", str(gear.damage))
    block = _set_attr(block, "DefaultSpeed", f6(gear.speed))
    block = _set_attr(block, "Life", f6(gear.life()))
    block = _set_attr(block, "DefaultBounces", str(gear.bounces))
    block = _set_attr(block, "PhysicsPush", f6(gear.knockback))
    block = _set_attr(block, "RagdollPush", f6(gear.knockback))
    block = _set_attr(block, "DroneImpulse", f6(gear.knockback))
    block = _set_attr(block, "CriticalHitModifier", f6(gear.crit))
    block = _set_attr(block, "Gravity", f6(gear.gravity))
    block = _set_attr(block, "Radius", f6(gear.radius))
    block = _set_attr(block, "Scale", "1.000000")
    block = _set_attr(block, "BounceDamping", "0.200000" if gear.bounces else "0.000000")
    block = _set_attr(block, "BounceMaxSpeed", f6(gear.speed if gear.bounces else 0))
    block = _set_attr(block, "BounceFinalStopTime", "0.500000" if gear.bounces else "0.000000")
    block = _set_attr(block, "HitOnBounce", "true" if gear.bounces else "false")
    block = _set_attr(block, "HomingDelay", "0.150000" if gear.homing else "0.000000")
    block = _set_attr(block, "HomingDuration", f6(gear.life() if gear.homing else 0))
    block = _set_attr(block, "PiercingDamagePercentage", "0.250000" if gear.piercing else "0.000000")
    block = _set_enum(block, "Class", "Player", "Class")
    block = _set_enum(block, "DamageType", ELEMENTS[gear.element_key].damage, "DamageType")
    block = _set_enum(block, "BehaviourFlags", "Homing" if gear.homing else "None", "BehaviourFlags")
    red, green, blue = ELEMENTS[gear.element_key].colour
    block = _paint_named(block, "Colour", red, green, blue)
    block = _paint_named(block, "LightColour", red, green, blue)
    block = _set_if(block, "ExtraPlayerDamage", "0.000000")
    block = _set_if(block, "ApplyCombatLevelMultipliers", "true")
    block = _set_if(block, "IsAutonomous", "false")
    block = _set_if(block, "UseCustomBulletData", "false")
    block = _set_if(block, "OverrideLightColour", "true")
    if gear.homing:
        block = _set_if(block, "MaxHomingAcceleration", "12.000000")
    return block


def patch_projectile_table(text: str, ready: bool) -> str:
    known, nxt = _known(text, "GcProjectileData")
    missing = [gear for gear in visible(ready) if gear.projectile_id and gear.projectile_id not in known]
    if not missing:
        return text
    source = _template(text, "GcProjectileData")
    clones = [_fill_projectile(source, gear, nxt + offset) for offset, gear in enumerate(missing)]
    return _append_blocks(text, "GcProjectileData", clones)


def _option_from(
    template: str,
    index: int,
    name: str,
    nxt: str,
    cost: str,
    rewards: list[str],
    display_cost: bool,
) -> str:
    block = _reindex(template, index)
    block = _set_text(block, "Name", name)
    block = _set_text(block, "Text", "")
    block = _set_text(block, "NextInteraction", nxt)
    block = _set_text(block, "Cost", cost)
    block = _set_string_list(block, "Rewards", rewards)
    block = _set_attr(block, "DisplayCost", "true" if display_cost else "false")
    block = _set_attr(block, "KeepOpen", "false")
    block = _set_attr(block, "MarkInteractionComplete", "false")
    block = _set_attr(block, "IsAlien", "false")
    if 'name="TitleOverride"' in block:
        block = _set_text(block, "TitleOverride", "")
    if 'name="SkipStraightToOptionsOnNextPuzzle"' in block:
        block = _set_attr(block, "SkipStraightToOptionsOnNextPuzzle", "false")
    if 'name="SelectedOnBackOut"' in block:
        block = _set_attr(block, "SelectedOnBackOut", "false")
    return block


def _fill_puzzle(source: str, puzzle_id: str, title: str, text_id: str, options: list[str], index: int) -> str:
    block = _reindex(source, index)
    block = _set_id(block, puzzle_id)
    block = _set_text(block, "Title", title)
    block = _set_text(block, "Text", text_id)
    if 'name="TextAlien"' in block:
        block = _set_text(block, "TextAlien", text_id)
    block = _set_enum(block, "Type", DEALER_INTERACTION, "InteractionType")
    if 'name="Category"' in block:
        block = _set_enum(block, "Category", "Default", "AlienPuzzleCategory")
    if 'name="Race"' in block:
        block = _set_enum(block, "Race", "None", "AlienRace")
    for name, value in (
        ("TranslateAlienText", "false"),
        ("TranslationBrackets", "false"),
        ("ProgressiveDialogue", "false"),
        ("RadialInteraction", "false"),
        ("AllowNoOptions", "false"),
    ):
        block = _set_if(block, name, value)
    block = _set_if(block, "MinProgressionForSelection", "0")
    if 'name="RequiresScanEvent"' in block:
        block = _set_text(block, "RequiresScanEvent", "")
    block = _replace_children(block, "Options", "\n".join(options))
    return block


def _puzzle_options(template: str) -> str:
    spans = _exact_spans(template, "GcAlienPuzzleOption")
    if not spans:
        raise SystemExit("weapon patch could not find a puzzle option to copy")
    return spans[0][2]


def _back(option: str, index: int, nxt: str) -> str:
    return _option_from(option, index, "NH_WBACK", nxt, "", [], False)


def _class_rows(ready: bool, kind: str, class_key: str) -> list[Gear]:
    return [gear for gear in by_kind(ready, kind) if gear.weapon_class == class_key]


def _families(rows: list[Gear]) -> list[tuple[str, list[Gear]]]:
    grouped: dict[str, list[Gear]] = {}
    order: list[str] = []
    for gear in rows:
        if gear.family not in grouped:
            order.append(gear.family)
            grouped[gear.family] = []
        grouped[gear.family].append(gear)
    return [(family, grouped[family]) for family in order]


def _module_pages(
    option: str,
    gear: Gear,
    back_buy: str,
    back_sell: str,
    ready: bool,
) -> list[tuple[str, str, str, list[str]]]:
    owned = [item for item in by_kind(ready, "upgrade") if item.parent_key == gear.key]
    lines = [
        _option_from(option, index, item.buy_option_id, "", "", [item.buy_reward_id], False)
        for index, item in enumerate(owned)
    ]
    lines.append(_back(option, len(lines), back_buy))
    sold = [
        _option_from(option, index, item.sell_option_id, "", item.product_id, [item.sell_reward_id], True)
        for index, item in enumerate(owned)
    ]
    sold.append(_back(option, len(sold), back_sell))
    return [
        (gear.upgrade_puzzle, gear.name_id, "NH_WUP_TEXT", lines),
        (gear.sell_upgrade_puzzle, gear.name_id, "NH_WSELL_TEXT", sold),
    ]


def _ultimate_pages(option: str, info) -> list[tuple[str, str, str, list[str]]]:
    code = info.code
    pages: list[tuple[str, str, str, list[str]]] = []
    ult_buy: list[str] = []
    ult_sell: list[str] = []
    ult_pick: list[str] = []
    ult_sell_pick: list[str] = []
    for family, tiers in _families(_class_rows(True, "ultimate", info.key)):
        ult_buy.append(_option_from(option, len(ult_buy), f"NH_WFZ_{family}", f"NH_WZT_{family}", "", [], False))
        ult_sell.append(_option_from(option, len(ult_sell), f"NH_WFZ_{family}", f"NH_WZTS_{family}", "", [], False))
        ult_pick.append(_option_from(option, len(ult_pick), f"NH_WFZ_{family}", f"NH_WUZT_{family}", "", [], False))
        ult_sell_pick.append(_option_from(option, len(ult_sell_pick), f"NH_WFZ_{family}", f"NH_WSZT_{family}", "", [], False))
        tier_buy = [
            _option_from(option, index, gear.buy_option_id, "", "", [gear.buy_reward_id], False)
            for index, gear in enumerate(tiers)
        ]
        tier_buy.append(_back(option, len(tier_buy), f"NH_WZ_{code}"))
        pages.append((f"NH_WZT_{family}", f"NH_WFZ_{family}", "NH_WTIER_TEXT", tier_buy))
        tier_sell = [
            _option_from(option, index, gear.sell_option_id, "", gear.product_id, [gear.sell_reward_id], True)
            for index, gear in enumerate(tiers)
        ]
        tier_sell.append(_back(option, len(tier_sell), f"NH_WZS_{code}"))
        pages.append((f"NH_WZTS_{family}", f"NH_WFZ_{family}", "NH_WTIER_TEXT", tier_sell))
        up_tiers = [
            _option_from(option, index, gear.name_id, gear.upgrade_puzzle, "", [], False)
            for index, gear in enumerate(tiers)
        ]
        up_tiers.append(_back(option, len(up_tiers), f"NH_WUZ_{code}"))
        pages.append((f"NH_WUZT_{family}", "NH_WUP_TITLE", "NH_WTIER_TEXT", up_tiers))
        up_sell = [
            _option_from(option, index, gear.name_id, gear.sell_upgrade_puzzle, "", [], False)
            for index, gear in enumerate(tiers)
        ]
        up_sell.append(_back(option, len(up_sell), f"NH_WSZ_{code}"))
        pages.append((f"NH_WSZT_{family}", "NH_WUP_TITLE", "NH_WSELL_TEXT", up_sell))
        for gear in tiers:
            pages.extend(_module_pages(option, gear, f"NH_WUZT_{family}", f"NH_WSZT_{family}", True))
    ult_buy.append(_option_from(option, len(ult_buy), "NH_WUP_OPT", f"NH_WUZ_{code}", "", [], False))
    ult_buy.append(_back(option, len(ult_buy), f"NH_WB_{code}"))
    pages.append((f"NH_WZ_{code}", "NH_WULT_TITLE", "NH_WULT_TEXT", ult_buy))
    ult_sell.append(_option_from(option, len(ult_sell), "NH_WUP_OPT", f"NH_WSZ_{code}", "", [], False))
    ult_sell.append(_back(option, len(ult_sell), f"NH_WS_{code}"))
    pages.append((f"NH_WZS_{code}", "NH_WULT_TITLE", "NH_WULT_TEXT", ult_sell))
    ult_pick.append(_back(option, len(ult_pick), f"NH_WZ_{code}"))
    pages.append((f"NH_WUZ_{code}", "NH_WUP_TITLE", "NH_WUP_TEXT", ult_pick))
    ult_sell_pick.append(_back(option, len(ult_sell_pick), f"NH_WZS_{code}"))
    pages.append((f"NH_WSZ_{code}", "NH_WUP_TITLE", "NH_WSELL_TEXT", ult_sell_pick))
    return pages


def _splice_option(text: str, puzzle_id: str, option: str, name: str, nxt: str) -> str:
    block = _record(text, "GcAlienPuzzleEntry", puzzle_id)
    existing = [item[2] for item in _exact_spans(_first_named(block, "Options"), "GcAlienPuzzleOption")]
    made = _option_from(option, len(existing), name, nxt, "", [], False)
    updated = _replace_children(block, "Options", "\n".join([*existing, made]))
    return text.replace(block, updated, 1)


def _graft_ultimates(text: str) -> str:
    """The dealer was written before the dragon parts. Add the ultimate shelves."""
    source = _record(text, "GcAlienPuzzleEntry", DEALER_PUZZLE)
    option = _puzzle_options(source)
    pages: list[tuple[str, str, str, list[str]]] = []
    for info in CLASSES.values():
        text = _splice_option(text, f"NH_WB_{info.code}", option, "NH_WULT_OPT", f"NH_WZ_{info.code}")
        text = _splice_option(text, f"NH_WS_{info.code}", option, "NH_WULT_SELL", f"NH_WZS_{info.code}")
        pages.extend(_ultimate_pages(option, info))
    dealer = _record(text, "GcAlienPuzzleEntry", DEALER_PUZZLE)
    updated = _set_text(dealer, "Text", "NH_WDEALER_DRACO")
    if 'name="TextAlien"' in updated:
        updated = _set_text(updated, "TextAlien", "NH_WDEALER_DRACO")
    text = text.replace(dealer, updated, 1)
    known, nxt = _known(text, "GcAlienPuzzleEntry")
    missing = [page for page in pages if page[0] not in known]
    clones = [
        _fill_puzzle(source, puzzle_id, title, text_id, choices, nxt + index)
        for index, (puzzle_id, title, text_id, choices) in enumerate(missing)
    ]
    if not clones:
        return text
    return _append_blocks(text, "GcAlienPuzzleEntry", clones)


def patch_puzzle_table(text: str, ready: bool) -> str:
    if _present(text, "GcAlienPuzzleEntry", DEALER_PUZZLE):
        if not ready or _present(text, "GcAlienPuzzleEntry", "NH_WZ_S"):
            return text
        return _graft_ultimates(text)
    source = _template(text, "GcAlienPuzzleEntry")
    option = _puzzle_options(source)
    pages: list[tuple[str, str, str, list[str]]] = []
    buy_root: list[str] = []
    sell_root: list[str] = []
    for info in CLASSES.values():
        code = info.code
        weapons = _class_rows(ready, "weapon", info.key)
        buy_lines = []
        sell_lines = []
        pick = []
        sell_pick = []
        for family, tiers in _families(weapons):
            buy_lines.append(_option_from(option, len(buy_lines), f"NH_WF_{family}", f"NH_WT_{family}", "", [], False))
            sell_lines.append(_option_from(option, len(sell_lines), f"NH_WF_{family}", f"NH_WTS_{family}", "", [], False))
            pick.append(_option_from(option, len(pick), f"NH_WF_{family}", f"NH_WUT_{family}", "", [], False))
            sell_pick.append(_option_from(option, len(sell_pick), f"NH_WF_{family}", f"NH_WUST_{family}", "", [], False))
            tier_buy = [
                _option_from(option, index, gear.buy_option_id, "", "", [gear.buy_reward_id], False)
                for index, gear in enumerate(tiers)
            ]
            tier_buy.append(_back(option, len(tier_buy), f"NH_WB_{code}"))
            pages.append((f"NH_WT_{family}", f"NH_WF_{family}", "NH_WTIER_TEXT", tier_buy))
            tier_sell = [
                _option_from(option, index, gear.sell_option_id, "", gear.product_id, [gear.sell_reward_id], True)
                for index, gear in enumerate(tiers)
            ]
            tier_sell.append(_back(option, len(tier_sell), f"NH_WS_{code}"))
            pages.append((f"NH_WTS_{family}", f"NH_WF_{family}", "NH_WTIER_TEXT", tier_sell))
            up_tiers = [
                _option_from(option, index, gear.name_id, gear.upgrade_puzzle, "", [], False)
                for index, gear in enumerate(tiers)
            ]
            up_tiers.append(_back(option, len(up_tiers), f"NH_WU_{code}"))
            pages.append((f"NH_WUT_{family}", "NH_WUP_TITLE", "NH_WTIER_TEXT", up_tiers))
            up_sell = [
                _option_from(option, index, gear.name_id, gear.sell_upgrade_puzzle, "", [], False)
                for index, gear in enumerate(tiers)
            ]
            up_sell.append(_back(option, len(up_sell), f"NH_WSU_{code}"))
            pages.append((f"NH_WUST_{family}", "NH_WUP_TITLE", "NH_WTIER_TEXT", up_sell))
            for gear in tiers:
                pages.extend(_module_pages(option, gear, f"NH_WUT_{family}", f"NH_WUST_{family}", ready))
        buy_lines.append(_option_from(option, len(buy_lines), "NH_WUP_OPT", f"NH_WU_{code}", "", [], False))
        if ready:
            buy_lines.append(_option_from(option, len(buy_lines), "NH_WULT_OPT", f"NH_WZ_{code}", "", [], False))
        buy_lines.append(_back(option, len(buy_lines), DEALER_BUY))
        pages.append((f"NH_WB_{code}", f"NH_WC_{code}", "NH_WBUY_TEXT", buy_lines))
        sell_lines.append(_option_from(option, len(sell_lines), "NH_WUP_OPT", f"NH_WSU_{code}", "", [], False))
        if ready:
            sell_lines.append(_option_from(option, len(sell_lines), "NH_WULT_SELL", f"NH_WZS_{code}", "", [], False))
        sell_lines.append(_back(option, len(sell_lines), DEALER_SELL))
        pages.append((f"NH_WS_{code}", f"NH_WC_{code}", "NH_WSELL_TEXT", sell_lines))
        pick.append(_back(option, len(pick), f"NH_WB_{code}"))
        pages.append((f"NH_WU_{code}", "NH_WUP_TITLE", "NH_WUP_TEXT", pick))
        sell_pick.append(_back(option, len(sell_pick), f"NH_WS_{code}"))
        pages.append((f"NH_WSU_{code}", "NH_WUP_TITLE", "NH_WUP_TEXT", sell_pick))
        if ready:
            pages.extend(_ultimate_pages(option, info))
        buy_root.append(_option_from(option, len(buy_root), f"NH_WC_{code}", f"NH_WB_{code}", "", [], False))
        sell_root.append(_option_from(option, len(sell_root), f"NH_WC_{code}", f"NH_WS_{code}", "", [], False))
    crate = next(gear for gear in visible(ready) if gear.kind == "crate")
    sell_root.append(
        _option_from(option, len(sell_root), crate.sell_option_id, "", crate.product_id, [crate.sell_reward_id], True)
    )
    buy_root.append(_back(option, len(buy_root), DEALER_PUZZLE))
    sell_root.append(_back(option, len(sell_root), DEALER_PUZZLE))
    greeting = "NH_WDEALER_DRACO" if ready else "NH_WDEALER_TEXT"
    root = [
        _option_from(option, 0, "NH_WBUY_OPT", DEALER_BUY, "", [], False),
        _option_from(option, 1, "NH_WSELL_OPT", DEALER_SELL, "", [], False),
        _option_from(option, 2, "NH_WLEAVE", "", "", [], False),
    ]
    pages.extend(
        [
            (DEALER_PUZZLE, "NH_WDEALER_TITLE", greeting, root),
            (DEALER_BUY, "NH_WBUY_TITLE", "NH_WBUY_TEXT", buy_root),
            (DEALER_SELL, "NH_WSELL_TITLE", "NH_WSELL_TEXT", sell_root),
        ]
    )
    nxt = _known(text, "GcAlienPuzzleEntry")[1]
    clones = [
        _fill_puzzle(source, puzzle_id, title, text_id, choices, nxt + index)
        for index, (puzzle_id, title, text_id, choices) in enumerate(pages)
    ]
    return _append_blocks(text, "GcAlienPuzzleEntry", clones)


def _station_template(text: str) -> str:
    spans = _exact_spans(text, "GcNPCPlacementInfo")
    if not spans:
        raise SystemExit("weapon patch could not find an NPC placement")
    shops: list[str] = []
    for _start, _end, block in spans:
        if _text_of(block, "ForceInteraction") == DEALER_PUZZLE:
            continue
        rule = (_text_of(block, "PlacementRuleId") or "").upper()
        if "ABANDON" in rule:
            continue
        if "STATION" in rule:
            return block
        if (_text_of(block, "SpawnInAbandoned") or "").lower() == "true":
            continue
        if "SHOP" in rule or rule.startswith("TECHSHOP"):
            shops.append(block)
    for block in shops:
        if (_text_of(block, "PlacementRuleId") or "").upper() == "TECHSHOP_WEAP":
            return block
    if shops:
        return shops[0]
    raise SystemExit("weapon patch could not find a lived-in station placement")


def patch_npc_table(text: str) -> str:
    for _start, _end, block in _exact_spans(text, "GcNPCPlacementInfo"):
        if _text_of(block, "ForceInteraction") == DEALER_PUZZLE:
            return text
    source = _station_template(text)
    block = _reindex(source, _next_index(text, "GcNPCPlacementInfo"))
    for name in ("SpawnChance", "FractionOfNodesActive"):
        if f'name="{name}"' not in block:
            raise SystemExit(f"weapon patch could not find {name} on the station NPC")
        block = _set_attr(block, name, f6(DEALER_SPAWN_CHANCE))
    for name in ("MustPlace", "SpawnInAbandoned"):
        if f'name="{name}"' not in block:
            raise SystemExit(f"weapon patch could not find {name} on the station NPC")
        block = _set_attr(block, name, "false")
    if 'name="ForceInteraction"' not in block:
        raise SystemExit("weapon patch could not find ForceInteraction on the station NPC")
    block = _set_text(block, "ForceInteraction", DEALER_PUZZLE)
    if 'name="InteractionOverride"' not in block:
        raise SystemExit("weapon patch could not find InteractionOverride on the station NPC")
    block = _set_enum(block, "InteractionOverride", DEALER_INTERACTION, "InteractionType")
    block = _set_if(block, "PlaceAtLeastOne", "false")
    block = _set_if(block, "DisableInteraction", "false")
    block = _set_if(block, "SpawnMoving", "false")
    block = _set_if(block, "SpawnAnyMajorRace", "true")
    block = _set_if(block, "OnlyUsePuzzleOverridesIfPlayerOwned", "false")
    block = _set_if(block, "MaxNodesActivated", "1")
    return _append_blocks(text, "GcNPCPlacementInfo", [block])


def _one(root: Path, relatives: tuple[Path, ...]) -> Path:
    expanded: list[Path] = []
    for relative in relatives:
        expanded.append(relative)
        if relative.suffix.lower() == ".mxml":
            expanded.append(relative.with_suffix(".EXML"))
    for relative in expanded:
        found = _find(root, relative)
        if found is not None and found.is_file():
            return found
    names = ", ".join(str(item) for item in relatives)
    raise SystemExit(f"weapon patch missing {names}")


def patch_unpacked_tree(root: Path) -> list[Path]:
    """Patch decompiled vanilla files in place. Do not commit those files."""
    assert_catalog()
    product_path = _one(root, _PRODUCTS)
    ready = dragons_are_cool_ready(product_path.read_text(encoding="utf-8"))
    jobs = (
        (product_path, lambda text: patch_product_table(text, ready)),
        (_one(root, _TECH), lambda text: patch_technology_table(text, ready)),
        (_one(root, _RECIPES), lambda text: patch_recipe_table(text, ready)),
        (_one(root, _REWARDS), lambda text: patch_reward_table(text, ready)),
        (_one(root, _CONSUMABLES), lambda text: patch_consumable_table(text, ready)),
        (_one(root, _PROJECTILES), lambda text: patch_projectile_table(text, ready)),
        (_one(root, _PUZZLES), lambda text: patch_puzzle_table(text, ready)),
        (_one(root, _NPCS), patch_npc_table),
    )
    written: list[Path] = []
    for path, patcher in jobs:
        updated = patcher(path.read_text(encoding="utf-8"))
        if _write_if_changed(path, updated):
            written.append(path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Patch unpacked No Man's Sky files with the sci-fi weapons.")
    parser.add_argument("root", help="Folder of decompiled MXML, the one that contains METADATA")
    args = parser.parse_args()
    for path in patch_unpacked_tree(Path(args.root)):
        print(path)


assert_catalog()


if __name__ == "__main__":
    main()
