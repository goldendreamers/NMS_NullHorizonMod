"""Find the dialogue functions inside an NMS.exe.

The byte patterns are the same ones the text hook scans for at startup.
Four bytes in GetText are a RIP displacement and are ignored. A pattern
that matches more than once is reported and not treated as the function.
"""

from __future__ import annotations

from pathlib import Path

# mov [rsp+10h], rsi; push rdi; sub rsp, 20h; mov rax, [rip+disp32]; mov rdi, rdx; mov rsi, rcx; cmp [rdx+18h], rax
GETTEXT_PATTERN = bytes([
    0x48, 0x89, 0x74, 0x24, 0x10, 0x57, 0x48, 0x83, 0xEC, 0x20,
    0x48, 0x8B, 0x05, 0x00, 0x00, 0x00, 0x00,
    0x48, 0x8B, 0xFA, 0x48, 0x8B, 0xF1, 0x48, 0x39, 0x42, 0x18,
])
GETTEXT_MASK = bytes([
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    1, 1, 1, 0, 0, 0, 0,
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
])
GETTEXT_CSTR_PATTERN = bytes([
    0x48, 0x89, 0x6C, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x57, 0x48, 0x83, 0xEC, 0x40,
    0x0F, 0x57, 0xC0, 0x49, 0x8B, 0xE8, 0x48, 0x8B, 0xF2, 0x48, 0x8B, 0xF9,
])
GETTEXT_CSTR_MASK = bytes([1]) * len(GETTEXT_CSTR_PATTERN)

if len(GETTEXT_PATTERN) != len(GETTEXT_MASK) or len(GETTEXT_CSTR_PATTERN) != len(GETTEXT_CSTR_MASK):
    raise RuntimeError("text-function pattern and mask differ in length")

# lea rax, [r8+r8*2]; shr rax, 32; mov [rbp+0Ch], eax
# That is the inhabited-system race, (seed * 3) >> 32, stored as 0, 1, or 2.
RACE_DRAW_PATTERN = bytes([
    0x4B, 0x8D, 0x04, 0x40,
    0x48, 0xC1, 0xE8, 0x20,
    0x89, 0x45, 0x0C,
])
RACE_DRAW_MASK = bytes([1]) * len(RACE_DRAW_PATTERN)

# cmp ebx, 2; jne; the Gek/Vy'keen/Korvax lifeform cases; then the non-people case.
LIFEFORM_PATTERN = bytes([
    0x83, 0xFB, 0x02,
    0x75, 0x12,
    0xC7, 0x85, 0xE0, 0x01, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00,
    0x41, 0xBF, 0x01, 0x00, 0x00, 0x00,
    0xEB, 0x16,
    0x41, 0xBF, 0x06, 0x00, 0x00, 0x00,
    0xC7, 0x85, 0xE0, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x0F, 0x8F,
])
LIFEFORM_MASK = bytes([1]) * len(LIFEFORM_PATTERN)


def find_masked(blob: bytes, pattern: bytes, mask: bytes) -> list[int]:
    if len(pattern) != len(mask):
        raise ValueError("pattern and mask differ in length")
    hits = []
    start = 0
    length = len(pattern)
    while start + length <= len(blob):
        index = blob.find(pattern[:1], start)
        if index < 0 or index + length > len(blob):
            break
        if all((not mask[slot]) or blob[index + slot] == pattern[slot] for slot in range(length)):
            hits.append(index)
        start = index + 1
    return hits


def _text_span(data: bytes) -> tuple[int, int, int]:
    if data[:2] != b"MZ":
        raise ValueError("not a Windows executable")
    e_lfanew = int.from_bytes(data[0x3C:0x40], "little")
    if data[e_lfanew:e_lfanew + 4] != b"PE\x00\x00":
        raise ValueError("not a PE executable")
    coff = e_lfanew + 4
    sections = int.from_bytes(data[coff + 2:coff + 4], "little")
    optional = int.from_bytes(data[coff + 16:coff + 18], "little")
    section = coff + 20 + optional
    for index in range(sections):
        off = section + index * 40
        name = data[off:off + 8].split(b"\x00", 1)[0]
        if name == b".text":
            virtual = int.from_bytes(data[off + 12:off + 16], "little")
            raw_size = int.from_bytes(data[off + 16:off + 20], "little")
            raw = int.from_bytes(data[off + 20:off + 24], "little")
            return virtual, raw, raw_size
    raise ValueError("executable has no .text section")


def locate_text_functions(path: Path) -> dict[str, int | None]:
    """Return the one RVA for each function, or None when the pattern is not unique."""
    data = path.read_bytes()
    virtual, raw, size = _text_span(data)
    blob = data[raw:raw + size]
    gettext = find_masked(blob, GETTEXT_PATTERN, GETTEXT_MASK)
    gettext_cstr = find_masked(blob, GETTEXT_CSTR_PATTERN, GETTEXT_CSTR_MASK)
    return {
        "gettext": virtual + gettext[0] if len(gettext) == 1 else None,
        "gettext_cstr": virtual + gettext_cstr[0] if len(gettext_cstr) == 1 else None,
        "gettext_matches": len(gettext),
        "gettext_cstr_matches": len(gettext_cstr),
    }


def locate_race_draw(path: Path) -> dict[str, int | None]:
    """Return the one race-draw RVA, or None when the pattern is not unique."""
    data = path.read_bytes()
    virtual, raw, size = _text_span(data)
    blob = data[raw:raw + size]
    hits = find_masked(blob, RACE_DRAW_PATTERN, RACE_DRAW_MASK)
    life = find_masked(blob, LIFEFORM_PATTERN, LIFEFORM_MASK)
    return {
        "race_draw": virtual + hits[0] if len(hits) == 1 else None,
        "race_draw_matches": len(hits),
        "lifeform": virtual + life[0] if len(life) == 1 else None,
        "lifeform_matches": len(life),
    }
