#!/usr/bin/env python3
"""Replace the Latin letter on keyboard prompt icons with the Hebrew keycap.

The game draws on-screen keys from
TEXTURES/UI/FRONTEND/INTEXTBUTTONS/KEYBOARD/KEY.<letter>.DDS
(and INTERACT.E.DDS, KEYWIDE.AD.DDS, KEYWIDE.WASD.DDS).
Those files are white key frames with a Latin letter. This keeps the frame
and paints the letter printed on that physical key (E is ק, A is ש).
The painted files are stored in keycaps/. The loader copies them onto the
game path only while the Hebrew setting is on.
"""

import struct
import urllib.request
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from hebrew_loc import HEBREW_KEYCAP

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".work" / "keys"
INSTALL = ROOT / "GAMEDATA" / "MODS" / "Hebrew" / "keycaps"
_SOURCE = (
    "https://raw.githubusercontent.com/NMSCD/dds-archive/main/"
    "TEXTURES/UI/FRONTEND/INTEXTBUTTONS/KEYBOARD/{name}.DDS"
)
_LATIN = ROOT / ".work" / "fonts" / "NotoSans-Regular.ttf"
_HEBREW = ROOT / ".work" / "fonts" / "NotoSansHebrew-Regular.ttf"

_FILES = tuple("KEY.%s" % letter for letter in HEBREW_KEYCAP) + (
    "INTERACT.E",
    "KEYWIDE.AD",
    "KEYWIDE.WASD",
)


def decode_alpha(data):
    """Return width, height, and one alpha byte per pixel for a DXT5 DDS."""
    if data[:4] != b"DDS ":
        raise ValueError("not a DDS")
    height, width = struct.unpack_from("<II", data, 12)
    fourcc = data[84:88]
    if fourcc != b"DXT5":
        raise ValueError("expected DXT5, got %r" % fourcc)
    blocks = data[128:]
    pixels = [0] * (width * height)
    offset = 0
    for by in range((height + 3) // 4):
        for bx in range((width + 3) // 4):
            block = blocks[offset : offset + 16]
            offset += 16
            a0, a1 = block[0], block[1]
            bits = int.from_bytes(block[2:8], "little")
            palette = [a0, a1]
            if a0 > a1:
                for step in range(1, 7):
                    palette.append(((7 - step) * a0 + step * a1) // 7)
            else:
                for step in range(1, 5):
                    palette.append(((5 - step) * a0 + step * a1) // 5)
                palette.extend((0, 255))
            for py in range(4):
                for px in range(4):
                    x, y = bx * 4 + px, by * 4 + py
                    if x < width and y < height:
                        pixels[y * width + x] = palette[(bits >> (3 * (py * 4 + px))) & 7]
    return width, height, pixels


def encode_dxt5(header, alpha, width, height):
    """Write a white DXT5 image using the source DDS header."""
    out = bytearray(header[:128])
    for by in range((height + 3) // 4):
        for bx in range((width + 3) // 4):
            values = []
            for py in range(4):
                for px in range(4):
                    x, y = bx * 4 + px, by * 4 + py
                    if x < width and y < height:
                        values.append(alpha[y * width + x])
                    else:
                        values.append(0)
            high, low = max(values), min(values)
            if high == low:
                indices = 0
            else:
                palette = [high, low]
                for step in range(1, 7):
                    palette.append(((7 - step) * high + step * low) // 7)
                indices = 0
                for index, value in enumerate(values):
                    choice = min(range(8), key=lambda slot: abs(palette[slot] - value))
                    indices |= choice << (3 * index)
            out += bytes((high, low)) + indices.to_bytes(6, "little")
            out += struct.pack("<HH", 0xFFFF, 0xFFFF) + b"\x00\x00\x00\x00"
    return bytes(out)


def _components(alpha, width, height, threshold=80):
    seen = bytearray(width * height)
    found = []
    for start, value in enumerate(alpha):
        if seen[start] or value < threshold:
            continue
        queue = deque([start])
        seen[start] = 1
        points = []
        while queue:
            point = queue.popleft()
            points.append(point)
            x, y = point % width, point // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    nxt = ny * width + nx
                    if not seen[nxt] and alpha[nxt] >= threshold:
                        seen[nxt] = 1
                        queue.append(nxt)
        found.append(points)
    return found


def _bbox(points, width):
    xs = [point % width for point in points]
    ys = [point // width for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def _hole_size(points, width):
    minx, miny, maxx, maxy = _bbox(points, width)
    blocked = set(points)
    seen = set()
    queue = deque()
    for x in range(minx, maxx + 1):
        queue.append((x, miny))
        queue.append((x, maxy))
    for y in range(miny, maxy + 1):
        queue.append((minx, y))
        queue.append((maxx, y))
    while queue:
        x, y = queue.popleft()
        if (x, y) in seen or not (minx <= x <= maxx and miny <= y <= maxy):
            continue
        if (x + y * width) in blocked:
            continue
        seen.add((x, y))
        queue.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    hole = 0
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            if (x, y) not in seen and (x + y * width) not in blocked:
                hole += 1
    return hole


def _interiors(frame, width, height):
    """Transparent regions enclosed by one key frame."""
    blocked = set(frame)
    outside = bytearray(width * height)
    queue = deque()
    for x in range(width):
        queue.append(x)
        queue.append((height - 1) * width + x)
    for y in range(height):
        queue.append(y * width)
        queue.append(y * width + width - 1)
    while queue:
        point = queue.popleft()
        if outside[point] or point in blocked:
            continue
        x, y = point % width, point // width
        if not (0 <= x < width and 0 <= y < height):
            continue
        outside[point] = 1
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < width and 0 <= ny < height:
                queue.append(ny * width + nx)
    holes = []
    seen = bytearray(width * height)
    for point in range(width * height):
        if seen[point] or outside[point] or point in blocked:
            continue
        queue = deque([point])
        seen[point] = 1
        group = []
        while queue:
            current = queue.popleft()
            group.append(current)
            x, y = current % width, current // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    nxt = ny * width + nx
                    if not seen[nxt] and not outside[nxt] and nxt not in blocked:
                        seen[nxt] = 1
                        queue.append(nxt)
        if len(group) >= 8:
            holes.append(group)
    return holes


def _ink(character, font_path):
    canvas = Image.new("L", (480, 480), 0)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(font_path), 220)
    for dx, dy in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)):
        draw.text((40 + dx, 40 + dy), character, font=font, fill=255)
    box = canvas.getbbox()
    if not box:
        raise ValueError("no ink for %r" % character)
    return canvas.crop(box)


def _paint(hole, character, alpha, width):
    minx, miny, maxx, maxy = _bbox(hole, width)
    hole_w = maxx - minx + 1
    hole_h = maxy - miny + 1
    hebrew = any("\u0590" <= ch <= "\u05ff" for ch in character)
    source = _ink(character, _HEBREW if hebrew else _LATIN)
    if character == "'":
        target_h = max(2, int(hole_h * 0.34))
        target_w = max(2, int(source.size[0] * target_h / source.size[1]))
        glyph = source.resize((target_w, target_h), Image.Resampling.LANCZOS)
        left = minx + (hole_w - target_w) // 2
        top = miny + max(1, hole_h // 8)
    else:
        limit_w = max(2, int(hole_w * 0.72))
        limit_h = max(2, int(hole_h * 0.72))
        scale = min(limit_w / source.size[0], limit_h / source.size[1])
        glyph = source.resize(
            (max(1, int(source.size[0] * scale)), max(1, int(source.size[1] * scale))),
            Image.Resampling.LANCZOS,
        )
        left = minx + (hole_w - glyph.size[0]) // 2
        top = miny + (hole_h - glyph.size[1]) // 2
    allowed = set(hole)
    for y in range(glyph.size[1]):
        for x in range(glyph.size[0]):
            px, py = left + x, top + y
            if (px + py * width) in allowed:
                alpha[py * width + px] = max(alpha[py * width + px], glyph.getpixel((x, y)))


def _sort_holes(holes, width):
    return sorted(holes, key=lambda hole: (_bbox(hole, width)[1], _bbox(hole, width)[0]))


def characters_for(name):
    if name.startswith("KEY.") and len(name) == 5 and name[4] in HEBREW_KEYCAP:
        return [HEBREW_KEYCAP[name[4]]]
    if name == "INTERACT.E":
        return [HEBREW_KEYCAP["E"]]
    if name == "KEYWIDE.AD":
        return [HEBREW_KEYCAP["A"], HEBREW_KEYCAP["D"]]
    if name == "KEYWIDE.WASD":
        return [HEBREW_KEYCAP[letter] for letter in "WASD"]
    raise ValueError(name)


def repaint(data, name):
    """Return a DDS whose key frames are unchanged and whose letters are keycaps."""
    width, height, alpha = decode_alpha(data)
    parts = _components(alpha, width, height)
    frames = []
    for points in parts:
        hole = _hole_size(points, width)
        if hole >= 80 and hole > len(points) * 0.45:
            frames.append(points)
    if not frames:
        raise RuntimeError("%s has no key frame" % name)
    frame_pixels = set()
    for frame in frames:
        frame_pixels.update(frame)
    for points in parts:
        if points in frames:
            continue
        minx, miny, maxx, maxy = _bbox(points, width)
        inside = any(
            minx >= box[0] and maxx <= box[2] and miny >= box[1] and maxy <= box[3]
            for box in (_bbox(frame, width) for frame in frames)
        )
        if not inside:
            continue
        for point in points:
            alpha[point] = 0
            x, y = point % width, point // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    nxt = ny * width + nx
                    if nxt not in frame_pixels:
                        alpha[nxt] = 0
    holes = []
    for frame in frames:
        holes.extend(_interiors(frame, width, height))
    holes = _sort_holes(holes, width)
    characters = characters_for(name)
    if len(holes) != len(characters):
        raise RuntimeError("%s has %s holes, expected %s" % (name, len(holes), len(characters)))
    for hole, character in zip(holes, characters):
        _paint(hole, character, alpha, width)
    return encode_dxt5(data, alpha, width, height)


def _download(name):
    dest = WORK / "src" / ("%s.DDS" % name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 200:
        return dest.read_bytes()
    request = urllib.request.Request(_SOURCE.format(name=name), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read()
    dest.write_bytes(payload)
    return payload


def build_keys():
    INSTALL.mkdir(parents=True, exist_ok=True)
    for name in _FILES:
        painted = repaint(_download(name), name)
        (INSTALL / ("%s.DDS" % name)).write_bytes(painted)
        print("key %s" % name, flush=True)


if __name__ == "__main__":
    build_keys()
