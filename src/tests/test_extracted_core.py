"""Tests for the extracted Null Horizon AI NPC, Story, and Lexicon core."""

import re
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon import (
    AlienFaction,
    AlienLexicon,
    NPCAIAgent,
    NPCAIAgentConfig,
    Stage,
    StoryDirector,
    generate_survivor,
)
from null_horizon.npc_ai_agent import clean_nms_text, infer_race_from_loc_id, sanitize_llm_reply
from null_horizon.proc_structures import structures_for_seed
from null_horizon.traveler_memory import TravelerMemory, detect_branch_request


class TestExtractedNullHorizonCore(unittest.TestCase):
    def test_story_director_five_act_progression(self) -> None:
        story = StoryDirector()
        self.assertEqual(story.current_stage, Stage.ACT1_REPAIR_SURVEY)
        story.record_event("scan_discovery", 2)
        story.record_event("crafted_metal_plating", 1)
        self.assertEqual(story.current_stage, Stage.ACT2_SURVIVOR_STEALTH)
        story.record_event("talked_npc")
        story.record_event("evaded_sweep")
        self.assertEqual(story.current_stage, Stage.ACT3_MONOLITH_HAVEN)
        story.record_event("word_learned", 1)
        story.record_event("built_haven")
        self.assertEqual(story.current_stage, Stage.ACT4_ORBITAL_RELAY)
        story.record_event("reached_orbit")
        story.record_event("docked_station")
        self.assertEqual(story.current_stage, Stage.ACT5_SANCTUARY_GATE)
        story.record_event("warped_star")
        story.record_event("activated_gate")
        self.assertEqual(story.current_stage, Stage.FREE_SANDBOX_EPOCH)
        self.assertEqual(len(story.lore_entries), 6)

    def test_branch_choice_updates_story_and_prompt(self) -> None:
        story = StoryDirector()
        self.assertEqual(story.branch_choice, "undecided")
        story.record_event("chose_escape")
        self.assertEqual(story.get_current_info()["branch_choice"], "escape")
        self.assertIn("GHOST RUN", story.get_current_info()["chapter"])
        story.record_event("chose_fight")
        self.assertEqual(story.get_current_info()["branch_choice"], "fight")
        self.assertIn("STAND & FIGHT", story.get_current_info()["chapter"])

        agent = NPCAIAgent(generate_survivor(77), story, NPCAIAgentConfig())
        p_lang = agent.build_system_prompt(speaker_role="Gek trader", is_alien_speech=True)
        self.assertIn("first-person spoken", p_lang)
        self.assertIn("STAND & FIGHT", p_lang)
        self.assertIn("GENERAL DIRECTION ONLY", p_lang)
        self.assertNotIn("1.", story.get_current_info()["direction"])
        story.record_event("chose_escape")
        self.assertEqual(story.branch_choice, "escape")
        self.assertIn("change to fighting", story.general_direction().lower())
        self.assertIn("null interval", story.general_direction().lower())
        self.assertIn("quiet star", story.general_direction().lower())
        self.assertIn("Sable", story.general_direction())

    def test_memory_keeps_player_choice_until_the_game_changes(self) -> None:
        mem = TravelerMemory(path=None)
        self.assertEqual(detect_branch_request("I want to flee", "fight"), "escape")
        self.assertEqual(detect_branch_request("switch", "fight"), "escape")
        mem.branch = "fight"
        mem.branch_source = "game"
        mem.game_branch = "fight"
        mem.remember_player_line("My name is Nimrod and I want to flee")
        self.assertEqual(mem.name, "Nimrod")
        self.assertEqual(mem.branch, "escape")
        self.assertEqual(mem.branch_source, "player")
        mem.note_game_branch("fight")
        self.assertEqual(mem.branch, "escape")
        mem.note_game_branch("escape")
        self.assertEqual(mem.branch_source, "game")
        sites = structures_for_seed(mem.seed or 7)
        again = structures_for_seed(mem.seed or 7)
        self.assertEqual(sites, again)
        self.assertEqual(len(sites), 11)
        self.assertTrue(any(site.kind == "derelict hull" for site in sites))
        self.assertIn("bearing", sites[0].rumor)

    def test_mission_table_has_switch_finale_and_structures(self) -> None:
        import importlib.util

        path = Path(__file__).resolve().parents[2] / "src" / "mod_data" / "build_null_horizon_mxml.py"
        spec = importlib.util.spec_from_file_location("build_nh", path)
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mod)
        xml = mod.build_modmissiontable_mxml()
        self.assertIn('MissionID" value="NH_SWITCH"', xml)
        self.assertIn('MissionID" value="NH_FINALE"', xml)
        self.assertIn('MissionID" value="NH_SITES"', xml)
        self.assertIsNone(re.search(
            r'value="GcRewardMission">\s*<Property name="GcRewardMission">\s*<Property name="Mission" value="NH_SITES"',
            xml,
        ))
        self.assertNotIn("R_NH_SIDES", xml)
        esc_choice = xml.split('_id="R_NH_ESCAPE"', 1)[1].split('_id="R_NH_FIGHT"', 1)[0]
        fight_choice = xml.split('_id="R_NH_FIGHT"', 1)[1].split("StartConditionTest", 1)[0]
        self.assertIn('value="NH_PURSUE"', esc_choice)
        self.assertNotIn('value="NH_SITES"', fight_choice)
        quiet = xml.split('_id="R_NH_QUIET"', 1)[1].split("_id=", 1)[0]
        for dropped in ("NH_SITES", "NH_ORBIT", "NH_LEDGER", "NH_VIGIL", "NH_MONO", "NH_SCOUT", "NH_TOWN", "NH_SABLE"):
            self.assertIn(f'value="{dropped}"', quiet)
        town = xml.split('MissionID" value="NH_TOWN"', 1)[1].split('MissionID" value="', 1)[0]
        sable = xml.split('MissionID" value="NH_SABLE"', 1)[1].split('MissionID" value="NH_CREW"', 1)[0]
        self.assertIn('AutoStart" value="None"', town)
        self.assertIn('AutoStart" value="None"', sable)
        self.assertIn("CrashedFreighter", xml)
        self.assertIn("Portal", xml)
        self.assertIn("R_NH_TO_ESC", xml)
        self.assertIn("R_NH_TO_FGT", xml)
        esc = xml.split('_id="R_NH_TO_ESC"', 1)[1].split('_id="R_NH_TO_FGT"', 1)[0]
        fgt = xml.split('_id="R_NH_TO_FGT"', 1)[1].split("StartConditionTest", 1)[0]
        self.assertIn("GcRewardCompleteMission", esc)
        self.assertIn('value="NH_GO_FIGHT"', esc)
        self.assertIn("GcRewardCompleteMission", fgt)
        self.assertIn('value="NH_GO_ESCAPE"', fgt)
        self.assertIn('MissionID" value="NH_PURSUE"', xml)
        self.assertIn('MissionID" value="NH_SWARM"', xml)
        self.assertIn('MissionID" value="NH_EVAC"', xml)
        self.assertIn('value="NH_EVAC"', xml.split('MissionID" value="NH_GO_ESCAPE"', 1)[1].split('MissionID" value="NH_GO_FIGHT"', 1)[0])
        self.assertIn('value="NH_SWARM"', xml.split('MissionID" value="NH_GO_FIGHT"', 1)[1].split('MissionID" value="NH_PURSUE"', 1)[0])
        self.assertIn('NumSquads" value="4"', xml)
        self.assertGreaterEqual(xml.count('LivingPirates" value="0"'), 5)
        self.assertIn("Iris. The caches can burn.", mod.build_loctable_mxml())
        from null_horizon.proc_structures import quiet_star_for_seed, one_rumor
        self.assertEqual(quiet_star_for_seed(7), quiet_star_for_seed(7))
        self.assertIn("quiet star", one_rumor(7, 4).lower())
        from null_horizon.proc_structures import margin_file_for_seed
        self.assertEqual(margin_file_for_seed(7), margin_file_for_seed(7))
        self.assertIn("margin file", one_rumor(7, 3).lower())
        self.assertIn('MissionID" value="NH_NPC_IRIS"', xml)
        iris = xml.split('MissionID" value="NH_NPC_IRIS"', 1)[1].split('MissionID" value="NH_NPC_KEEL"', 1)[0]
        self.assertIn('PulseEncounterID" value="NH_VIS_IRIS"', iris)
        self.assertIn('UsePulseEncounterObjectAsAttachment" value="true"', iris)
        self.assertIn('value="R_NH_EGG_IRIS"', iris)
        self.assertIn("SE_NH_IRIS", iris)
        self.assertNotIn("R_NH_PETS", xml)
        keel = xml.split('MissionID" value="NH_NPC_KEEL"', 1)[1].split('MissionID" value="NH_NPC_VESS"', 1)[0]
        self.assertIn('PulseEncounterID" value="NH_VIS_KEEL"', keel)
        vess = xml.split('MissionID" value="NH_NPC_VESS"', 1)[1].split('MissionID" value="NH_SABLE"', 1)[0]
        self.assertIn('PulseEncounterID" value="NH_VIS_VESS"', vess)
        sable = xml.split('MissionID" value="NH_SABLE"', 1)[1].split('MissionID" value="NH_CREW"', 1)[0]
        self.assertNotIn("NH_VIS_", sable)
        evac = xml.split('_id="NH_EVAC"', 1)[1].split('_id="NH_FINALE"', 1)[0]
        self.assertIn('PulseEncounterID" value="NH_VIS_CREW"', evac)
        self.assertIn('UsePulseEncounterObjectAsAttachment" value="true"', evac)
        import tempfile
        from null_horizon.crew_presence import write_scenes
        with tempfile.TemporaryDirectory() as tmp:
            write_scenes(Path(tmp))
            crew = Path(tmp, "MODELS/PLANETS/CREATURES/NULLHORIZON/CREW.SCENE.MXML").read_text()
            iris_scene = Path(tmp, "MODELS/PLANETS/CREATURES/NULLHORIZON/IRIS.SCENE.MXML").read_text()
            town = Path(tmp, "MODELS/PLANETS/CREATURES/NULLHORIZON/TOWN.SCENE.MXML").read_text()
        self.assertIn("BUTTERFLY.SCENE.MBIN", crew)
        self.assertIn("BIRD.SCENE.MBIN", crew)
        self.assertIn("HERMITCRAB.SCENE.MBIN", crew)
        self.assertIn("BUTTERFLY.SCENE.MBIN", iris_scene)
        self.assertNotIn("HERMITCRAB.SCENE.MBIN", iris_scene)
        self.assertGreaterEqual(town.count("BIRD.SCENE.MBIN"), 2)
        self.assertIn('MissionID" value="NH_TOWN"', xml)
        self.assertIn("Settlement_Hub", xml)
        self.assertIn("Join my crew", mod.build_loctable_mxml())
        self.assertIn("you start alone", mod.build_loctable_mxml().lower())
        self.assertIn('MissionID" value="NH_CREW"', xml)
        self.assertIn('MissionID" value="NH_LEDGER"', xml)
        self.assertIn('MissionID" value="NH_VIGIL"', xml)
        self.assertIn('MissionID" value="NH_MONO"', xml)
        self.assertIn('MissionID" value="NH_SCOUT"', xml)
        self.assertIn('value="4813"', xml)
        self.assertIn("Monolith", xml)
        self.assertIn('value="Butterfly"', xml)
        self.assertIn('value="Bird"', xml)
        self.assertIn('value="Crab"', xml)
        self.assertIn('value="Iris"', xml)
        self.assertIn('value="Keel"', xml)
        self.assertIn('value="Vess"', xml)
        self.assertIn("SE_NH_MUSTER", xml)
        self.assertIn("You are no longer a rumor.", mod.build_loctable_mxml())
        ship = xml.split('MissionID" value="NH_SHIP"', 1)[1].split('MissionID" value="NH_SHIP2"', 1)[0]
        self.assertEqual(ship.count("GcMissionSequenceWaitForWarps"), 10)
        self.assertEqual(ship.count('AutoOpen" value="true"'), 5)
        self.assertIn('RestartOnCompletion" value="false"', ship)
        self.assertIn("Keep the ship mean", ship)
        late = xml.split('MissionID" value="NH_SHIP2"', 1)[1]
        self.assertEqual(late.count("GcMissionSequenceWaitForWarps"), 2)
        self.assertIn('AutoOpen" value="true"', late)
        loc = mod.build_loctable_mxml()
        self.assertEqual(loc.count("this solar system"), 12)
        self.assertIn("I get meaner", loc)

    def test_empty_worlds_change_shape_and_stay_sparse(self) -> None:
        from null_horizon.empty_worlds import landmark_inserts, patch_building_table, patch_dead_biome, patch_object_list

        source = """
<Property name="Landmarks" value="GcObjectSpawnData" _index="0">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/WIRECELLS/WIRECELLMEGATREE.SCENE.MBIN" />
<Property name="Coverage" value="0.130000" />
<Property name="FlatDensity" value="0.016000" />
<Property name="Placement" value="JAMESPATCH" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
<Property name="Landmarks" value="GcObjectSpawnData" _index="1">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/WIRECELLS/WIRECELLBLOCK.SCENE.MBIN" />
<Property name="Coverage" value="0.400000" />
<Property name="FlatDensity" value="0.040000" />
<Property name="Placement" value="FOREST" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
<Property name="Objects" value="GcObjectSpawnData" _index="0">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/WIRECELLS/WIRECELLFLOATCUBE.SCENE.MBIN" />
<Property name="Coverage" value="0.200000" />
<Property name="FlatDensity" value="0.020000" />
<Property name="Placement" value="BLANKETCLUMP" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
<Property name="Objects" value="GcObjectSpawnData" _index="1">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/HEXAGON/HUGEOBJECT.SCENE.MBIN" />
<Property name="Coverage" value="0.100000" />
<Property name="FlatDensity" value="0.030000" />
<Property name="Placement" value="BLANKETCLUMP" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
<Property name="Objects" value="GcObjectSpawnData" _index="2">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/SHARDS/TALLSHARD.SCENE.MBIN" />
<Property name="Coverage" value="0.080000" />
<Property name="FlatDensity" value="0.010000" />
<Property name="Placement" value="BLANKETCLUMP" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
<Property name="Objects" value="GcObjectSpawnData" _index="3">
<Property name="Filename" value="MODELS/PLANETS/BIOMES/WEIRD/MSTRUCTURES/MSTRUCTURE.SCENE.MBIN" />
<Property name="Coverage" value="0.400000" />
<Property name="FlatDensity" value="0.040000" />
<Property name="Placement" value="FOREST" />
<Property name="MinHeight" value="-1.000000" />
<Property name="MaxHeight" value="128.000000" />
</Property>
"""
        landmarks = landmark_inserts([source])
        self.assertEqual(landmarks.count("WIRECELLMEGATREE.SCENE.MBIN"), 1)
        self.assertIn('Coverage" value="0.040000"', landmarks)
        self.assertNotIn('Coverage" value="0.400000"', landmarks)
        self.assertIn('Placement" value="SPARSECLUMP"', landmarks)
        self.assertNotIn("BLANKETCLUMP", landmarks)
        self.assertIn('MaxHeight" value="42.000000"', landmarks)
        objects = patch_object_list('<Property name="Landmarks" />\n<Property name="Objects" />\n', landmarks)
        self.assertEqual(objects.count("WIRECELLMEGATREE.SCENE.MBIN"), 1)
        again = patch_object_list(objects, landmarks)
        self.assertEqual(again.count("WIRECELLMEGATREE.SCENE.MBIN"), 1)

        biome = """
<Property name="NoiseLayers">
<Property name="Hill" value="1.000000" />
<Property name="Mountain" value="1.000000" />
<Property name="Rock" value="1.000000" />
<Property name="Elevation" value="1.000000" />
<Property name="Continent" value="1.000000" />
<Property name="GridLayers">
<Property name="Small" value="0.750000" />
<Property name="Large" value="0.750000" />
<Property name="Features">
<Property name="River" value="1.000000" />
<Property name="Crater" value="1.000000" />
<Property name="Arches" value="1.000000" />
<Property name="ArchesSmall" value="1.000000" />
<Property name="Blobs" value="1.000000" />
<Property name="BlobsSmall" value="1.000000" />
<Property name="ForceContinentalNoise" value="false" />
"""
        patched_biome = patch_dead_biome(biome)
        self.assertIn('Continent" value="0.220000"', patched_biome)
        self.assertIn('Small" value="1.550000"', patched_biome)
        self.assertIn('Arches" value="1.700000"', patched_biome)
        self.assertIn('ArchesSmall" value="1.450000"', patched_biome)
        self.assertIn('ForceContinentalNoise" value="false"', patched_biome)

        def building(class_name: str, dead: str, normal: str, abandoned: str) -> str:
            return f"""
<Property name="{class_name}" value="GcBuildingDefinitionData">
<Property name="Density">
<Property name="Dead" value="{dead}" />
<Property name="Low" value="3.000000" />
</Property>
</Property>
<Property name="{class_name}" value="GcBuildingFilename">
<Property name="LSystem">
<Property name="Normal" value="{normal}" />
<Property name="AbandonedSystem" value="{abandoned}" />
</Property>
<Property name="Scene">
<Property name="Normal" value="{normal}" />
<Property name="AbandonedSystem" value="{abandoned}" />
</Property>
<Property name="WFC">
<Property name="Normal" value="" />
<Property name="AbandonedSystem" value="" />
</Property>
</Property>
"""

        table = "\n".join([
            building("Factory", "0.000000", "FACTORY.LSYSTEM.MBIN", "FACTORY_ABANDONED.LSYSTEM.MBIN"),
            building("Harvester", "0.000000", "HARVESTER.SCENE.MBIN", "HARVESTER.SCENE.MBIN"),
            building("DroneHive", "0.000000", "HIVE.SCENE.MBIN", "HIVE.SCENE.MBIN"),
            building("LargeBuilding", "0.000000", "LARGE.SCENE.MBIN", "LARGE.SCENE.MBIN"),
            building("StoryGlitch", "0.000000", "GLITCH.SCENE.MBIN", "GLITCH.SCENE.MBIN"),
            building("Depot", "0.000000", "DEPOT.SCENE.MBIN", "DEPOT.SCENE.MBIN"),
            building("Ruin", "1.000000", "PROCRUINS.SCENE.MBIN", "PROCRUINS.SCENE.MBIN"),
            building("Plaque", "3.000000", "PLAQUE.SCENE.MBIN", "PLAQUE.SCENE.MBIN"),
            building("Shelter", "0.000000", "SHACK.LSYSTEM.MBIN", "SHACK.LSYSTEM.MBIN"),
        ])
        patched = patch_building_table(table)
        self.assertIn('name="Factory" value="GcBuildingDefinitionData"', patched)
        factory = patched.split('name="Factory" value="GcBuildingDefinitionData"', 1)[1].split('name="Harvester"', 1)[0]
        self.assertIn('Dead" value="1.200000"', factory)
        self.assertIn('Low" value="3.000000"', factory)
        self.assertIn("FACTORY.LSYSTEM.MBIN", factory)
        ruin = patched.split('name="Ruin" value="GcBuildingFilename"', 1)[1].split('name="Plaque"', 1)[0]
        self.assertIn("HUGEOBJECT.SCENE.MBIN", ruin)
        self.assertIn('Normal" value="PROCRUINS.SCENE.MBIN"', ruin)
        shelter = patched.split('name="Shelter" value="GcBuildingFilename"', 1)[1]
        self.assertIn('AbandonedSystem" value="SHACK.LSYSTEM.MBIN"', shelter)
        self.assertNotIn("AbandonedSystemProbability", patched)

    def test_corner_hints_show_for_a_minute_then_stop(self) -> None:
        from null_horizon.corner_hints import patch_ui_globals

        sample = """
<Property name="NotificationMissionHintTime" value="21.000000" />
<Property name="NotificationMissionHintTimeSecondary" value="15.000000" />
<Property name="NotificationMessageCycleTime" value="4.000000" />
<Property name="NotificationMissionHintPauseTime">
<Property name="X" value="5.000000" />
<Property name="Y" value="30.000000" />
</Property>
<Property name="NotificationMissionHintPauseTimeCritical">
<Property name="X" value="0.000000" />
<Property name="Y" value="0.000000" />
</Property>
<Property name="NotificationMissionHintPauseTimeSecondary">
<Property name="X" value="20.000000" />
<Property name="Y" value="60.000000" />
</Property>
"""
        patched = patch_ui_globals(sample)
        self.assertIn('NotificationMissionHintTime" value="60.000000"', patched)
        self.assertIn('NotificationMissionHintTimeSecondary" value="60.000000"', patched)
        self.assertIn('NotificationMessageCycleTime" value="60.000000"', patched)
        self.assertNotIn('value="4.000000"', patched)
        self.assertNotIn('value="5.000000"', patched)
        self.assertEqual(patched.count("3600.000000"), 6)

    def test_lexicon_incremental_translation(self) -> None:
        lex = AlienLexicon()
        before = lex.translate_text(AlienFaction.KORVEX_LATTICE, "Warning traveler near station!")
        self.assertEqual(before["known_words"], 0)
        self.assertEqual(before["unknown_words"], 3)
        lex.learn_word(AlienFaction.KORVEX_LATTICE, "warning")
        after = lex.translate_text(AlienFaction.KORVEX_LATTICE, "Warning traveler near station!")
        self.assertIn("[warning]", after["text"])
        self.assertEqual(after["known_words"], 1)

    def test_ai_agent_rewrites_vanilla_dialogue_async_with_offline_fallback(self) -> None:
        story = StoryDirector()
        prof = generate_survivor(313)
        cfg = NPCAIAgentConfig(api_url="http://127.0.0.1:59999/v1/chat/completions", request_timeout_sec=0.05)
        agent = NPCAIAgent(prof, story, cfg)
        agent.update_world_context(planet_name="Eissentam Prime", nms_race="Korvax")

        prompt = agent.build_system_prompt()
        self.assertIn("Korvax", prompt)
        self.assertIn("ACT I // NULL HORIZON AWAKENING", prompt)
        self.assertEqual(infer_race_from_loc_id("WAR_FILLER_DESC_11"), "Vy'keen warrior")
        self.assertEqual(infer_race_from_loc_id("TRA_FILLER_DESC_18"), "Gek trader")
        self.assertEqual(infer_race_from_loc_id("FTH_NPC_DESC_1"), "Traveller wanderer")
        self.assertEqual(
            clean_nms_text("Agony <DELAY>0.5<> and <STELLAR>kzzktt<> static"),
            "Agony and kzzktt static",
        )
        self.assertEqual(
            sanitize_llm_reply('"Scan two specimens with your Analysis Visor."', 380),
            "Scan two specimens with your Analysis Visor.",
        )
        self.assertEqual(
            sanitize_llm_reply('The Vy\'keen snorts. "Craft Metal Plating now."', 380),
            'The Vy\'keen snorts. "Craft Metal Plating now."',
        )

        done = threading.Event()
        received: list[tuple[str, bool]] = []

        def _cb(text: str, from_llm: bool) -> None:
            received.append((text, from_llm))
            done.set()

        immediate = agent.rewrite_vanilla_dialogue_async(
            "The Korvax entity tilts its casing toward your multi-tool.", _cb
        )
        self.assertTrue(len(immediate) > 0)
        self.assertTrue(done.wait(timeout=2.0))
        self.assertEqual(len(received), 1)
        self.assertFalse(received[0][1])
        self.assertIn("ACT I", received[0][0])
        from null_horizon.npc_ai_agent import ship_voice_rules
        rules = ship_voice_rules()
        self.assertIn("this solar system", rules)
        self.assertIn("polite and vicious", rules)
        self.assertIn("worse", rules)
        offline, from_llm = agent.consult_traveler("Should I warp again?")
        self.assertFalse(from_llm)
        self.assertIn("this solar system", offline)
        self.assertIn("worse", offline)

    def test_lattice_craft_replace_stock_pirates(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "build_null_horizon_mxml",
            Path(__file__).resolve().parents[1] / "mod_data" / "build_null_horizon_mxml.py",
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        xml = mod.build_modmissiontable_mxml()
        pursue = xml.split('_id="NH_PURSUE"', 1)[1].split('name="Missions"', 1)[0]
        swarm = xml.split('_id="NH_SWARM"', 1)[1].split('name="Missions"', 1)[0]
        fight = xml.split('_id="NH_GO_FIGHT"', 1)[1].split('name="Missions"', 1)[0]
        self.assertEqual(pursue.count('AttackDefinition" value="NH_RECON"'), 3)
        self.assertIn('AttackDefinition" value="NH_FLANK"', swarm)
        self.assertIn('AttackDefinition" value="NH_GUN"', swarm)
        self.assertIn('AttackDefinition" value="NH_HARV"', swarm)
        self.assertIn('AttackDefinition" value="NH_SWARM"', swarm)
        self.assertIn('AttackDefinition" value="NH_FLANK"', fight)
        self.assertNotIn('AttackDefinition" value="PIRATE"', xml)
        from null_horizon.lattice_enemies import patch_attack_table
        table = """
<Property name="Definitions" value="GcShipAICombatDefinition" _id="PIRATE">
<Property name="Id" value="PIRATE" />
<Property name="Behaviour" value="SPACE" />
<Property name="PlanetBehaviour" value="PLANET" />
<Property name="Engine" value="SPACE_HARD" />
<Property name="PlanetEngine" value="PLANET_HARD" />
<Property name="Reward" value="PIRATELOOT" />
<Property name="Health" value="5200" />
<Property name="LevelledExtraHealth" value="14000" />
<Property name="CapOneShotDamagePercent" value="0.000000" />
<Property name="DamageMultiplier" value="SHIP_HULL" />
<Property name="Shield" value="STRONG" />
<Property name="UsesShieldGenerators" value="false" />
<Property name="Gun" value="AISHIPGUN" />
<Property name="LaserDamageLevel" value="1" />
<Property name="AutofollowDistance" value="120.000000" />
</Property>
<Property name="BehaviourTable" value="GcShipAIAttackData" _id="SPACE">
<Property name="Id" value="SPACE" />
<Property name="GunDispersionAngle" value="5.500000" />
<Property name="GunFireRate" value="0.150000" />
<Property name="AttackWeaponRange" value="700.000000" />
<Property name="AttackAngle" value="30.000000" />
<Property name="AttackShootWaitTime" value="1.000000" />
<Property name="AttackShootTimeMin" value="1.000000" />
<Property name="AttackShootTimeMax" value="3.000000" />
<Property name="AttackApproachMinRange" value="300.000000" />
<Property name="AttackApproachMaxRange" value="800.000000" />
<Property name="AttackTooCloseRange" value="90.000000" />
<Property name="AttackTurnMultiplier" value="1.150000" />
<Property name="NumHitsBeforeBail" value="3000" />
<Property name="NumHitsBeforeReposition" value="2000" />
</Property>
<Property name="EngineTable" value="GcSpaceshipTravelData" _id="SPACE_EASY">
<Property name="Id" value="SPACE_EASY" />
<Property name="MinSpeed" value="10.000000" />
<Property name="MaxSpeed" value="60.000000" />
<Property name="BoostSpeed" value="900.000000" />
<Property name="TurnMin" value="0.600000" />
<Property name="TurnMax" value="1.200000" />
</Property>
<Property name="ShieldTable" value="GcSpaceshipShieldData" _id="WEAK">
<Property name="Id" value="WEAK" />
<Property name="Health" value="1200" />
<Property name="LevelledExtraHealth" value="12000" />
<Property name="RechargeTime" value="10.000000" />
<Property name="RechargeDelayTime" value="12.000000" />
<Property name="BlockHullDamageWhileActive" value="true" />
</Property>
"""
        patched = patch_attack_table(table)
        self.assertEqual(patched, patch_attack_table(patched))
        self.assertIn('_id="PIRATE"', patched)
        self.assertIn('_id="NH_RECON"', patched)
        self.assertIn('value="POLICEGUN"', patched)
        harv = patched.split('_id="NH_HARV"', 1)[1].split("_id=", 1)[0]
        self.assertIn('UsesShieldGenerators" value="true"', harv)
        self.assertIn('CapOneShotDamagePercent" value="0.250000"', harv)

    def test_loc_table_follows_selected_language(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "build_null_horizon_mxml",
            Path(__file__).resolve().parents[1] / "mod_data" / "build_null_horizon_mxml.py",
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        xml = mod.build_loctable_mxml()
        from null_horizon.lang import GAME_LANGUAGES

        self.assertIn("Iris. The caches can burn.", xml)
        self.assertIn("Join my crew", xml)
        self.assertIn("you start alone", xml.lower())
        entry_count = len(mod.LOC_ENTRIES) + len(mod.DRAGON_LOC_ENTRIES) + len(mod.KOBOLD_LOC_ENTRIES)
        for language in GAME_LANGUAGES:
            self.assertEqual(xml.count(f'name="{language}"'), entry_count)
        answer = xml.split('_id="NH_ACT1_OBJ"', 1)[1].split('value="TkLocalisationEntry"', 1)[0]
        self.assertIn('name="English" value="Answer the call"', answer)
        self.assertIn('name="USEnglish" value="Answer the call"', answer)
        self.assertIn('name="French" value="Prends l\'appel"', answer)
        self.assertIn('name="Japanese" value="通信を取れ"', answer)
        self.assertIn('name="SimplifiedChinese" value="接通讯"', answer)
        self.assertIn('name="TencentChinese" value="接通讯"', answer)
        self.assertIn('name="TraditionalChinese" value="接通訊"', answer)
        story = StoryDirector()
        agent = NPCAIAgent(generate_survivor(313), story, NPCAIAgentConfig())
        kept = agent.generate_offline_reply("Le Korvax incline son boîtier.")
        self.assertIn("boîtier", kept)
        self.assertNotIn("ACT I", kept)
        prompt = agent.build_system_prompt()
        self.assertIn("same language as the original line", prompt)


if __name__ == "__main__":
    unittest.main()
