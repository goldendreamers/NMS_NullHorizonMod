"""The world dragon is data the game can actually spawn, shoot, and hatch."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.dragons import (  # noqa: E402
    BLOOD,
    BODY,
    DOSE,
    EGG,
    EGG_VALUE,
    HEART,
    HORN,
    HUNT_STAT,
    PLATE,
    SCALE,
    SPAWN_DISTANCE,
    WYRM_HEALTH,
    assert_ids_fit,
    patch_consumable_table,
    patch_creature_globals,
    patch_product_table,
    patch_reward_table,
    patch_role_table,
    patch_technology_table,
    patch_unpacked_tree,
)
from null_horizon.geometry import DRAGON_DESCRIPTOR, DRAGON_ID, DRAGON_VOID_SCENE  # noqa: E402


def _role(index: str = "0") -> str:
    return f'''<Property name="RoleDescription" value="GcCreatureRoleDescription" _index="{index}">
  <Property name="Role" value="GcCreatureRoles">
    <Property name="CreatureRole" value="Bird" />
  </Property>
  <Property name="ForceType" value="GcCreatureTypes">
    <Property name="CreatureType" value="None" />
  </Property>
  <Property name="ForceID" value="BIRD" />
  <Property name="RequireTag" value="TAG" />
  <Property name="MinSize" value="GcCreatureSizeClasses">
    <Property name="CreatureSizeClass" value="Small" />
  </Property>
  <Property name="MaxSize" value="GcCreatureSizeClasses">
    <Property name="CreatureSizeClass" value="Medium" />
  </Property>
  <Property name="MinGroupSize" value="4" />
  <Property name="MaxGroupSize" value="7" />
  <Property name="Density" value="GcCreatureGenerationDensity">
    <Property name="Density" value="Normal" />
  </Property>
  <Property name="ActiveTime" value="GcCreatureActiveTime">
    <Property name="CreatureActiveTime" value="MostlyDay" />
  </Property>
  <Property name="ProbabilityOfBeingEnabled" value="0.250000" />
  <Property name="IncreasedSpawnDistance" value="0.000000" />
  <Property name="Filter" value="KEEP" />
</Property>'''


def _air_table() -> str:
    return (
        '<Data template="cGcCreatureRoleDescriptionTable">\n'
        '<Property name="RoleDescription">\n'
        + _role()
        + "\n</Property>\n</Data>\n"
    )


def _product(item_id: str, base: str, requirement: str) -> str:
    return f'''<Property name="Table" value="GcProductData" _index="0">
  <Property name="ID" value="{item_id}" />
  <Property name="Name" value="{item_id}_NAME" />
  <Property name="NameLower" value="{item_id}_NAME_L" />
  <Property name="Subtitle" value="{item_id}_SUB" />
  <Property name="Description" value="{item_id}_DESC" />
  <Property name="BaseValue" value="{base}" />
  <Property name="Consumable" value="false" />
  <Property name="IsCraftable" value="true" />
  <Property name="GoodForSelling" value="false" />
  <Property name="StackMultiplier" value="5" />
  <Property name="EconomyInfluenceMultiplier" value="1.000000" />
  <Property name="CanSendToOtherPlayers" value="true" />
  <Property name="Rarity" value="GcRarity">
    <Property name="Rarity" value="Common" />
  </Property>
  <Property name="Type" value="GcProductCategory">
    <Property name="ProductCategory" value="Component" />
  </Property>
  <Property name="TradeCategory" value="GcTradeCategory">
    <Property name="TradeCategory" value="Component" />
  </Property>
  <Property name="Colour" value="Colour">
    <Property name="R" value="1.000000" />
    <Property name="G" value="1.000000" />
    <Property name="B" value="1.000000" />
    <Property name="A" value="1.000000" />
  </Property>
  <Property name="Cost" value="GcItemPriceModifiers">
    <Property name="SpaceStationMarkup" value="1.000000" />
    <Property name="LowPriceMod" value="1.000000" />
    <Property name="HighPriceMod" value="1.000000" />
    <Property name="BuyBaseMarkup" value="1.000000" />
    <Property name="BuyMarkupMod" value="1.000000" />
  </Property>
  <Property name="FoodBonusStat" value="GcStatsTypes">
    <Property name="StatsType" value="Unspecified" />
  </Property>
  <Property name="FoodBonusStatAmount" value="0.000000" />
  <Property name="Requirements">
    <Property name="Requirements" value="GcTechnologyRequirement" _index="0">
      <Property name="ID" value="{requirement}" />
      <Property name="Type" value="GcInventoryType">
        <Property name="InventoryType" value="Substance" />
      </Property>
      <Property name="Amount" value="50" />
    </Property>
  </Property>
  <Property name="AltRequirements" />
</Property>'''


def _products() -> str:
    return (
        "<Data>\n<Property name=\"Table\">\n"
        + _product("DUMMY", "5", "CASING")
        + "\n"
        + _product("CASING", "800", "LAND1").replace('_index="0"', '_index="1"', 1)
        + "\n</Property>\n</Data>\n"
    )


def _technology() -> str:
    return '''<Data>
<Property name="Table">
<Property name="Table" value="GcTechnology" _index="3">
  <Property name="ID" value="ENERGY" />
  <Property name="Name" value="ENERGY_NAME" />
  <Property name="NameLower" value="ENERGY_NAME_L" />
  <Property name="Subtitle" value="ENERGY_SUB" />
  <Property name="Description" value="ENERGY_DESC" />
  <Property name="Category" value="GcTechnologyCategory">
    <Property name="TechnologyCategory" value="Suit" />
  </Property>
  <Property name="Core" value="true" />
  <Property name="Teach" value="false" />
  <Property name="Chargeable" value="true" />
  <Property name="Upgrade" value="true" />
  <Property name="Procedural" value="true" />
  <Property name="PrimaryItem" value="true" />
  <Property name="BaseStat" value="GcStatsTypes">
    <Property name="StatsType" value="Suit_Energy" />
  </Property>
  <Property name="BaseValue" value="99" />
  <Property name="FragmentCost" value="4" />
  <Property name="RequiredRank" value="2" />
  <Property name="RequiredLevel" value="2" />
  <Property name="DispensingRace" value="GcAlienRace">
    <Property name="AlienRace" value="Explorers" />
  </Property>
  <Property name="WikiEnabled" value="true" />
  <Property name="StatBonuses">
    <Property name="StatBonuses" value="GcStatsBonus" _index="0">
      <Property name="Stat" value="GcStatsTypes">
        <Property name="StatsType" value="Suit_Energy" />
      </Property>
      <Property name="Bonus" value="1.000000" />
      <Property name="Level" value="1" />
    </Property>
  </Property>
  <Property name="Requirements">
    <Property name="Requirements" value="GcTechnologyRequirement" _index="0">
      <Property name="ID" value="OXYGEN" />
      <Property name="Type" value="GcInventoryType">
        <Property name="InventoryType" value="Substance" />
      </Property>
      <Property name="Amount" value="1" />
    </Property>
  </Property>
</Property>
</Property>
</Data>
'''


def _consumables() -> str:
    return '''<Data>
<Property name="Table">
<Property name="Table" value="GcConsumableItem" _index="0">
  <Property name="ID" value="FOOD" />
  <Property name="RewardID" value="R_FOOD" />
  <Property name="TutorialRewardID" value="R_FOOD" />
  <Property name="ButtonLocID" value="UI_EAT" />
  <Property name="ButtonSubLocID" value="UI_EAT_SUB" />
  <Property name="CloseInventoryWhenUsed" value="false" />
  <Property name="DestroyItemWhenConsumed" value="false" />
  <Property name="RequiresMissionActive" value="SOME_MISSION" />
</Property>
</Property>
</Data>
'''


def _rewards() -> str:
    return '''<Data>
<Property name="GenericTable">
  <Property name="GenericTable" value="GcGenericRewardTableEntry" _index="4" _id="OLD">
    <Property name="Id" value="OLD" />
  </Property>
</Property>
</Data>
'''


def _globals(creature: str = "Fiend", item: str = "FIENDCORE") -> str:
    return f'''<Data>
<Property name="PredatorHugeHealth" value="900" />
<Property name="KillingProducts">
  <Property name="KillingProducts" value="GcCreatureSubstanceList" _index="0">
    <Property name="CreatureType" value="{creature}" />
    <Property name="Item" value="{item}" />
  </Property>
</Property>
</Data>
'''


def _projectile() -> str:
    return '''<Data>
<Property name="Table" value="GcProjectileData" _index="0" _id="SHOT">
  <Property name="Id" value="SHOT" />
  <Property name="Class" value="GcProjectileLineStyle">
    <Property name="ProjectileLineStyle" value="Ship" />
  </Property>
  <Property name="DamageType" value="GcDamageType">
    <Property name="DamageType" value="Laser" />
  </Property>
  <Property name="DefaultDamage" value="10" />
  <Property name="Colour">
    <Property name="R" value="1.000000" />
    <Property name="G" value="1.000000" />
    <Property name="B" value="1.000000" />
    <Property name="A" value="1.000000" />
  </Property>
</Property>
</Data>
'''


def _ship_attack() -> str:
    return '''<Data>
<Property name="Definitions" value="GcShipAICombatDefinition" _index="0" _id="PIRATE">
  <Property name="Id" value="PIRATE" />
  <Property name="Behaviour" value="PIRATEATK" />
  <Property name="PlanetBehaviour" value="PIRATEATK" />
  <Property name="Gun" value="SHOT" />
  <Property name="Shield" value="PIRATESHLD" />
  <Property name="Health" value="100" />
  <Property name="CapOneShotDamagePercent" value="1.000000" />
  <Property name="Reward" value="PIRATELOOT" />
</Property>
<Property name="BehaviourTable" value="GcShipAIAttackData" _index="0" _id="PIRATEATK">
  <Property name="Id" value="PIRATEATK" />
  <Property name="NumHitsBeforeBail" value="1" />
  <Property name="GunFireRate" value="1.000000" />
</Property>
<Property name="ShieldTable" value="GcSpaceshipShieldData" _index="0" _id="PIRATESHLD">
  <Property name="Id" value="PIRATESHLD" />
  <Property name="Health" value="50" />
  <Property name="RechargeTime" value="1.000000" />
  <Property name="RechargeDelayTime" value="1.000000" />
  <Property name="BlockHullDamageWhileActive" value="false" />
</Property>
</Data>
'''


def _experience() -> str:
    return '''<Data>
<Property name="PulseEncounters" value="GcPulseEncounterInfo" _index="0" _id="OLD">
  <Property name="Id" value="OLD" />
  <Property name="SpawnChance" value="0.100000" />
  <Property name="StandardEncounter" value="false" />
  <Property name="MissionEncounter" value="false" />
  <Property name="CustomNotifyOSD" value="" />
  <Property name="SpawnObject" value="GcPulseEncounterSpawnSpaceHostiles">
    <Property name="GcPulseEncounterSpawnSpaceHostiles">
      <Property name="AttackDefinition" value="PIRATE" />
      <Property name="NumberOfShips" value="3" />
      <Property name="CustomShipResource">
        <Property name="Filename" value="OLD.SCENE.MBIN" />
      </Property>
    </Property>
  </Property>
</Property>
</Data>
'''


def _stat_definition() -> str:
    return '''<Data>
<Property name="StatDefinitionTable" value="GcStatDefinition" _index="0" _id="OLDSTAT">
  <Property name="Id" value="OLDSTAT" />
  <Property name="Type" value="GcStatType">
    <Property name="StatType" value="Int" />
  </Property>
  <Property name="TrackType" value="GcStatTrackType">
    <Property name="StatTrackType" value="Add" />
  </Property>
  <Property name="IsProgression" value="false" />
  <Property name="TelemetryUpload" value="true" />
  <Property name="DefaultValue" value="GcStatValueData">
    <Property name="IntValue" value="1" />
  </Property>
</Property>
</Data>
'''


def _leveled() -> str:
    levels = []
    for index in range(11):
        levels.append(f'''<Property name="StatLevels" value="GcStatLevelData" _index="{index}">
  <Property name="LevelName" value="OLD" />
  <Property name="LevelNameUpper" value="OLD" />
  <Property name="OSDLevelName" value="OLD" />
  <Property name="TrophyToUnlock" value="TROPHY" />
  <Property name="Value" value="GcStatValueData">
    <Property name="IntValue" value="1" />
  </Property>
</Property>''')
    body = "\n".join(levels)
    return f'''<Data>
<Property name="Table" value="GcLeveledStatData" _index="0">
  <Property name="StatId" value="OLDSTAT" />
  <Property name="StatTitle" value="OLD" />
  <Property name="ShowInTerminal" value="false" />
  <Property name="ShowStatLevel" value="false" />
  <Property name="UseRankNotStats" value="false" />
  <Property name="StatLevels">
{body}
  </Property>
</Property>
</Data>
'''


def _journey() -> str:
    return '''<Data>
<Property name="Medals" value="GcJourneyMedal" _index="0">
  <Property name="LevelledStatID" value="OLDSTAT" />
  <Property name="MedalTitle" value="OLD" />
  <Property name="MedalProgressText" value="OLD" />
  <Property name="PinnedDescription" value="OLD" />
  <Property name="PinnedMission" value="" />
</Property>
</Data>
'''


def _filenames() -> str:
    return '''<Data>
<Property name="Table" value="GcCreatureFilename" _index="0">
  <Property name="ID" value="BIRD" />
  <Property name="Filename" value="MODELS/BIRD.SCENE.MBIN" />
  <Property name="ExtraFilename" value="MODELS/BIRD_EXTRA.SCENE.MBIN" />
</Property>
</Data>
'''


def _plate(text: str) -> str:
    start = text.find(f'name="ID" value="{PLATE}"')
    tech_at = text.rfind('<Property name="Table" value="GcTechnology"', 0, start)
    end = text.find("</Property>", start)
    # The technology element closes after its children. Take a wide slice and stop at the next technology if any.
    return text[tech_at:]


def _speech() -> str:
    return """<Data template="cGcAlienSpeechTable">
<Property name="Table">
<Property name="Table" value="GcAlienSpeechEntry" _index="0">
  <Property name="Id" value="OLD" />
  <Property name="Text" value="old" />
  <Property name="Group" value="OLD" />
  <Property name="Category" value="GcWordCategoryTableEnum">
    <Property name="wordcategorytableEnum" value="MISC" />
  </Property>
  <Property name="Frequency" value="1" />
  <Property name="WordInteractEffect" value="Heal" />
  <Property name="Level" value="0" />
  <Property name="Race" value="GcAlienRace">
    <Property name="AlienRace" value="Traders" />
  </Property>
</Property>
</Property>
</Data>
"""


def _npc_spawn() -> str:
    gek = "MODELS/GEK.SCENE.MBIN"
    blank = ""
    one = "1.000000"
    zero = "0.000000"
    models = "\n".join(
        f'<Property name="NPCModelNames" value="{gek if index == 0 else blank}" _index="{index}" />'
        for index in range(9)
    )
    scales = "\n".join(
        f'<Property name="NPCRaceScale" value="{one if index == 0 else zero}" _index="{index}" />'
        for index in range(9)
    )
    return f"""<Data template="cGcNPCSpawnTable">
{models}
{scales}
<Property name="PlacementInfos">
<Property name="PlacementInfos" value="GcNPCPlacementInfo" _index="0">
  <Property name="PlacementRuleId" value="SHOP" />
  <Property name="PlacmentNodeName" value="SHOP" />
  <Property name="SpawnChance" value="1.000000" />
  <Property name="Race" value="GcAlienRace">
    <Property name="AlienRace" value="Traders" />
  </Property>
  <Property name="SpawnAnyMajorRace" value="false" />
  <Property name="MustPlace" value="true" />
  <Property name="PlaceAtLeastOne" value="true" />
</Property>
</Property>
</Data>
"""


def _bobble() -> str:
    return """<Data template="cGcCustomisationShipBobbleHeads">
<Property name="BobbleHeads">
<Property name="BobbleHeads" value="GcCustomisationBobbleHead" _index="0">
  <Property name="LinkedTechId" value="OLDTECH" />
  <Property name="Filename" value="MODELS/OLD.SCENE.MBIN" />
</Property>
</Property>
</Data>
"""


def _objects() -> str:
    return """<Data template="cGcObjectSpawnDataList">
<Property name="Objects">
<Property name="Objects" value="GcObjectSpawnData" _index="0">
  <Property name="Filename" value="MODELS/ROCK.SCENE.MBIN" />
  <Property name="Coverage" value="0.100000" />
  <Property name="FlatDensity" value="0.100000" />
  <Property name="Placement" value="FLATS" />
</Property>
</Property>
</Data>
"""


class TestDragons(unittest.TestCase):
    def test_ids_fit_the_game_string(self) -> None:
        assert_ids_fit()
        self.assertEqual(len(EGG), 13)
        self.assertLessEqual(len(PLATE), 15)

    def test_role_is_one_huge_hunter_and_a_second_run_is_quiet(self) -> None:
        patched = patch_role_table(_air_table())
        self.assertEqual(patched, patch_role_table(patched))
        self.assertEqual(patched.count('value="GcCreatureRoleDescription"'), 2)
        self.assertIn('CreatureRole" value="Bird"', patched)
        hunter = patched[patched.find('CreatureRole" value="Predator"'):]
        self.assertIn('CreatureRole" value="Predator"', hunter)
        self.assertIn('CreatureType" value="FlyingLizard"', hunter)
        self.assertIn('CreatureSizeClass" value="Huge"', hunter)
        self.assertNotIn('CreatureSizeClass" value="Small"', hunter)
        self.assertIn('MinGroupSize" value="1"', hunter)
        self.assertIn('MaxGroupSize" value="1"', hunter)
        self.assertIn('Density" value="Sparse"', hunter)
        self.assertIn('CreatureActiveTime" value="AnyTime"', hunter)
        self.assertIn(f'value="{SPAWN_DISTANCE}"', hunter)
        self.assertIn(f'ForceID" value="{DRAGON_ID}"', hunter)

    def test_empty_air_table_copies_a_role(self) -> None:
        empty = '<Data><Property name="RoleDescription" /></Data>'
        patched = patch_role_table(empty, _role())
        self.assertIn('CreatureRole" value="Predator"', patched)
        self.assertEqual(patched, patch_role_table(patched, _role()))

    def test_kill_drops_one_carcass_and_leaves_health(self) -> None:
        patched = patch_creature_globals(_globals())
        self.assertEqual(patched, patch_creature_globals(patched))
        self.assertIn('PredatorHugeHealth" value="900"', patched)
        self.assertIn('CreatureType" value="Fiend"', patched)
        self.assertIn('Item" value="FIENDCORE"', patched)
        self.assertIn('CreatureType" value="FlyingLizard"', patched)
        self.assertIn(f'Item" value="{BODY}"', patched)
        replaced = patch_creature_globals(_globals("FlyingLizard", "MORDITE"))
        self.assertNotIn("MORDITE", replaced)
        self.assertEqual(replaced.count("FlyingLizard"), 1)
        self.assertIn(f'Item" value="{BODY}"', replaced)

    def test_products_keep_the_old_records_and_price_the_egg(self) -> None:
        patched = patch_product_table(_products())
        self.assertEqual(patched, patch_product_table(patched))
        self.assertIn('name="ID" value="DUMMY"', patched)
        self.assertIn('name="ID" value="CASING"', patched)
        dummy = patched.split('name="ID" value="DUMMY"', 1)[1].split('name="ID" value="CASING"', 1)[0]
        self.assertIn('name="BaseValue" value="5"', dummy)
        egg = patched.split(f'name="ID" value="{EGG}"', 1)[1].split('name="ID" value=', 1)[0]
        self.assertIn(f'name="BaseValue" value="{EGG_VALUE}"', egg)
        self.assertIn('ProductCategory" value="CreatureEgg"', egg)
        self.assertIn('Consumable" value="true"', egg)
        self.assertIn('TradeCategory" value="None"', egg)
        self.assertIn('SpaceStationMarkup" value="0.000000"', egg)
        dose = patched.split(f'name="ID" value="{DOSE}"', 1)[1].split(f'name="ID" value="{BODY}"', 1)[0]
        self.assertIn(f'name="ID" value="{BLOOD}"', dose)
        self.assertIn(f'name="ID" value="{HEART}"', dose)
        self.assertIn('IsCraftable" value="true"', dose)
        self.assertIn('StatsType" value="Suit_Protection"', dose)
        scale = patched.split(f'name="ID" value="{SCALE}"', 1)[1].split('name="ID" value=', 1)[0]
        self.assertIn('IsCraftable" value="false"', scale)
        self.assertNotIn("LAND1", scale)
        kit = patched.split('name="ID" value="NH_CORV_PARTS"', 1)[1]
        self.assertIn('ProductCategory" value="Consumable"', kit.split('name="Requirements"', 1)[0])
        costs = kit.split('name="Requirements"', 1)[1].split('value="GcProductData"', 1)[0]
        self.assertIn(f'name="ID" value="{SCALE}"', costs)
        self.assertIn('name="Amount" value="6"', costs)
        self.assertIn(f'name="ID" value="{HORN}"', costs)
        self.assertIn(f'name="ID" value="{HEART}"', costs)

    def test_plate_is_a_suit_module_made_from_scales_and_horns(self) -> None:
        patched = patch_technology_table(_technology())
        self.assertEqual(patched, patch_technology_table(patched))
        self.assertIn('name="ID" value="ENERGY"', patched)
        plate = _plate(patched)
        self.assertIn('TechnologyCategory" value="Suit"', plate)
        self.assertIn('Core" value="false"', plate)
        self.assertIn('Teach" value="true"', plate)
        self.assertIn(f'name="ID" value="{SCALE}"', plate)
        self.assertIn('name="Amount" value="8"', plate)
        self.assertIn(f'name="ID" value="{HORN}"', plate)
        self.assertIn('name="Amount" value="2"', plate)
        self.assertIn('StatsType" value="Suit_Armour_Shield_Strength"', plate)
        self.assertIn('Bonus" value="50.000000"', plate)
        self.assertNotIn("OXYGEN", plate.split(f'name="ID" value="{PLATE}"', 1)[1])
        self.assertIn('TechnologyCategory" value="Ship"', patched.split("NH_SHIP_PLATE", 1)[1][:1500])
        self.assertIn('TechnologyCategory" value="Corvette"', patched.split("NH_CORV_HULL", 1)[1][:1500])

    def test_using_the_items_pays_the_hoard_or_hatches(self) -> None:
        consumable = patch_consumable_table(_consumables())
        self.assertEqual(consumable, patch_consumable_table(consumable))
        self.assertIn('name="ID" value="FOOD"', consumable)
        self.assertIn(f'name="ID" value="{BODY}"', consumable)
        self.assertIn('name="RewardID" value="R_NH_WYRM"', consumable)
        self.assertIn(f'name="ID" value="{EGG}"', consumable)
        self.assertIn('name="RewardID" value="R_NH_WYRM_EGG"', consumable)
        self.assertIn('DestroyItemWhenConsumed" value="true"', consumable)
        rewards = patch_reward_table(_rewards())
        self.assertEqual(rewards, patch_reward_table(rewards))
        self.assertIn('value="OLD"', rewards)
        self.assertIn('value="R_NH_WYRM"', rewards)
        self.assertIn(f'value="{SCALE}"', rewards)
        self.assertIn(f'value="{EGG}"', rewards)
        self.assertIn('CreatureType" value="FlyingLizard"', rewards)
        self.assertIn('CustomName" value="SSS Dragon"', rewards)
        self.assertIn('Trust" value="1.000000"', rewards)
        self.assertIn('Scale" value="4.000000"', rewards)
        self.assertIn(f'CreatureID" value="{DRAGON_ID}"', rewards)
        self.assertIn('Predator" value="false"', rewards)
        self.assertIn(f'Stat" value="{HUNT_STAT}"', rewards)
        horn = rewards.split(f'value="{HORN}"', 1)[1][:400]
        self.assertIn('AmountMin" value="4"', horn)
        self.assertIn('value="GcRewardHealth"', rewards)
        self.assertIn('value="GcRewardEnergy"', rewards)
        self.assertIn('Hazard" value="ExtremeHeat"', rewards)
        self.assertIn('Hazard" value="ExtremeCold"', rewards)
        self.assertNotIn("breathe", rewards.lower())
        self.assertIn('value="R_NH_CORV"', rewards)
        self.assertIn('CorvettePartCategory" value="Hull"', rewards)
        self.assertIn('CorvettePartCategory" value="Wing"', rewards)
        self.assertIn('value="R_NH_KBWORD"', rewards)
        self.assertIn("GcRewardTeachWord", rewards)

    def test_unpacked_tree_patches_every_table_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            air = root / "METADATA" / "SIMULATION" / "ECOSYSTEM" / "ROLEDESCRIPTIONTABLES" / "AIR"
            air.mkdir(parents=True)
            (air / "AIRTABLEDEAD.MXML").write_text(
                '<Data template="cGcCreatureRoleDescriptionTable"><Property name="RoleDescription" /></Data>',
                encoding="utf-8",
            )
            (air / "AIRTABLECOMMON.MXML").write_text(_air_table(), encoding="utf-8")
            (root / "GLOBALS").mkdir()
            (root / "GLOBALS" / "GCCREATUREGLOBALS.MXML").write_text(_globals(), encoding="utf-8")
            tables = root / "METADATA" / "REALITY" / "TABLES"
            tables.mkdir(parents=True)
            (tables / "NMS_REALITY_GCPRODUCTTABLE.MXML").write_text(_products(), encoding="utf-8")
            (tables / "NMS_REALITY_GCTECHNOLOGYTABLE.MXML").write_text(_technology(), encoding="utf-8")
            (tables / "CONSUMABLEITEMTABLE.MXML").write_text(_consumables(), encoding="utf-8")
            (tables / "REWARDTABLE.MXML").write_text(_rewards(), encoding="utf-8")
            (root / "METADATA" / "PROJECTILES").mkdir()
            (root / "METADATA" / "PROJECTILES" / "PROJECTILETABLE.MXML").write_text(_projectile(), encoding="utf-8")
            space = root / "METADATA" / "SIMULATION" / "SPACE"
            space.mkdir(parents=True)
            (space / "AISPACESHIPATTACKDATATABLE.MXML").write_text(_ship_attack(), encoding="utf-8")
            scene = root / "METADATA" / "SIMULATION" / "SCENE"
            scene.mkdir()
            (scene / "EXPERIENCESPAWNTABLE.MXML").write_text(_experience(), encoding="utf-8")
            stats = root / "METADATA" / "GAMESTATE" / "STATS"
            stats.mkdir(parents=True)
            (stats / "STATDEFINITIONSTABLE.MXML").write_text(_stat_definition(), encoding="utf-8")
            (stats / "LEVELEDSTATTABLE.MXML").write_text(_leveled(), encoding="utf-8")
            journey = root / "METADATA" / "GAMESTATE" / "JOURNEY"
            journey.mkdir()
            (journey / "JOURNEY.MXML").write_text(_journey(), encoding="utf-8")
            eco = root / "METADATA" / "SIMULATION" / "ECOSYSTEM"
            (eco / "CREATUREFILENAMETABLE.MXML").write_text(_filenames(), encoding="utf-8")
            speech = tables / "NMS_DIALOG_GCALIENSPEECHTABLE.MXML"
            speech.write_text(_speech(), encoding="utf-8")
            npcs = root / "METADATA" / "SIMULATION" / "NPCS"
            npcs.mkdir(parents=True)
            (npcs / "NPCSPAWNTABLE.MXML").write_text(_npc_spawn(), encoding="utf-8")
            (tables / "CUSTOMISATIONSHIPBOBBLEHEADS.MXML").write_text(_bobble(), encoding="utf-8")
            biome = root / "METADATA" / "SIMULATION" / "SOLARSYSTEM" / "BIOMES" / "LUSH"
            biome.mkdir(parents=True)
            (biome / "OBJECTLIST.MXML").write_text(_objects(), encoding="utf-8")
            written = patch_unpacked_tree(root)
            self.assertEqual(len(written), 17)
            self.assertEqual(patch_unpacked_tree(root), [])
            dead = (air / "AIRTABLEDEAD.MXML").read_text(encoding="utf-8")
            self.assertIn("FlyingLizard", dead)
            self.assertEqual(dead.count('CreatureRole" value="Predator"'), 1)
            self.assertIn(f'ForceID" value="{DRAGON_ID}"', dead)
            names = (eco / "CREATUREFILENAMETABLE.MXML").read_text(encoding="utf-8")
            self.assertIn(DRAGON_ID, names)
            self.assertIn(DRAGON_DESCRIPTOR, names)
            shot = (root / "METADATA" / "PROJECTILES" / "PROJECTILETABLE.MXML").read_text(encoding="utf-8")
            self.assertIn('value="0.550000"', shot)
            self.assertIn('DamageType" value="ShipPlasma"', shot)
            ships = (space / "AISPACESHIPATTACKDATATABLE.MXML").read_text(encoding="utf-8")
            self.assertIn(f'Health" value="{WYRM_HEALTH}"', ships)
            pulse = (scene / "EXPERIENCESPAWNTABLE.MXML").read_text(encoding="utf-8")
            self.assertIn(DRAGON_VOID_SCENE, pulse)
            levels = (stats / "LEVELEDSTATTABLE.MXML").read_text(encoding="utf-8")
            self.assertIn(HUNT_STAT, levels)
            self.assertEqual(levels.count('IntValue" value="100"'), 6)
            words = speech.read_text(encoding="utf-8")
            self.assertIn("Guteviniyesu", words)
            self.assertIn('AlienRace" value="Robots"', words)
            crowd = (npcs / "NPCSPAWNTABLE.MXML").read_text(encoding="utf-8")
            self.assertIn("KOBOLD.SCENE.MBIN", crowd)
            self.assertEqual(crowd.count('value="GcNPCPlacementInfo"'), 1)
            self.assertIn('AlienRace" value="Traders"', crowd)
            self.assertNotIn('AlienRace" value="Diplomats"', crowd)
            self.assertNotIn('SpawnChance" value="0.340000"', crowd)
            self.assertNotIn('SpawnAnyMajorRace" value="true"', crowd)
            stones = (biome / "OBJECTLIST.MXML").read_text(encoding="utf-8")
            self.assertIn("ROCK.SCENE.MBIN", stones)
            self.assertNotIn("STONE.SCENE.MBIN", stones)
            self.assertNotIn("DRAGONBLOOD.SCENE.MBIN", stones)

    def test_language_table_names_the_egg(self) -> None:
        import importlib.util

        path = Path(__file__).resolve().parents[2] / "src" / "mod_data" / "build_null_horizon_mxml.py"
        spec = importlib.util.spec_from_file_location("build_nh_dragons", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        loc = module.build_dragon_loctable_mxml()
        self.assertIn("Sell it for a billion units", loc)
        self.assertIn("blue on ice", loc)
        self.assertIn("Hunt a dragon", loc)
        self.assertIn("Chasse un dragon", loc)
        self.assertIn("Ask it to consider you", loc)
        self.assertIn("Guteviniyesu. Fama daga. Kine domu.", loc)
        self.assertNotIn("Fly with me", loc)
        self.assertNotIn("breathe", loc.lower())
        self.assertNotIn("10 minutes", loc)
        self.assertNotIn("Hunt a dragon", module.build_loctable_mxml())
        story = module.build_modmissiontable_mxml()
        self.assertNotIn('_id="NH_HUNT"', story)
        self.assertNotIn('_id="NH_WYRM"', story)
        missions = module.build_dragon_mission_mxml()
        hunt = missions.split('_id="NH_HUNT"', 1)[1].split('name="Missions"', 1)[0]
        self.assertIn('MissionFaction" value="TradeGuild"', hunt)
        self.assertIn('MissionType" value="LocalPredators"', hunt)
        wyrm = missions.split('_id="NH_WYRM"', 1)[1].split('name="Missions"', 1)[0]
        self.assertIn("NH_WYRM_OPT_JOIN", wyrm)
        self.assertIn("NH_WYRM_YES", wyrm)
        self.assertIn("GcMissionConditionWordCategoryKnown", wyrm)
        self.assertIn("NH_WYRM_VOID", wyrm)
        ids = [item[0] for item in module.LOC_ENTRIES]
        ids += [item[0] for item in module.DRAGON_LOC_ENTRIES]
        ids += [item[0] for item in module.KOBOLD_LOC_ENTRIES]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
