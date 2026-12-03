"""The SDK creates a mod, packs an OBJ, and finds a unique text-function pattern."""

import contextlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.geometry import find_blender, load_mesh, mesh_from_gltf_file, mesh_from_obj  # noqa: E402
from null_horizon.lang import GAME_LANGUAGES  # noqa: E402
from null_horizon.sdk.cli import main  # noqa: E402
from null_horizon.sdk.locate import (  # noqa: E402
    GETTEXT_CSTR_MASK,
    GETTEXT_CSTR_PATTERN,
    GETTEXT_MASK,
    GETTEXT_PATTERN,
    LIFEFORM_PATTERN,
    RACE_DRAW_PATTERN,
    find_masked,
    locate_race_draw,
    locate_text_functions,
)


CRATE = Path(__file__).resolve().parents[2] / "sdk" / "examples" / "crate.obj"


def _pe(text: bytes) -> bytes:
    """A PE32+ just large enough for locate_text_functions to read .text."""
    dos = bytearray(0x80)
    dos[0:2] = b"MZ"
    dos[0x3C:0x40] = (0x80).to_bytes(4, "little")
    pe = bytearray()
    pe += b"PE\x00\x00"
    pe += struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, 0xF0, 0x22)
    optional = bytearray(0xF0)
    optional[0:2] = struct.pack("<H", 0x20B)
    section = bytearray(40)
    section[0:5] = b".text"
    section[8:12] = len(text).to_bytes(4, "little")
    section[12:16] = (0x1000).to_bytes(4, "little")
    section[16:20] = len(text).to_bytes(4, "little")
    section[20:24] = (0x200).to_bytes(4, "little")
    blob = bytes(dos) + bytes(pe) + bytes(optional) + bytes(section)
    blob = blob.ljust(0x200, b"\x00") + text
    return blob


class TestSdk(unittest.TestCase):
    def test_obj_crate_has_twelve_triangles(self) -> None:
        mesh = mesh_from_obj(CRATE.read_text(encoding="utf-8"))
        self.assertEqual(len(mesh.indices), 36)
        self.assertEqual(len(mesh.positions), 36)

    def test_gltf_json_reads_an_embedded_buffer(self) -> None:
        positions = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
        blob = b"".join(struct.pack("<3f", *point) for point in positions)
        payload = {
            "asset": {"version": "2.0"},
            "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + __import__("base64").b64encode(blob).decode()}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(blob)}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "mode": 4}]}],
            "nodes": [{"mesh": 0}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tri.gltf"
            path.write_text(json.dumps(payload), encoding="utf-8")
            mesh = mesh_from_gltf_file(path)
        self.assertEqual(mesh.positions[1], (1.0, 0.0, 0.0))

    def test_new_import_and_text_write_a_mod_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "CrateMod"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["new", str(folder), "--id", "CrateMod", "--name", "Crate"]), 0)
                self.assertEqual(
                    main(["import", str(CRATE), "--project", str(folder), "--name", "CRATE", "--colour", "10,20,30"]),
                    0,
                )
                self.assertEqual(main(["text", str(folder), "--id", "MY_CRATE", "--text", "A crate."]), 0)
                self.assertEqual(main(["build", str(folder)]), 0)
            scene = folder / "GAMEDATA" / "MODS" / "CrateMod" / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON" / "CRATE" / "CRATE.SCENE.MXML"
            self.assertIn("CRATE.MATERIAL.MBIN", scene.read_text(encoding="utf-8"))
            table = ET.fromstring((folder / "GAMEDATA" / "MODS" / "CrateMod" / "LOCTABLE.MXML").read_text(encoding="utf-8"))
            entry = table.find(".//Property[@_id='MY_CRATE']")
            self.assertIsNotNone(entry)
            columns = {child.attrib["name"]: child.attrib["value"] for child in entry if "value" in child.attrib and child.attrib["name"] != "Id"}
            self.assertEqual(set(columns), set(GAME_LANGUAGES))
            self.assertTrue(all(value == "A crate." for value in columns.values()))
            game = Path(tmp) / "Game"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["install", str(folder), "--game", str(game)]), 0)
            self.assertTrue((game / "GAMEDATA" / "MODS" / "CrateMod" / "LOCTABLE.MXML").is_file())

    def test_pattern_is_unique_inside_a_section(self) -> None:
        noise = bytes([0x48, 0x89, 0x74, 0x24, 0x10, 0x90]) * 8
        text = noise + GETTEXT_PATTERN[:13] + b"\x11\x22\x33\x44" + GETTEXT_PATTERN[17:] + noise
        text += GETTEXT_CSTR_PATTERN + noise
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "NMS.exe"
            exe.write_bytes(_pe(text))
            found = locate_text_functions(exe)
        self.assertEqual(found["gettext_matches"], 1)
        self.assertEqual(found["gettext_cstr_matches"], 1)
        self.assertEqual(found["gettext"], 0x1000 + len(noise))
        self.assertIsNotNone(found["gettext_cstr"])

    def test_race_draw_is_the_one_three_way_multiply(self) -> None:
        noise = b"\x90" * 16
        text = noise + RACE_DRAW_PATTERN + noise
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "NMS.exe"
            exe.write_bytes(_pe(text))
            found = locate_race_draw(exe)
        self.assertEqual(found["race_draw_matches"], 1)
        self.assertEqual(found["race_draw"], 0x1000 + len(noise))

    def test_lifeform_switch_is_the_three_people_branch(self) -> None:
        noise = b"\x90" * 8
        text = noise + LIFEFORM_PATTERN + b"\x00\x00\x00\x00" + noise
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "NMS.exe"
            exe.write_bytes(_pe(text))
            found = locate_race_draw(exe)
        self.assertEqual(found["lifeform_matches"], 1)
        self.assertEqual(found["lifeform"], 0x1000 + len(noise))

    def test_two_race_draws_are_left_alone(self) -> None:
        text = RACE_DRAW_PATTERN + b"\x90" + RACE_DRAW_PATTERN
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "NMS.exe"
            exe.write_bytes(_pe(text))
            found = locate_race_draw(exe)
        self.assertEqual(found["race_draw_matches"], 2)
        self.assertIsNone(found["race_draw"])

    def test_a_repeated_pattern_is_not_a_hit(self) -> None:
        hits = find_masked(GETTEXT_CSTR_PATTERN + GETTEXT_CSTR_PATTERN, GETTEXT_CSTR_PATTERN, GETTEXT_CSTR_MASK)
        self.assertEqual(len(hits), 2)
        hits = find_masked(GETTEXT_PATTERN, GETTEXT_PATTERN, GETTEXT_MASK)
        self.assertEqual(hits, [0])

    @unittest.skipUnless(find_blender(), "Blender is not installed")
    def test_blender_cube_packs(self) -> None:
        blender = find_blender()
        with tempfile.TemporaryDirectory() as tmp:
            blend = Path(tmp) / "cube.blend"
            script = Path(tmp) / "save.py"
            script.write_text(
                "import bpy, sys\nbpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--') + 1])\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [str(blender), "--background", "--python", str(script), "--", str(blend)],
                check=False,
                capture_output=True,
                text=True,
                timeout=180,
            )
            self.assertEqual(result.returncode, 0, result.stderr[-400:])
            mesh = load_mesh(blend)
        self.assertGreaterEqual(len(mesh.indices), 3)


if __name__ == "__main__":
    unittest.main()
