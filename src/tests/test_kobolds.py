"""Kobolds are their own people: four bodies, Koboxora words, a mastery gate."""

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.kobolds import (  # noqa: E402
    KOBOLD_SCENE,
    MASTERY,
    SKINS,
    STATION_CHANCE,
    WORDS,
    _SKIN_IDS,
    patch_npc_spawn,
    patch_speech_table,
    skin_descriptor_mxml,
    stone_entity_mxml,
    write_knowledge_stones,
    write_skins,
)
from tests.test_dragons import _npc_spawn, _speech  # noqa: E402


class TestKobolds(unittest.TestCase):
    def test_words_are_koboxora_on_the_spare_index(self) -> None:
        patched = patch_speech_table(_speech())
        self.assertEqual(patched, patch_speech_table(patched))
        for word_id, spelling, category, effect in WORDS:
            self.assertLessEqual(len(word_id), 15)
            self.assertIn(spelling, patched)
            row = patched.split(f'name="Id" value="{word_id}"', 1)[1].split('value="GcAlienSpeechEntry"', 1)[0]
            self.assertIn(f'wordcategorytableEnum" value="{category}"', row)
            self.assertIn(f'WordInteractEffect" value="{effect}"', row)
            self.assertIn('AlienRace" value="Robots"', row)
        self.assertEqual(set(MASTERY), {"HELP", "MISC", "LORE", "DIRECTIONS", "TECH", "THREAT"})
        self.assertNotIn("TRADE", MASTERY)

    def test_talking_body_is_the_kobold_scene(self) -> None:
        source = _npc_spawn()
        patched = patch_npc_spawn(source)
        self.assertEqual(patched, patch_npc_spawn(patched))
        self.assertIn(KOBOLD_SCENE, patched)
        self.assertEqual(patched.count('value="GcNPCPlacementInfo"'), 1)
        self.assertEqual(patched.count('AlienRace" value="Traders"'), 1)
        self.assertNotIn('AlienRace" value="Diplomats"', patched)
        self.assertNotIn('SpawnAnyMajorRace" value="true"', patched)
        self.assertEqual(len(set(_SKIN_IDS.values())), 4)

    def test_a_guest_copy_on_the_gek_is_rewritten(self) -> None:
        source = _npc_spawn().replace(
            '  <Property name="PlaceAtLeastOne" value="true" />\n</Property>\n</Property>\n</Data>\n',
            "\n".join([
                '  <Property name="PlaceAtLeastOne" value="true" />',
                "</Property>",
                '<Property name="PlacementInfos" value="GcNPCPlacementInfo" _index="1">',
                '  <Property name="PlacementRuleId" value="SHOP" />',
                '  <Property name="PlacmentNodeName" value="SHOP" />',
                '  <Property name="SpawnChance" value="0.340000" />',
                '  <Property name="Race" value="GcAlienRace">',
                '    <Property name="AlienRace" value="Diplomats" />',
                "  </Property>",
                '  <Property name="SpawnAnyMajorRace" value="true" />',
                '  <Property name="MustPlace" value="false" />',
                '  <Property name="PlaceAtLeastOne" value="false" />',
                "</Property>",
                "</Property>",
                "</Data>",
                "",
            ]),
            1,
        )
        patched = patch_npc_spawn(source)
        self.assertEqual(patched, patch_npc_spawn(patched))
        self.assertEqual(patched.count('value="GcNPCPlacementInfo"'), 1)
        self.assertEqual(patched.count('AlienRace" value="Traders"'), 1)
        self.assertNotIn('AlienRace" value="Diplomats"', patched)
        self.assertNotIn("0.340000", patched)
        self.assertNotIn('SpawnAnyMajorRace" value="true"', patched)
        self.assertIn('MustPlace" value="true"', patched)

    def test_kobolds_stand_on_other_stations_and_gek_posts_stay_gek(self) -> None:
        source = _npc_spawn().replace(
            '  <Property name="PlaceAtLeastOne" value="true" />\n</Property>\n</Property>\n</Data>\n',
            "\n".join([
                '  <Property name="PlaceAtLeastOne" value="true" />',
                "</Property>",
                '<Property name="PlacementInfos" value="GcNPCPlacementInfo" _index="1">',
                '  <Property name="PlacementRuleId" value="GENERIC" />',
                '  <Property name="PlacmentNodeName" value="GENERIC" />',
                '  <Property name="SpawnChance" value="0.500000" />',
                '  <Property name="Race" value="GcAlienRace">',
                '    <Property name="AlienRace" value="None" />',
                "  </Property>",
                '  <Property name="SpawnAnyMajorRace" value="false" />',
                '  <Property name="MustPlace" value="false" />',
                '  <Property name="PlaceAtLeastOne" value="false" />',
                "</Property>",
                '<Property name="PlacementInfos" value="GcNPCPlacementInfo" _index="2">',
                '  <Property name="PlacementRuleId" value="POLO" />',
                '  <Property name="PlacmentNodeName" value="POLO" />',
                '  <Property name="SpawnChance" value="1.000000" />',
                '  <Property name="Race" value="GcAlienRace">',
                '    <Property name="AlienRace" value="Traders" />',
                "  </Property>",
                '  <Property name="SpawnAnyMajorRace" value="false" />',
                '  <Property name="MustPlace" value="true" />',
                '  <Property name="PlaceAtLeastOne" value="true" />',
                "</Property>",
                "</Property>",
                "</Data>",
                "",
            ]),
            1,
        )
        patched = patch_npc_spawn(source)
        self.assertEqual(patched, patch_npc_spawn(patched))
        self.assertEqual(patched.count('value="GcNPCPlacementInfo"'), 4)
        self.assertEqual(patched.count('PlacementRuleId" value="POLO"'), 1)
        self.assertEqual(patched.count('PlacementRuleId" value="GENERIC"'), 2)
        guest = patched.split('PlacementRuleId" value="GENERIC"', 1)[1]
        guest = guest.split('PlacementRuleId" value="GENERIC"', 1)[1]
        self.assertIn('AlienRace" value="Robots"', guest)
        self.assertIn('SpawnAnyMajorRace" value="true"', guest)
        self.assertIn(f'SpawnChance" value="{STATION_CHANCE}"', guest)
        self.assertIn('MustPlace" value="false"', guest)
        polo = patched.split('PlacementRuleId" value="POLO"', 1)[1].split('value="GcNPCPlacementInfo"', 1)[0]
        self.assertIn('AlienRace" value="Traders"', polo)
        self.assertNotIn('AlienRace" value="Diplomats"', polo)

    def test_four_skins_and_the_stone_pack(self) -> None:
        descriptor = skin_descriptor_mxml()
        ET.fromstring(descriptor)
        for stem, _file, _colour, _scale in SKINS:
            self.assertIn(f'value="{_SKIN_IDS[stem]}"', descriptor)
            self.assertIn(f"{stem}.SCENE.MBIN", descriptor)
        entity = stone_entity_mxml()
        self.assertIn('SimpleInteractionType" value="GenericReward"', entity)
        self.assertIn('value="R_NH_KBWORD"', entity)
        with tempfile.TemporaryDirectory() as tmp:
            skins = write_skins(Path(tmp))
            stones = write_knowledge_stones(Path(tmp))
            names = {path.name for path in skins}
            self.assertIn("KOBOLD.SCENE.MXML", names)
            self.assertIn("DRAGONBLOOD.SCENE.MXML", names)
            self.assertIn("HALFDRAGON.SCENE.MXML", names)
            self.assertIn("DRAGONKIN.SCENE.MXML", names)
            self.assertIn("SPEAK.ENTITY.MXML", names)
            self.assertIn("KOBOLDS.DESCRIPTOR.MXML", names)
            for path in (*skins, *stones):
                if path.suffix == ".MXML" and "GEOMETRY.DATA" not in path.name:
                    ET.fromstring(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
