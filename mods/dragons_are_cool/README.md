# dragons are cool

A separate No Man's Sky mod. It is not Null Horizon. Dragons, the void wyrm, and kobolds live here.

The game loads it from `GAMEDATA/MODS/dragons are cool`, next to `GAMEDATA/MODS/NullHorizon`. Both folders can be installed together. This folder holds the dragon and kobold models, the items, the air tables, and the NPC table.

The game keeps one text file and one mission file. `LOCTABLE.MXML` and `MODMISSIONTABLE.MBIN` are therefore the same in both folders, and each copy contains the story lines and the hunt and wyrm missions.

Three tables stay in Null Horizon because the story edits those same files: creature globals, the pulse encounter table, and the ship attack table. Putting a second copy in this folder would make the game keep only one of them.

Build the text, missions, and models from the repository root:

```bash
python3 mods/dragons_are_cool/build.py
```

Compile `MODMISSIONTABLE.MXML` with MBINCompiler and install the `.MBIN`. Keep `LOCTABLE.MXML`. The vanilla tables the dragons patch are applied with `python3 src/null_horizon/dragons.py` on a decompiled game tree, then compiled into this folder. Those vanilla files are not part of the repository.

None of this has been playtested.
