"""Pack a dragon mesh into the No Man's Sky 7.15 geometry the compiler already reads.

MBINCompiler 7.15 splits a mesh into two streams. Positions are four half-floats
(x, y, z, 1). The other stream is twenty bytes: four half-floats of UV, a
packed normal, a packed tangent, and four colour bytes. The scene, the
material, and the creature descriptor sit beside those streams. The mesh is
rigid. The creature root, or the ship that instances this scene, carries it.
Wing bones are not in the file.

A model file replaces the built-in body when one is passed in. GLB and
glTF are read directly. OBJ is read directly. A Blender file, or an FBX,
Collada, STL, or PLY file, is exported through Blender when Blender is
installed. The built-in body is what ships when no file is there.
"""

from __future__ import annotations

import base64
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

DRAGON_ID = "NH_DRAGON"
MODEL_ROOT = "MODELS/PLANETS/CREATURES/NULLHORIZON/DRAGON"
DRAGON_SCENE = f"{MODEL_ROOT}/DRAGON.SCENE.MBIN"
DRAGON_VOID_SCENE = f"{MODEL_ROOT}/DRAGONVOID.SCENE.MBIN"
DRAGON_HEAD_SCENE = f"{MODEL_ROOT}/DRAGONHEAD.SCENE.MBIN"
HEAD_SCALE = "0.150000"
DRAGON_DESCRIPTOR = f"{MODEL_ROOT}/DRAGON.DESCRIPTOR.MBIN"
DRAGON_MATERIAL = f"{MODEL_ROOT}/DRAGON.MATERIAL.MBIN"
VOID_SCALE = "64.000000"
MESH_NAME = "Dragon"
_MAX_VERTS = 12000

_HIDE = (186, 164, 148, 255)
_BELLY = (230, 214, 196, 255)
_WING = (92, 78, 112, 255)
_HORN = (232, 206, 150, 255)
_EYE = (186, 236, 255, 255)

_SHADER = "SHADERS/CODE/BIN/UBERSHADER.BIN"
_DIFFUSE = "TEXTURES/COMMON/SPACECRAFT/FIGHTERS/SHARED/SHARED_GREY.DDS"


@dataclass
class Mesh:
    positions: list[tuple[float, float, float]]
    normals: list[tuple[float, float, float]]
    uvs: list[tuple[float, float]]
    colours: list[tuple[int, int, int, int]]
    indices: list[int]


@dataclass
class PackedMesh:
    vertex_count: int
    indices: list[int]
    position_bytes: bytes
    attribute_bytes: bytes
    position_stream: bytes
    attribute_stream: bytes
    aabb_min: tuple[float, float, float]
    aabb_max: tuple[float, float, float]


def float_to_half(value: float) -> int:
    """IEEE binary16, round-to-nearest."""
    bits = struct.unpack("<I", struct.pack("<f", float(value)))[0]
    sign = (bits >> 16) & 0x8000
    if (bits & 0x7FFFFFFF) == 0:
        return sign
    exponent = ((bits >> 23) & 0xFF) - 127 + 15
    mantissa = bits & 0x007FFFFF
    if exponent <= 0:
        if exponent < -10:
            return sign
        mantissa = (mantissa | 0x00800000) >> (1 - exponent)
        half = mantissa >> 13
        if (mantissa >> 12) & 1:
            half += 1
        return sign | (half & 0x3FF)
    if exponent >= 31:
        return sign | 0x7C00
    half = mantissa >> 13
    if (mantissa >> 12) & 1:
        half += 1
        if half == 0x400:
            half = 0
            exponent += 1
            if exponent >= 31:
                return sign | 0x7C00
    return sign | (exponent << 10) | (half & 0x3FF)


def half_to_float(half: int) -> float:
    sign = (half >> 15) & 1
    exponent = (half >> 10) & 0x1F
    mantissa = half & 0x3FF
    if exponent == 0:
        value = (mantissa / 1024.0) * (2.0 ** -14) if mantissa else 0.0
    elif exponent == 31:
        value = math.inf
    else:
        value = (1.0 + mantissa / 1024.0) * (2.0 ** (exponent - 15))
    return -value if sign else value


def _unit(vector: tuple[float, float, float]) -> tuple[float, float, float]:
    length = math.sqrt(vector[0] ** 2 + vector[1] ** 2 + vector[2] ** 2)
    if length < 1e-8:
        return (0.0, 1.0, 0.0)
    return (vector[0] / length, vector[1] / length, vector[2] / length)


def _cross(
    left: tuple[float, float, float], right: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (
        left[1] * right[2] - left[2] * right[1],
        left[2] * right[0] - left[0] * right[2],
        left[0] * right[1] - left[1] * right[0],
    )


def _add(left: tuple[float, float, float], right: tuple[float, float, float]) -> tuple[float, float, float]:
    return (left[0] + right[0], left[1] + right[1], left[2] + right[2])


def _scale(vector: tuple[float, float, float], factor: float) -> tuple[float, float, float]:
    return (vector[0] * factor, vector[1] * factor, vector[2] * factor)


def pack_snorm(x: float, y: float, z: float) -> bytes:
    """OpenGL INT_2_10_10_10_REV. The top two bits stay 1, matching the game's reader."""
    word = 1 << 30
    for shift, component in enumerate((x, y, z)):
        scaled = int(round(max(-1.0, min(1.0, component)) * 511.0))
        if scaled < 0:
            scaled = ((-scaled) ^ 0x3FF) + 1
        word |= (scaled & 0x3FF) << (shift * 10)
    return struct.pack("<I", word)


def unpack_snorm(word: int) -> tuple[float, float, float]:
    parts = []
    for shift in range(3):
        bits = (word >> (shift * 10)) & 0x3FF
        if bits & 0x200:
            bits -= 0x400
        parts.append(bits)
    return _unit((float(parts[0]), float(parts[1]), float(parts[2])))


def decode_positions(stream: bytes, count: int) -> list[tuple[float, float, float]]:
    found = []
    for index in range(count):
        at = index * 8
        halves = struct.unpack_from("<4H", stream, at)
        found.append(tuple(half_to_float(half) for half in halves[:3]))
    return found


def _pad_pair(attributes: bytes, positions: bytes) -> tuple[bytes, bytes]:
    """Keep the two streams the same length.

    MBINCompiler 7.15-pre1 writes both stream counts from the attribute stream
    length. Equal lengths make that header match the bytes that follow. The
    vertex count and the real strides still describe the live data, which is
    the prefix of each stream.
    """
    size = max(len(attributes), len(positions))
    if size % 8:
        size += 8 - (size % 8)
    return attributes.ljust(size, b"\0"), positions.ljust(size, b"\0")


def pack_mesh(mesh: Mesh) -> PackedMesh:
    if not mesh.positions or len(mesh.indices) < 3:
        raise ValueError("dragon mesh is empty")
    count = len(mesh.positions)
    if len(mesh.normals) != count or len(mesh.uvs) != count or len(mesh.colours) != count:
        raise ValueError("dragon mesh channels do not match the vertex count")
    attributes = bytearray()
    positions = bytearray()
    low = [math.inf, math.inf, math.inf]
    high = [-math.inf, -math.inf, -math.inf]
    for index, position in enumerate(mesh.positions):
        for axis in range(3):
            low[axis] = min(low[axis], position[axis])
            high[axis] = max(high[axis], position[axis])
        for axis in range(3):
            positions.extend(struct.pack("<H", float_to_half(position[axis])))
        positions.extend(struct.pack("<H", float_to_half(1.0)))
        u, v = mesh.uvs[index]
        for channel in (u, v, 0.0, 1.0):
            attributes.extend(struct.pack("<H", float_to_half(channel)))
        normal = _unit(mesh.normals[index])
        attributes.extend(pack_snorm(*normal))
        helper = (0.0, 1.0, 0.0) if abs(normal[1]) < 0.95 else (1.0, 0.0, 0.0)
        attributes.extend(pack_snorm(*_unit(_cross(normal, helper))))
        red, green, blue, alpha = mesh.colours[index]
        attributes.extend(bytes((
            max(0, min(255, int(red))),
            max(0, min(255, int(green))),
            max(0, min(255, int(blue))),
            max(0, min(255, int(alpha))),
        )))
    attribute_stream, position_stream = _pad_pair(bytes(attributes), bytes(positions))
    return PackedMesh(
        vertex_count=count,
        indices=list(mesh.indices),
        position_bytes=bytes(positions),
        attribute_bytes=bytes(attributes),
        position_stream=position_stream,
        attribute_stream=attribute_stream,
        aabb_min=(low[0], low[1], low[2]),
        aabb_max=(high[0], high[1], high[2]),
    )


class _Pen:
    def __init__(self) -> None:
        self.positions: list[tuple[float, float, float]] = []
        self.normals: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.colours: list[tuple[int, int, int, int]] = []
        self.indices: list[int] = []

    def add(
        self,
        position: tuple[float, float, float],
        normal: tuple[float, float, float],
        uv: tuple[float, float],
        colour: tuple[int, int, int, int],
    ) -> int:
        self.positions.append(position)
        self.normals.append(_unit(normal))
        self.uvs.append(uv)
        self.colours.append(colour)
        return len(self.positions) - 1

    def tri(self, a: int, b: int, c: int) -> None:
        pa, pb, pc = self.positions[a], self.positions[b], self.positions[c]
        area = _cross(
            (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]),
            (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]),
        )
        if area[0] ** 2 + area[1] ** 2 + area[2] ** 2 < 1e-12:
            return
        self.indices.extend((a, b, c))

    def mesh(self) -> Mesh:
        return Mesh(self.positions, self.normals, self.uvs, self.colours, self.indices)


def _basis(forward: tuple[float, float, float]) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    forward = _unit(forward)
    up = (0.0, 1.0, 0.0) if abs(forward[1]) < 0.92 else (1.0, 0.0, 0.0)
    right = _unit(_cross(up, forward))
    return right, _unit(_cross(forward, right))


def _ring(
    pen: _Pen,
    center: tuple[float, float, float],
    forward: tuple[float, float, float],
    radius: float,
    sides: int,
    colour_of,
    u: float,
) -> list[int]:
    right, up = _basis(forward)
    found = []
    for side in range(sides):
        angle = math.tau * side / sides
        offset = _add(_scale(right, math.cos(angle) * radius), _scale(up, math.sin(angle) * radius))
        found.append(pen.add(_add(center, offset), offset, (u, side / sides), colour_of(math.sin(angle))))
    return found


def _bridge(pen: _Pen, start: list[int], end: list[int]) -> None:
    count = len(start)
    for side in range(count):
        nxt = (side + 1) % count
        pen.tri(start[side], end[side], end[nxt])
        pen.tri(start[side], end[nxt], start[nxt])


def _cap(pen: _Pen, ring: list[int], center: tuple[float, float, float], colour, outward: float) -> None:
    normal = (0.0, 0.0, outward)
    hub = pen.add(center, normal, (0.0, 0.0), colour)
    for side in range(len(ring)):
        nxt = (side + 1) % len(ring)
        if outward < 0:
            pen.tri(hub, ring[side], ring[nxt])
        else:
            pen.tri(hub, ring[nxt], ring[side])


def _tube(pen: _Pen, points: list[tuple[tuple[float, float, float], float]], sides: int, colour_of) -> list[list[int]]:
    rings = []
    for index, (center, radius) in enumerate(points):
        if index + 1 < len(points):
            forward = (
                points[index + 1][0][0] - center[0],
                points[index + 1][0][1] - center[1],
                points[index + 1][0][2] - center[2],
            )
        else:
            previous = points[index - 1][0]
            forward = (center[0] - previous[0], center[1] - previous[1], center[2] - previous[2])
        rings.append(_ring(pen, center, forward, radius, sides, colour_of, index / max(1, len(points) - 1)))
    for index in range(len(rings) - 1):
        _bridge(pen, rings[index], rings[index + 1])
    return rings


def _hide(height: float) -> tuple[int, int, int, int]:
    return _BELLY if height < -0.15 else _HIDE


def dragon_mesh() -> Mesh:
    """A winged body, nose toward -Z, about five units long. The game scales it."""
    pen = _Pen()
    spine = [
        ((0.0, 0.22, 2.45), 0.035),
        ((0.0, 0.30, 2.00), 0.10),
        ((0.0, 0.38, 1.50), 0.18),
        ((0.0, 0.44, 1.00), 0.26),
        ((0.0, 0.48, 0.45), 0.33),
        ((0.0, 0.50, -0.05), 0.36),
        ((0.0, 0.52, -0.55), 0.34),
        ((0.0, 0.62, -1.05), 0.28),
        ((0.0, 0.86, -1.45), 0.20),
        ((0.0, 1.08, -1.78), 0.22),
        ((0.0, 1.16, -2.08), 0.15),
        ((0.0, 1.10, -2.38), 0.07),
    ]
    rings = _tube(pen, spine, 8, _hide)
    _cap(pen, rings[0], spine[0][0], _HIDE, 1.0)
    _cap(pen, rings[-1], spine[-1][0], _HIDE, -1.0)
    _wings(pen)
    _horns(pen)
    _legs(pen)
    _eyes(pen)
    return pen.mesh()


def _wings(pen: _Pen) -> None:
    for sign in (1.0, -1.0):
        root = (sign * 0.28, 0.62, -0.85)
        mid = (sign * 1.35, 1.05, -0.55)
        tip = (sign * 2.45, 1.20, -0.15)
        trail = (sign * 1.55, 0.48, 0.55)
        back = (sign * 0.40, 0.46, 0.15)
        ids = [
            pen.add(point, (0.0, 1.0, 0.0), (abs(point[0]) / 2.5, 0.2), _WING)
            for point in (root, mid, tip, trail, back)
        ]
        pen.tri(ids[0], ids[1], ids[4])
        pen.tri(ids[1], ids[3], ids[4])
        pen.tri(ids[1], ids[2], ids[3])


def _horns(pen: _Pen) -> None:
    for sign in (1.0, -1.0):
        points = [
            ((sign * 0.10, 1.28, -1.70), 0.045),
            ((sign * 0.16, 1.48, -1.48), 0.035),
            ((sign * 0.20, 1.68, -1.22), 0.02),
        ]
        rings = _tube(pen, points, 5, lambda _height: _HORN)
        _cap(pen, rings[-1], points[-1][0], _HORN, 1.0)


def _legs(pen: _Pen) -> None:
    hips = ((0.16, 0.28, 0.35), (-0.16, 0.28, 0.35), (0.18, 0.32, -0.70), (-0.18, 0.32, -0.70))
    for hip in hips:
        foot = (hip[0] * 1.4, -0.55, hip[2] + 0.18)
        knee = (hip[0] * 1.15, -0.05, hip[2] + 0.05)
        points = [(hip, 0.07), (knee, 0.055), (foot, 0.04)]
        rings = _tube(pen, points, 5, lambda _height: _HIDE)
        _cap(pen, rings[-1], foot, _HIDE, -1.0)


def _eyes(pen: _Pen) -> None:
    for sign in (1.0, -1.0):
        center = (sign * 0.12, 1.16, -2.05)
        normal = (sign, 0.1, -0.4)
        a = pen.add(_add(center, (0.0, 0.045, 0.0)), normal, (0.5, 0.8), _EYE)
        b = pen.add(_add(center, (sign * 0.04, -0.02, 0.02)), normal, (0.7, 0.6), _EYE)
        c = pen.add(_add(center, (sign * -0.01, -0.02, -0.03)), normal, (0.3, 0.6), _EYE)
        pen.tri(a, b, c)


def _read_accessor(document: dict, blob: bytes, index: int) -> list[tuple]:
    accessor = document["accessors"][index]
    if accessor.get("sparse"):
        raise ValueError("sparse glTF accessors are not packed")
    view = document["bufferViews"][accessor["bufferView"]]
    if view.get("buffer", 0) != 0:
        raise ValueError("only the first glTF buffer is packed")
    components = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[accessor["type"]]
    fmt = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}[accessor["componentType"]]
    width = struct.calcsize("<" + fmt)
    stride = view.get("byteStride", width * components)
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    rows = []
    for row in range(accessor["count"]):
        rows.append(struct.unpack_from("<" + fmt * components, blob, start + row * stride))
    return rows


def _transform(position: tuple[float, float, float], node: dict) -> tuple[float, float, float]:
    if "matrix" in node:
        m = node["matrix"]
        x, y, z = position
        return (
            m[0] * x + m[4] * y + m[8] * z + m[12],
            m[1] * x + m[5] * y + m[9] * z + m[13],
            m[2] * x + m[6] * y + m[10] * z + m[14],
        )
    scale = node.get("scale", [1.0, 1.0, 1.0])
    translation = node.get("translation", [0.0, 0.0, 0.0])
    return (
        position[0] * scale[0] + translation[0],
        position[1] * scale[1] + translation[1],
        position[2] * scale[2] + translation[2],
    )


def _colour_row(row: tuple, component: int) -> tuple[int, int, int, int]:
    values = list(row) + [1.0] * (4 - len(row))
    if component == 5126:
        return tuple(max(0, min(255, int(round(channel * 255.0)))) for channel in values[:4])
    return tuple(int(channel) for channel in values[:4])


def mesh_from_gltf(data: bytes) -> Mesh:
    """Read a GLB into one rigid triangle mesh. Skinning is left in the bind pose."""
    if data[:4] != b"glTF":
        raise ValueError("not a GLB file")
    _magic, version, _length = struct.unpack_from("<4sII", data, 0)
    if version != 2:
        raise ValueError("only glTF 2 is packed")
    offset = 12
    document = None
    blob = b""
    while offset + 8 <= len(data):
        chunk_len, chunk_type = struct.unpack_from("<I4s", data, offset)
        chunk = data[offset + 8 : offset + 8 + chunk_len]
        if chunk_type == b"JSON":
            document = json.loads(chunk)
        elif chunk_type == b"BIN\x00":
            blob = chunk
        offset += 8 + chunk_len
    if document is None:
        raise ValueError("GLB has no JSON chunk")
    return _mesh_from_document(document, blob)


def _mesh_from_document(document: dict, blob: bytes) -> Mesh:
    pen = _Pen()
    nodes = document.get("nodes", [])
    node_for_mesh = {}
    for node in nodes:
        if "mesh" in node:
            node_for_mesh.setdefault(node["mesh"], node)
    for mesh_index, source in enumerate(document.get("meshes", [])):
        node = node_for_mesh.get(mesh_index, {})
        for primitive in source.get("primitives", []):
            mode = primitive.get("mode", 4)
            if mode != 4:
                raise ValueError("only triangle glTF meshes are packed")
            attributes = primitive.get("attributes", {})
            if "POSITION" not in attributes:
                continue
            positions = _read_accessor(document, blob, attributes["POSITION"])
            normals = (
                _read_accessor(document, blob, attributes["NORMAL"]) if "NORMAL" in attributes else None
            )
            uvs = _read_accessor(document, blob, attributes["TEXCOORD_0"]) if "TEXCOORD_0" in attributes else None
            colours = None
            colour_type = None
            if "COLOR_0" in attributes:
                colour_acc = document["accessors"][attributes["COLOR_0"]]
                colour_type = colour_acc["componentType"]
                colours = _read_accessor(document, blob, attributes["COLOR_0"])
            base = len(pen.positions)
            for index, raw in enumerate(positions):
                point = _transform((float(raw[0]), float(raw[1]), float(raw[2])), node)
                if normals is not None:
                    normal = (float(normals[index][0]), float(normals[index][1]), float(normals[index][2]))
                else:
                    normal = (0.0, 1.0, 0.0)
                uv = (float(uvs[index][0]), float(uvs[index][1])) if uvs is not None else (0.0, 0.0)
                colour = _colour_row(colours[index], colour_type) if colours is not None else _HIDE
                pen.add(point, normal, uv, colour)
            if "indices" in primitive:
                for raw in _read_accessor(document, blob, primitive["indices"]):
                    pen.indices.append(base + int(raw[0]))
            else:
                for index in range(0, len(positions) - 2, 3):
                    pen.indices.extend((base + index, base + index + 1, base + index + 2))
    mesh = _limit(pen.mesh())
    if not mesh.indices:
        raise ValueError("glTF contained no triangles")
    return mesh


def _limit(mesh: Mesh) -> Mesh:
    triangles = len(mesh.indices) // 3
    if len(mesh.positions) <= _MAX_VERTS and triangles <= _MAX_VERTS:
        return mesh
    step = max(1, math.ceil(triangles / _MAX_VERTS))
    remap: dict[int, int] = {}
    positions = []
    normals = []
    uvs = []
    colours = []
    indices = []
    for triangle in range(0, triangles, step):
        for slot in range(3):
            source = mesh.indices[triangle * 3 + slot]
            if source not in remap:
                remap[source] = len(positions)
                positions.append(mesh.positions[source])
                normals.append(mesh.normals[source])
                uvs.append(mesh.uvs[source])
                colours.append(mesh.colours[source])
            indices.append(remap[source])
    return Mesh(positions, normals, uvs, colours, indices)


def mesh_from_gltf_file(path: Path) -> Mesh:
    """Read a .gltf JSON file and its first buffer, embedded or beside the file."""
    document = json.loads(path.read_text(encoding="utf-8"))
    blob = b""
    buffers = document.get("buffers") or []
    if buffers:
        uri = buffers[0].get("uri") or ""
        if uri.startswith("data:"):
            blob = base64.b64decode(uri.split(",", 1)[1])
        elif uri:
            blob = (path.parent / uri).read_bytes()
    return _mesh_from_document(document, blob)


def mesh_from_obj(text: str) -> Mesh:
    """Read a Wavefront OBJ. Faces with more than three corners are fanned."""
    positions: list[tuple[float, float, float]] = []
    normals: list[tuple[float, float, float]] = []
    uvs: list[tuple[float, float]] = []
    pen = _Pen()

    def slot(token: str, pool: list) -> int | None:
        if not token:
            return None
        number = int(token)
        return number - 1 if number > 0 else len(pool) + number

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        kind = parts[0]
        if kind == "v" and len(parts) >= 4:
            positions.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif kind == "vn" and len(parts) >= 4:
            normals.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif kind == "vt" and len(parts) >= 3:
            uvs.append((float(parts[1]), float(parts[2])))
        elif kind == "f" and len(parts) >= 4:
            corners = []
            for token in parts[1:]:
                bits = token.split("/")
                corners.append((
                    slot(bits[0], positions),
                    slot(bits[1], uvs) if len(bits) > 1 else None,
                    slot(bits[2], normals) if len(bits) > 2 else None,
                ))
            for index in range(1, len(corners) - 1):
                ids = []
                for vertex, uv_index, normal_index in (corners[0], corners[index], corners[index + 1]):
                    if vertex is None:
                        raise ValueError("OBJ face is missing a position")
                    point = positions[vertex]
                    normal = normals[normal_index] if normal_index is not None else (0.0, 1.0, 0.0)
                    uv = uvs[uv_index] if uv_index is not None else (0.0, 0.0)
                    ids.append(pen.add(point, normal, uv, _HIDE))
                pen.tri(*ids)
    mesh = _limit(pen.mesh())
    if not mesh.indices:
        raise ValueError("OBJ contained no triangles")
    return mesh


def find_blender() -> Path | None:
    """The Blender executable from BLENDER, PATH, or the Mac application."""
    chosen = os.environ.get("BLENDER")
    if chosen and Path(chosen).is_file():
        return Path(chosen)
    found = shutil.which("blender")
    if found:
        return Path(found)
    mac = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    if mac.is_file():
        return mac
    return None


_BLEND_EXPORT = """
import bpy
import sys

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
"""

_FOREIGN_EXPORT = """
import bpy
import sys

src = sys.argv[sys.argv.index("--") + 1]
out = sys.argv[sys.argv.index("--") + 2]
ext = src.lower().rsplit(".", 1)[-1]
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
if ext == "fbx":
    bpy.ops.import_scene.fbx(filepath=src)
elif ext == "dae":
    bpy.ops.wm.collada_import(filepath=src)
elif ext == "stl":
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=src)
    else:
        bpy.ops.import_mesh.stl(filepath=src)
elif ext == "ply":
    if hasattr(bpy.ops.wm, "ply_import"):
        bpy.ops.wm.ply_import(filepath=src)
    else:
        bpy.ops.import_mesh.ply(filepath=src)
else:
    raise SystemExit("unsupported import")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
"""


def mesh_from_blend(path: Path) -> Mesh:
    """Open a .blend in Blender and pack the scene it exports."""
    blender = find_blender()
    if blender is None:
        raise ValueError(
            "Blender is not installed. Set BLENDER to the Blender executable, or export a GLB yourself."
        )
    with tempfile.TemporaryDirectory(prefix="nh_blend_") as tmp:
        folder = Path(tmp)
        script_path = folder / "export_glb.py"
        glb = folder / "export.glb"
        script_path.write_text(_BLEND_EXPORT, encoding="utf-8")
        result = subprocess.run(
            [str(blender), "--background", str(path), "--python", str(script_path), "--", str(glb)],
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode != 0 or not glb.is_file():
            detail = (result.stderr or result.stdout or "Blender produced no GLB").strip()
            raise ValueError(detail[-800:])
        return mesh_from_gltf(glb.read_bytes())


def mesh_from_exchange(path: Path) -> Mesh:
    """Import FBX, Collada, STL, or PLY through Blender, then pack the mesh."""
    blender = find_blender()
    if blender is None:
        raise ValueError(
            "Blender is not installed. Set BLENDER to the Blender executable, or export a GLB yourself."
        )
    with tempfile.TemporaryDirectory(prefix="nh_blend_") as tmp:
        folder = Path(tmp)
        script_path = folder / "export_glb.py"
        glb = folder / "export.glb"
        script_path.write_text(_FOREIGN_EXPORT, encoding="utf-8")
        result = subprocess.run(
            [
                str(blender),
                "--background",
                "--python",
                str(script_path),
                "--",
                str(path),
                str(glb),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode != 0 or not glb.is_file():
            detail = (result.stderr or result.stdout or "Blender produced no GLB").strip()
            raise ValueError(detail[-800:])
        return mesh_from_gltf(glb.read_bytes())


def load_mesh(path: Path | None) -> Mesh:
    if path is None:
        bundled = Path(__file__).resolve().parent / "assets" / "dragon.glb"
        path = bundled if bundled.is_file() else None
    if path is None:
        return dragon_mesh()
    suffix = path.suffix.lower()
    if suffix == ".gltf":
        return mesh_from_gltf_file(path)
    if suffix == ".obj":
        return mesh_from_obj(path.read_text(encoding="utf-8"))
    if suffix == ".blend":
        return mesh_from_blend(path)
    if suffix in {".fbx", ".dae", ".stl", ".ply"}:
        return mesh_from_exchange(path)
    data = path.read_bytes()
    if data[:4] == b"glTF" or suffix == ".glb":
        return mesh_from_gltf(data)
    raise ValueError(f"{path.name} is not a GLB, glTF, OBJ, Blender, FBX, Collada, STL, or PLY file")


def _fmt(value: float) -> str:
    return f"{value:.6f}"


def _xml_list(name: str, values: list[int]) -> str:
    if not values:
        return f'\t<Property name="{name}" />'
    rows = "\n".join(
        f'\t\t<Property name="{name}" value="{value}" _index="{index}" />' for index, value in enumerate(values)
    )
    return f'\t<Property name="{name}">\n{rows}\n\t</Property>'


def _vector(name: str, point: tuple[float, float, float], index: int | None = None) -> str:
    index_attr = "" if index is None else f' _index="{index}"'
    return "\n".join([
        f'<Property name="{name}" value="Vector4f"{index_attr}>',
        f'\t<Property name="X" value="{_fmt(point[0])}" />',
        f'\t<Property name="Y" value="{_fmt(point[1])}" />',
        f'\t<Property name="Z" value="{_fmt(point[2])}" />',
        '\t<Property name="W" value="1.000000" />',
        "</Property>",
    ])


def _vertex_element(index: int, semantic: int, kind: int, offset: int, size: int, normalise: int) -> str:
    return "\n".join([
        f'<Property name="VertexElements" value="TkVertexElement" _index="{index}">',
        '\t<Property name="Instancing" value="PerVertex" />',
        f'\t<Property name="Type" value="{kind}" />',
        f'\t<Property name="Normalise" value="{normalise}" />',
        f'\t<Property name="Offset" value="{offset}" />',
        f'\t<Property name="SemanticID" value="{semantic}" />',
        f'\t<Property name="Size" value="{size}" />',
        "</Property>",
    ])


def _layout(elements: str, count: int, stride: int) -> str:
    return "\n".join([
        '\t<Property name="VertexElements">',
        elements,
        "\t</Property>",
        '\t<Property name="PlatformData" value="0" />',
        f'\t<Property name="ElementCount" value="{count}" />',
        f'\t<Property name="Stride" value="{stride}" />',
    ])


def geometry_mxml(packed: PackedMesh) -> str:
    position = _layout(
        _vertex_element(0, 0, 5131, 0, 4, 0),
        1,
        8,
    )
    attributes = _layout(
        "\n".join([
            _vertex_element(0, 1, 5131, 0, 4, 0),
            _vertex_element(1, 2, 36255, 8, 4, 1),
            _vertex_element(2, 3, 36255, 12, 4, 1),
            _vertex_element(3, 4, 5121, 16, 4, 1),
        ]),
        4,
        20,
    )
    hull = [
        (packed.aabb_min[0], packed.aabb_min[1], packed.aabb_min[2]),
        (packed.aabb_max[0], packed.aabb_min[1], packed.aabb_min[2]),
        (packed.aabb_min[0], packed.aabb_max[1], packed.aabb_min[2]),
        (packed.aabb_max[0], packed.aabb_max[1], packed.aabb_min[2]),
        (packed.aabb_min[0], packed.aabb_min[1], packed.aabb_max[2]),
        (packed.aabb_max[0], packed.aabb_min[1], packed.aabb_max[2]),
        (packed.aabb_min[0], packed.aabb_max[1], packed.aabb_max[2]),
        (packed.aabb_max[0], packed.aabb_max[1], packed.aabb_max[2]),
    ]
    index_bytes = len(packed.indices) * 4
    meta = "\n".join([
        '<Property name="StreamMetaDataArray" value="TkMeshMetaData" _index="0">',
        f'\t<Property name="IdString" value="{MESH_NAME}" />',
        '\t<Property name="Hash" value="88001001" />',
        '\t<Property name="VertexDataSize" value="%d" />' % len(packed.attribute_bytes),
        '\t<Property name="VertexDataOffset" value="0" />',
        '\t<Property name="VertexPositionDataSize" value="%d" />' % len(packed.position_bytes),
        '\t<Property name="VertexPositionDataOffset" value="0" />',
        f'\t<Property name="IndexDataSize" value="{index_bytes}" />',
        '\t<Property name="IndexDataOffset" value="0" />',
        '\t<Property name="DoubleBufferGeometry" value="false" />',
        "</Property>",
    ])
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkGeometryData">',
        f'\t<Property name="VertexCount" value="{packed.vertex_count}" />',
        f'\t<Property name="IndexCount" value="{len(packed.indices)}" />',
        '\t<Property name="Indices16Bit" value="0" />',
        '\t<Property name="CollisionIndexCount" value="0" />',
        '\t<Property name="JointBindings" />',
        '\t<Property name="JointExtents" />',
        '\t<Property name="JointMirrorPairs" />',
        '\t<Property name="JointMirrorAxes" />',
        '\t<Property name="SkinMatrixLayout" />',
        _xml_list("MeshVertRStart", [0]),
        _xml_list("MeshVertREnd", [packed.vertex_count]),
        _xml_list("BoundHullVertSt", [0]),
        _xml_list("BoundHullVertEd", [len(hull)]),
        '\t<Property name="MeshBaseSkinMat">',
        '\t\t<Property name="MeshBaseSkinMat" value="0" _index="0" />',
        "\t</Property>",
        '\t<Property name="MeshAABBMin">',
        "\t\t" + _vector("MeshAABBMin", packed.aabb_min, 0).replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="MeshAABBMax">',
        "\t\t" + _vector("MeshAABBMax", packed.aabb_max, 0).replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="BoundHullVerts">',
        "\n".join("\t\t" + _vector("BoundHullVerts", corner, index).replace("\n", "\n\t\t") for index, corner in enumerate(hull)),
        "\t</Property>",
        '\t<Property name="ProcGenParentId" />',
        '\t<Property name="ProcGenNodeNames" />',
        '\t<Property name="StreamMetaDataArray">',
        meta,
        "\t</Property>",
        '\t<Property name="VertexLayout" value="TkVertexLayout">',
        attributes,
        "\t</Property>",
        '\t<Property name="PositionVertexLayout" value="TkVertexLayout">',
        position,
        "\t</Property>",
        _xml_list("IndexBuffer", packed.indices),
        "</Data>",
        "",
    ]
    return "\n".join(parts)


def stream_mxml(packed: PackedMesh) -> str:
    attributes = base64.b64encode(packed.attribute_stream).decode("ascii")
    positions = base64.b64encode(packed.position_stream).decode("ascii")
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkGeometryStreamData">',
        '\t<Property name="StreamDataArray">',
        '\t\t<Property name="StreamDataArray" value="TkMeshData" _index="0">',
        f'\t\t\t<Property name="IdString" value="{MESH_NAME}" />',
        '\t\t\t<Property name="Hash" value="88001001" />',
        f'\t\t\t<Property name="VertexDataSize" value="{len(packed.attribute_bytes)}" />',
        f'\t\t\t<Property name="VertexPositionDataSize" value="{len(packed.position_bytes)}" />',
        f'\t\t\t<Property name="IndexDataSize" value="{len(packed.indices) * 4}" />',
        f'\t\t\t<Property name="MeshDataStream" value="{attributes}" />',
        f'\t\t\t<Property name="MeshPositionDataStream" value="{positions}" />',
        "\t\t</Property>",
        "\t</Property>",
        "</Data>",
        "",
    ])


def _transform_xml(scale: str) -> str:
    return "\n".join([
        '<Property name="Transform" value="TkTransformData">',
        '\t<Property name="TransX" value="0.000000" />',
        '\t<Property name="TransY" value="0.000000" />',
        '\t<Property name="TransZ" value="0.000000" />',
        '\t<Property name="RotX" value="0.000000" />',
        '\t<Property name="RotY" value="0.000000" />',
        '\t<Property name="RotZ" value="0.000000" />',
        f'\t<Property name="ScaleX" value="{scale}" />',
        f'\t<Property name="ScaleY" value="{scale}" />',
        f'\t<Property name="ScaleZ" value="{scale}" />',
        "</Property>",
    ])


def _attribute(index: int, name: str, value: str) -> str:
    return "\n".join([
        f'<Property name="Attributes" value="TkSceneNodeAttributeData" _index="{index}">',
        f'\t<Property name="Name" value="{name}" />',
        f'\t<Property name="Value" value="{value}" />',
        "</Property>",
    ])


def scene_mxml(packed: PackedMesh) -> str:
    low, high = packed.aabb_min, packed.aabb_max
    attributes = "\n".join([
        _attribute(0, "BATCHSTART", "0"),
        _attribute(1, "BATCHCOUNT", str(len(packed.indices))),
        _attribute(2, "VERTRSTART", "0"),
        _attribute(3, "VERTREND", str(packed.vertex_count)),
        _attribute(4, "FIRSTSKINMAT", "0"),
        _attribute(5, "LASTSKINMAT", "0"),
        _attribute(6, "LODLEVEL", "0"),
        _attribute(7, "BOUNDHULLST", "0"),
        _attribute(8, "BOUNDHULLED", "8"),
        _attribute(9, "AABBMINX", _fmt(low[0])),
        _attribute(10, "AABBMINY", _fmt(low[1])),
        _attribute(11, "AABBMINZ", _fmt(low[2])),
        _attribute(12, "AABBMAXX", _fmt(high[0])),
        _attribute(13, "AABBMAXY", _fmt(high[1])),
        _attribute(14, "AABBMAXZ", _fmt(high[2])),
        _attribute(15, "HASH", "88001001"),
        _attribute(16, "MATERIAL", DRAGON_MATERIAL),
        _attribute(17, "MESH", MESH_NAME),
    ])
    mesh = "\n".join([
        '<Property name="Children" value="TkSceneNodeData" _index="0">',
        f'\t<Property name="Name" value="{MESH_NAME}" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="MESH" />',
        "\t" + _transform_xml("1.000000").replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        "\t<Property name=\"Attributes\">",
        "\t\t" + attributes.replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="InstanceTransforms" />',
        '\t<Property name="Children" />',
        "</Property>",
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        '\t<Property name="Name" value="Dragon" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        "\t" + _transform_xml("1.000000").replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes" />',
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        mesh,
        "\t</Property>",
        "</Data>",
        "",
    ])


def void_scene_mxml() -> str:
    """The same body, instanced large enough to read as a capital ship."""
    child = "\n".join([
        '<Property name="Children" value="TkSceneNodeData" _index="0">',
        '\t<Property name="Name" value="VoidWyrm" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="REFERENCE" />',
        "\t" + _transform_xml(VOID_SCALE).replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes">',
        "\t\t" + _attribute(0, "SCENEGRAPH", DRAGON_SCENE).replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="InstanceTransforms" />',
        '\t<Property name="Children" />',
        "</Property>",
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        '\t<Property name="Name" value="VoidWyrm" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        "\t" + _transform_xml("1.000000").replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes" />',
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        child,
        "\t</Property>",
        "</Data>",
        "",
    ])


def head_scene_mxml() -> str:
    """A small copy of the body for the ship dashboard head mount."""
    child = "\n".join([
        '<Property name="Children" value="TkSceneNodeData" _index="0">',
        '\t<Property name="Name" value="DragonHead" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="REFERENCE" />',
        "\t" + _transform_xml(HEAD_SCALE).replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes">',
        "\t\t" + _attribute(0, "SCENEGRAPH", DRAGON_SCENE).replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="InstanceTransforms" />',
        '\t<Property name="Children" />',
        "</Property>",
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        '\t<Property name="Name" value="DragonHead" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        "\t" + _transform_xml("1.000000").replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes" />',
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        child,
        "\t</Property>",
        "</Data>",
        "",
    ])


def tint_mesh(mesh: Mesh, colour: tuple[int, int, int, int]) -> Mesh:
    """One flat vertex colour so a borrowed body reads as its own skin."""
    return Mesh(
        positions=list(mesh.positions),
        normals=list(mesh.normals),
        uvs=list(mesh.uvs),
        colours=[colour] * len(mesh.positions),
        indices=list(mesh.indices),
    )


def write_prop_model(
    folder: Path,
    stem: str,
    mesh: Mesh,
    material_path: str,
    scale: str = "1.000000",
    attachment: str = "",
) -> list[Path]:
    """Write one rigid scene. The game loads STEM.GEOMETRY beside STEM.SCENE."""
    if len(stem) > 15:
        raise ValueError(f"{stem} is longer than 15 characters")
    packed = pack_mesh(mesh)
    material = material_path
    low, high = packed.aabb_min, packed.aabb_max
    attributes = "\n".join([
        _attribute(0, "BATCHSTART", "0"),
        _attribute(1, "BATCHCOUNT", str(len(packed.indices))),
        _attribute(2, "VERTRSTART", "0"),
        _attribute(3, "VERTREND", str(packed.vertex_count)),
        _attribute(4, "FIRSTSKINMAT", "0"),
        _attribute(5, "LASTSKINMAT", "0"),
        _attribute(6, "LODLEVEL", "0"),
        _attribute(7, "BOUNDHULLST", "0"),
        _attribute(8, "BOUNDHULLED", "8"),
        _attribute(9, "AABBMINX", _fmt(low[0])),
        _attribute(10, "AABBMINY", _fmt(low[1])),
        _attribute(11, "AABBMINZ", _fmt(low[2])),
        _attribute(12, "AABBMAXX", _fmt(high[0])),
        _attribute(13, "AABBMAXY", _fmt(high[1])),
        _attribute(14, "AABBMAXZ", _fmt(high[2])),
        _attribute(15, "HASH", "88002001"),
        _attribute(16, "MATERIAL", material),
        _attribute(17, "MESH", stem),
    ])
    mesh_node = "\n".join([
        '<Property name="Children" value="TkSceneNodeData" _index="0">',
        f'\t<Property name="Name" value="{stem}" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="MESH" />',
        "\t" + _transform_xml(scale).replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        "\t<Property name=\"Attributes\">",
        "\t\t" + attributes.replace("\n", "\n\t\t"),
        "\t</Property>",
        '\t<Property name="InstanceTransforms" />',
        '\t<Property name="Children" />',
        "</Property>",
    ])
    root_attributes = "\t<Property name=\"Attributes\" />"
    if attachment:
        root_attributes = "\n".join([
            "\t<Property name=\"Attributes\">",
            "\t\t" + _attribute(0, "ATTACHMENT", attachment).replace("\n", "\n\t\t"),
            "\t</Property>",
        ])
    scene = "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        f'\t<Property name="Name" value="{stem}" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        "\t" + _transform_xml("1.000000").replace("\n", "\n\t"),
        '\t<Property name="PlatformExclusion" value="0" />',
        root_attributes,
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        mesh_node,
        "\t</Property>",
        "</Data>",
        "",
    ])
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        f"{stem}.GEOMETRY.MXML": geometry_mxml(packed),
        f"{stem}.GEOMETRY.DATA.MXML": stream_mxml(packed),
        f"{stem}.SCENE.MXML": scene,
        f"{stem}.MATERIAL.MXML": material_mxml(stem),
    }
    written = []
    for name, text in files.items():
        path = folder / name
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def material_mxml(name: str = "Dragon") -> str:
    flags = "\n".join(
        "\n".join([
            f'<Property name="Flags" value="TkMaterialFlags" _index="{index}">',
            f'\t<Property name="MaterialFlag" value="{flag}" />',
            "</Property>",
        ])
        for index, flag in enumerate((
            "_F01_DIFFUSEMAP",
            "_F07_UNLIT",
            "_F21_VERTEXCUSTOM",
            "_F36_DOUBLESIDED",
            "_F53_COLOURISABLE",
        ))
    )
    sampler = "\n".join([
        '<Property name="Samplers" value="TkMaterialSampler" _index="0">',
        '\t<Property name="Name" value="gDiffuseMap" />',
        f'\t<Property name="Map" value="{_DIFFUSE}" />',
        '\t<Property name="IsCube" value="false" />',
        '\t<Property name="UseCompression" value="true" />',
        '\t<Property name="UseMipMaps" value="true" />',
        '\t<Property name="IsSRGB" value="true" />',
        '\t<Property name="MaterialAlternativeId" value="" />',
        '\t<Property name="TextureAddressMode" value="Wrap" />',
        '\t<Property name="TextureFilterMode" value="Trilinear" />',
        '\t<Property name="Anisotropy" value="0" />',
        "</Property>",
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkMaterialData">',
        f'\t<Property name="Name" value="{name}" />',
        '\t<Property name="Metamaterial" value="" />',
        '\t<Property name="Class" value="TkMaterialClass">',
        '\t\t<Property name="MaterialClass" value="Opaque" />',
        "\t</Property>",
        '\t<Property name="TransparencyLayerID" value="0" />',
        '\t<Property name="CastShadow" value="true" />',
        '\t<Property name="DisableZTest" value="false" />',
        '\t<Property name="CreateFur" value="false" />',
        '\t<Property name="EnableLodFade" value="false" />',
        '\t<Property name="UseShaderMill" value="false" />',
        '\t<Property name="Link" value="" />',
        f'\t<Property name="Shader" value="{_SHADER}" />',
        '\t<Property name="Flags">',
        flags,
        "\t</Property>",
        '\t<Property name="FxFlags" />',
        '\t<Property name="Uniforms_Float" />',
        '\t<Property name="Uniforms_UInt" />',
        '\t<Property name="Samplers">',
        sampler,
        "\t</Property>",
        '\t<Property name="ShaderMillDataHash" value="0" />',
        "</Data>",
        "",
    ])


def descriptor_mxml() -> str:
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkModelDescriptorList">',
        '\t<Property name="List">',
        '\t\t<Property name="List" value="TkResourceDescriptorList" _index="0">',
        '\t\t\t<Property name="TypeId" value="_BODY_" />',
        '\t\t\t<Property name="Descriptors">',
        '\t\t\t\t<Property name="Descriptors" value="TkResourceDescriptorData" _index="0">',
        f'\t\t\t\t\t<Property name="Id" value="{DRAGON_ID}" />',
        '\t\t\t\t\t<Property name="Name" value="Dragon" />',
        '\t\t\t\t\t<Property name="ReferencePaths">',
        f'\t\t\t\t\t\t<Property name="ReferencePaths" value="{DRAGON_SCENE}" _index="0" />',
        "\t\t\t\t\t</Property>",
        '\t\t\t\t\t<Property name="Chance" value="1.000000" />',
        '\t\t\t\t\t<Property name="Children" />',
        "\t\t\t\t</Property>",
        "\t\t\t</Property>",
        "\t\t</Property>",
        "\t</Property>",
        "</Data>",
        "",
    ])


def write_dragon_model(out_dir: Path, source: Path | None = None) -> list[Path]:
    """Write the dragon scene into a loose mod folder."""
    mesh = load_mesh(source)
    packed = pack_mesh(mesh)
    folder = out_dir / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON" / "DRAGON"
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "DRAGON.GEOMETRY.MXML": geometry_mxml(packed),
        "DRAGON.GEOMETRY.DATA.MXML": stream_mxml(packed),
        "DRAGON.SCENE.MXML": scene_mxml(packed),
        "DRAGON.MATERIAL.MXML": material_mxml(),
        "DRAGON.DESCRIPTOR.MXML": descriptor_mxml(),
        "DRAGONVOID.SCENE.MXML": void_scene_mxml(),
        "DRAGONHEAD.SCENE.MXML": head_scene_mxml(),
    }
    written = []
    for name, text in files.items():
        path = folder / name
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written
