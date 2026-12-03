"""Rules for the Horizon loader.

No Man's Sky reads every folder in GAMEDATA/MODS when the process starts.
It does not store a mod list on a save. The loader stores that list and
copies one save's mods into GAMEDATA/MODS before launch.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from dataclasses import dataclass


class LoaderError(Exception):
    """A problem the player can act on."""


ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SAVE_NAME_RE = re.compile(r"^save(\d*)\.hg$", re.IGNORECASE)

SLOT_MIN = 1
SLOT_MAX = 15
VISIBLE_SLOTS = 5

OWNER = "horizon-loader"
MARKER = ".horizon-loader.json"
DEPLOY_MANIFEST = ".horizon-deploy.json"
STAGING_DIR = ".horizon-staging"
PREVIOUS_DIR = ".horizon-previous"


@dataclass(frozen=True)
class Manifest:
    id: str
    name: str
    version: str
    author: str
    description: str
    depends: tuple[str, ...]
    conflicts: tuple[str, ...]
    load_after: tuple[str, ...]
    load_before: tuple[str, ...]
    download: str = ""
    page: str = ""

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "depends": list(self.depends),
            "conflicts": list(self.conflicts),
            "loadAfter": list(self.load_after),
            "loadBefore": list(self.load_before),
            "download": self.download,
            "page": self.page,
        }


def slugify(name: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    text = text[:64].strip("-")
    if not text or not ID_RE.fullmatch(text):
        return "mod"
    return text


def clean_link(value: object, field: str, *, https_only: bool) -> str:
    """A mod page or a zip address. Empty is allowed. Anything else is refused."""
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise LoaderError(f"The {field} link must be an address.")
    text = value.strip()
    if not text:
        return ""
    if len(text) > 500 or any(char in text for char in ("\n", "\r", "\t", " ")):
        raise LoaderError(f"The {field} link must be a single address.")
    parsed = urllib.parse.urlparse(text)
    if parsed.username or parsed.password:
        raise LoaderError(f"The {field} link cannot contain a password.")
    scheme = parsed.scheme.lower()
    allowed = ("https",) if https_only else ("https", "http")
    if scheme not in allowed or not parsed.hostname:
        if https_only:
            raise LoaderError(f"The {field} link must start with https.")
        raise LoaderError(f"The {field} link must start with http or https.")
    return text


def clean_label(name: str, label: str) -> str:
    text = " ".join(str(name).split())
    if not text or len(text) > 48:
        raise LoaderError(f"Use a {label} name up to 48 characters.")
    return text


def check_slot(slot: int) -> int:
    if isinstance(slot, bool) or not isinstance(slot, int):
        raise LoaderError(f"Save slots are {SLOT_MIN} to {SLOT_MAX}.")
    if slot < SLOT_MIN or slot > SLOT_MAX:
        raise LoaderError(f"Save slots are {SLOT_MIN} to {SLOT_MAX}.")
    return slot


def slot_from_save_filename(name: str) -> int | None:
    """Map a No Man's Sky save file to a menu slot.

    Slot 1 is save.hg (auto) and save2.hg (manual). Slot 2 is save3.hg
    and save4.hg. Each later slot follows that pair.
    """
    match = SAVE_NAME_RE.fullmatch(name)
    if not match:
        return None
    number = int(match.group(1) or "1")
    if number < 1:
        return None
    slot = (number + 1) // 2
    if slot < SLOT_MIN or slot > SLOT_MAX:
        return None
    return slot


def save_filenames(slot: int) -> tuple[str, str]:
    check_slot(slot)
    auto_n = 2 * slot - 1
    manual_n = 2 * slot
    auto = "save.hg" if auto_n == 1 else f"save{auto_n}.hg"
    return auto, f"save{manual_n}.hg"


def _text_field(data: dict, key: str, default: str, limit: int) -> str:
    value = data.get(key, default)
    if not isinstance(value, str):
        raise LoaderError(f"{key} must be text.")
    value = " ".join(value.split())
    if len(value) > limit:
        raise LoaderError(f"{key} must be {limit} characters or fewer.")
    return value


def _id_list(data: dict, key: str) -> tuple[str, ...]:
    raw = data.get(key, [])
    if raw is None:
        raw = []
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        raise LoaderError(f"{key} must be a list of mod ids.")
    cleaned = []
    for item in raw:
        if not ID_RE.fullmatch(item):
            raise LoaderError(f"{key} has an invalid mod id: {item}")
        cleaned.append(item)
    return tuple(cleaned)


def parse_manifest(data: dict, fallback_name: str) -> tuple[Manifest, bool]:
    """Return the manifest and whether the file set the id itself."""
    if not isinstance(data, dict):
        raise LoaderError("horizon.json must be an object.")
    explicit = "id" in data and bool(data.get("id"))
    raw_id = data.get("id")
    if explicit:
        if not isinstance(raw_id, str) or not ID_RE.fullmatch(raw_id):
            raise LoaderError("The mod id must use lowercase letters, numbers, hyphens, or underscores.")
        mod_id = raw_id
    else:
        mod_id = slugify(fallback_name)
    name = _text_field(data, "name", fallback_name, 80) or fallback_name
    version = _text_field(data, "version", "0", 32) or "0"
    author = _text_field(data, "author", "", 80)
    description = _text_field(data, "description", "", 400)
    # loadAfter / loadBefore are the file keys. depends / conflicts too.
    depends = _id_list(data, "depends")
    conflicts = _id_list(data, "conflicts")
    load_after = _id_list(data, "loadAfter")
    load_before = _id_list(data, "loadBefore")
    download = clean_link(data.get("download", ""), "download", https_only=True)
    page = clean_link(data.get("page", ""), "page", https_only=False)
    return (
        Manifest(
            id=mod_id,
            name=name,
            version=version,
            author=author,
            description=description,
            depends=depends,
            conflicts=conflicts,
            load_after=load_after,
            load_before=load_before,
            download=download,
            page=page,
        ),
        explicit,
    )


def hard_problems(manifests: dict[str, Manifest], enabled: list[str]) -> list[str]:
    """Errors that block a mod from being on."""
    problems = []
    if len(enabled) != len(set(enabled)):
        problems.append("A mod is listed twice.")
    enabled_set = set(enabled)
    for mod_id in enabled:
        manifest = manifests.get(mod_id)
        if manifest is None:
            problems.append(f"{mod_id} is not installed.")
            continue
        for dep in manifest.depends:
            dep_manifest = manifests.get(dep)
            dep_name = dep_manifest.name if dep_manifest else dep
            if dep not in manifests:
                problems.append(f"{manifest.name} needs {dep_name}, and it is not installed.")
            elif dep not in enabled_set:
                problems.append(f"{manifest.name} needs {dep_name} turned on.")
    reported: set[tuple[str, str]] = set()
    for mod_id in enabled:
        manifest = manifests.get(mod_id)
        if manifest is None:
            continue
        for other in manifest.conflicts:
            if other in enabled_set and other != mod_id:
                pair = tuple(sorted((mod_id, other)))
                if pair in reported:
                    continue
                reported.add(pair)
                other_manifest = manifests.get(other)
                other_name = other_manifest.name if other_manifest else other
                problems.append(f"{manifest.name} conflicts with {other_name}.")
    return problems


def resolve_order(
    ids: list[str], manifests: dict[str, Manifest]
) -> tuple[list[str], list[str]]:
    """Apply loadAfter and loadBefore. A loop keeps the listed order."""
    unique: list[str] = []
    seen: set[str] = set()
    for mod_id in ids:
        if mod_id not in seen:
            unique.append(mod_id)
            seen.add(mod_id)
    index = {mod_id: position for position, mod_id in enumerate(unique)}
    incoming = {mod_id: set() for mod_id in unique}
    for mod_id in unique:
        manifest = manifests.get(mod_id)
        if manifest is None:
            continue
        for other in manifest.depends:
            if other in index:
                incoming[mod_id].add(other)
        for other in manifest.load_after:
            if other in index:
                incoming[mod_id].add(other)
        for other in manifest.load_before:
            if other in index:
                incoming[other].add(mod_id)
    remaining = set(unique)
    ordered: list[str] = []
    while remaining:
        ready = [
            mod_id
            for mod_id in unique
            if mod_id in remaining and not (incoming[mod_id] & remaining)
        ]
        if not ready:
            return list(unique), ["The load order has a loop, so the listed order was kept."]
        ready.sort(key=lambda mod_id: index[mod_id])
        pick = ready[0]
        ordered.append(pick)
        remaining.remove(pick)
    return ordered, []


def file_overrides(
    order: list[str], files_by_mod: dict[str, set[str]]
) -> tuple[dict[str, set[str]], list[dict]]:
    """Later mods in the list own a shared path. Earlier copies of it are skipped."""
    winner: dict[str, str] = {}
    records = []
    for mod_id in order:
        for rel in sorted(files_by_mod.get(mod_id, ())):
            previous = winner.get(rel)
            if previous and previous != mod_id:
                records.append({"path": rel, "winner": mod_id, "loser": previous})
            winner[rel] = mod_id
    skips = {}
    for mod_id in order:
        owned = {rel for rel, owner in winner.items() if owner == mod_id}
        skips[mod_id] = set(files_by_mod.get(mod_id, ())) - owned
    return skips, records


def signature(kind: str, files: list[tuple[str, str, str]], language: str = "english") -> str:
    payload_data = {"kind": kind, "files": files}
    if language == "hebrew":
        payload_data["language"] = "hebrew"
    payload = json.dumps(
        payload_data,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def empty_state() -> dict:
    return {
        "version": 1,
        "activeSlot": None,
        "profiles": {},
        "saves": {},
        "registered": [],
        "launchCommand": ["steam", "-applaunch", "275850"],
        "language": "english",
    }
