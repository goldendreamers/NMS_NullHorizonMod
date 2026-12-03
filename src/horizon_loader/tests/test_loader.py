"""Horizon loader: per-save mods, profiles, and deploy."""

import io
import json
import sys
import tempfile
import threading
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from horizon_loader.__main__ import main
from horizon_loader.files import MAX_ZIP_BYTES, assert_zip_members
from horizon_loader.loader import Loader, format_status
from horizon_loader.model import LoaderError, file_overrides, resolve_order, slot_from_save_filename
from horizon_loader.server import LoaderServer


def write_mod(root: Path, mod_id: str, files: dict, **extra) -> Path:
    folder = root / mod_id
    content = folder / "content"
    for rel, text in files.items():
        path = content / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    data = {"id": mod_id, "name": extra.pop("name", mod_id)}
    data.update(extra)
    (folder / "horizon.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


class TestRules(unittest.TestCase):
    def test_save_slot_pairs(self) -> None:
        self.assertEqual(slot_from_save_filename("save.hg"), 1)
        self.assertEqual(slot_from_save_filename("save2.hg"), 1)
        self.assertEqual(slot_from_save_filename("save3.hg"), 2)
        self.assertEqual(slot_from_save_filename("save4.hg"), 2)
        self.assertEqual(slot_from_save_filename("SAVE10.hg"), 5)
        self.assertIsNone(slot_from_save_filename("mf_save.hg"))
        self.assertIsNone(slot_from_save_filename("save.hg.bak"))

    def test_dependency_loads_first_and_loops_keep_the_list(self) -> None:
        manifests = {
            "extra": SimpleNamespace(depends=("base",), load_after=(), load_before=()),
            "base": SimpleNamespace(depends=(), load_after=(), load_before=()),
            "loop-a": SimpleNamespace(depends=(), load_after=("loop-b",), load_before=()),
            "loop-b": SimpleNamespace(depends=(), load_after=("loop-a",), load_before=()),
        }
        order, warnings = resolve_order(["extra", "base"], manifests)
        self.assertEqual(order, ["base", "extra"])
        self.assertEqual(warnings, [])
        order, warnings = resolve_order(["loop-a", "loop-b"], manifests)
        self.assertEqual(order, ["loop-a", "loop-b"])
        self.assertTrue(any("loop" in warning for warning in warnings))

    def test_later_mod_owns_a_shared_file(self) -> None:
        skips, records = file_overrides(
            ["alpha", "beta"],
            {"alpha": {"a.txt", "shared.txt"}, "beta": {"shared.txt"}},
        )
        self.assertEqual(skips["alpha"], {"shared.txt"})
        self.assertEqual(skips["beta"], set())
        self.assertEqual(records, [{"path": "shared.txt", "winner": "beta", "loser": "alpha"}])

    def test_zip_members_reject_escape_and_huge_archives(self) -> None:
        with self.assertRaises(LoaderError):
            assert_zip_members([SimpleNamespace(filename="../x", file_size=1)])
        with self.assertRaises(LoaderError):
            assert_zip_members([SimpleNamespace(filename="a.txt", file_size=MAX_ZIP_BYTES + 1)])


class TestLoader(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.data = self.tmp / "data"
        self.game = self.tmp / "game"
        (self.game / "GAMEDATA").mkdir(parents=True)
        self.saves = self.tmp / "saves"
        self.saves.mkdir()
        self.mods_root = self.tmp / "mods"
        self.mods_root.mkdir()
        self.loader = Loader(self.data, self.game, self.saves)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def install_pair(self) -> None:
        write_mod(self.mods_root, "alpha", {"A.txt": "a", "shared.txt": "from-alpha"}, name="Alpha")
        write_mod(self.mods_root, "beta", {"shared.txt": "from-beta"}, name="Beta", loadAfter=["alpha"])
        self.loader.install(self.mods_root / "alpha")
        self.loader.install(self.mods_root / "beta")

    def save(self, slot: int) -> dict:
        return next(item for item in self.loader.view()["saves"] if item["slot"] == slot)

    def managed(self) -> list[Path]:
        mods = self.game / "GAMEDATA" / "MODS"
        if not mods.is_dir():
            return []
        return [path for path in mods.iterdir() if (path / ".horizon-loader.json").is_file()]

    def test_install_raw_folder_zip_and_reject_bad_archives(self) -> None:
        plain = self.mods_root / "Plain Mod"
        target = plain / "METADATA" / "A.MBIN"
        target.parent.mkdir(parents=True)
        target.write_text("x", encoding="utf-8")
        (plain / "b.txt").write_text("root", encoding="utf-8")
        content = plain / "content"
        content.mkdir()
        (content / "only.txt").write_text("inside", encoding="utf-8")
        installed = self.loader.install(plain)
        self.assertEqual(installed["id"], "plain-mod")
        stored = (self.data / "library" / "plain-mod" / "content" / "only.txt").read_text(encoding="utf-8")
        self.assertEqual(stored, "inside")
        self.assertFalse((self.data / "library" / "plain-mod" / "content" / "b.txt").exists())

        archive = self.tmp / "beta.zip"
        folder = write_mod(self.mods_root, "beta", {"B.txt": "b"}, name="Beta")
        with zipfile.ZipFile(archive, "w") as handle:
            for path in folder.rglob("*"):
                if path.is_file():
                    handle.write(path, path.relative_to(folder.parent).as_posix())
        self.loader.install(archive)
        self.assertTrue((self.data / "library" / "beta" / "content" / "B.txt").is_file())

        slipped = self.tmp / "slip.zip"
        with zipfile.ZipFile(slipped, "w") as handle:
            handle.writestr("../evil.txt", "no")
        with self.assertRaises(LoaderError):
            self.loader.install(slipped)
        self.assertFalse((self.tmp / "evil.txt").exists())

        empty = self.mods_root / "empty"
        empty.mkdir()
        with self.assertRaises(LoaderError):
            self.loader.install(empty)
        (self.mods_root / "beta" / "content" / "B.txt").write_text("b2", encoding="utf-8")
        again = self.loader.install(self.mods_root / "beta")
        self.assertEqual(again["id"], "beta")
        self.assertEqual([item["version"] for item in again["versions"]], ["0"])
        self.assertEqual((self.data / "library" / "beta" / "content" / "B.txt").read_text(encoding="utf-8"), "b2")
        self.assertEqual(len(self.loader.view()["mods"]), 2)

    def test_saves_keep_their_own_mods_and_profiles_are_copies(self) -> None:
        self.install_pair()
        self.loader.create_profile("Story", ["alpha"])
        self.loader.create_profile("Both", ["alpha", "beta"])
        self.loader.assign_save(1, "modded", name="One", profile_id="story")
        self.loader.assign_save(2, "modded", name="Two", profile_id="both")
        self.loader.set_save_mod(1, "beta", True)
        first = self.save(1)
        second = self.save(2)
        self.assertEqual(first["mods"], ["alpha", "beta"])
        self.assertEqual(second["mods"], ["alpha", "beta"])
        self.loader.set_save_mod(2, "beta", False)
        self.assertEqual(self.save(1)["mods"], ["alpha", "beta"])
        self.assertEqual(self.save(2)["mods"], ["alpha"])
        story = next(item for item in self.loader.view()["profiles"] if item["id"] == "story")
        self.assertEqual(story["mods"], ["alpha"])
        self.assertTrue(self.save(1)["drifted"])
        self.loader.delete_profile("story")
        self.assertEqual(self.save(1)["mods"], ["alpha", "beta"])
        self.assertTrue(self.save(1)["profileMissing"])

    def test_new_modded_save_copies_one_profile(self) -> None:
        self.install_pair()
        self.loader.assign_save(1, "modded", new_profile_name="Scout", mods=["beta", "alpha"])
        self.assertEqual(self.save(1)["mods"], ["alpha", "beta"])
        self.assertEqual(self.save(1)["profileId"], "scout")
        self.loader.assign_save(2, "vanilla", name="Clean")
        self.assertEqual(self.save(2)["kind"], "vanilla")
        self.assertEqual(self.save(2)["mods"], [])
        with self.assertRaises(LoaderError):
            self.loader.set_save_mod(2, "alpha", True)

    def test_vanilla_deploy_removes_managed_mods_and_leaves_foreign_folders(self) -> None:
        self.install_pair()
        self.loader.create_profile("Story", ["alpha", "beta"])
        self.loader.assign_save(1, "modded", profile_id="story")
        self.loader.deploy(1)
        mods = self.game / "GAMEDATA" / "MODS"
        shared = next(path for path in mods.rglob("shared.txt") if path.is_file())
        self.assertEqual(shared.read_text(encoding="utf-8"), "from-beta")
        alpha = next(path for path in self.managed() if path.name.endswith("_alpha"))
        self.assertFalse((alpha / "shared.txt").exists())
        self.assertTrue((alpha / "A.txt").is_file())
        custom = mods / "Custom"
        custom.mkdir()
        (custom / "keep.txt").write_text("stay", encoding="utf-8")
        self.loader.assign_save(1, "vanilla")
        result = self.loader.deploy(1)
        self.assertEqual(self.managed(), [])
        self.assertTrue((custom / "keep.txt").is_file())
        self.assertEqual(result["unmanaged"], [{"name": "Custom", "folder": True}])
        self.assertFalse(self.loader.view()["needsDeploy"])
        self.assertIn("none", format_status(self.loader.view()))
        self.assertIn("Custom", format_status(self.loader.view()))

    def test_import_unmanaged_then_enable_only_on_a_modded_save(self) -> None:
        mods = self.game / "GAMEDATA" / "MODS"
        custom = mods / "Custom"
        custom.mkdir(parents=True)
        (custom / "keep.txt").write_text("stay", encoding="utf-8")
        installed = self.loader.import_unmanaged("Custom")
        self.assertEqual(installed["id"], "custom")
        self.assertFalse(custom.exists())
        self.assertTrue((self.data / "quarantine" / "Custom" / "keep.txt").is_file())
        self.loader.assign_save(1, "vanilla", name="Clean")
        self.loader.deploy(1)
        self.assertEqual(self.managed(), [])
        self.loader.assign_save(2, "modded", new_profile_name="Imported", mods=["custom"])
        self.loader.deploy(2)
        self.assertTrue(any(path.name.endswith("_custom") for path in self.managed()))
        self.loader.deploy(1)
        self.assertEqual(self.managed(), [])

    def test_conflicts_dependencies_and_order(self) -> None:
        write_mod(self.mods_root, "alpha", {"A.txt": "a"}, name="Alpha", conflicts=["beta"])
        write_mod(self.mods_root, "beta", {"B.txt": "b"}, name="Beta", conflicts=["alpha"])
        write_mod(self.mods_root, "base", {"Base.txt": "base"}, name="Base")
        write_mod(self.mods_root, "extra", {"Extra.txt": "extra"}, name="Extra", depends=["base"])
        for mod_id in ("alpha", "beta", "base", "extra"):
            self.loader.install(self.mods_root / mod_id)
        self.loader.assign_save(1, "modded", new_profile_name="Mix", mods=["alpha"])
        with self.assertRaises(LoaderError):
            self.loader.set_save_mod(1, "beta", True)
        with self.assertRaises(LoaderError):
            self.loader.set_save_mod(1, "extra", True)
        self.loader.set_save_mod(1, "base", True)
        self.loader.set_save_mod(1, "extra", True)
        self.assertEqual(self.save(1)["mods"], ["alpha", "base", "extra"])
        self.loader.disable_all(1)
        skipped = self.loader.enable_all(1)["skipped"]
        self.assertTrue(any("conflict" in message.lower() for message in skipped))
        enabled = set(self.save(1)["mods"])
        self.assertTrue(enabled == {"alpha"} or enabled == {"beta"} or enabled == {"alpha", "base", "extra"} or "alpha" in enabled)
        self.assertFalse("alpha" in enabled and "beta" in enabled)
        self.assertIn("base", enabled)
        self.assertIn("extra", enabled)
        self.assertLess(self.save(1)["mods"].index("base"), self.save(1)["mods"].index("extra"))
        with self.assertRaises(LoaderError):
            self.loader.move_save_mod(1, "extra", -1)

    def test_unanswered_save_file_blocks_deploy(self) -> None:
        (self.saves / "save.hg").write_bytes(b"auto")
        (self.saves / "save2.hg").write_bytes(b"manual")
        (self.saves / "save3.hg").write_bytes(b"other")
        slot = self.save(1)
        self.assertEqual(slot["kind"], "unclassified")
        self.assertEqual(slot["files"], ["save.hg", "save2.hg"])
        self.assertEqual(self.save(2)["files"], ["save3.hg"])
        with self.assertRaises(LoaderError):
            self.loader.deploy(1)
        self.loader.assign_save(1, "vanilla", name="One")
        self.loader.deploy(1)
        self.assertEqual(self.managed(), [])

    def test_vanilla_keeps_the_list_for_a_later_modded_choice(self) -> None:
        self.install_pair()
        self.loader.create_profile("Story", ["alpha"])
        self.loader.assign_save(1, "modded", profile_id="story")
        self.loader.assign_save(1, "vanilla")
        self.assertEqual(self.save(1)["mods"], ["alpha"])
        self.loader.deploy(1)
        self.assertEqual(self.managed(), [])
        self.loader.assign_save(1, "modded", keep=True)
        self.assertEqual(self.save(1)["kind"], "modded")
        self.assertEqual(self.save(1)["mods"], ["alpha"])

    def test_remove_redeploys_the_active_save(self) -> None:
        self.install_pair()
        self.loader.assign_save(1, "modded", new_profile_name="Both", mods=["alpha", "beta"])
        self.loader.deploy(1)
        self.loader.remove("alpha")
        names = [path.name for path in self.managed()]
        self.assertFalse(any(name.endswith("_alpha") for name in names))
        self.assertTrue(any(name.endswith("_beta") for name in names))
        self.assertNotIn("alpha", self.save(1)["mods"])

    def test_a_different_version_is_kept_and_can_be_made_current(self) -> None:
        folder = write_mod(self.mods_root, "alpha", {"A.txt": "old"}, name="Alpha", version="1")
        self.loader.install(folder)
        (folder / "content" / "A.txt").write_text("new", encoding="utf-8")
        manifest = json.loads((folder / "horizon.json").read_text(encoding="utf-8"))
        manifest["version"] = "2"
        (folder / "horizon.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.loader.install(folder)
        mod = next(item for item in self.loader.view()["mods"] if item["id"] == "alpha")
        self.assertEqual(mod["version"], "2")
        self.assertEqual(
            [(item["version"], item["current"]) for item in mod["versions"]],
            [("2", True), ("1", False)],
        )
        self.assertEqual((self.data / "library" / "alpha" / "content" / "A.txt").read_text(encoding="utf-8"), "new")
        kept = self.data / "library" / "alpha" / "versions" / "1" / "content" / "A.txt"
        self.assertEqual(kept.read_text(encoding="utf-8"), "old")
        self.loader.assign_save(1, "modded", new_profile_name="Story", mods=["alpha"])
        self.loader.deploy(1)
        self.assertFalse(self.loader.view()["needsDeploy"])
        switched = self.loader.use_version("alpha", "1")
        self.assertEqual(switched["version"], "1")
        self.assertEqual((self.data / "library" / "alpha" / "content" / "A.txt").read_text(encoding="utf-8"), "old")
        self.assertTrue(self.loader.view()["needsDeploy"])
        self.loader.use_version("alpha", "2")
        self.assertEqual((self.data / "library" / "alpha" / "content" / "A.txt").read_text(encoding="utf-8"), "new")
        (folder / "content" / "A.txt").write_text("replaced", encoding="utf-8")
        self.loader.install(folder)
        mod = next(item for item in self.loader.view()["mods"] if item["id"] == "alpha")
        self.assertEqual([item["version"] for item in mod["versions"]], ["2", "1"])
        self.assertEqual((self.data / "library" / "alpha" / "content" / "A.txt").read_text(encoding="utf-8"), "replaced")
        self.loader.drop_version("alpha", "1")
        mod = next(item for item in self.loader.view()["mods"] if item["id"] == "alpha")
        self.assertEqual([item["version"] for item in mod["versions"]], ["2"])
        with self.assertRaises(LoaderError):
            self.loader.drop_version("alpha", "2")

    def test_changed_mod_file_needs_another_deploy(self) -> None:
        self.install_pair()
        self.loader.assign_save(1, "modded", new_profile_name="Story", mods=["alpha"])
        self.loader.deploy(1)
        self.assertFalse(self.loader.view()["needsDeploy"])
        target = self.data / "library" / "alpha" / "content" / "A.txt"
        target.write_text("changed", encoding="utf-8")
        self.assertTrue(self.loader.view()["needsDeploy"])

    def test_deploy_requires_the_game_folder(self) -> None:
        loader = Loader(self.data / "other", self.tmp / "missing")
        loader.assign_save(1, "vanilla")
        with self.assertRaises(LoaderError):
            loader.deploy(1)

    def test_launch_uses_the_saved_command(self) -> None:
        marker = self.tmp / "launched.txt"
        script = f"open(r'{marker}', 'w', encoding='utf-8').write('ok')"
        command = f'{sys.executable} -c "{script}"'
        self.loader.assign_save(1, "vanilla", name="Clean")
        self.loader.set_launch_command(command)
        self.loader.launch(1)
        self.assertEqual(self.loader._launched.wait(timeout=5), 0)
        self.assertEqual(marker.read_text(encoding="utf-8"), "ok")

    def test_options_page_asks_the_save_question(self) -> None:
        page = Path(__file__).resolve().parents[1] / "ui" / "index.html"
        text = page.read_text(encoding="utf-8")
        self.assertIn("NO MAN'S SKY", text)
        self.assertIn("CONTINUE", text)
        self.assertIn("NEW SAVE", text)
        self.assertIn("Is this a modded save?", text)
        self.assertIn("VANILLA", text)
        self.assertIn("MODDED", text)
        self.assertIn("OPTIONS", text)
        self.assertIn("FRIENDS", text)
        self.assertIn("same mods turned on", text)
        self.assertIn("does not host mods", text)
        self.assertIn("Join a vanilla game", text)
        self.assertIn("Choose zip", text)
        self.assertIn("Make current", text)
        self.assertIn("Current version:", text)
        self.assertIn("Page version:", text)
        self.assertIn("Update the loader", text)
        self.assertIn("THIS LOADER", text)
        self.assertIn("REGISTERED MODS", text)
        self.assertIn("separate game mods", text)
        self.assertIn("Steam has no Workshop", text)
        self.assertIn("Where: ", text)
        self.assertIn("lang-english", text)
        self.assertIn("lang-hebrew", text)
        self.assertIn("Hebrew is its own setting", text)
        self.assertNotIn("downloadJoinMod", text)

    def test_hebrew_is_a_setting_and_english_stays_english(self) -> None:
        from horizon_loader.hebrew import apply_deployed_language, rewrite_loctable

        rewritten = rewrite_loctable(
            '<Property name="Id" value="NH_Q" />\n<Property name="English" value="Say" />\n',
            {"NH_Q": 'a "b" & c'},
        )
        self.assertIn('value="a &quot;b&quot; &amp; c"', rewritten)

        write_mod(
            self.mods_root,
            "hebrew",
            {
                "LANGUAGE/NMS_LOC10_HEBREW.MBIN": "HEB",
                "keycaps/KEY.E.DDS": "KEY",
                "font/GAMEFONT.TTF": "FONT",
                "MODSTRINGS.json": json.dumps({"NH_A": "םולש", "NH_B": "ראשנ"}),
            },
            name="Hebrew",
        )
        table = """<?xml version="1.0" encoding="utf-8"?>
<Data template="cTkLocalisationTable">
	<Property name="Table">
		<Property name="Table" value="TkLocalisationEntry" _id="NH_A">
			<Property name="Id" value="NH_A" />
			<Property name="English" value="Hello" />
			<Property name="French" value="Bonjour" />
			<Property name="USEnglish" value="Hello" />
		</Property>
		<Property name="Table" value="TkLocalisationEntry" _id="NH_B">
			<Property name="Id" value="NH_B" />
			<Property name="English" value="Stay" />
			<Property name="USEnglish" value="Stay" />
		</Property>
	</Property>
</Data>
"""
        write_mod(self.mods_root, "story", {"LOCTABLE.MXML": table}, name="Story")
        self.loader.install(self.mods_root / "hebrew")
        self.loader.install(self.mods_root / "story")
        with self.assertRaises(LoaderError):
            self.loader.set_language("klingon")
        self.loader.assign_save(1, "modded", name="One", new_profile_name="Story", mods=["story"])
        self.loader.set_save_mod(1, "hebrew", True)
        self.loader.deploy(1)
        mods = self.game / "GAMEDATA" / "MODS"
        hebrew_dir = next(path for path in mods.iterdir() if path.name.endswith("_hebrew"))
        story = next(path for path in mods.iterdir() if path.name.endswith("_story"))
        self.assertFalse((hebrew_dir / "LANGUAGE" / "NMS_LOC10_ENGLISH.MBIN").exists())
        self.assertFalse((hebrew_dir / "TEXTURES").exists())
        self.assertFalse((hebrew_dir / "FONTS").exists())
        self.assertEqual((hebrew_dir / "LANGUAGE" / "NMS_LOC10_HEBREW.MBIN").read_text(encoding="utf-8"), "HEB")
        loc = (story / "LOCTABLE.MXML").read_text(encoding="utf-8")
        self.assertIn('name="English" value="Hello"', loc)
        self.assertIn('name="French" value="Bonjour"', loc)
        self.assertEqual(self.loader.view()["language"], "english")

        self.loader.set_language("hebrew")
        self.assertTrue(self.loader.view()["needsDeploy"])
        self.loader.deploy(1)
        self.assertFalse(self.loader.view()["needsDeploy"])
        self.assertEqual(self.loader.view()["language"], "hebrew")
        hebrew_dir = next(path for path in mods.iterdir() if path.name.endswith("_hebrew"))
        story = next(path for path in mods.iterdir() if path.name.endswith("_story"))
        self.assertEqual((hebrew_dir / "LANGUAGE" / "NMS_LOC10_ENGLISH.MBIN").read_text(encoding="utf-8"), "HEB")
        self.assertEqual((hebrew_dir / "LANGUAGE" / "NMS_LOC10_USENGLISH.MBIN").read_text(encoding="utf-8"), "HEB")
        key = hebrew_dir / "TEXTURES" / "UI" / "FRONTEND" / "INTEXTBUTTONS" / "KEYBOARD" / "KEY.E.DDS"
        self.assertEqual(key.read_text(encoding="utf-8"), "KEY")
        self.assertEqual((hebrew_dir / "FONTS" / "GAME" / "GAMEFONT.TTF").read_text(encoding="utf-8"), "FONT")
        loc = (story / "LOCTABLE.MXML").read_text(encoding="utf-8")
        self.assertIn('name="English" value="םולש"', loc)
        self.assertIn('name="USEnglish" value="םולש"', loc)
        self.assertIn('name="French" value="Bonjour"', loc)
        self.assertIn('name="English" value="ראשנ"', loc)
        self.assertNotIn('name="English" value="Stay"', loc)

        self.loader.set_language("english")
        self.assertTrue(self.loader.view()["needsDeploy"])
        self.loader.deploy(1)
        story = next(path for path in mods.iterdir() if path.name.endswith("_story"))
        loc = (story / "LOCTABLE.MXML").read_text(encoding="utf-8")
        self.assertIn('name="English" value="Hello"', loc)
        self.assertFalse((next(path for path in mods.iterdir() if path.name.endswith("_hebrew")) / "FONTS").exists())

        self.loader.assign_save(2, "vanilla", name="Clean")
        self.loader.set_language("hebrew")
        self.loader.deploy(2)
        managed = [path.name for path in mods.iterdir() if (path / ".horizon-loader.json").is_file()]
        self.assertEqual(managed, ["01_hebrew"])
        self.loader.remove("hebrew")
        self.assertEqual(self.loader.view()["language"], "english")
        with self.assertRaises(LoaderError):
            self.loader.set_language("hebrew")

    def test_a_new_mod_line_is_translated_on_deploy(self) -> None:
        from horizon_loader.hebrew import apply_deployed_language

        staging = self.tmp / "staging"
        story = staging / "01_story"
        story.mkdir(parents=True)
        table = (
            '<Property name="Id" value="NH_NEW" />\n'
            '<Property name="English" value="Brand new" />\n'
            '<Property name="USEnglish" value="Brand new" />\n'
        )
        (story / "LOCTABLE.MXML").write_text(table, encoding="utf-8")
        hebrew = staging / "01_hebrew"
        hebrew.mkdir()
        (hebrew / "MODSTRINGS.json").write_text("{}", encoding="utf-8")
        (hebrew / ".horizon-loader.json").write_text(
            json.dumps({"owner": "horizon-loader", "modId": "hebrew"}),
            encoding="utf-8",
        )
        calls = []

        def translator(texts):
            calls.append(list(texts))
            return ["םולש" for _text in texts]

        cache = self.tmp / "hebrew-cache.jsonl"
        apply_deployed_language(staging, "hebrew", cache, translator)
        self.assertEqual(calls, [["Brand new"]])
        self.assertIn('value="םולש"', (story / "LOCTABLE.MXML").read_text(encoding="utf-8"))
        (story / "LOCTABLE.MXML").write_text(table, encoding="utf-8")
        apply_deployed_language(staging, "hebrew", cache, translator)
        self.assertEqual(calls, [["Brand new"]])
        self.assertIn('value="םולש"', (story / "LOCTABLE.MXML").read_text(encoding="utf-8"))


class TestHttp(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        game = self.tmp / "game"
        (game / "GAMEDATA").mkdir(parents=True)
        self.loader = Loader(self.tmp / "data", game, self.tmp / "saves")
        self.server = LoaderServer(("127.0.0.1", 0), self.loader)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()
        self._tmp.cleanup()

    def test_page_and_action_roundtrip(self) -> None:
        page = urlopen(self.base + "/", timeout=5).read().decode("utf-8")
        self.assertIn("Is this a modded save?", page)
        blocked = Request(
            self.base + "/api/action",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(Exception):
            urlopen(blocked, timeout=5)
        folder = write_mod(self.tmp, "alpha", {"A.txt": "a"}, name="Alpha")
        body = json.dumps({"op": "install", "path": str(folder)}).encode("utf-8")
        request = Request(
            self.base + "/api/action",
            data=body,
            headers={"Content-Type": "application/json", "X-Horizon-Loader": "1"},
            method="POST",
        )
        payload = json.loads(urlopen(request, timeout=5).read().decode("utf-8"))
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["state"]["mods"][0]["id"], "alpha")

    def test_upload_installs_a_zip_the_player_already_has(self) -> None:
        archive = zip_bytes(
            {
                "horizon.json": json.dumps({"id": "gamma", "name": "Gamma", "page": "https://example.com/gamma"}),
                "content/G.txt": "g",
            }
        )
        request = Request(
            self.base + "/api/upload",
            data=archive,
            headers={"X-Horizon-Loader": "1", "X-Horizon-Filename": "gamma.zip"},
            method="POST",
        )
        payload = json.loads(urlopen(request, timeout=5).read().decode("utf-8"))
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["result"]["name"], "Gamma")
        self.assertEqual(payload["result"]["page"], "https://example.com/gamma")
        refused = Request(
            self.base + "/api/upload",
            data=b"notes",
            headers={"X-Horizon-Loader": "1", "X-Horizon-Filename": "notes.txt"},
            method="POST",
        )
        with self.assertRaises(Exception):
            urlopen(refused, timeout=5)


class TestCli(unittest.TestCase):
    def test_install_profile_deploy_and_status(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        try:
            root = Path(tmp.name)
            game = root / "game"
            (game / "GAMEDATA").mkdir(parents=True)
            data = root / "data"
            folder = write_mod(root, "alpha", {"A.txt": "a"}, name="Alpha")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--data", str(data), "--game", str(game), "install", str(folder)]), 0)
                self.assertEqual(
                    main(["--data", str(data), "--game", str(game), "profile", "--name", "Story", "--mod", "alpha"]),
                    0,
                )
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(["--data", str(data), "--game", str(game), "new-save", "--slot", "1", "--kind", "modded"]),
                    2,
                )
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main(
                        [
                            "--data",
                            str(data),
                            "--game",
                            str(game),
                            "new-save",
                            "--slot",
                            "1",
                            "--kind",
                            "modded",
                            "--profile",
                            "story",
                            "--name",
                            "One",
                        ]
                    ),
                    0,
                )
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["--data", str(data), "--game", str(game), "deploy", "--slot", "1"])
            self.assertEqual(code, 0)
            self.assertIn("Quit the game completely", output.getvalue())
            self.assertTrue((game / "GAMEDATA" / "MODS" / "01_alpha" / "A.txt").is_file())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--data", str(data), "--game", str(game), "status"]), 0)
            error = io.StringIO()
            with redirect_stderr(error):
                self.assertEqual(main(["--data", str(data), "--game", str(game), "install", str(root / "missing")]), 1)
        finally:
            tmp.cleanup()


def zip_bytes(members: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    return buffer.getvalue()


class TestJoin(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.data = self.tmp / "data"
        self.game = self.tmp / "game"
        (self.game / "GAMEDATA").mkdir(parents=True)
        self.calls = []

        def fetcher(url: str) -> bytes:
            self.calls.append(url)
            return self.payloads[url]

        self.payloads = {}
        self.loader = Loader(self.data, self.game, self.tmp / "saves", fetcher=fetcher)
        self.mods = self.tmp / "mods"
        self.mods.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def install(self, mod_id: str, **extra) -> None:
        write_mod(self.mods, mod_id, {mod_id + ".txt": mod_id}, name=extra.pop("name", mod_id), **extra)
        self.loader.install(self.mods / mod_id)

    def card(self, mods: list, name: str = "Friday") -> str:
        from horizon_loader.join import encode_join_card

        return encode_join_card({"name": name, "mods": mods})

    def test_only_enabled_mods_match_and_a_missing_one_asks_for_a_save(self) -> None:
        self.install(
            "alpha",
            name="Alpha",
            version="1",
            download="https://mods.example/alpha.zip",
            page="https://mods.example/alpha",
        )
        self.install("beta", name="Beta", version="2")
        self.loader.assign_save(1, "modded", name="Mine", new_profile_name="Story", mods=["alpha"])
        shared = self.loader.share_join(1)
        self.assertEqual(shared["mods"][0]["download"], "https://mods.example/alpha.zip")
        self.assertEqual(shared["mods"][0]["page"], "https://mods.example/alpha")
        plan = self.loader.read_join(shared["code"])
        self.assertEqual([item["slot"] for item in plan["ready"]], [1])
        self.assertFalse(plan["ready"][0]["orderDiffers"])

        both = self.card(
            [
                {"id": "alpha", "name": "Alpha", "version": "9"},
                {"id": "beta", "name": "Beta", "version": "2"},
            ]
        )
        plan = self.loader.read_join(both)
        self.assertEqual(plan["ready"], [])
        self.assertEqual(plan["missing"], [])
        self.assertIn("Your Alpha is 1. Your friend has 9 turned on.", plan["notes"])
        self.loader.assign_save(2, "vanilla", name="Clean")
        self.loader.assign_save(3, "modded", name="Quiet", new_profile_name="Empty", mods=[])
        plan = self.loader.read_join(both)
        self.assertEqual(plan["ready"], [])
        created = self.loader.create_join_save(both, 4, "Together")
        self.assertEqual([item["slot"] for item in created["ready"]], [4])
        story = self.loader.view()["profiles"]
        self.assertEqual(next(item["mods"] for item in story if item["name"] == "Story"), ["alpha"])
        self.assertEqual(next(item["mods"] for item in self.loader.view()["saves"] if item["slot"] == 1), ["alpha"])
        self.loader.deploy(4)
        names = sorted(path.name for path in (self.game / "GAMEDATA" / "MODS").iterdir() if path.is_dir())
        self.assertEqual(names, ["01_alpha", "02_beta"])

    def test_same_mods_in_a_different_order_can_be_matched(self) -> None:
        self.install("alpha", name="Alpha")
        self.install("beta", name="Beta")
        self.loader.assign_save(1, "modded", name="Mine", new_profile_name="Story", mods=["beta", "alpha"])
        code = self.card(
            [
                {"id": "alpha", "name": "Alpha", "version": "0"},
                {"id": "beta", "name": "Beta", "version": "0"},
            ]
        )
        plan = self.loader.read_join(code)
        self.assertTrue(plan["ready"][0]["orderDiffers"])
        aligned = self.loader.align_join_save(code, 1)
        self.assertFalse(aligned["ready"][0]["orderDiffers"])
        self.assertEqual(next(item["mods"] for item in self.loader.view()["saves"] if item["slot"] == 1), ["alpha", "beta"])

    def test_download_installs_the_zip_and_a_page_is_not_fetched(self) -> None:
        from horizon_loader.server import perform

        self.payloads["https://mods.example/beta.zip"] = zip_bytes(
            {"horizon.json": json.dumps({"id": "beta", "name": "Beta"}), "content/B.txt": "b"}
        )
        code = self.card(
            [
                {"id": "beta", "name": "Beta", "version": "1", "download": "https://mods.example/beta.zip"},
                {"id": "gamma", "name": "Gamma", "version": "1", "page": "http://mods.example/gamma"},
            ]
        )
        plan = self.loader.read_join(code)
        self.assertEqual([item["id"] for item in plan["missing"]], ["beta", "gamma"])
        self.assertEqual(plan["missing"][1]["page"], "http://mods.example/gamma")
        with self.assertRaises(LoaderError):
            self.loader.create_join_save(code, 1, "Group")
        downloaded = self.loader.download_join_mod(code, "beta")
        self.assertEqual(self.calls, ["https://mods.example/beta.zip"])
        self.assertEqual([item["id"] for item in downloaded["missing"]], ["gamma"])
        with self.assertRaises(LoaderError):
            self.loader.download_join_mod(code, "gamma")
        self.assertEqual(self.calls, ["https://mods.example/beta.zip"])
        wired = perform(self.loader, {"op": "readJoin", "code": code})
        self.assertEqual(wired["missing"][0]["id"], "gamma")

    def test_bad_downloads_are_refused(self) -> None:
        from horizon_loader import loader as loader_module
        from horizon_loader.join import fetch_https

        code = self.card([{"id": "beta", "name": "Beta", "version": "1", "download": "https://mods.example/beta.zip"}])
        self.payloads["https://mods.example/beta.zip"] = zip_bytes(
            {"horizon.json": json.dumps({"id": "other", "name": "Other"}), "content/B.txt": "b"}
        )
        with self.assertRaises(LoaderError):
            self.loader.download_join_mod(code, "beta")
        self.assertFalse((self.data / "library").exists() and any((self.data / "library").iterdir()))
        self.payloads["https://mods.example/beta.zip"] = b"not-a-zip"
        with self.assertRaises(LoaderError):
            self.loader.download_join_mod(code, "beta")
        self.payloads["https://mods.example/beta.zip"] = zip_bytes({"../evil.txt": "no"})
        with self.assertRaises(LoaderError):
            self.loader.download_join_mod(code, "beta")
        self.payloads["https://mods.example/beta.zip"] = b"PK" + b"x" * 20
        old = loader_module.MAX_ZIP_BYTES
        loader_module.MAX_ZIP_BYTES = 8
        try:
            with self.assertRaises(LoaderError):
                self.loader.download_join_mod(code, "beta")
        finally:
            loader_module.MAX_ZIP_BYTES = old
        with self.assertRaises(LoaderError):
            self.loader.read_join(self.card([{"id": "beta", "download": "http://mods.example/beta.zip"}]))
        with self.assertRaises(LoaderError):
            self.loader.read_join(self.card([{"id": "beta", "page": "javascript:alert(1)"}]))
        with self.assertRaises(LoaderError):
            fetch_https("http://mods.example/beta.zip")
        self.assertFalse((self.data / "library" / "beta").exists())

    def test_vanilla_group_matches_a_save_with_nothing_on(self) -> None:
        self.install("alpha", name="Alpha")
        self.loader.assign_save(1, "modded", name="Mine", new_profile_name="Story", mods=["alpha"])
        self.loader.assign_save(2, "vanilla", name="Clean")
        code = self.card([])
        plan = self.loader.read_join(code)
        self.assertEqual([item["slot"] for item in plan["ready"]], [2])
        (self.tmp / "saves").mkdir()
        (self.tmp / "saves" / "save5.hg").write_bytes(b"save")
        with self.assertRaises(LoaderError):
            self.loader.create_join_save(code, 3, "Plain")
        created = self.loader.create_join_save(code, 4, "Plain")
        self.assertEqual(next(item["kind"] for item in created["ready"] if item["slot"] == 4), "vanilla")

    def test_a_save_file_blocks_that_slot(self) -> None:
        saves = self.tmp / "saves"
        saves.mkdir()
        (saves / "save.hg").write_bytes(b"save")
        code = self.card([])
        plan = self.loader.read_join(code)
        self.assertNotIn(1, plan["emptySlots"])


class TestRegistry(unittest.TestCase):
    def test_setup_lists_separate_mods_and_a_zip_link_saves_into_the_library(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        try:
            root = Path(tmp.name)
            data = root / "data"
            game = root / "game"
            (game / "GAMEDATA").mkdir(parents=True)
            saves = root / "saves"
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["--data", str(data), "--game", str(game), "--saves", str(saves), "setup"])
            self.assertEqual(code, 0)
            text = output.getvalue()
            self.assertIn("Null Horizon: no download link yet.", text)
            self.assertIn("Dragons are cool: no download link yet.", text)
            self.assertIn("Hebrew: no download link yet.", text)
            self.assertIn(str(data / "library"), text)
            config = json.loads((data / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["game"], str(game))
            self.assertEqual(config["saves"], str(saves))

            calls = []

            def fetcher(url: str) -> bytes:
                calls.append(url)
                return zip_bytes(
                    {
                        "horizon.json": json.dumps({"id": "hebrew", "name": "Hebrew"}),
                        "content/H.txt": "h",
                    }
                )

            loader = Loader(data, game, saves, fetcher=fetcher)
            with self.assertRaises(LoaderError):
                loader.download_registered("hebrew")
            self.assertEqual(calls, [])
            loader.register_mod("Hebrew", download="https://mods.example/hebrew.zip", mod_id="hebrew")
            installed = loader.download_registered("hebrew")
            self.assertEqual(installed["id"], "hebrew")
            self.assertTrue((data / "library" / "hebrew" / "content" / "H.txt").is_file())
            self.assertEqual(calls, ["https://mods.example/hebrew.zip"])
            self.assertFalse((game / "GAMEDATA" / "MODS").exists())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--data", str(data), "status"]), 0)
        finally:
            tmp.cleanup()

    def test_tools_and_plugins_stay_out_of_the_library(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        try:
            root = Path(tmp.name)
            game = root / "game"
            (game / "GAMEDATA").mkdir(parents=True)
            calls = []
            loader = Loader(root / "data", game, root / "saves", fetcher=lambda url: calls.append(url) or b"")
            catalog = {item["id"]: item for item in loader.catalog()}
            self.assertEqual(catalog["fast-actions"]["page"], "https://www.nexusmods.com/nomanssky/mods/1081")
            self.assertEqual(catalog["fast-actions"]["version"], "7.1")
            self.assertEqual(catalog["fast-actions"]["kind"], "mod")
            self.assertIn("GAMEDATA/MODS", catalog["fast-actions"]["where"])
            self.assertIn("quit", catalog["fast-actions"]["run"].lower())
            self.assertEqual(catalog["amumss"]["kind"], "tool")
            self.assertEqual(catalog["vr-direction-fix"]["kind"], "plugin")
            self.assertIn("Binaries", catalog["opencomposite-nms-vr"]["where"])
            self.assertEqual(catalog["nomnom"]["download"], "")
            for item in catalog.values():
                self.assertEqual(item["download"], "")
            with self.assertRaises(LoaderError) as caught:
                loader.download_registered("amumss")
            self.assertIn("does not go in the mod library", str(caught.exception))
            self.assertEqual(calls, [])
            self.assertFalse((game / "GAMEDATA" / "MODS").exists())
        finally:
            tmp.cleanup()


class TestSelfUpdate(unittest.TestCase):
    def test_a_loader_zip_replaces_the_program_and_leaves_the_library(self) -> None:
        from horizon_loader.selfupdate import apply_package, read_version

        tmp = tempfile.TemporaryDirectory()
        try:
            root = Path(tmp.name)
            dest = root / "program"
            (dest / "ui").mkdir(parents=True)
            (dest / "loader.py").write_text("old", encoding="utf-8")
            (dest / "ui" / "index.html").write_text("old", encoding="utf-8")
            (dest / "VERSION").write_text("1\n", encoding="utf-8")
            library = root / "data" / "library"
            library.mkdir(parents=True)
            (library / "keep.txt").write_text("stay", encoding="utf-8")
            source = root / "incoming"
            (source / "ui").mkdir(parents=True)
            (source / "loader.py").write_text("new", encoding="utf-8")
            (source / "ui" / "index.html").write_text("new page", encoding="utf-8")
            (source / "VERSION").write_text("4\n", encoding="utf-8")
            (source / "__pycache__").mkdir()
            (source / "__pycache__" / "loader.pyc").write_bytes(b"no")
            archive = root / "loader.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                for path in source.rglob("*"):
                    if path.is_file():
                        handle.write(path, path.relative_to(source).as_posix())
            self.assertEqual(apply_package(archive, dest), "4")
            self.assertEqual((dest / "loader.py").read_text(encoding="utf-8"), "new")
            self.assertEqual((dest / "ui" / "index.html").read_text(encoding="utf-8"), "new page")
            self.assertEqual(read_version(dest), "4")
            self.assertFalse((dest / "__pycache__").exists())
            self.assertEqual((library / "keep.txt").read_text(encoding="utf-8"), "stay")
            (source / "VERSION").write_text("not a version\n", encoding="utf-8")
            with self.assertRaises(LoaderError):
                apply_package(source, dest)
            self.assertEqual(read_version(dest), "4")
        finally:
            tmp.cleanup()


class TestSteamLaunch(unittest.TestCase):
    def test_play_keeps_the_existing_launch_options(self) -> None:
        from horizon_loader.steamlaunch import update_launch_options, write_scripts

        text = (
            '\t\t"CompatToolMapping"\n'
            "\t\t{\n"
            '\t\t\t"275850"\n'
            "\t\t\t{\n"
            '\t\t\t\t"name"\t\t"proton"\n'
            "\t\t\t}\n"
            "\t\t}\n"
            '\t\t"apps"\n'
            "\t\t{\n"
            '\t\t\t"275850"\n'
            "\t\t\t{\n"
            '\t\t\t\t"LastPlayed"\t\t"1"\n'
            '\t\t\t\t"LaunchOptions"\t\t"WINEDLLOVERRIDES=\\"xinput9_1_0=n,b\\" %command%"\n'
            "\t\t\t}\n"
            '\t\t\t"730"\n'
            "\t\t\t{\n"
            '\t\t\t\t"LaunchOptions"\t\t"%command%"\n'
            "\t\t\t}\n"
            "\t\t}\n"
        )
        script = "/home/player/.local/share/horizon-loader/steam-play.sh"
        updated = update_launch_options(text, script)
        self.assertIn(f'WINEDLLOVERRIDES=\\"xinput9_1_0=n,b\\" {script} %command%', updated)
        self.assertEqual(updated.count(script), 1)
        self.assertIn('\t\t\t"730"\n', updated)
        self.assertNotIn("proton", updated[updated.find("steam-play.sh"):])
        self.assertEqual(updated.count('"LaunchOptions"'), 2)
        again = update_launch_options(updated, script)
        self.assertEqual(again, updated)
        missing = update_launch_options(
            '\t\t"CompatToolMapping"\n\t\t{\n\t\t\t"275850"\n\t\t\t{\n\t\t\t\t"name"\t\t"proton"\n\t\t\t}\n\t\t}\n'
            '\t\t"apps"\n\t\t{\n\t\t\t"275850"\n\t\t\t{\n\t\t\t\t"LastPlayed"\t\t"1"\n\t\t\t}\n\t\t}\n',
            script,
        )
        self.assertEqual(missing.count(script), 1)
        self.assertIn("proton", missing)
        self.assertLess(missing.find("proton"), missing.find(script))
        self.assertIn(script, missing)
        self.assertIn("%command%", missing)
        tmp = tempfile.TemporaryDirectory()
        try:
            play, game = write_scripts(Path(tmp.name))
            play_text = play.read_text(encoding="utf-8")
            game_text = game.read_text(encoding="utf-8")
            self.assertIn("launch-now", play_text)
            self.assertIn('exec "$@"', play_text)
            self.assertIn("steam -applaunch 275850", game_text)
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
