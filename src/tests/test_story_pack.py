"""The shared story tables keep both mods, and the world overrides stay out."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from null_horizon.story_pack import WORLD_OVERRIDES


def _builder():
    path = Path(__file__).resolve().parents[1] / "mod_data" / "build_null_horizon_mxml.py"
    spec = importlib.util.spec_from_file_location("build_nh_story_pack", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class StoryPackTests(unittest.TestCase):
    def test_shared_tables_keep_the_story_and_the_dragon(self) -> None:
        module = _builder()
        loc = module.build_shared_loctable_mxml()
        missions = module.build_shared_mission_mxml()
        self.assertIn("Iris. The caches can burn.", loc)
        self.assertIn("Hunt a dragon", loc)
        self.assertIn("Guteviniyesu. Fama daga. Kine domu.", loc)
        self.assertEqual(missions.count('_id="NH_ACT1_AWAKEN"'), 1)
        self.assertEqual(missions.count('_id="NH_HUNT"'), 1)
        self.assertEqual(missions.count('_id="NH_WYRM"'), 1)
        self.assertNotIn("Hunt a dragon", module.build_loctable_mxml())
        self.assertNotIn('_id="NH_WYRM"', module.build_modmissiontable_mxml())

    def test_the_story_install_leaves_the_galaxy_alone(self) -> None:
        self.assertIn("gcsettlementglobals.mbin", WORLD_OVERRIDES)
        self.assertIn("gccreatureglobals.mbin", WORLD_OVERRIDES)
        self.assertIn("gcuiglobals.global.mbin", WORLD_OVERRIDES)
        self.assertIn("METADATA/SIMULATION/ENVIRONMENT/PLANETBUILDINGTABLE.MBIN", WORLD_OVERRIDES)
        self.assertIn("METADATA/SIMULATION/SOLARSYSTEM", WORLD_OVERRIDES)
        self.assertNotIn("LOCTABLE.MXML", WORLD_OVERRIDES)
        self.assertNotIn("METADATA/SIMULATION/MISSIONS/TABLES/MODMISSIONTABLE.MBIN", WORLD_OVERRIDES)


if __name__ == "__main__":
    unittest.main()
