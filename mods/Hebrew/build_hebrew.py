#!/usr/bin/env python3
"""Build the Hebrew language mod from the Cosmos 7.06 English banks.

The English MXML banks live in mods/Hebrew/.work/src (not part of the
install). The installable result is mods/Hebrew/GAMEDATA/MODS/Hebrew.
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

from hebrew_loc import apply_table, finish, prepare, repair_stored

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".work"
SRC = WORK / "src"
CACHE = WORK / "cache-v1.jsonl"
MXML_OUT = WORK / "mxml"
INSTALL = ROOT / "GAMEDATA" / "MODS" / "Hebrew"
LANGUAGE = INSTALL / "LANGUAGE"
FONT_PATH = INSTALL / "FONTS" / "GAME" / "GAMEFONT.TTF"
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

_LATIN_FONT = "https://cdn.jsdelivr.net/fontsource/fonts/noto-sans@5.2.5/latin-400-normal.ttf"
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
        shutil.copy2(mbin, LANGUAGE / mbin.name)
        us_name = mbin.name.replace("_ENGLISH.MBIN", "_USENGLISH.MBIN")
        shutil.copy2(mbin, LANGUAGE / us_name)
        print("installed %s and %s" % (mbin.name, us_name), flush=True)


def _download(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        dest.write_bytes(response.read())


def build_font():
    from fontTools.merge import Merger
    from fontTools.ttLib import TTFont

    latin = WORK / "fonts" / "NotoSans-Regular.ttf"
    hebrew = WORK / "fonts" / "NotoSansHebrew-Regular.ttf"
    _download(_LATIN_FONT, latin)
    _download(_HEBREW_FONT, hebrew)
    merged = Merger().merge([str(latin), str(hebrew)])
    name = merged["name"]
    for record in name.names:
        if record.nameID == 1:
            record.string = "Roboto"
        elif record.nameID == 2:
            record.string = "Regular"
        elif record.nameID == 4:
            record.string = "Roboto Regular"
        elif record.nameID == 6:
            record.string = "Roboto-Regular"
        elif record.nameID == 16:
            record.string = "Roboto"
    FONT_PATH.parent.mkdir(parents=True, exist_ok=True)
    merged.save(str(FONT_PATH))
    font = TTFont(str(FONT_PATH))
    cmap = font.getBestCmap() or {}
    missing = [cp for cp in (0x41, 0x5A, 0x30, 0x25, 0x05D0, 0x05EA) if cp not in cmap]
    if missing:
        raise RuntimeError("font is missing codepoints %s" % missing)
    print("font %s (%s bytes)" % (FONT_PATH, FONT_PATH.stat().st_size), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[], help="bank filename, repeatable")
    parser.add_argument("--skip-font", action="store_true")
    parser.add_argument("--skip-compile", action="store_true")
    args = parser.parse_args()
    banks = tuple(args.only) if args.only else _BANKS
    for name in banks:
        if not (SRC / name).exists():
            sys.exit("missing %s" % (SRC / name))

    if not args.skip_font:
        build_font()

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
