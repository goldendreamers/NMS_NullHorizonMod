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
            self.assertIn('AlienRace" value="Diplomats"', row)
        self.assertEqual(set(MASTERY), {"HELP", "MISC", "LORE", "DIRECTIONS", "TECH", "THREAT"})
        self.assertNotIn("TRADE", MASTERY)

    def test_talking_body_is_the_kobold_scene(self) -> None:
        patched = patch_npc_spawn(_npc_spawn())
        self.assertEqual(patched, patch_npc_spawn(patched))
        self.assertIn(KOBOLD_SCENE, patched)
        self.assertIn('SpawnChance" value="0.340000"', patched)
        self.assertIn('SpawnAnyMajorRace" value="true"', patched)
        self.assertEqual(len(set(_SKIN_IDS.values())), 4)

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
