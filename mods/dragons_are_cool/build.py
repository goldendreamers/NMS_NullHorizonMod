"""Write the dragons are cool mod folder.

The folder name is the name the game shows. It is separate from Null Horizon.
The game keeps one text file and one mission file, so this folder writes the
same two files the story folder writes. Planets, settlements, creature rules,
and the notification timer are not in either folder.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mod_data.build_null_horizon_mxml import (  # noqa: E402
    build_shared_loctable_mxml,
    build_shared_mission_mxml,
)
from null_horizon.geometry import write_dragon_model  # noqa: E402
from null_horizon.kobolds import write_knowledge_stones, write_skins  # noqa: E402

MOD_NAME = "dragons are cool"


def build(out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    (out / "LOCTABLE.MXML").write_text(build_shared_loctable_mxml(), encoding="utf-8")
    write_dragon_model(out)
    write_skins(out)
    write_knowledge_stones(out)
    missions = out / "METADATA" / "SIMULATION" / "MISSIONS" / "TABLES"
    missions.mkdir(parents=True, exist_ok=True)
    (missions / "MODMISSIONTABLE.MXML").write_text(build_shared_mission_mxml(), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the dragons are cool mod.")
    parser.add_argument(
        "--out",
        type=Path,
        help="Mod folder. The default is GAMEDATA/MODS/dragons are cool under this directory.",
    )
    args = parser.parse_args()
    out = args.out or (Path(__file__).resolve().parent / "GAMEDATA" / "MODS" / MOD_NAME)
    print(build(out))


if __name__ == "__main__":
    main()
