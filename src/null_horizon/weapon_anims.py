"""Pull one named clip out of a CC0 glTF or GLB.

The character mesh is left behind. The clip keeps the skeleton nodes it
already targets, so a viewer can still play that one swing.
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path


def parse_glb(data: bytes) -> tuple[dict, bytes]:
    if data[:4] != b"glTF":
        raise ValueError("not a glb")
    chunk_len, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A:
        raise ValueError("glb is missing its json chunk")
    document = json.loads(data[20 : 20 + chunk_len])
    binary_at = 20 + chunk_len
    bin_len, bin_type = struct.unpack_from("<II", data, binary_at)
    if bin_type != 0x004E4942:
        raise ValueError("glb is missing its bin chunk")
    blob = data[binary_at + 8 : binary_at + 8 + bin_len]
    return document, blob


def pack_glb(document: dict, blob: bytes) -> bytes:
    raw = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(raw) % 4:
        raw += b" "
    binary = blob
    while len(binary) % 4:
        binary += b"\x00"
    total = 12 + 8 + len(raw) + 8 + len(binary)
    header = struct.pack("<4sII", b"glTF", 2, total)
    json_header = struct.pack("<II", len(raw), 0x4E4F534A)
    bin_header = struct.pack("<II", len(binary), 0x004E4942)
    return header + json_header + raw + bin_header + binary


def extract_clip(document: dict, blob: bytes, clip: str) -> bytes:
    """One animation, the nodes it moves, and the keyframes those curves need."""
    matches = [item for item in document.get("animations", []) if item.get("name") == clip]
    if len(matches) != 1:
        raise ValueError(f"{clip} matched {len(matches)} animations")
    animation = matches[0]
    accessor_ids: list[int] = []
    for sampler in animation["samplers"]:
        accessor_ids.append(sampler["input"])
        accessor_ids.append(sampler["output"])
    view_ids: list[int] = []
    for accessor_id in dict.fromkeys(accessor_ids):
        accessor = document["accessors"][accessor_id]
        if "sparse" in accessor:
            raise ValueError(f"{clip} uses a sparse accessor")
        view_ids.append(accessor["bufferView"])
    new_blob = bytearray()
    new_views: list[dict] = []
    view_remap: dict[int, int] = {}
    for view_id in dict.fromkeys(view_ids):
        view = document["bufferViews"][view_id]
        start = int(view.get("byteOffset", 0))
        length = int(view["byteLength"])
        while len(new_blob) % 4:
            new_blob.append(0)
        view_remap[view_id] = len(new_views)
        packed: dict = {"buffer": 0, "byteOffset": len(new_blob), "byteLength": length}
        if "byteStride" in view:
            packed["byteStride"] = view["byteStride"]
        new_views.append(packed)
        new_blob += blob[start : start + length]
    accessor_remap: dict[int, int] = {}
    new_accessors: list[dict] = []
    for accessor_id in dict.fromkeys(accessor_ids):
        accessor = document["accessors"][accessor_id]
        accessor_remap[accessor_id] = len(new_accessors)
        copied = {
            "bufferView": view_remap[accessor["bufferView"]],
            "componentType": accessor["componentType"],
            "count": accessor["count"],
            "type": accessor["type"],
        }
        for key in ("byteOffset", "normalized", "min", "max"):
            if key in accessor:
                copied[key] = accessor[key]
        new_accessors.append(copied)
    scene_nodes = [0]
    if document.get("scenes"):
        scene_nodes = list(document["scenes"][0].get("nodes", [0]))
    nodes = []
    for node in document.get("nodes", []):
        nodes.append(
            {key: value for key, value in node.items() if key not in {"mesh", "skin", "weights", "extras", "extensions"}}
        )
    stripped = {
        "asset": {"version": "2.0", "generator": "sci-fi weapons clip extract"},
        "scene": 0,
        "scenes": [{"nodes": scene_nodes}],
        "nodes": nodes,
        "animations": [
            {
                "name": clip,
                "samplers": [
                    {
                        "input": accessor_remap[sampler["input"]],
                        "output": accessor_remap[sampler["output"]],
                        "interpolation": sampler.get("interpolation", "LINEAR"),
                    }
                    for sampler in animation["samplers"]
                ],
                "channels": [
                    {
                        "sampler": channel["sampler"],
                        "target": {
                            "node": channel["target"]["node"],
                            "path": channel["target"]["path"],
                        },
                    }
                    for channel in animation["channels"]
                ],
            }
        ],
        "accessors": new_accessors,
        "bufferViews": new_views,
        "buffers": [{"byteLength": len(new_blob)}],
    }
    if not stripped["animations"][0]["channels"]:
        raise ValueError(f"{clip} has no curves")
    return pack_glb(stripped, bytes(new_blob))


def write_class_clips(knight: Path, library: Path, library_bin: Path, out: Path) -> list[Path]:
    """Write one GLB per weapon class from the two CC0 packs."""
    from null_horizon.weapons import CLASSES

    knight_doc, knight_blob = parse_glb(knight.read_bytes())
    library_doc = json.loads(library.read_text(encoding="utf-8"))
    library_blob = library_bin.read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for info in CLASSES.values():
        if info.origin == "kaykit":
            data = extract_clip(knight_doc, knight_blob, info.clip)
        elif info.origin == "quaternius":
            data = extract_clip(library_doc, library_blob, info.clip)
        else:
            raise ValueError(f"unknown animation origin {info.origin}")
        path = out / info.filename
        path.write_bytes(data)
        written.append(path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract one CC0 clip for each weapon class.")
    parser.add_argument("--knight", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--library-bin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for path in write_class_clips(args.knight, args.library, args.library_bin, args.out):
        print(path)


if __name__ == "__main__":
    main()
