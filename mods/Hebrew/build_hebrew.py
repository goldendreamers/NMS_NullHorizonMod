#!/usr/bin/env python3
"""Build the Hebrew language mod from the Cosmos 7.06 English banks.

The English MXML banks live in mods/Hebrew/.work/src (not part of the
install). The installable result is mods/Hebrew/GAMEDATA/MODS/Hebrew.
Compiled banks are stored as NMS_*_HEBREW.MBIN. The loader publishes
English filenames only while the Hebrew setting is on.
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from hebrew_keys import build_keys
from hebrew_loc import apply_table, finish, prepare, repair_stored

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".work"
SRC = WORK / "src"
CACHE = WORK / "cache-v1.jsonl"
MXML_OUT = WORK / "mxml"
INSTALL = ROOT / "GAMEDATA" / "MODS" / "Hebrew"
LANGUAGE = INSTALL / "LANGUAGE"
FONT_PATH = INSTALL / "font" / "GAMEFONT.TTF"
COMPILER = WORK / "tools" / "MBINCompiler-macOS" / "MBINCompiler"
DOTNET = WORK / "dotnet"

_ENGLISH = re.compile(r'<Property name="English" value="([^"]*)" />')
_BANKS = (
    "NMS_LOC1_ENGLISH.MXML",
    "NMS_LOC4_ENGLISH.MXML",
    "NMS_LOC5_ENGLISH.MXML",
    "NMS_LOC6_ENGLISH.MXML",
    "NMS_LOC7_ENGLISH.MXML",
    "NMS_LOC8_ENGLISH.MXML",
    "NMS_LOC9_ENGLISH.MXML",
    "NMS_UPDATE3_ENGLISH.MXML",
    "NMS_LOC10_ENGLISH.MXML",
)

_LATIN_FONT = "https://cdn.jsdelivr.net/gh/googlefonts/roboto@main/src/hinted/Roboto-Regular.ttf"
_HEBREW_FONT = "https://cdn.jsdelivr.net/fontsource/fonts/noto-sans-hebrew@5.2.5/hebrew-400-normal.ttf"


def english_values(text):
    for match in _ENGLISH.finditer(text):
        yield html.unescape(match.group(1))


def load_cache():
    table = {}
    if not CACHE.exists():
        return table
    with CACHE.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            table[row["s"]] = row["t"]
    return table


def append_cache(rows):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with CACHE.open("a", encoding="utf-8") as handle:
        for source, rendered in rows:
            handle.write(json.dumps({"s": source, "t": rendered}, ensure_ascii=False) + "\n")


def translate_batch(texts):
    params = [("client", "dict-chrome-ex"), ("sl", "en"), ("tl", "he")]
    for text in texts:
        params.append(("q", text))
    url = "https://clients5.google.com/translate_a/t?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if isinstance(payload, str):
        payload = [payload]
    if payload and isinstance(payload[0], list):
        payload = [item[0] if item else "" for item in payload]
    if len(payload) != len(texts):
        raise ValueError("translator returned %s lines for %s" % (len(payload), len(texts)))
    return ["" if item is None else str(item) for item in payload]


def translate_resilient(texts):
    delay = 1.5
    for _attempt in range(6):
        try:
            return translate_batch(texts)
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError, json.JSONDecodeError, TimeoutError):
            if len(texts) > 1 and _attempt >= 2:
                mid = len(texts) // 2
                return translate_resilient(texts[:mid]) + translate_resilient(texts[mid:])
            time.sleep(delay)
            delay = min(delay * 2, 30)
    raise RuntimeError("translation failed after retries")


def chunks(items, max_count, max_chars):
    batch = []
    size = 0
    for item in items:
        extra = len(item[1]) + 20
        if batch and (len(batch) >= max_count or size + extra > max_chars):
            yield batch
            batch = []
            size = 0
        batch.append(item)
        size += extra
    if batch:
        yield batch


def translate_missing(table, sources):
    pending = []
    prepared = {}
    for source in sources:
        if source in table:
            continue
        job = prepare(source)
        prepared[source] = job
        if job.final is not None:
            table[source] = job.final
        else:
            pending.append((source, job.mt_input))
    done_now = [(s, table[s]) for s, job in prepared.items() if job.final is not None]
    if done_now:
        append_cache(done_now)

    total = len(pending)
    finished = 0
    started = time.time()
    for batch in chunks(pending, max_count=30, max_chars=4500):
        translated = translate_resilient([item[1] for item in batch])
        rows = []
        for (source, _mt), rendered in zip(batch, translated):
            final = finish(prepared[source], rendered)
            table[source] = final
            rows.append((source, final))
        append_cache(rows)
        finished += len(batch)
        elapsed = max(time.time() - started, 0.001)
        print(
            "translated %s/%s (%.1f/s)" % (finished, total, finished / elapsed),
            flush=True,
        )
        time.sleep(0.08)
    return table


def write_banks(table, banks):
    MXML_OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for name in banks:
        source = (SRC / name).read_text(encoding="utf-8")
        updated = apply_table(source, table)
        dest = MXML_OUT / name
        dest.write_text(updated, encoding="utf-8")
        written.append(dest)
        print("wrote %s" % dest, flush=True)
    return written


def compile_banks(paths):
    LANGUAGE.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["DOTNET_ROOT"] = str(DOTNET)
    env["PATH"] = str(DOTNET) + os.pathsep + env.get("PATH", "")
    for path in paths:
        print("compile %s" % path.name, flush=True)
        existing = path.with_suffix(".MBIN")
        if existing.exists():
            existing.unlink()
        subprocess.check_call([str(COMPILER), str(path)], cwd=str(path.parent), env=env)
        mbin = path.with_suffix(".MBIN")
        hebrew_name = mbin.name.replace("_ENGLISH.MBIN", "_HEBREW.MBIN")
        shutil.copy2(mbin, LANGUAGE / hebrew_name)
        for stale_name in (mbin.name, mbin.name.replace("_ENGLISH.MBIN", "_USENGLISH.MBIN")):
            stale = LANGUAGE / stale_name
            if stale.exists() and stale.name != hebrew_name:
                stale.unlink()
        print("installed %s" % hebrew_name, flush=True)


def _download(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        dest.write_bytes(response.read())


def build_font():
    """Add Hebrew letters to Roboto, which is the face the menu already loads.

    A tiny Noto subset made every Hebrew letter draw as an empty box.
    """
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont

    latin = WORK / "fonts" / "Roboto-Regular.ttf"
    hebrew = WORK / "fonts" / "NotoSansHebrew-Regular.ttf"
    _download(_LATIN_FONT, latin)
    _download(_HEBREW_FONT, hebrew)
    base = TTFont(str(latin))
    extra = TTFont(str(hebrew))
    scale = base["head"].unitsPerEm / extra["head"].unitsPerEm
    source = extra.getBestCmap() or {}
    tables = [table for table in base["cmap"].tables if table.format in (4, 12)]
    if not tables:
        raise RuntimeError("Roboto has no Unicode cmap")
    glyf = base["glyf"]
    metrics = base["hmtx"].metrics
    order = base.getGlyphOrder()
    added = 0
    for codepoint, glyph_name in sorted(source.items()):
        if not (0x0590 <= codepoint <= 0x05FF) or any(codepoint in table.cmap for table in tables):
            continue
        recorded = DecomposingRecordingPen(extra.getGlyphSet())
        extra.getGlyphSet()[glyph_name].draw(recorded)
        pen = TTGlyphPen(None)
        recorded.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        name = "heb%04X" % codepoint
        glyf[name] = pen.glyph()
        advance, left = extra["hmtx"][glyph_name]
        metrics[name] = (int(round(advance * scale)), int(round(left * scale)))
        order.append(name)
        for table in tables:
            table.cmap[codepoint] = name
        added += 1
    final = []
    seen = set()
    for name in order:
        if name in glyf.glyphs and name not in seen:
            final.append(name)
            seen.add(name)
    for name in glyf.glyphs:
        if name not in seen:
            final.append(name)
            seen.add(name)
    glyf.glyphOrder = final
    base.setGlyphOrder(final)
    base["maxp"].numGlyphs = len(final)
    base["hhea"].numberOfHMetrics = len(final)
    ranges = base["OS/2"]
    ranges.ulUnicodeRange1 |= 0x800
    ranges.usLastCharIndex = max(ranges.usLastCharIndex, 0x05FF)
    FONT_PATH.parent.mkdir(parents=True, exist_ok=True)
    base.save(str(FONT_PATH))
    font = TTFont(str(FONT_PATH))
    cmap = font.getBestCmap() or {}
    missing = [cp for cp in (0x41, 0x5A, 0x30, 0x25, 0x05D0, 0x05EA) if cp not in cmap]
    if missing:
        raise RuntimeError("font is missing codepoints %s" % missing)
    print("font %s (%s bytes, %s hebrew glyphs)" % (FONT_PATH, FONT_PATH.stat().st_size, added), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[], help="bank filename, repeatable")
    parser.add_argument("--skip-font", action="store_true")
    parser.add_argument("--skip-keys", action="store_true")
    parser.add_argument("--skip-compile", action="store_true")
    args = parser.parse_args()
    banks = tuple(args.only) if args.only else _BANKS
    for name in banks:
        if not (SRC / name).exists():
            sys.exit("missing %s" % (SRC / name))

    if not args.skip_font:
        build_font()
    if not args.skip_keys:
        build_keys()

    table = {source: repair_stored(source, rendered) for source, rendered in load_cache().items()}
    sources = []
    seen = set()
    for name in banks:
        for value in english_values((SRC / name).read_text(encoding="utf-8")):
            if value not in seen:
                seen.add(value)
                sources.append(value)
    print("unique strings %s, cached %s" % (len(sources), sum(1 for s in sources if s in table)), flush=True)
    translate_missing(table, sources)
    written = write_banks(table, banks)
    if not args.skip_compile:
        compile_banks(written)
    hebrew = 0
    kept = 0
    for source in sources:
        rendered = table.get(source, source)
        if rendered == source:
            kept += 1
        elif any("\u0590" <= ch <= "\u05ff" for ch in rendered):
            hebrew += 1
    print("hebrew %s kept-english %s" % (hebrew, kept), flush=True)


if __name__ == "__main__":
    main()
