"""Lifeless worlds change shape, and strange buildings show up in patches.

No Man's Sky builds a planet from its seed the next time that planet generates.
It will not crawl the ground while you stand on it. These edits stay small on
purpose: the dead biome's land breaks up, a handful of exotic landmarks are
spaced across lifeless ground, and only the empty-life building counts go up.
Living worlds keep their own models.
"""

from __future__ import annotations

import re
from pathlib import Path

# coverage, flat density, min height, max height
_LANDMARKS: dict[str, tuple[str, str, str, str]] = {
    "WIRECELLMEGATREE.SCENE.MBIN": ("0.040000", "0.008000", "-1.000000", "42.000000"),
    "WIRECELLBLOCK.SCENE.MBIN": ("0.035000", "0.007000", "28.000000", "90.000000"),
    "WIRECELLFLOATCUBE.SCENE.MBIN": ("0.028000", "0.006000", "40.000000", "160.000000"),
    "HUGEOBJECT.SCENE.MBIN": ("0.032000", "0.007000", "-1.000000", "70.000000"),
    "TALLSHARD.SCENE.MBIN": ("0.030000", "0.006000", "64.000000", "256.000000"),
    "MSTRUCTURE.SCENE.MBIN": ("0.036000", "0.008000", "12.000000", "100.000000"),
}

_DEAD_DENSITY = {
    "Factory": "1.200000",
    "Harvester": "1.000000",
    "DroneHive": "0.800000",
    "LargeBuilding": "0.800000",
    "StoryGlitch": "1.000000",
    "Depot": "0.800000",
}

# Abandoned-system slot only. The normal-system model stays so lived-in planets do not change.
_ABANDONED_SCENE = {
    "Ruin": "MODELS/PLANETS/BIOMES/WEIRD/HEXAGON/HUGEOBJECT.SCENE.MBIN",
    "Plaque": "MODELS/PLANETS/BIOMES/WEIRD/HEXAGON/GEOMETRIC.SCENE.MBIN",
    "Harvester": "MODELS/PLANETS/BIOMES/WEIRD/MSTRUCTURES/MSTRUCTURE.SCENE.MBIN",
}

_TERRAIN = {
    'name="Hill" value="1.000000"': 'name="Hill" value="1.350000"',
    'name="Mountain" value="1.000000"': 'name="Mountain" value="1.500000"',
    'name="Rock" value="1.000000"': 'name="Rock" value="1.250000"',
    'name="Elevation" value="1.000000"': 'name="Elevation" value="1.200000"',
    'name="Continent" value="1.000000"': 'name="Continent" value="0.220000"',
    'name="Small" value="0.750000"': 'name="Small" value="1.550000"',
    'name="Large" value="0.750000"': 'name="Large" value="1.400000"',
    'name="River" value="1.000000"': 'name="River" value="0.350000"',
    'name="Crater" value="1.000000"': 'name="Crater" value="1.550000"',
    'name="Arches" value="1.000000"': 'name="Arches" value="1.700000"',
    'name="ArchesSmall" value="1.000000"': 'name="ArchesSmall" value="1.450000"',
    'name="Blobs" value="1.000000"': 'name="Blobs" value="1.800000"',
    'name="BlobsSmall" value="1.000000"': 'name="BlobsSmall" value="1.500000"',
}

_EMPTY_LIFE = (
    "barren/barrenobjectsdead.MXML",
    "dead/deadobjectsdead.MXML",
    "frozen/frozenobjectsdead.MXML",
    "lush/lushobjectsdead.MXML",
    "radioactive/radioactiveobjectsdead.MXML",
    "scorched/scorchedobjectsdead.MXML",
    "toxic/toxicobjectsdead.MXML",
)

_LANDMARK_SOURCES = (
    "weird/wirecells/wirecellsobjectsdead.MXML",
    "weird/hexagon/hexagonobjectsdead.MXML",
    "weird/shards/shardsobjectsdead.MXML",
    "weird/mstructures/mstructobjectsdead.MXML",
)

_TOKEN = re.compile(r"<Property\b[^>]*?/?>|</Property>")
_MARKER = "WIRECELLMEGATREE.SCENE.MBIN"


def _depth_delta(token: str) -> int:
    if token.startswith("</"):
        return -1
    if token.endswith("/>"):
        return 0
    return 1


def _spawn_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    for match in re.finditer(r'<Property name="[^"]*" value="GcObjectSpawnData"', text):
        start = text.rfind("<Property", 0, match.end())
        depth = 0
        close_at = None
        for token in _TOKEN.finditer(text, start):
            depth += _depth_delta(token.group(0))
            if depth == 0:
                close_at = token.end()
                break
        if close_at is None:
            raise SystemExit("unclosed object spawn")
        blocks.append(text[start:close_at])
    return blocks


def _retune(block: str, coverage: str, density: str, min_height: str, max_height: str, index: int) -> str:
    block = re.sub(r'(<Property name="Coverage" value=")[^"]+(")', rf"\g<1>{coverage}\2", block)
    block = re.sub(r'(<Property name="FlatDensity" value=")[^"]+(")', rf"\g<1>{density}\2", block)
    block = re.sub(r'(<Property name="Placement" value=")[^"]+(")', r"\g<1>SPARSECLUMP\2", block)
    block = re.sub(r'(<Property name="MinHeight" value=")[^"]+(")', rf"\g<1>{min_height}\2", block)
    block = re.sub(r'(<Property name="MaxHeight" value=")[^"]+(")', rf"\g<1>{max_height}\2", block)
    block = re.sub(
        r'(value="GcObjectSpawnData" _index=")\d+(")',
        rf"\g<1>{index}\2",
        block,
        count=1,
    )
    if not block.endswith("\n"):
        block += "\n"
    return block


def landmark_inserts(source_texts: list[str]) -> str:
    """Pull the big exotic landmarks and space them out."""
    found: dict[str, str] = {}
    for text in source_texts:
        for block in _spawn_blocks(text):
            for name in _LANDMARKS:
                if name in found:
                    continue
                if f"/{name}" in block or block.rstrip().endswith(name + '" />') or f"{name}\"" in block:
                    if name in block:
                        found[name] = block
    missing = [name for name in _LANDMARKS if name not in found]
    if missing:
        raise SystemExit("missing landmark " + ", ".join(missing))
    parts = []
    for index, name in enumerate(_LANDMARKS):
        coverage, density, min_height, max_height = _LANDMARKS[name]
        parts.append(_retune(found[name], coverage, density, min_height, max_height, index))
    return "".join(parts)


def patch_object_list(text: str, landmarks: str) -> str:
    if _MARKER in text:
        return text
    if not landmarks.strip():
        raise SystemExit("no landmarks to insert")
    empty = re.search(r'<Property name="Landmarks"\s*/>', text)
    if empty:
        line_start = text.rfind("\n", 0, empty.start()) + 1
        indent = text[line_start:empty.start()]
        repl = f'<Property name="Landmarks">\n{landmarks}{indent}</Property>'
        return text[: empty.start()] + repl + text[empty.end() :]
    open_match = re.search(r'<Property name="Landmarks">', text)
    if open_match is None:
        raise SystemExit("landmarks list missing")
    depth = 0
    close_at = None
    for token in _TOKEN.finditer(text, open_match.start()):
        depth += _depth_delta(token.group(0))
        if depth == 0:
            close_at = token.start()
            break
    if close_at is None:
        raise SystemExit("unclosed landmarks list")
    return text[:close_at] + landmarks + text[close_at:]


def patch_dead_biome(text: str) -> str:
    start = text.find('<Property name="NoiseLayers">')
    end = text.find('<Property name="ForceContinentalNoise"', start)
    if start < 0 or end < 0:
        raise SystemExit("dead biome terrain block missing")
    end = text.find("/>", end) + 2
    block = text[start:end]
    for old, new in _TERRAIN.items():
        if old not in block:
            raise SystemExit(f"terrain value missing: {old}")
        block = block.replace(old, new, 1)
    if 'name="Continent" value="0.220000"' not in block:
        raise SystemExit("continent was not lowered")
    return text[:start] + block + text[end:]


def _definition_slice(text: str, class_name: str) -> tuple[int, int]:
    marker = f'<Property name="{class_name}" value="GcBuildingDefinitionData">'
    start = text.find(marker)
    if start < 0:
        raise SystemExit(f"building density missing for {class_name}")
    depth = 0
    for token in _TOKEN.finditer(text, start):
        depth += _depth_delta(token.group(0))
        if depth == 0:
            return start, token.end()
    raise SystemExit(f"unclosed density for {class_name}")


def _set_dead_density(text: str, class_name: str, value: str) -> str:
    start, end = _definition_slice(text, class_name)
    block = text[start:end]
    updated, count = re.subn(
        r'(<Property name="Dead" value=")[^"]+(")',
        rf"\g<1>{value}\2",
        block,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"dead density missing for {class_name}")
    return text[:start] + updated + text[end:]


def _filename_blocks(text: str, class_name: str) -> list[tuple[int, int]]:
    marker = f'<Property name="{class_name}" value="GcBuildingFilename">'
    spans = []
    cursor = 0
    while True:
        start = text.find(marker, cursor)
        if start < 0:
            break
        depth = 0
        end = None
        for token in _TOKEN.finditer(text, start):
            depth += _depth_delta(token.group(0))
            if depth == 0:
                end = token.end()
                break
        if end is None:
            raise SystemExit(f"unclosed building file for {class_name}")
        spans.append((start, end))
        cursor = end
    return spans


def _set_group_abandoned(block: str, group: str, value: str) -> str:
    open_tag = f'<Property name="{group}">'
    start = block.find(open_tag)
    if start < 0:
        raise SystemExit(f"{group} group missing")
    depth = 0
    end = None
    for token in _TOKEN.finditer(block, start):
        depth += _depth_delta(token.group(0))
        if depth == 0:
            end = token.end()
            break
    if end is None:
        raise SystemExit(f"unclosed {group}")
    section = block[start:end]
    updated, count = re.subn(
        r'(<Property name="AbandonedSystem" value=")[^"]*(")',
        rf"\g<1>{value}\2",
        section,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"AbandonedSystem missing in {group}")
    if 'name="Normal" value="' not in updated:
        raise SystemExit(f"normal model missing in {group}")
    return block[:start] + updated + block[end:]


def _retarget_abandoned(text: str, class_name: str, scene: str) -> str:
    spans = _filename_blocks(text, class_name)
    if not spans:
        raise SystemExit(f"no building file for {class_name}")
    for start, end in reversed(spans):
        block = text[start:end]
        normal_scenes = re.findall(r'<Property name="Scene">.*?<Property name="Normal" value="([^"]*)"', block, re.S)
        block = _set_group_abandoned(block, "Scene", scene)
        block = _set_group_abandoned(block, "LSystem", "")
        block = _set_group_abandoned(block, "WFC", "")
        for normal in normal_scenes:
            if f'<Property name="Normal" value="{normal}"' not in block:
                raise SystemExit(f"normal {class_name} model was rewritten")
        text = text[:start] + block + text[end:]
    return text


def patch_building_table(text: str) -> str:
    for class_name, value in _DEAD_DENSITY.items():
        text = _set_dead_density(text, class_name, value)
    for class_name, scene in _ABANDONED_SCENE.items():
        text = _retarget_abandoned(text, class_name, scene)
    return text


def _find(root: Path, rel: str) -> Path | None:
    current = root
    for part in Path(rel).parts:
        matches = [item for item in current.iterdir() if item.name.lower() == part.lower()] if current.is_dir() else []
        if not matches:
            return None
        current = matches[0]
    return current


def patch_unpacked_tree(root: Path) -> list[Path]:
    """Patch decompiled vanilla files in place. Do not copy those files into git."""
    biome_root = _find(root, "metadata/simulation/solarsystem/biomes")
    if biome_root is None:
        raise SystemExit(f"biomes folder missing under {root}")
    sources = []
    for rel in _LANDMARK_SOURCES:
        path = _find(biome_root, rel)
        if path is None:
            raise SystemExit(f"landmark source missing: {rel}")
        sources.append(path.read_text(encoding="utf-8"))
    landmarks = landmark_inserts(sources)
    written: list[Path] = []
    for rel in _EMPTY_LIFE:
        path = _find(biome_root, rel)
        if path is None:
            raise SystemExit(f"object list missing: {rel}")
        path.write_text(patch_object_list(path.read_text(encoding="utf-8"), landmarks), encoding="utf-8")
        written.append(path)
    dead = _find(biome_root, "dead/deadbiome.MXML")
    if dead is None:
        raise SystemExit("dead biome missing")
    dead.write_text(patch_dead_biome(dead.read_text(encoding="utf-8")), encoding="utf-8")
    written.append(dead)
    table = _find(root, "metadata/simulation/environment/planetbuildingtable.MXML")
    if table is None:
        raise SystemExit("planet building table missing")
    table.write_text(patch_building_table(table.read_text(encoding="utf-8")), encoding="utf-8")
    written.append(table)
    return written
