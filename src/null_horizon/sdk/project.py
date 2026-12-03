"""A mod folder: one id, source text, imported meshes, and a GAMEDATA tree."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from null_horizon.geometry import find_blender, load_mesh, tint_mesh, write_prop_model
from null_horizon.lang import GAME_LANGUAGES
from null_horizon.sdk import GAME_BUILD

_MOD_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")
_STEM = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,14}$")
_LOC_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,30}$")
_BAD_TEXT = ('"', "&", "<", "\n", "\r")
_MODEL_KINDS = {".glb", ".gltf", ".obj", ".blend", ".fbx", ".dae", ".stl", ".ply"}


def check_mod_id(mod_id: str) -> str:
    if not _MOD_ID.fullmatch(mod_id):
        raise ValueError(f"{mod_id} must start with a letter and stay within 32 letters, digits, or underscores")
    return mod_id


def read_project(folder: Path) -> dict[str, str]:
    path = folder / "mod.toml"
    if not path.is_file():
        raise ValueError(f"{folder} has no mod.toml. Create one with: nms-sdk new {folder.name}")
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"')
    if "id" not in values:
        raise ValueError(f"{path} needs an id")
    values["id"] = check_mod_id(values["id"])
    return values


def mod_root(folder: Path, mod_id: str) -> Path:
    return folder / "GAMEDATA" / "MODS" / mod_id


def create_project(folder: Path, mod_id: str, name: str, author: str = "") -> Path:
    mod_id = check_mod_id(mod_id)
    if any(mark in name or mark in author for mark in _BAD_TEXT):
        raise ValueError("name and author cannot contain quotes, &, or <")
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f"{folder} already has files")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "assets").mkdir()
    (folder / "text").mkdir()
    (folder / "text" / "strings.txt").write_text(
        "# One line per string. The id is at most 31 characters. The same English line fills every language column.\n",
        encoding="utf-8",
    )
    root = mod_root(folder, mod_id)
    root.mkdir(parents=True)
    (folder / "mod.toml").write_text(
        "\n".join([
            f'id = "{mod_id}"',
            f'name = "{name}"',
            f'author = "{author}"',
            f'game_build = "{GAME_BUILD}"',
            "",
        ]),
        encoding="utf-8",
    )
    (folder / "README.md").write_text(
        "\n".join([
            f"# {name}",
            "",
            "This folder is a Null Horizon SDK mod.",
            "",
            "```bash",
            "nms-sdk import path/to/model.blend --project . --name CRATE",
            'nms-sdk text . --id MY_HELLO --text "Hello."',
            "nms-sdk build .",
            'nms-sdk install . --game "/path/to/No Man\'s Sky"',
            "```",
            "",
            "Quit the game completely before you launch with the new files.",
            "",
        ]),
        encoding="utf-8",
    )
    return folder


def _strings_path(folder: Path) -> Path:
    return folder / "text" / "strings.txt"


def read_strings(folder: Path) -> list[tuple[str, str]]:
    path = _strings_path(folder)
    if not path.is_file():
        return []
    rows = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        loc_id, text = line.split("=", 1)
        loc_id = loc_id.strip()
        text = text.strip()
        if not _LOC_ID.fullmatch(loc_id):
            raise ValueError(f"{loc_id} is not a localisation id of 31 characters or fewer")
        if any(mark in text for mark in _BAD_TEXT) or not text:
            raise ValueError(f"{loc_id} needs text without quotes, &, or <")
        rows.append((loc_id, text))
    return rows


def set_string(folder: Path, loc_id: str, text: str) -> None:
    if not _LOC_ID.fullmatch(loc_id):
        raise ValueError(f"{loc_id} is not a localisation id of 31 characters or fewer")
    if any(mark in text for mark in _BAD_TEXT) or not text.strip():
        raise ValueError("text needs characters, and it cannot contain quotes, &, or <")
    path = _strings_path(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    kept = [line for line in existing if not line.startswith(f"{loc_id}=")]
    if not any(line.startswith("#") for line in kept):
        kept.insert(0, "# id = English. The same line is written into every language column.")
    kept.append(f"{loc_id}={text.strip()}")
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def write_loc_table(folder: Path) -> Path | None:
    project = read_project(folder)
    rows = read_strings(folder)
    if not rows:
        return None
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkLocalisationTable">',
        '\t<Property name="Table">',
    ]
    for loc_id, text in rows:
        lines.append(f'\t\t<Property name="Table" value="TkLocalisationEntry" _id="{loc_id}">')
        lines.append(f'\t\t\t<Property name="Id" value="{loc_id}" />')
        for language in GAME_LANGUAGES:
            lines.append(f'\t\t\t<Property name="{language}" value="{text}" />')
        lines.append("\t\t</Property>")
    lines.extend(["\t</Property>", "</Data>", ""])
    path = mod_root(folder, project["id"]) / "LOCTABLE.MXML"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def import_model(
    folder: Path,
    source: Path,
    stem: str,
    colour: tuple[int, int, int, int] | None = None,
) -> list[Path]:
    project = read_project(folder)
    if not _STEM.fullmatch(stem):
        raise ValueError(f"{stem} must be a model name of 15 characters or fewer")
    if source.suffix.lower() not in _MODEL_KINDS:
        raise ValueError(f"{source.name} is not a GLB, glTF, OBJ, Blender, FBX, Collada, STL, or PLY file")
    mesh = load_mesh(source)
    if colour is not None:
        mesh = tint_mesh(mesh, colour)
    scene = f"MODELS/PLANETS/CREATURES/NULLHORIZON/{stem}"
    return write_prop_model(
        mod_root(folder, project["id"]) / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON" / stem,
        stem,
        mesh,
        f"{scene}/{stem}.MATERIAL.MBIN",
    )


def find_compiler() -> Path | None:
    chosen = os.environ.get("MBINCOMPILER")
    if chosen and Path(chosen).is_file():
        return Path(chosen)
    found = shutil.which("MBINCompiler")
    if found:
        return Path(found)
    for candidate in (
        Path.home() / "nms_mod_work" / "tools" / "MBINCompiler-7.15.2",
        Path.home() / "nms_mod_work" / "tools" / "MBINCompiler",
    ):
        if candidate.is_file():
            return candidate
    return None


def build_project(folder: Path) -> list[str]:
    project = read_project(folder)
    notes = []
    table = write_loc_table(folder)
    if table is not None:
        notes.append(f"wrote {table}")
    root = mod_root(folder, project["id"])
    compiler = find_compiler()
    if compiler is None:
        notes.append("MBINCompiler was not found. The MXML is ready. Set MBINCOMPILER to compile it.")
        return notes
    env = os.environ.copy()
    dotnet = Path.home() / ".dotnet"
    if dotnet.is_dir() and "DOTNET_ROOT" not in env:
        env["DOTNET_ROOT"] = str(dotnet)
    result = subprocess.run(
        [str(compiler), "--input-format=MXML", str(root)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "MBINCompiler failed").strip()
        raise ValueError(detail[-800:])
    notes.append(f"compiled with {compiler}")
    return notes


def install_project(folder: Path, game: Path) -> Path:
    project = read_project(folder)
    source = mod_root(folder, project["id"])
    if not source.is_dir():
        raise ValueError(f"{source} does not exist yet. Import a model or add text first.")
    destination = game / "GAMEDATA" / "MODS" / project["id"]
    if destination.resolve() == source.resolve():
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, dirs_exist_ok=True)
    return destination


def doctor_lines() -> list[str]:
    blender = find_blender()
    compiler = find_compiler()
    game = os.environ.get("NMS_DIR")
    lines = [
        f"SDK game build {GAME_BUILD}",
        f"Blender: {blender if blender else 'not found. Set BLENDER, or export a GLB.'}",
        f"MBINCompiler: {compiler if compiler else 'not found. Set MBINCOMPILER.'}",
        f"NMS_DIR: {game if game else 'not set. Pass --game to install.'}",
    ]
    dotnet = Path.home() / ".dotnet"
    if dotnet.is_dir():
        lines.append(f"DOTNET_ROOT can use {dotnet}")
    return lines
