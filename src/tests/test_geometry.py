"""The dragon mesh round-trips through the 7.15 streams."""

import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.geometry import (  # noqa: E402
    DRAGON_ID,
    DRAGON_SCENE,
    VOID_SCALE,
    decode_positions,
    descriptor_mxml,
    dragon_mesh,
    float_to_half,
    geometry_mxml,
    half_to_float,
    material_mxml,
    mesh_from_gltf,
    pack_mesh,
    scene_mxml,
    stream_mxml,
    unpack_snorm,
    void_scene_mxml,
    write_dragon_model,
)


def _glb(positions, translation=(0.0, 0.0, 0.0)) -> bytes:
    blob = b"".join(struct.pack("<3f", *point) for point in positions)
    payload = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(blob)}],
        "accessors": [{
            "bufferView": 0,
            "componentType": 5126,
            "count": len(positions),
            "type": "VEC3",
        }],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "mode": 4}]}],
        "nodes": [{"mesh": 0, "translation": list(translation)}],
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    while len(raw) % 4:
        raw += b" "
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw + struct.pack("<I4s", len(blob), b"BIN\x00") + blob
    return b"glTF" + struct.pack("<II", 2, 12 + len(chunks)) + chunks


class TestGeometry(unittest.TestCase):
    def test_half_float_keeps_small_values(self) -> None:
        for value in (0.0, 1.0, -2.0):
            self.assertEqual(half_to_float(float_to_half(value)), value)

    def test_dragon_positions_survive_the_stream(self) -> None:
        mesh = dragon_mesh()
        packed = pack_mesh(mesh)
        decoded = decode_positions(packed.position_stream, packed.vertex_count)
        self.assertEqual(len(decoded), len(mesh.positions))
        for got, want in zip(decoded, mesh.positions):
            self.assertAlmostEqual(got[0], want[0], places=2)
            self.assertAlmostEqual(got[1], want[1], places=2)
            self.assertAlmostEqual(got[2], want[2], places=2)
        self.assertEqual(len(packed.position_stream), len(packed.attribute_stream))
        self.assertEqual(len(packed.position_bytes), packed.vertex_count * 8)
        self.assertEqual(len(packed.attribute_bytes), packed.vertex_count * 20)
        normal = unpack_snorm(struct.unpack_from("<I", packed.attribute_bytes, 8)[0])
        want = mesh.normals[0]
        self.assertAlmostEqual(normal[0], want[0], places=1)
        self.assertAlmostEqual(normal[1], want[1], places=1)
        self.assertAlmostEqual(normal[2], want[2], places=1)
        ys = [point[1] for point in mesh.positions]
        xs = [point[0] for point in mesh.positions]
        zs = [point[2] for point in mesh.positions]
        self.assertGreater(max(zs) - min(zs), 4.0)
        self.assertGreater(max(xs) - min(xs), 4.0)
        self.assertLess(min(ys), 0.0)
        self.assertGreater(max(ys), 1.2)

    def test_gltf_translation_is_packed(self) -> None:
        mesh = mesh_from_gltf(_glb([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)], (3.0, 4.0, 5.0)))
        self.assertEqual(mesh.positions[0], (3.0, 4.0, 5.0))
        packed = pack_mesh(mesh)
        decoded = decode_positions(packed.position_stream, 1)
        self.assertAlmostEqual(decoded[0][0], 3.0, places=2)
        self.assertAlmostEqual(decoded[0][1], 4.0, places=2)
        self.assertAlmostEqual(decoded[0][2], 5.0, places=2)

    def test_written_files_are_xml_and_name_the_dragon(self) -> None:
        mesh = dragon_mesh()
        packed = pack_mesh(mesh)
        for text in (
            geometry_mxml(packed),
            stream_mxml(packed),
            scene_mxml(packed),
            material_mxml(),
            descriptor_mxml(),
            void_scene_mxml(),
        ):
            ET.fromstring(text)
        self.assertIn('template="cTkGeometryData"', geometry_mxml(packed))
        self.assertIn('Type" value="5131"', geometry_mxml(packed))
        self.assertIn('Indices16Bit" value="0"', geometry_mxml(packed))
        self.assertIn("_F53_COLOURISABLE", material_mxml())
        self.assertIn(DRAGON_ID, descriptor_mxml())
        self.assertIn(DRAGON_SCENE, descriptor_mxml())
        self.assertIn(VOID_SCALE, void_scene_mxml())
        self.assertIn('Type" value="MESH"', scene_mxml(packed))
        with tempfile.TemporaryDirectory() as tmp:
            written = write_dragon_model(Path(tmp))
            names = {path.name for path in written}
            self.assertIn("DRAGON.GEOMETRY.MXML", names)
            self.assertIn("DRAGON.GEOMETRY.DATA.MXML", names)
            self.assertIn("DRAGONVOID.SCENE.MXML", names)
            self.assertIn("DRAGONHEAD.SCENE.MXML", names)


if __name__ == "__main__":
    unittest.main()
