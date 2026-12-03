#!/usr/bin/env python3
"""Translate this project's mod sentences into the Hebrew mod's string map.

Story, dragon, kobold, and weapon lines are included. The map is a loc id
to visual Hebrew. The loader writes those lines into a deployed LOCTABLE
only when the Hebrew setting is on. English columns in the source mods stay
English.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(ROOT))

import build_hebrew  # noqa: E402
from hebrew_loc import strip_nikud, to_visual  # noqa: E402
from mod_data.build_null_horizon_mxml import (  # noqa: E402
    DRAGON_LOC_ENTRIES,
    KOBOLD_LOC_ENTRIES,
    LOC_ENTRIES,
)
from null_horizon.lang.weapons import english_rows  # noqa: E402

INSTALL = ROOT / "GAMEDATA" / "MODS" / "Hebrew"
MOD_CACHE = ROOT / ".work" / "mod-cache.jsonl"

# Google leaves these titles in English. The subtitle is translated and the
# whole line is stored in the same visual order as the other strings.
_TITLE = {
    "NH_BOW_NAME": "קשת קו הכוכבים",
    "NH_ESC_TITLE_1": "Null Horizon: ריצת רפאים",
    "NH_EVAC_VESS_TITLE": "וס",
    "NH_KEEL_TITLE_1": "Null Horizon: מצא את קיל",
    "NH_SW_TITLE_1": "Null Horizon: שנה פרוטוקול",
    "NH_VESS_TITLE": "וס",
    "NH_VESS_TITLE_1": "Null Horizon: מצא את וס",
    "NH_WYRM_TITLE_1": "Null Horizon: ויירם הריק",
}


def collect() -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    rows.extend(LOC_ENTRIES)
    rows.extend(DRAGON_LOC_ENTRIES)
    rows.extend(KOBOLD_LOC_ENTRIES)
    rows.extend(english_rows())
    return rows


def main() -> None:
    rows = collect()
    sources = []
    seen = set()
    for _loc_id, text in rows:
        if text not in seen:
            seen.add(text)
            sources.append(text)
    vanilla = build_hebrew.load_cache()
    build_hebrew.CACHE = MOD_CACHE
    mod_cache = build_hebrew.load_cache()
    table = dict(vanilla)
    table.update(mod_cache)
    build_hebrew.translate_missing(table, sources)
    mapping: dict[str, str] = {}
    conflicts = []
    for loc_id, text in rows:
        rendered = table.get(text, text)
        previous = mapping.get(loc_id)
        if previous is not None and previous != rendered:
            conflicts.append(loc_id)
        mapping[loc_id] = rendered
    for loc_id, logical in _TITLE.items():
        if loc_id not in mapping:
            raise SystemExit("missing title %s" % loc_id)
        mapping[loc_id] = to_visual(strip_nikud(logical))
    if conflicts:
        raise SystemExit("one id has two Hebrew lines: %s" % ", ".join(conflicts))
    INSTALL.mkdir(parents=True, exist_ok=True)
    dest = INSTALL / "MODSTRINGS.json"
    dest.write_text(json.dumps(mapping, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    kept = sum(1 for _loc_id, text in rows if mapping[_loc_id] == text and any(ch.isascii() and ch.isalpha() for ch in text))
    print("ids %s unique %s kept-english %s" % (len(mapping), len(sources), kept), flush=True)
    print("wrote %s" % dest, flush=True)


if __name__ == "__main__":
    main()
