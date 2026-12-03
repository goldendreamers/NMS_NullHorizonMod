import html
import unittest

from hebrew_loc import HEBREW_KEYCAP, apply_table, finish, label_for, prepare, to_visual


class HebrewLocTests(unittest.TestCase):
    def test_pure_hebrew_is_reversed_for_left_to_right_drawing(self):
        self.assertEqual(to_visual("שלום"), "םולש")

    def test_id_is_not_translated(self):
        job = prepare("BUILDING_TERMINAL")
        self.assertIsNone(job.mt_input)
        self.assertEqual(job.final, "BUILDING_TERMINAL")

    def test_icon_and_percent_tokens_stay_intact(self):
        source = "<IMG>PULSEJUMP<> to engage warp systems"
        job = prepare(source)
        self.assertNotIn("<IMG>", job.mt_input)
        self.assertIn("XH0HX", job.mt_input)
        final = finish(job, job.mt_input.replace("to engage warp systems", "להפעלת מערכות עיוות"))
        self.assertIn("<IMG>PULSEJUMP<>", final)
        self.assertNotIn("engage", final)

    def test_percent_token_is_not_reversed(self):
        job = prepare("%ITEM% Unavailable")
        final = finish(job, "לא זמין XH0HX")
        self.assertIn("%ITEM%", final)
        self.assertNotIn("Unavailable", final)
        self.assertNotIn("XH0HX", final)

    def test_parentheses_and_two_tokens_keep_reading_order(self):
        visual = to_visual("יעד משימה: %MISSION% (%JUMPS% קפיצות)")
        self.assertEqual(visual, ")תוציפק %JUMPS%( %MISSION% :המישמ דעי")
        self.assertIn("%MISSION%", visual)
        self.assertIn("%JUMPS%", visual)

    def test_newline_tag_stays_in_source_order(self):
        visual = to_visual("שקט.<NEWLINE>הסאגה")
        self.assertIn("<NEWLINE>", visual)
        self.assertNotIn(">NEWLINE<", visual)

    def test_flipped_newline_is_repaired(self):
        from hebrew_loc import repair_stored
        source = "The plaque is cold.<NEWLINE>The saga ended."
        stored = ".המייתסה הגאסה >NEWLINE<.רק חולה"
        fixed = repair_stored(source, stored)
        self.assertIn("<NEWLINE>", fixed)
        self.assertNotIn(">NEWLINE<", fixed)

    def test_ruined_icon_line_stays_english(self):
        from hebrew_loc import repair_stored
        source = "Press <IMG>SCAN<> to scan"
        ruined = "נקותס >NACS>GMI<"
        self.assertEqual(repair_stored(source, ruined), source)

    def test_style_span_stays_parseable(self):
        visual = to_visual("<FUEL>אדום<> והמשיכו")
        self.assertIn("<FUEL>םודא<>", visual)
        self.assertTrue(visual.endswith("<FUEL>םודא<>"))

    def test_sentinel_name_is_hebrew_before_translation(self):
        job = prepare("Destroy the Sentinel")
        self.assertIn("סנטינל", job.mt_input)
        self.assertNotIn("Sentinel", job.mt_input)

    def test_override_skips_translator(self):
        job = prepare("Life Support")
        self.assertIsNone(job.mt_input)
        self.assertTrue(any("\u05d0" <= ch <= "\u05ea" for ch in job.final))
        self.assertNotIn("Life", job.final)

    def test_keycaps_follow_the_hebrew_keyboard(self):
        self.assertEqual(HEBREW_KEYCAP["A"], "ש")
        self.assertEqual(HEBREW_KEYCAP["E"], "ק")
        self.assertEqual(HEBREW_KEYCAP["K"], "ל")
        self.assertEqual(HEBREW_KEYCAP["L"], "ך")
        self.assertNotEqual(HEBREW_KEYCAP["A"], "א")

    def test_space_bar_is_not_outer_space(self):
        source = """<?xml version="1.0" encoding="utf-8"?>
<Data template="cTkLocalisationTable">
	<Property name="Table">
		<Property name="Table" value="TkLocalisationEntry" _id="PC_KEYBOARD_SPACE">
			<Property name="Id" value="PC_KEYBOARD_SPACE" />
			<Property name="English" value="Space" />
			<Property name="French" value="" />
			<Property name="USEnglish" value="" />
		</Property>
		<Property name="Table" value="TkLocalisationEntry" _id="PC_KEYBOARD_E">
			<Property name="Id" value="PC_KEYBOARD_E" />
			<Property name="English" value="E" />
			<Property name="French" value="" />
			<Property name="USEnglish" value="" />
		</Property>
	</Property>
</Data>
"""
        updated = apply_table(source, {"Space": "מרחב", "E": "א"})
        self.assertIn('value="%s"' % to_visual("רווח"), updated)
        self.assertNotIn("מרחב", updated)
        self.assertIn('value="ק"', updated)
        self.assertNotIn('value="א"', updated)

    def test_chat_shortcuts_use_the_hebrew_keycap(self):
        self.assertEqual(label_for("UI_CHAT_COMMAND_LOCAL_SHORT", "l"), "ך")
        self.assertEqual(label_for("UI_CHAT_COMMAND_PARTY_SHORT", "g"), "ע")
        self.assertEqual(label_for("UI_CHAT_COMMAND_INVITE_SHORT", "i"), "ן")
        self.assertEqual(label_for("UI_CHAT_COMMAND_KICK_SHORT", "k"), "ל")
        self.assertEqual(label_for("UI_CHAT_COMMAND_JOIN_SHORT", "j"), "ח")
        self.assertEqual(label_for("UI_CHAT_COMMAND_WHISPER_SHORT", "w"), "'")
        self.assertEqual(label_for("BUI_I", "i"), None)

    def test_table_writes_both_english_columns(self):
        source = """<?xml version="1.0" encoding="utf-8"?>
<Data template="cTkLocalisationTable">
	<Property name="Table">
		<Property name="Table" value="TkLocalisationEntry" _id="UI_DEMO">
			<Property name="Id" value="UI_DEMO" />
			<Property name="English" value="Warp unavailable" />
			<Property name="French" value="" />
			<Property name="USEnglish" value="" />
		</Property>
	</Property>
</Data>
"""
        job = prepare("Warp unavailable")
        updated = apply_table(source, {"Warp unavailable": job.final})
        self.assertIn('name="English" value="%s"' % html.escape(job.final, quote=True).replace("&#x27;", "'"), updated)
        self.assertEqual(updated.count(job.final), 2)
        self.assertIn('name="French" value=""', updated)


class HebrewKeyTests(unittest.TestCase):
    def test_prompt_icon_keeps_the_frame_and_replaces_the_letter(self):
        from pathlib import Path

        from hebrew_keys import decode_alpha, repaint

        source_path = Path(__file__).resolve().parent / ".work" / "keys" / "src" / "KEY.E.DDS"
        if not source_path.exists():
            self.skipTest("key icon source is not downloaded")
        original = source_path.read_bytes()
        painted = repaint(original, "KEY.E")
        self.assertEqual(len(painted), len(original))
        self.assertNotEqual(painted, original)
        width, height, before = decode_alpha(original)
        _, _, after = decode_alpha(painted)
        self.assertEqual((width, height), (32, 32))

        def ring(alpha):
            total = 0
            for y in range(height):
                for x in range(width):
                    if x < 4 or y < 4 or x >= width - 4 or y >= height - 4:
                        if alpha[y * width + x] > 200:
                            total += 1
            return total

        self.assertAlmostEqual(ring(before), ring(after), delta=8)
        self.assertGreater(max(after[y * width + x] for y in range(12, 22) for x in range(10, 22)), 200)


if __name__ == "__main__":
    unittest.main()
