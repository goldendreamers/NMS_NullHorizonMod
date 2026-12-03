# Null Horizon

An AI-made mission mod for No Man's Sky. It adds the Null Horizon story on top of the normal game: a choice to run or fight, hunters that still find a runner, a crew that leaves together, and a lattice that hits back if you stay.

**This mod was made by AI (Cursor), with human playtesting by Nimrod.** See [AI_MADE.txt](AI_MADE.txt).

## What you play

- **Run or fight.** You can switch later from Change Protocol. Close this, or press back, ends that call. It does not pop back up on its own.
- **The ship.** After every warp the ship calls. It wants you to stand in the system you just entered, and it gets meaner each time you leave. Hang up, or press back, ends that call. The next warp starts the next one.
- **Ghost Run.** You are not safe. Three hunters arrive one at a time. The long gap between them is the null interval. Sable, who keeps a paper margin the lattice cannot index, calls the first gap borrowed quiet. Then she stamps a manifest she refuses to finish, Iris, Keel, and Vess meet you at a radio mast, and you warp to a new star system. The crew calls that system a quiet star. Sable will not write the name. Ask the contact.
- **Stand & Fight.** Clear the first squadron, break a monolith cipher, plant a haven. The lattice then speaks. The only way on is to fight it. It sends its own craft: flankers, a gunship wing, a harvester that brings shield generators, then a swarm. A runner gets slow scouts instead. After each wave it loses, it refiles you. Destroy each wave.
- **Three hails.** Iris keeps the archives, Keel watches the docks, Vess keeps the havens. Open them from the log. They do not pop on their own.
- **You start alone.** Iris, Keel, and Vess are not handed to you. Open You Start Alone. Iris is at a ruin, Keel is at a crashed freighter, and Vess is inside a shelter. Ask each one to join. The animal stays in the hail for the whole conversation. Hatch the egg that person gives you and call them from the companion register. Sable is not crew.
- **The settlement.** Planetary settlements were keeping animals off the square and repeating the corner hint. Animals can appear in the square, more settlers can be present, and a corner reminder stays about a minute and then stops coming back. The mission log still has the task.
- **Empty worlds.** A lifeless planet comes up with broken ground: shorter continents, more shelves, arches, and lumps. Strange buildings are spaced across that ground, so you meet the next one by travelling. The whole planet is not coated. Ground you already walked keeps its old shape until that planet generates again. Lived-in worlds keep their own buildings.
- **Dragons are cool.** Dragons, the void wyrm, and kobolds are a separate mod. Its folder is `GAMEDATA/MODS/dragons are cool`. The notes for that mod are [mods/dragons_are_cool/README.md](mods/dragons_are_cool/README.md).
- **Sci-fi weapons.** Six classes, ten weapons in each, four tiers on every weapon, a charge bar refilled by the weapon's element, and upgrades sold by a dealer who is not on every station. Ultimate weapons are added only when dragon horn, blood, and scale are already real items. The notes are [file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/sci_fi_weapons/README.md](file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/sci_fi_weapons/README.md).
- **Sanctuary gate.** Both endings still lead to a planetary portal.

The local contact at `http://127.0.0.1:17420/talk` is optional and stays outside the game. It remembers your name and gives one direction, not a checklist. The mission log keeps the exact steps. The contact needs the AI daemon and Ollama on the same PC. The missions themselves do not. NPC conversations use the game's own options.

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

The hook source is [src/proxy_dll/xinput9_1_0.c](src/proxy_dll/xinput9_1_0.c). It searches the running executable for the text functions. On build 27085133 those are `0x2c4d3d0` and `0x2c4d5a0`. Zero matches, or more than one match, is logged and skipped.

A new mod starts from the SDK. The handbook is [sdk/README.md](sdk/README.md).

```bash
./nms-sdk doctor
./nms-sdk new MyCrate --id MyCrate --name "My Crate"
./nms-sdk import model.blend --project MyCrate --name CRATE
./nms-sdk text MyCrate --id MY_CRATE --text "A crate."
./nms-sdk build MyCrate
```

`import` reads GLB, glTF, and OBJ itself. A Blender file, FBX, Collada, STL, or PLY file is exported through Blender. Set `BLENDER` when the executable is not on `PATH`.

The dragon mod is built with `python3 mods/dragons_are_cool/build.py`. A GLB at `src/null_horizon/assets/dragon.glb` replaces the built-in body. The packer is [src/null_horizon/geometry.py](src/null_horizon/geometry.py).

## VR

Community VR mods that make the official VR mode feel less like a flat game dropped into a headset are listed in [MODPACK.md](MODPACK.md). That file is a manifest and an install order. It does not contain those authors' files.

## Tests

```bash
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
```
