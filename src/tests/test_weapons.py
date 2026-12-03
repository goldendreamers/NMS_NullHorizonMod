"""Sci-fi weapons: catalogue, charge, dragon ultimates, dealer, and clips."""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.lang import localised  # noqa: E402
from null_horizon.lang.weapons import (  # noqa: E402
    EXTRA,
    english_rows,
    merge_loctable,
)
from null_horizon.weapon_anims import extract_clip, parse_glb  # noqa: E402
from null_horizon.weapon_catalog import (  # noqa: E402
    ALL_GEAR,
    CLASSES,
    ELEMENTS,
    visible,
)
from null_horizon.weapons import (  # noqa: E402
    ANIMATION_DIR,
    DEALER_PUZZLE,
    DEALER_SPAWN_CHANCE,
    _record,
    assert_catalog,
    dealer_from_roll,
    dragons_are_cool_ready,
    patch_unpacked_tree,
)


def _wrap(body: str) -> str:
    return f'<?xml version="1.0" encoding="utf-8"?>\n<Data>\n<Property name="Table">\n{body}\n</Property>\n</Data>\n'


def _product(index: str, item_id: str, name: str, price: str) -> str:
    return f'''<Property name="Table" value="GcProductData" _index="{index}">
  <Property name="ID" value="{item_id}" />
  <Property name="Name" value="NMSString0x80"><Property name="Value" value="{name}" /></Property>
  <Property name="NameLower" value="NMSString0x80"><Property name="Value" value="{name}" /></Property>
  <Property name="Subtitle" value="NMSString0x80"><Property name="Value" value="SUB" /></Property>
  <Property name="Description" value="VariableSizeString"><Property name="Value" value="DESC" /></Property>
  <Property name="Requirements">
    <Property name="Requirements" value="GcTechnologyRequirement" _index="0">
      <Property name="ID" value="FUEL1" />
      <Property name="Type" value="GcInventoryType"><Property name="InventoryType" value="Substance" /></Property>
      <Property name="Amount" value="1" />
    </Property>
  </Property>
  <Property name="Type" value="GcProductCategory"><Property name="ProductCategory" value="Component" /></Property>
  <Property name="Rarity" value="GcRarity"><Property name="Rarity" value="Common" /></Property>
  <Property name="TradeCategory" value="GcTradeCategory"><Property name="TradeCategory" value="None" /></Property>
  <Property name="BaseValue" value="{price}" />
  <Property name="Level" value="1" />
  <Property name="Consumable" value="false" />
  <Property name="IsCraftable" value="false" />
  <Property name="GoodForSelling" value="false" />
  <Property name="StackMultiplier" value="1" />
  <Property name="EconomyInfluenceMultiplier" value="0.000000" />
  <Property name="CanSendToOtherPlayers" value="true" />
  <Property name="Colour"><Property name="R" value="1" /><Property name="G" value="1" /><Property name="B" value="1" /></Property>
  <Property name="WikiCategory" value="Tech" />
  <Property name="GroupID" value="NMSString0x10"><Property name="Value" value="OLD" /></Property>
  <Property name="RecipeCost" value="0" />
  <Property name="DefaultCraftAmount" value="1" />
  <Property name="CraftAmountStepSize" value="1" />
  <Property name="CraftAmountMultiplier" value="1" />
  <Property name="SpaceStationMarkup" value="1.000000" />
  <Property name="LowPriceMod" value="1.000000" />
  <Property name="HighPriceMod" value="1.000000" />
  <Property name="BuyBaseMarkup" value="1.000000" />
  <Property name="BuyMarkupMod" value="1.000000" />
</Property>'''


def _tech() -> str:
    return '''<Property name="Table" value="GcTechnology" _index="0">
  <Property name="ID" value="BOLT" />
  <Property name="Name" value="NMSString0x80"><Property name="Value" value="BOLT" /></Property>
  <Property name="NameLower" value="NMSString0x80"><Property name="Value" value="bolt" /></Property>
  <Property name="Subtitle" value="NMSString0x80"><Property name="Value" value="SUB" /></Property>
  <Property name="Description" value="VariableSizeString"><Property name="Value" value="DESC" /></Property>
  <Property name="Category" value="GcTechnologyCategory"><Property name="TechnologyCategory" value="Weapon" /></Property>
  <Property name="Core" value="true" />
  <Property name="Teach" value="false" />
  <Property name="Chargeable" value="false" />
  <Property name="Upgrade" value="false" />
  <Property name="Procedural" value="false" />
  <Property name="PrimaryItem" value="true" />
  <Property name="BaseValue" value="1" />
  <Property name="RequiredLevel" value="1" />
  <Property name="ChargeAmount" value="0" />
  <Property name="ChargeType" value="GcRealitySubstanceCategory"><Property name="SubstanceCategory" value="Fuel" /></Property>
  <Property name="ChargeBy">
    <Property name="ChargeBy" value="NMSString0x10" _index="0"><Property name="Value" value="FUEL1" /></Property>
  </Property>
  <Property name="UsesAmmo" value="true" />
  <Property name="BaseStat" value="GcStatsTypes"><Property name="StatsType" value="Weapon_Projectile" /></Property>
  <Property name="Rarity" value="GcTechnologyRarity"><Property name="TechnologyRarity" value="Common" /></Property>
  <Property name="StatBonuses">
    <Property name="StatBonuses" value="GcStatsBonus" _index="0">
      <Property name="Stat" value="GcStatsTypes"><Property name="StatsType" value="Weapon_Projectile" /></Property>
      <Property name="Bonus" value="1.000000" />
      <Property name="Level" value="0" />
    </Property>
  </Property>
  <Property name="Requirements"></Property>
  <Property name="Level" value="9" />
  <Property name="AmmoId" value="AMMO" />
  <Property name="ParentTechId" value="" />
  <Property name="RequiredTech" value="" />
  <Property name="Group" value="" />
  <Property name="Colour"><Property name="R" value="1" /><Property name="G" value="1" /><Property name="B" value="1" /></Property>
</Property>'''


def _recipe() -> str:
    return '''<Property name="Table" value="GcRefinerRecipe" _index="0">
  <Property name="Id" value="BASE" />
  <Property name="RecipeType" value="RECIPE_PRODUCT" />
  <Property name="RecipeName" value="BASE" />
  <Property name="TimeToMake" value="1.000000" />
  <Property name="Cooking" value="false" />
  <Property name="Result" value="GcRefinerRecipeElement">
    <Property name="Id" value="CASING" />
    <Property name="Type" value="GcInventoryType"><Property name="InventoryType" value="Product" /></Property>
    <Property name="Amount" value="1" />
  </Property>
  <Property name="Ingredients"></Property>
</Property>'''


def _reward() -> str:
    return '''<Property name="GenericTable" value="GcGenericRewardTableEntry" _index="0" _id="SALVAGE_C">
  <Property name="Id" value="SALVAGE_C" />
  <Property name="List" value="GcRewardTableItemList">
    <Property name="RewardChoice" value="GiveAll" />
    <Property name="OverrideZeroSeed" value="false" />
    <Property name="List">
      <Property name="List" value="GcRewardTableItem" _index="0">
        <Property name="PercentageChance" value="100.000000" />
        <Property name="LabelID" value="" />
      </Property>
    </Property>
  </Property>
</Property>'''


def _consumable() -> str:
    return '''<Property name="Table" value="GcConsumableItem" _index="0">
  <Property name="ID" value="FUEL1" />
  <Property name="RewardID" value="" />
  <Property name="ButtonLocID" value="" />
  <Property name="ButtonSubLocID" value="" />
  <Property name="CloseInventoryWhenUsed" value="false" />
  <Property name="DestroyItemWhenConsumed" value="false" />
</Property>'''


def _projectile() -> str:
    return '''<Property name="Table" value="GcProjectileData" _index="0">
  <Property name="Id" value="BOLT" />
  <Property name="Class" value="GcProjectileClass"><Property name="Class" value="None" /></Property>
  <Property name="DamageType" value="GcDamageType"><Property name="DamageType" value="Gun" /></Property>
  <Property name="BehaviourFlags" value="GcProjectileBehaviourFlags"><Property name="BehaviourFlags" value="None" /></Property>
  <Property name="DefaultDamage" value="1" />
  <Property name="DefaultSpeed" value="1.000000" />
  <Property name="Life" value="1.000000" />
  <Property name="DefaultBounces" value="0" />
  <Property name="PhysicsPush" value="0.000000" />
  <Property name="RagdollPush" value="0.000000" />
  <Property name="DroneImpulse" value="0.000000" />
  <Property name="CriticalHitModifier" value="1.000000" />
  <Property name="Gravity" value="0.000000" />
  <Property name="Radius" value="0.200000" />
  <Property name="Scale" value="1.000000" />
  <Property name="BounceDamping" value="0.000000" />
  <Property name="BounceMaxSpeed" value="0.000000" />
  <Property name="BounceFinalStopTime" value="0.000000" />
  <Property name="HitOnBounce" value="false" />
  <Property name="HomingDelay" value="0.000000" />
  <Property name="HomingDuration" value="0.000000" />
  <Property name="PiercingDamagePercentage" value="0.000000" />
  <Property name="Colour"><Property name="R" value="1" /><Property name="G" value="1" /><Property name="B" value="1" /></Property>
  <Property name="LightColour"><Property name="R" value="1" /><Property name="G" value="1" /><Property name="B" value="1" /></Property>
</Property>'''


def _puzzle() -> str:
    return '''<Property name="Table" value="GcAlienPuzzleEntry" _index="0">
  <Property name="Id" value="SHOP" />
  <Property name="Title" value="" />
  <Property name="Text" value="" />
  <Property name="TextAlien" value="" />
  <Property name="Type" value="GcInteractionType"><Property name="InteractionType" value="None" /></Property>
  <Property name="Category" value="GcAlienPuzzleCategory"><Property name="AlienPuzzleCategory" value="Default" /></Property>
  <Property name="Race" value="GcAlienRace"><Property name="AlienRace" value="None" /></Property>
  <Property name="Options">
    <Property name="Options" value="GcAlienPuzzleOption" _index="0">
      <Property name="Name" value="" />
      <Property name="Text" value="" />
      <Property name="NextInteraction" value="" />
      <Property name="Cost" value="" />
      <Property name="Rewards" />
      <Property name="DisplayCost" value="false" />
      <Property name="KeepOpen" value="false" />
      <Property name="MarkInteractionComplete" value="true" />
      <Property name="IsAlien" value="false" />
    </Property>
  </Property>
</Property>'''


def _npc(index: str, rule: str) -> str:
    return f'''<Property name="Placement" value="GcNPCPlacementInfo" _index="{index}">
  <Property name="PlacementRuleId" value="{rule}" />
  <Property name="SpawnChance" value="1.000000" />
  <Property name="FractionOfNodesActive" value="1.000000" />
  <Property name="MustPlace" value="true" />
  <Property name="SpawnInAbandoned" value="true" />
  <Property name="ForceInteraction" value="" />
  <Property name="InteractionOverride" value="GcInteractionType"><Property name="InteractionType" value="None" /></Property>
</Property>'''


def _write_tree(root: Path) -> None:
    files = {
        "metadata/reality/tables/nms_reality_gcproducttable.MXML": _wrap(_product("0", "CASING", "CASING", "1")),
        "metadata/reality/tables/nms_reality_gctechnologytable.MXML": _wrap(_tech()),
        "metadata/reality/tables/nms_reality_gcrecipetable.MXML": _wrap(_recipe()),
        "metadata/reality/tables/rewardtable.MXML": _wrap(_reward()),
        "metadata/reality/tables/consumableitemtable.MXML": _wrap(_consumable()),
        "metadata/projectiles/projectiletable.MXML": _wrap(_projectile()),
        "metadata/reality/tables/nms_dialog_gcalienpuzzletable.MXML": _wrap(_puzzle()),
        "metadata/simulation/npcs/npcspawntable.MXML": _wrap(_npc("0", "ABANDONED_STATION") + "\n" + _npc("1", "STATION_SHOP")),
    }
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _dragon_parts() -> str:
    parts = (
        ("90", "NH_DRAGON_HORN", "1500000"),
        ("91", "NH_DRAGON_BLOOD", "750000"),
        ("92", "NH_DRAGON_SCALE", "750000"),
    )
    return "\n".join(_product(index, item_id, item_id, price) for index, item_id, price in parts)


class CatalogTests(unittest.TestCase):
    def test_counts_and_ids(self) -> None:
        assert_catalog()
        self.assertGreaterEqual(len(CLASSES), 5)
        self.assertEqual(len(ELEMENTS), 20)
        self.assertEqual(len(ALL_GEAR), 6241)
        self.assertEqual(len(visible(False)), 3121)
        self.assertEqual(len(visible(True)), 6241)
        for info in CLASSES.values():
            weapons = [gear for gear in ALL_GEAR if gear.kind == "weapon" and gear.weapon_class == info.key]
            self.assertGreaterEqual(len(weapons), 10)
        saber_upgrades = [
            gear
            for gear in ALL_GEAR
            if gear.kind == "upgrade" and gear.parent_key == "S01C" and gear.parent_kind == "weapon"
        ]
        self.assertEqual(len(saber_upgrades), 12)
        self.assertTrue(all(len(item) <= 15 for gear in ALL_GEAR for item in gear.item_ids()))
        self.assertTrue(all(len(item) <= 31 for gear in ALL_GEAR for item in gear.loc_ids()))
        plain = next(gear for gear in ALL_GEAR if gear.product_id == "NH_S01C")
        strong = next(gear for gear in ALL_GEAR if gear.product_id == "NH_S01S")
        self.assertEqual(plain.grade, "C")
        self.assertEqual(strong.grade, "S")
        self.assertGreater(strong.damage, plain.damage)
        self.assertGreater(strong.price, plain.price)
        self.assertGreater(strong.range_m, plain.range_m)
        self.assertEqual(
            [gear.grade for gear in ALL_GEAR if gear.kind == "weapon" and gear.family == "S01"],
            ["C", "B", "A", "S"],
        )

    def test_dealer_roll(self) -> None:
        self.assertTrue(0 < DEALER_SPAWN_CHANCE < 1)
        self.assertTrue(dealer_from_roll(0))
        self.assertTrue(dealer_from_roll(0.39))
        self.assertFalse(dealer_from_roll(0.4))
        self.assertFalse(dealer_from_roll(1))
        self.assertFalse(dealer_from_roll(0, abandoned=True))
        with self.assertRaises(ValueError):
            dealer_from_roll(1.1)
        with self.assertRaises(ValueError):
            dealer_from_roll(True)  # type: ignore[arg-type]

    def test_dragon_parts_and_ratios(self) -> None:
        priced = "\n".join(
            _product(str(index), item_id, item_id, "10")
            for index, item_id in enumerate(("NH_DRAGON_HORN", "NH_DRAGON_BLOOD", "NH_DRAGON_SCALE"))
        )
        self.assertFalse(dragons_are_cool_ready(_wrap(_product("0", "CASING", "CASING", "1"))))
        self.assertFalse(dragons_are_cool_ready(_wrap(_product("0", "NH_DRAGON_HORN", "HORN", "10"))))
        self.assertFalse(
            dragons_are_cool_ready(
                _wrap(
                    "\n".join(
                        _product(str(index), item_id, item_id, "0" if item_id.endswith("SCALE") else "10")
                        for index, item_id in enumerate(("NH_DRAGON_HORN", "NH_DRAGON_BLOOD", "NH_DRAGON_SCALE"))
                    )
                )
            )
        )
        self.assertTrue(dragons_are_cool_ready(_wrap(priced)))
        first = next(gear for gear in ALL_GEAR if gear.product_id == "NHZ_S01C")
        second = next(gear for gear in ALL_GEAR if gear.product_id == "NHZ_S01S")
        self.assertNotEqual(
            tuple(item.amount for item in first.recipe),
            tuple(item.amount for item in second.recipe),
        )
        self.assertEqual(tuple(item.item_id for item in first.recipe), ("NH_DRAGON_HORN", "NH_DRAGON_BLOOD", "NH_DRAGON_SCALE"))


class LanguageTests(unittest.TestCase):
    def test_weapon_line_and_merge(self) -> None:
        rows = dict(english_rows())
        columns = localised("NH_S01C_DESC", rows["NH_S01C_DESC"])
        self.assertEqual(columns["USEnglish"], columns["English"])
        self.assertEqual(columns["TencentChinese"], columns["SimplifiedChinese"])
        self.assertNotEqual(columns["SimplifiedChinese"], columns["TraditionalChinese"])
        self.assertIn("Tier C", columns["English"])
        self.assertIn("80", columns["English"])
        self.assertIn("22000", columns["English"])
        self.assertIn("Carbon", columns["English"])
        self.assertIn("130", columns["English"])
        self.assertIn("Fabrico", columns["Portuguese"])
        self.assertIn("Fabricação", columns["BrazilianPortuguese"])
        for text in columns.values():
            self.assertNotIn('"', text)
            self.assertNotIn("&", text)
            self.assertNotIn("<", text)
        antimatter = localised("NH_S06C_DESC", rows["NH_S06C_DESC"])
        self.assertIn("Antimatter", antimatter["English"])
        self.assertNotEqual(antimatter["SimplifiedChinese"], antimatter["TraditionalChinese"])
        self.assertIn("Lattice Saber C", rows["NHX_S01C_DM_DESC"])
        existing = _wrap(
            '<Property name="Table" value="TkLocalisationEntry" _id="KEEP"><Property name="Id" value="KEEP" /></Property>'
        )
        addition = _wrap(
            '<Property name="Table" value="TkLocalisationEntry" _id="KEEP"><Property name="Id" value="KEEP" /></Property>\n'
            '<Property name="Table" value="TkLocalisationEntry" _id="NH_S01_NAME"><Property name="Id" value="NH_S01_NAME" /></Property>'
        )
        merged = merge_loctable(existing, addition)
        self.assertEqual(merged.count('<Property name="Id" value="NH_S01_NAME" />'), 1)
        self.assertEqual(merge_loctable(merged, addition), merged)
        self.assertIn("NH_S01C_NAME", EXTRA["French"])


class PatchTests(unittest.TestCase):
    def test_patch_is_idempotent_and_grows_ultimates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tree(root)
            first = patch_unpacked_tree(root)
            self.assertEqual(len(first), 8)
            product = (root / "metadata/reality/tables/nms_reality_gcproducttable.MXML").read_text(encoding="utf-8")
            tech = (root / "metadata/reality/tables/nms_reality_gctechnologytable.MXML").read_text(encoding="utf-8")
            recipe = (root / "metadata/reality/tables/nms_reality_gcrecipetable.MXML").read_text(encoding="utf-8")
            reward = (root / "metadata/reality/tables/rewardtable.MXML").read_text(encoding="utf-8")
            consumable = (root / "metadata/reality/tables/consumableitemtable.MXML").read_text(encoding="utf-8")
            projectile = (root / "metadata/projectiles/projectiletable.MXML").read_text(encoding="utf-8")
            puzzle = (root / "metadata/reality/tables/nms_dialog_gcalienpuzzletable.MXML").read_text(encoding="utf-8")
            npc = (root / "metadata/simulation/npcs/npcspawntable.MXML").read_text(encoding="utf-8")
            self.assertIn('value="NH_S01C"', product)
            self.assertNotIn('value="NHZ_', product)
            saber = _record(product, "GcProductData", "NH_S01C")
            self.assertIn('ProductCategory" value="Consumable"', saber)
            self.assertIn('InventoryType" value="Substance"', saber)
            saber_tech = _record(tech, "GcTechnology", "NH_T_S01C")
            self.assertIn('name="ChargeAmount" value="130"', saber_tech)
            self.assertIn('value="FUEL1"', saber_tech)
            self.assertIn('SubstanceCategory" value="Fuel"', saber_tech)
            self.assertIn('name="Level" value="1"', saber_tech)
            self.assertIn('name="Level" value="0"', saber_tech)
            self.assertNotIn("Weapon_Projectile_Range", saber_tech)
            antimatter = _record(tech, "GcTechnology", "NH_T_S06C")
            self.assertIn('value="ANTIMATTER"', antimatter)
            self.assertIn('SubstanceCategory" value="Exotic"', antimatter)
            caster = _record(tech, "GcTechnology", "NH_T_C01C")
            self.assertIn("Weapon_Projectile_Range", caster)
            upgrade = _record(tech, "GcTechnology", "NHT_S01C_DM")
            self.assertIn('Chargeable" value="false"', upgrade)
            self.assertNotIn("FUEL1", upgrade)
            self.assertIn('value="NH_T_S01C"', upgrade)
            thrown = _record(projectile, "GcProjectileData", "NH_P_T01C")
            self.assertIn('value="Homing"', thrown)
            saber_shot = _record(projectile, "GcProjectileData", "NH_P_S01C")
            self.assertNotIn('value="Homing"', saber_shot)
            buy = _record(reward, "GcGenericRewardTableEntry", "NHB_S01C")
            self.assertIn('value="-22000"', buy)
            self.assertIn('value="NH_S01C"', buy)
            sell = _record(reward, "GcGenericRewardTableEntry", "NHS_S01C")
            self.assertIn('value="8800"', sell)
            install = _record(reward, "GcGenericRewardTableEntry", "NHU_S01C")
            self.assertIn('value="NH_T_S01C"', install)
            self.assertIn('value="Weapon"', install)
            made = _record(recipe, "GcRefinerRecipe", "NHR_S01C")
            self.assertIn('value="FUEL1"', made)
            self.assertIn('value="NH_S01C"', made)
            used = _record(consumable, "GcConsumableItem", "NH_S01C")
            self.assertIn("NH_WINSTALL", used)
            salvage = _record(reward, "GcGenericRewardTableEntry", "SALVAGE_C")
            self.assertIn("NH_WCRATE", salvage)
            self.assertIn('PercentageChance" value="10.000000"', salvage)
            planet = _record(reward, "GcGenericRewardTableEntry", "NH_WPLANET")
            self.assertIn('RewardChoice" value="SelectAlways"', planet)
            dealer = _record(puzzle, "GcAlienPuzzleEntry", DEALER_PUZZLE)
            self.assertIn("NH_WDEALER_TEXT", dealer)
            self.assertNotIn("NH_WDEALER_DRACO", dealer)
            self.assertIn("NH_WT_S01", puzzle)
            self.assertIn("NH_BUY_S01C", puzzle)
            self.assertIn("NH_BUY_S01S", puzzle)
            self.assertEqual(npc.count('value="0.400000"'), 2)
            self.assertIn('value="1.000000"', npc)
            self.assertIn("NH_WDEALER", npc)
            self.assertIn("STATION_SHOP", npc)
            self.assertIn("ABANDONED_STATION", npc)
            self.assertIn('SpawnInAbandoned" value="false"', npc)
            self.assertEqual(patch_unpacked_tree(root), [])

            product_path = root / "metadata/reality/tables/nms_reality_gcproducttable.MXML"
            product_path.write_text(product_path.read_text(encoding="utf-8").replace("</Data>", _dragon_parts() + "\n</Data>"), encoding="utf-8")
            grown = patch_unpacked_tree(root)
            self.assertTrue(grown)
            grown_product = product_path.read_text(encoding="utf-8")
            self.assertIn('value="NHZ_S01C"', grown_product)
            self.assertIn('value="NHZ_S01S"', grown_product)
            grown_puzzle = (root / "metadata/reality/tables/nms_dialog_gcalienpuzzletable.MXML").read_text(encoding="utf-8")
            self.assertIn("NH_WZ_S", grown_puzzle)
            self.assertIn("NH_WDEALER_DRACO", _record(grown_puzzle, "GcAlienPuzzleEntry", DEALER_PUZZLE))
            grown_reward = (root / "metadata/reality/tables/rewardtable.MXML").read_text(encoding="utf-8")
            self.assertIn("NHX_Z", _record(grown_reward, "GcGenericRewardTableEntry", "NH_WPLANET"))
            self.assertEqual(patch_unpacked_tree(root), [])


class ClipTests(unittest.TestCase):
    def test_extract_roundtrip(self) -> None:
        blob = struct.pack("<2f", 0.0, 1.0) + struct.pack("<6f", 0, 0, 0, 1, 0, 0)
        document = {
            "asset": {"version": "2.0"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"name": "Root"}],
            "animations": [
                {
                    "name": "Sword_Attack",
                    "samplers": [{"input": 0, "output": 1, "interpolation": "LINEAR"}],
                    "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
                }
            ],
            "accessors": [
                {"bufferView": 0, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0], "max": [1]},
                {"bufferView": 1, "componentType": 5126, "count": 2, "type": "VEC3"},
            ],
            "bufferViews": [
                {"buffer": 0, "byteOffset": 0, "byteLength": 8},
                {"buffer": 0, "byteOffset": 8, "byteLength": 24},
            ],
            "buffers": [{"byteLength": 32}],
        }
        parsed, _blob = parse_glb(extract_clip(document, blob, "Sword_Attack"))
        self.assertEqual([item["name"] for item in parsed["animations"]], ["Sword_Attack"])

    def test_class_clips(self) -> None:
        notice = (ANIMATION_DIR / "NOTICE.txt").read_text(encoding="utf-8")
        self.assertIn("Quaternius", notice)
        self.assertIn("Kay Lousberg", notice)
        self.assertIn("CC0", notice)
        for info in CLASSES.values():
            path = ANIMATION_DIR / info.filename
            data = path.read_bytes()
            self.assertTrue(data.startswith(b"glTF"))
            self.assertLess(len(data), 250_000)
            parsed, _blob = parse_glb(data)
            self.assertEqual([item["name"] for item in parsed["animations"]], [info.clip])
            self.assertEqual(info.license, "CC0-1.0")
            self.assertTrue(info.page.startswith("https://"))
            self.assertTrue(info.mirror.startswith("https://"))
            self.assertIn(info.origin, {"quaternius", "kaykit"})


if __name__ == "__main__":
    unittest.main()
