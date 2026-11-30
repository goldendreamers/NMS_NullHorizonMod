"""Tests for the extracted Null Horizon AI NPC, Story, and Lexicon core."""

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
        self.assertIn('MissionID" value="NH_SABLE"', xml)
        self.assertIn("SE_NH_MUSTER", xml)
        self.assertIn("You are no longer a rumor.", mod.build_loctable_mxml())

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


if __name__ == "__main__":
    unittest.main()
