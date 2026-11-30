# Null Horizon

An AI-made mission mod for No Man's Sky. It adds the Null Horizon story on top of the normal game: a choice to run or fight, hunters that still find a runner, a crew that leaves together, and a lattice that hits back if you stay.

**This mod was made by AI (Cursor), with human playtesting by Nimrod.** See [AI_MADE.txt](file:///Users/goldendreamers/quest/NMS_NullHorizonMod/AI_MADE.txt).

## What you play

- **The Ultimatum.** Run, or stand and fight. You can change that later from Change Protocol.
- **Ghost Run.** You are not safe. Three hunters arrive one at a time. The long gap between them is the null interval. Sable, who keeps a paper margin the lattice cannot index, calls the first gap borrowed quiet. Then she stamps a manifest she refuses to finish, Iris, Keel, and Vess meet you at a radio mast, and you warp to a new star system. The crew calls that system a quiet star. Sable will not write the name. Ask the contact.
- **Stand & Fight.** Clear the first squadron, break a monolith cipher, plant a haven. The lattice then speaks. The only way on is to fight it. Flankers, a gunship wing, a harvester, then the swarm. After each wave it loses, it refiles you. Destroy each wave.
- **Field marks and orbit.** Wreck, cache, spire, radio mast, boundary stone, trade spur, plus an orbital dock and a derelict hull.
- **Three hails.** Iris keeps the archives, Keel watches the docks, Vess keeps the havens. Open them from the log. They do not pop on their own.
- **Sanctuary gate.** Both endings still lead to a planetary portal.

The local contact at `http://127.0.0.1:17420/talk` is optional. It remembers your name and gives one direction, not a checklist. The mission log keeps the exact steps. The contact needs the AI daemon and Ollama on the same PC. The missions themselves do not.

## Install

1. Copy `GAMEDATA/MODS/NullHorizon` into the No Man's Sky folder.
2. Copy `Binaries/xinput9_1_0.dll` into the game's `Binaries` folder. This file is the text hook. Do not let another mod replace it.
3. In Steam, set the launch options to:

```text
WINEDLLOVERRIDES="xinput9_1_0=n,b" %command%
```

4. Quit No Man's Sky completely and start it again. Mission data loads at startup, not when you load a save.
5. If you were already on Ghost Run or Stand & Fight, open Change Protocol and choose that path again. That starts the slow sweep, or clears it when you turn to fight.

## Build

From this folder, on a machine with MBINCompiler 7.15 and a Windows-target C compiler:

```bash
python3 src/mod_data/build_null_horizon_mxml.py --out /tmp/NullHorizon
```

Compile `MODMISSIONTABLE.MXML` to `MODMISSIONTABLE.MBIN`, then remove the mission MXML from the folder you install. Keep `LOCTABLE.MXML`.

The hook source is [src/proxy_dll/xinput9_1_0.c](file:///Users/goldendreamers/quest/NMS_NullHorizonMod/src/proxy_dll/xinput9_1_0.c). It was built for No Man's Sky build id 26924890. A signature mismatch is logged and skipped instead of crashing.

## VR

Community VR mods that make the official VR mode feel less like a flat game dropped into a headset are listed in [MODPACK.md](file:///Users/goldendreamers/quest/NMS_NullHorizonMod/MODPACK.md). That file is a manifest and an install order. It does not contain those authors' files.

## Tests

```bash
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
```
