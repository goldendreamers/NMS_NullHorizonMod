"""Write the sci-fi weapons mod folder.

The folder name is the name the game shows. Weapon records are patched into a
decompiled game tree by src/null_horizon/weapons.py and then compiled. This
script writes the text and copies the class clips.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from null_horizon.lang.weapons import build_loctable_mxml, merge_loctable  # noqa: E402

MOD_NAME = "sci-fi weapons"
_CLIPS = Path(__file__).resolve().parent / "animations"


def build(out: Path, merge_loc: Path | None = None) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    table = build_loctable_mxml()
    if merge_loc is not None:
        table = merge_loctable(merge_loc.read_text(encoding="utf-8"), table)
    (out / "LOCTABLE.MXML").write_text(table, encoding="utf-8")
    animations = out / "ANIMATIONS"
    animations.mkdir(parents=True, exist_ok=True)
    for path in sorted(_CLIPS.iterdir()):
        if path.suffix.lower() == ".glb" or path.name == "NOTICE.txt":
            (animations / path.name).write_bytes(path.read_bytes())
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the sci-fi weapons mod folder.")
    parser.add_argument(
        "--out",
        type=Path,
        help="Mod folder. The default is GAMEDATA/MODS/sci-fi weapons under this directory.",
    )
    parser.add_argument(
        "--merge-loc",
        type=Path,
        help="An existing LOCTABLE.MXML. Missing weapon lines are appended into the table this script writes.",
    )
    args = parser.parse_args()
    out = args.out or (Path(__file__).resolve().parent / "GAMEDATA" / "MODS" / MOD_NAME)
    print(build(out, args.merge_loc))


if __name__ == "__main__":
    main()
