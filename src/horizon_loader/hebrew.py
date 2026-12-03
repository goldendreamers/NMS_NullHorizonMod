"""Publish Hebrew only when the loader's language setting is Hebrew.

The game reads English and US English filenames. The Hebrew mod stores its
banks under Hebrew names and its key icons in keycaps/. This step runs on
the staged copy, after the library files have been hashed, so an English
deploy leaves those English files untouched.
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from horizon_loader.model import MARKER

_ID = re.compile(r'<Property name="Id" value="([^"]*)"\s*/>')
_ENGLISH = re.compile(r'<Property name="English" value="([^"]*)"\s*/>')
_COLUMN = re.compile(r'(<Property name="(?:English|USEnglish)" value=")([^"]*)("\s*/>)')
_KEY_DIR = Path("TEXTURES/UI/FRONTEND/INTEXTBUTTONS/KEYBOARD")
_FONT = Path("FONTS/GAME/GAMEFONT.TTF")
_FONT_STASH = Path("font/GAMEFONT.TTF")


def rewrite_loctable(text: str, translations: dict[str, str]) -> str:
    """Replace the English and US English columns for ids in the map."""
    lines = text.splitlines(keepends=True)
    current = None
    out = []
    for line in lines:
        found = _ID.search(line)
        if found:
            current = found.group(1)
        if current in translations:
            value = escape(translations[current], {'"': "&quot;"})
            line = _COLUMN.sub(lambda match, value=value: match.group(1) + value + match.group(3), line)
        out.append(line)
    return "".join(out)


def _marker_id(folder: Path) -> str:
    path = folder / MARKER
    if not path.is_file():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    if isinstance(data, dict) and isinstance(data.get("modId"), str):
        return data["modId"]
    return ""


def _hebrew_folders(staging: Path) -> list[Path]:
    found = []
    for folder in staging.iterdir():
        if not folder.is_dir():
            continue
        language = folder / "LANGUAGE"
        has_banks = language.is_dir() and any(language.glob("NMS_*_HEBREW.MBIN"))
        if has_banks or (folder / "MODSTRINGS.json").is_file() or (folder / "keycaps").is_dir():
            found.append(folder)
    return found


def _translations_path(staging: Path) -> Path | None:
    found = [folder / "MODSTRINGS.json" for folder in _hebrew_folders(staging) if (folder / "MODSTRINGS.json").is_file()]
    for path in found:
        if _marker_id(path.parent) == "hebrew":
            return path
    return found[0] if found else None


def load_translations(staging: Path) -> dict[str, str]:
    path = _translations_path(staging)
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(key): value for key, value in data.items() if isinstance(value, str)}


def _english_by_id(text: str) -> dict[str, str]:
    current = None
    found: dict[str, str] = {}
    for line in text.splitlines():
        id_match = _ID.search(line)
        if id_match:
            current = id_match.group(1)
        column = _ENGLISH.search(line)
        if column and current and current not in found:
            found[current] = html.unescape(column.group(1))
    return found


def _missing_lines(staging: Path, translations: dict[str, str]) -> dict[str, str]:
    missing: dict[str, str] = {}
    for path in staging.rglob("LOCTABLE.MXML"):
        if "keycaps" in path.parts or "backups" in path.parts:
            continue
        for loc_id, english in _english_by_id(path.read_text(encoding="utf-8")).items():
            if loc_id not in translations and english:
                missing.setdefault(loc_id, english)
    return missing


def _read_cache(path: Path | None) -> dict[str, str]:
    table: dict[str, str] = {}
    if path is None or not path.is_file():
        return table
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        source = row.get("s")
        rendered = row.get("t")
        if isinstance(source, str) and isinstance(rendered, str):
            table[source] = rendered
    return table


def _store_cache(path: Path | None, rows: list[tuple[str, str]]) -> None:
    if path is None or not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for source, rendered in rows:
            handle.write(json.dumps({"s": source, "t": rendered}, ensure_ascii=False) + "\n")


def _load_hebrew_module():
    candidates = [Path(__file__).resolve().parents[2] / "mods" / "Hebrew" / "hebrew_loc.py"]
    for path in candidates:
        if not path.is_file():
            continue
        spec = importlib.util.spec_from_file_location("hebrew_loc_runtime", path)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return None


def _google_batch(texts: list[str]) -> list[str]:
    params = [("client", "dict-chrome-ex"), ("sl", "en"), ("tl", "he")]
    for text in texts:
        params.append(("q", text))
    url = "https://clients5.google.com/translate_a/t?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if isinstance(payload, str):
        payload = [payload]
    if payload and isinstance(payload[0], list):
        payload = [item[0] if item else "" for item in payload]
    if len(payload) != len(texts):
        raise ValueError("translator returned the wrong number of lines")
    return ["" if item is None else str(item) for item in payload]


def _chunks(texts: list[str], max_count: int = 20, max_chars: int = 4000):
    batch: list[str] = []
    size = 0
    for text in texts:
        extra = len(text) + 20
        if batch and (len(batch) >= max_count or size + extra > max_chars):
            yield batch
            batch = []
            size = 0
        batch.append(text)
        size += extra
    if batch:
        yield batch


def default_translator(texts: list[str]) -> list[str]:
    """Turn new mod lines into visual Hebrew. A failed request leaves English."""
    module = _load_hebrew_module()
    if module is None:
        raise FileNotFoundError("hebrew_loc.py")
    prepared = [module.prepare(source) for source in texts]
    pending = [job.mt_input for job in prepared if job.final is None]
    rendered: dict[str, str] = {}
    for batch in _chunks(pending):
        translated = _google_batch(batch)
        rendered.update(zip(batch, translated))
    results = []
    for job in prepared:
        if job.final is not None:
            results.append(job.final)
        elif job.mt_input in rendered:
            results.append(module.finish(job, rendered[job.mt_input]))
        else:
            results.append(job.source)
    return results


def _fill_missing(translations: dict[str, str], missing: dict[str, str], cache_path: Path | None, translator) -> None:
    if not missing:
        return
    by_english: dict[str, list[str]] = {}
    for loc_id, english in missing.items():
        by_english.setdefault(english, []).append(loc_id)
    cached = _read_cache(cache_path)
    needed = [text for text in by_english if text not in cached]
    if needed:
        try:
            rendered = translator(needed)
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError, json.JSONDecodeError, TimeoutError, OSError):
            rendered = None
        if rendered is not None and len(rendered) == len(needed):
            rows = list(zip(needed, rendered))
            _store_cache(cache_path, rows)
            cached.update(dict(rows))
    for english, ids in by_english.items():
        if english not in cached:
            continue
        for loc_id in ids:
            translations[loc_id] = cached[english]


def _materialize(folder: Path) -> None:
    language = folder / "LANGUAGE"
    if not language.is_dir():
        return
    for heb in sorted(language.glob("NMS_*_HEBREW.MBIN")):
        data = heb.read_bytes()
        stem = heb.name[: -len("_HEBREW.MBIN")]
        for suffix in ("_ENGLISH.MBIN", "_USENGLISH.MBIN"):
            (language / f"{stem}{suffix}").write_bytes(data)


def _publish_font(folder: Path) -> None:
    stash = folder / _FONT_STASH
    if not stash.is_file():
        return
    dest = folder / _FONT
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(stash.read_bytes())


def _publish_keys(folder: Path) -> None:
    stash = folder / "keycaps"
    if not stash.is_dir():
        return
    dest = folder / _KEY_DIR
    dest.mkdir(parents=True, exist_ok=True)
    for dds in sorted(stash.glob("*.DDS")):
        (dest / dds.name).write_bytes(dds.read_bytes())


def _prune_empty(folder: Path, start: Path) -> None:
    current = start
    while current != folder and current.is_dir():
        if any(current.iterdir()):
            return
        parent = current.parent
        current.rmdir()
        current = parent


def _hide_overrides(folder: Path) -> None:
    keyboard = folder / _KEY_DIR
    if keyboard.is_dir():
        shutil.rmtree(keyboard)
        _prune_empty(folder, keyboard.parent)
    font = folder / _FONT
    if font.is_file():
        font.unlink()
        _prune_empty(folder, font.parent)


def _rewrite_tables(staging: Path, translations: dict[str, str]) -> None:
    if not translations:
        return
    for path in staging.rglob("LOCTABLE.MXML"):
        if "keycaps" in path.parts or "backups" in path.parts:
            continue
        original = path.read_text(encoding="utf-8")
        updated = rewrite_loctable(original, translations)
        if updated != original:
            path.write_text(updated, encoding="utf-8")


def apply_deployed_language(
    staging: Path,
    language: str,
    cache_path: Path | None = None,
    translator=None,
) -> None:
    """Make the staged mods match the language setting.

    English removes the Hebrew font and key icons from the Hebrew package
    and leaves every LOCTABLE in the language it was written in.
    Hebrew publishes the Hebrew banks under the English filenames the game
    loads, publishes the key icons, and writes Hebrew into the English and
    US English columns.
    """
    folders = _hebrew_folders(staging)
    if language != "hebrew":
        for folder in folders:
            _hide_overrides(folder)
        return
    for folder in folders:
        _materialize(folder)
        _publish_font(folder)
        _publish_keys(folder)
    translations = load_translations(staging)
    missing = _missing_lines(staging, translations)
    _fill_missing(translations, missing, cache_path, translator or default_translator)
    _rewrite_tables(staging, translations)
