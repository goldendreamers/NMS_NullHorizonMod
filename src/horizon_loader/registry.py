"""Known game mods. This file stores links, not the mod files."""

from __future__ import annotations

import json
from pathlib import Path

from horizon_loader.model import ID_RE, LoaderError, clean_link

REGISTRY_PATH = Path(__file__).with_name("registry.json")


def built_in_mods() -> list[dict]:
    try:
        raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LoaderError("The mod list could not be read.") from exc
    items = raw.get("mods") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        raise LoaderError("The mod list could not be read.")
    return [_entry(item) for item in items]


def _entry(item: object) -> dict:
    if not isinstance(item, dict):
        raise LoaderError("The mod list could not be read.")
    mod_id = item.get("id")
    name = item.get("name")
    if not isinstance(mod_id, str) or not ID_RE.fullmatch(mod_id):
        raise LoaderError("The mod list has an id this loader cannot use.")
    if not isinstance(name, str) or not name.strip():
        raise LoaderError("The mod list could not be read.")
    kind = item.get("kind") or "mod"
    if kind not in ("mod", "tool", "plugin"):
        raise LoaderError("The mod list could not be read.")
    return {
        "id": mod_id,
        "name": " ".join(name.split()),
        "description": _note(item.get("description"), "description"),
        "version": _note(item.get("version"), "version", 32),
        "kind": kind,
        "where": _note(item.get("where"), "where"),
        "run": _note(item.get("run"), "run"),
        "notes": _note(item.get("notes"), "notes"),
        "download": clean_link(item.get("download", ""), "download", https_only=True),
        "page": clean_link(item.get("page", ""), "page", https_only=False),
    }


def _note(value: object, field: str, limit: int = 700) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise LoaderError("The mod list could not be read.")
    text = " ".join(value.split())
    if len(text) > limit:
        raise LoaderError(f"The {field} note is too long.")
    return text
