"""Share the mods a save has turned on, and match a friend's list.

Installed mods do not count. Only the mods enabled on the save do.
A missing mod is downloaded from an https zip when the list has one,
or left as a page link when it does not.
"""

from __future__ import annotations

import base64
import json
import urllib.parse
import urllib.request

from horizon_loader import files as file_tools
from horizon_loader.model import ID_RE, LoaderError, clean_link

JOIN_KIND = "horizon-join"
MAX_JOIN_CHARS = 100_000
MAX_JOIN_MODS = 200


def encode_join_card(card: dict) -> str:
    payload = {
        "kind": JOIN_KIND,
        "v": 1,
        "name": card.get("name") or "Friends",
        "mods": [_public_mod(mod) for mod in card.get("mods") or []],
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_join_card(text: str) -> dict:
    stripped = str(text or "").strip()
    if not stripped:
        raise LoaderError("Paste the join code from your friend.")
    if len(stripped) > MAX_JOIN_CHARS:
        raise LoaderError("That join code is too long.")
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise LoaderError("That join code could not be read.") from exc
    else:
        cleaned = "".join(stripped.split())
        padding = "=" * (-len(cleaned) % 4)
        try:
            raw = base64.urlsafe_b64decode(cleaned + padding)
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise LoaderError("That join code could not be read.") from exc
    if not isinstance(data, dict) or data.get("kind") != JOIN_KIND or data.get("v") != 1:
        raise LoaderError("That join code could not be read.")
    name = data.get("name") or "Friends"
    if not isinstance(name, str):
        raise LoaderError("That join code could not be read.")
    name = " ".join(name.split()) or "Friends"
    if len(name) > 48:
        name = name[:48].rstrip()
    raw_mods = data.get("mods") or []
    if not isinstance(raw_mods, list):
        raise LoaderError("That join code could not be read.")
    if len(raw_mods) > MAX_JOIN_MODS:
        raise LoaderError("That join code lists too many mods.")
    mods = []
    seen: set[str] = set()
    for item in raw_mods:
        mod = _read_mod(item)
        if mod["id"] in seen:
            raise LoaderError("That join code lists a mod twice.")
        seen.add(mod["id"])
        mods.append(mod)
    return {"kind": JOIN_KIND, "v": 1, "name": name, "mods": mods}


def match_saves(wanted: list[str], saves: list[dict]) -> list[dict]:
    """Saves whose enabled mods are the same set as the friend's list."""
    wanted_set = set(wanted)
    ready = []
    for save in saves:
        mods = list(save.get("mods") or [])
        kind = save.get("kind")
        if not wanted:
            matches = kind == "vanilla" or (kind == "modded" and not mods)
            order_differs = False
        else:
            matches = (
                kind == "modded"
                and len(mods) == len(wanted)
                and len(set(mods)) == len(mods)
                and set(mods) == wanted_set
            )
            order_differs = matches and mods != list(wanted)
        if not matches:
            continue
        ready.append(
            {
                "slot": save.get("slot"),
                "name": save.get("name") or "",
                "kind": kind,
                "orderDiffers": order_differs,
            }
        )
    ready.sort(key=lambda item: item["slot"] or 0)
    return ready


def fetch_https(url: str) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise LoaderError("Downloads have to be https links.")
    request = urllib.request.Request(url, headers={"User-Agent": "HorizonLoader"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            final = urllib.parse.urlparse(response.geturl())
            if final.scheme.lower() != "https" or not final.hostname:
                raise LoaderError("The download left https.")
            chunks = []
            total = 0
            while True:
                block = response.read(256 * 1024)
                if not block:
                    break
                total += len(block)
                if total > file_tools.MAX_ZIP_BYTES:
                    raise LoaderError("That download is too large.")
                chunks.append(block)
            return b"".join(chunks)
    except LoaderError:
        raise
    except Exception as exc:
        raise LoaderError("The download did not finish.") from exc


def _public_mod(mod: dict) -> dict:
    public = {
        "id": mod["id"],
        "name": mod.get("name") or mod["id"],
        "version": mod.get("version") or "0",
    }
    if mod.get("download"):
        public["download"] = mod["download"]
    if mod.get("page"):
        public["page"] = mod["page"]
    return public


def _read_mod(item: object) -> dict:
    if not isinstance(item, dict):
        raise LoaderError("That join code could not be read.")
    mod_id = item.get("id")
    if not isinstance(mod_id, str) or not ID_RE.fullmatch(mod_id):
        raise LoaderError("That join code has a mod this loader cannot use.")
    name = item.get("name") or mod_id
    if not isinstance(name, str):
        raise LoaderError("That join code could not be read.")
    name = " ".join(name.split()) or mod_id
    if len(name) > 80:
        name = name[:80].rstrip()
    version = item.get("version") or "0"
    if not isinstance(version, str):
        raise LoaderError("That join code could not be read.")
    version = version.strip() or "0"
    if len(version) > 32:
        version = version[:32]
    download = clean_link(item.get("download", ""), "download", https_only=True)
    page = clean_link(item.get("page", ""), "page", https_only=False)
    return {"id": mod_id, "name": name, "version": version, "download": download, "page": page}
