"""Write one save's mods into GAMEDATA/MODS and take the previous set out."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from horizon_loader.files import hash_file, inside, iter_payload_files
from horizon_loader.hebrew import apply_deployed_language
from horizon_loader.model import (
    DEPLOY_MANIFEST,
    MARKER,
    OWNER,
    PREVIOUS_DIR,
    STAGING_DIR,
    LoaderError,
    file_overrides,
    signature,
)


def is_managed(path: Path) -> bool:
    marker_path = path / MARKER
    if not path.is_dir() or not marker_path.is_file():
        return False
    try:
        data = json.loads(marker_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return isinstance(data, dict) and data.get("owner") == OWNER


def list_unmanaged(mods_dir: Path) -> list[str]:
    if not mods_dir.is_dir():
        return []
    reserved = {STAGING_DIR, PREVIOUS_DIR, DEPLOY_MANIFEST}
    names = []
    for child in sorted(mods_dir.iterdir(), key=lambda item: item.name):
        if child.name in reserved or child.name.startswith("."):
            continue
        if child.is_dir() and not is_managed(child):
            names.append({"name": child.name, "folder": True})
        elif child.is_file():
            names.append({"name": child.name, "folder": False})
    return names


def read_deploy_manifest(mods_dir: Path) -> dict | None:
    path = mods_dir / DEPLOY_MANIFEST
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("owner") != OWNER:
        return None
    return data


def plan_deployment(
    library_dir: Path, order: list[str]
) -> tuple[list[tuple[str, str, Path]], list[dict]]:
    files_by_mod: dict[str, set[str]] = {}
    located: dict[str, list[tuple[str, Path]]] = {}
    for mod_id in order:
        found = iter_payload_files(library_dir / mod_id / "content")
        files_by_mod[mod_id] = {rel for rel, _path in found}
        located[mod_id] = found
    skips, overrides = file_overrides(order, files_by_mod)
    planned = []
    for mod_id in order:
        skipped = skips.get(mod_id, set())
        for rel, path in located.get(mod_id, []):
            if rel in skipped:
                continue
            planned.append((mod_id, rel, path))
    return planned, overrides


def _restore_previous(mods_dir: Path, previous: Path) -> None:
    for path in list(mods_dir.iterdir()):
        if is_managed(path):
            shutil.rmtree(path)
    if previous.is_dir():
        for path in list(previous.iterdir()):
            path.rename(mods_dir / path.name)


def _recover_interrupted(mods_dir: Path) -> None:
    previous = mods_dir / PREVIOUS_DIR
    staging = mods_dir / STAGING_DIR
    if previous.is_dir():
        live = [path for path in mods_dir.iterdir() if is_managed(path)]
        if not live:
            for path in list(previous.iterdir()):
                destination = mods_dir / path.name
                if not destination.exists():
                    path.rename(destination)
        shutil.rmtree(previous, ignore_errors=True)
    if staging.is_dir():
        shutil.rmtree(staging, ignore_errors=True)


def deploy_to(
    mods_dir: Path,
    library_dir: Path,
    order: list[str],
    slot: int,
    kind: str,
    language: str = "english",
    cache_path: Path | None = None,
) -> dict:
    """Replace loader-owned mod folders. Leave folders the loader did not create."""
    mods_dir.mkdir(parents=True, exist_ok=True)
    _recover_interrupted(mods_dir)
    planned, overrides = plan_deployment(library_dir, order)
    hashed = [(mod_id, rel, hash_file(path)) for mod_id, rel, path in planned]
    digest = signature(kind, hashed, language)

    staging = mods_dir / STAGING_DIR
    staging.mkdir()
    by_mod: dict[str, list[tuple[str, Path]]] = {}
    for mod_id, rel, path in planned:
        by_mod.setdefault(mod_id, []).append((rel, path))

    folders = []
    try:
        for index, mod_id in enumerate(order, start=1):
            rows = by_mod.get(mod_id) or []
            if not rows:
                continue
            folder_name = f"{index:02d}_{mod_id}"
            folder = staging / folder_name
            folder.mkdir()
            for rel, path in rows:
                target = folder.joinpath(*Path(rel).parts)
                if not inside(folder, target):
                    raise LoaderError("A mod file would be written outside its folder.")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
            marker = {"owner": OWNER, "modId": mod_id, "folder": folder_name}
            (folder / MARKER).write_text(json.dumps(marker), encoding="utf-8")
            folders.append(folder_name)
        apply_deployed_language(staging, language, cache_path)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    previous = mods_dir / PREVIOUS_DIR
    if previous.exists():
        shutil.rmtree(previous)
    managed = [path for path in mods_dir.iterdir() if is_managed(path)]
    removed = [path.name for path in managed]
    previous.mkdir()
    try:
        for path in managed:
            path.rename(previous / path.name)
        for folder_name in folders:
            destination = mods_dir / folder_name
            if destination.exists():
                raise LoaderError(f"{folder_name} is already in the mods folder and was not created by the loader.")
            (staging / folder_name).rename(destination)
        manifest = {
            "owner": OWNER,
            "slot": slot,
            "kind": kind,
            "mods": list(order),
            "folders": folders,
            "signature": digest,
            "language": language if language == "hebrew" else "english",
        }
        (mods_dir / DEPLOY_MANIFEST).write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )
    except Exception:
        _restore_previous(mods_dir, previous)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        if previous.exists():
            shutil.rmtree(previous, ignore_errors=True)

    return {
        "slot": slot,
        "kind": kind,
        "mods": list(order),
        "folders": folders,
        "removed": removed,
        "overrides": overrides,
        "unmanaged": list_unmanaged(mods_dir),
        "signature": digest,
    }
